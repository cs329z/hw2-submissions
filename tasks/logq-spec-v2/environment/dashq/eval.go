// Evaluation, ported from the dashboard's TypeScript engine.
//
// The TypeScript behavior this keeps:
//   - exists(path) is Object.hasOwn(obj, key): true for a key set to null.
//   - comparisons treat null like a missing field.
//   - numeric strings use JavaScript Number() (trimmed, exponents, hex),
//     except that the empty or blank string is not a number.
//   - string ordering and pattern matching work on UTF-16 code units.
//   - `~` lowercases both sides before matching.
//   - `!=` on an array is `arr.some(e => !eq(e, v))`.
package main

import (
	"math"
	"math/big"
	"regexp"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf16"
)

type missingT struct{}

var missing = missingT{}

// lookup follows a dotted path. present reports Object.hasOwn(obj, key) at the
// last step (own keys only: "constructor" is not a field of {}).
func lookup(record *Obj, path string) (value interface{}, present bool) {
	var current interface{} = record
	for _, key := range strings.Split(path, ".") {
		obj, ok := current.(*Obj)
		if !ok {
			return missing, false
		}
		v, ok := obj.Vals[key]
		if !ok {
			return missing, false
		}
		current = v
	}
	return current, true
}

func isJSSpace(r rune) bool {
	switch r {
	case '\t', '\n', '\v', '\f', '\r', ' ', 0xa0, 0x1680, 0x2028, 0x2029, 0x202f, 0x205f, 0x3000, 0xfeff:
		return true
	}
	return r >= 0x2000 && r <= 0x200a
}

var (
	decimalRe = regexp.MustCompile(`^[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?$`)
	hexRe     = regexp.MustCompile(`^0[xX][0-9a-fA-F]+$`)
	octalRe   = regexp.MustCompile(`^0[oO][0-7]+$`)
	binaryRe  = regexp.MustCompile(`^0[bB][01]+$`)
)

// jsNumber is JavaScript Number(s), with the dashboard's guard that a blank
// string is not a number. ok is false where Number(s) would be NaN.
func jsNumber(s string) (float64, bool) {
	t := strings.TrimFunc(s, isJSSpace)
	if t == "" {
		return 0, false
	}
	switch t {
	case "Infinity", "+Infinity":
		return math.Inf(1), true
	case "-Infinity":
		return math.Inf(-1), true
	}
	for _, base := range []struct {
		re   *regexp.Regexp
		base int
	}{{hexRe, 16}, {octalRe, 8}, {binaryRe, 2}} {
		if base.re.MatchString(t) {
			n, _ := new(big.Int).SetString(t[2:], base.base)
			f, _ := new(big.Float).SetInt(n).Float64()
			return f, true
		}
	}
	if decimalRe.MatchString(t) {
		f, _ := strconv.ParseFloat(t, 64) // out-of-range values come back as ±Inf, as in JS
		return f, true
	}
	return 0, false
}

func numberPair(a, b interface{}) (float64, float64, bool) {
	switch x := a.(type) {
	case float64:
		switch y := b.(type) {
		case float64:
			return x, y, true
		case string:
			ny, ok := jsNumber(y)
			return x, ny, ok
		}
	case string:
		if y, ok := b.(float64); ok {
			nx, ok := jsNumber(x)
			return nx, y, ok
		}
	}
	return 0, 0, false
}

func scalar(v interface{}) bool {
	switch v.(type) {
	case float64, string, bool:
		return true
	}
	return false
}

func equal(v, lit interface{}) bool {
	if !scalar(v) {
		return false
	}
	vb, vIsBool := v.(bool)
	lb, lIsBool := lit.(bool)
	if vIsBool || lIsBool {
		return vIsBool && lIsBool && vb == lb
	}
	if vs, ok := v.(string); ok {
		if ls, ok := lit.(string); ok {
			return vs == ls
		}
	}
	x, y, ok := numberPair(v, lit)
	return ok && x == y
}

func compareUnits(a, b string) int {
	ua, ub := utf16.Encode([]rune(a)), utf16.Encode([]rune(b))
	for i := 0; i < len(ua) && i < len(ub); i++ {
		if ua[i] != ub[i] {
			if ua[i] < ub[i] {
				return -1
			}
			return 1
		}
	}
	return len(ua) - len(ub)
}

func ordered(v interface{}, op string, lit interface{}) bool {
	if !scalar(v) {
		return false
	}
	_, vIsBool := v.(bool)
	_, lIsBool := lit.(bool)
	if vIsBool || lIsBool {
		return false
	}
	var c float64
	vs, vStr := v.(string)
	ls, lStr := lit.(string)
	if vStr && lStr {
		c = float64(compareUnits(vs, ls))
	} else {
		x, y, ok := numberPair(v, lit)
		if !ok || math.IsNaN(x) || math.IsNaN(y) {
			return false
		}
		c = x - y
		if x == y {
			c = 0
		}
	}
	switch op {
	case "<":
		return c < 0
	case "<=":
		return c <= 0
	case ">":
		return c > 0
	}
	return c >= 0
}

type patUnit struct {
	unit     uint16
	wildcard rune // 0, '*' or '?'
}

func lowerUnits(rs []rune) []uint16 {
	out := make([]rune, len(rs))
	for i, r := range rs {
		out[i] = unicode.ToLower(r)
	}
	return utf16.Encode(out)
}

func compilePattern(p StrLit) []patUnit {
	var out []patUnit
	for i, r := range p.Runes {
		if (r == '*' || r == '?') && !p.Literal[i] {
			out = append(out, patUnit{wildcard: r})
			continue
		}
		for _, u := range lowerUnits([]rune{r}) {
			out = append(out, patUnit{unit: u})
		}
	}
	return out
}

func globMatch(pat []patUnit, text []uint16) bool {
	// dp[j] = pattern[:i] matches text[:j]
	dp := make([]bool, len(text)+1)
	dp[0] = true
	for _, p := range pat {
		next := make([]bool, len(text)+1)
		if p.wildcard == '*' {
			next[0] = dp[0]
		}
		for j := 1; j <= len(text); j++ {
			switch p.wildcard {
			case '*':
				next[j] = dp[j] || next[j-1]
			case '?':
				next[j] = dp[j-1]
			default:
				next[j] = dp[j-1] && text[j-1] == p.unit
			}
		}
		dp = next
	}
	return dp[len(text)]
}

func anyElement(v interface{}, pred func(interface{}) bool) bool {
	if arr, ok := v.([]interface{}); ok {
		for _, e := range arr {
			if scalar(e) && pred(e) {
				return true
			}
		}
		return false
	}
	return scalar(v) && pred(v)
}

func evaluate(node Node, record *Obj) bool {
	switch n := node.(type) {
	case And:
		return evaluate(n.Left, record) && evaluate(n.Right, record)
	case Or:
		return evaluate(n.Left, record) || evaluate(n.Right, record)
	case Not:
		return !evaluate(n.Operand, record)
	case Exists:
		_, present := lookup(record, n.Path)
		return present
	}

	value, present := lookup(record, pathOf(node))
	if !present || value == nil {
		return false
	}
	switch n := node.(type) {
	case Compare:
		switch n.Op {
		case "=":
			return anyElement(value, func(e interface{}) bool { return equal(e, n.Value) })
		case "!=":
			if arr, ok := value.([]interface{}); ok {
				for _, e := range arr {
					if !equal(e, n.Value) {
						return true
					}
				}
				return false
			}
			return !equal(value, n.Value)
		}
		return anyElement(value, func(e interface{}) bool { return ordered(e, n.Op, n.Value) })
	case In:
		return anyElement(value, func(e interface{}) bool {
			for _, lit := range n.Values {
				if equal(e, lit) {
					return true
				}
			}
			return false
		})
	case Match:
		pat := compilePattern(n.Pattern)
		return anyElement(value, func(e interface{}) bool {
			s, ok := e.(string)
			return ok && globMatch(pat, lowerUnits([]rune(s)))
		})
	}
	return false
}

func pathOf(node Node) string {
	switch n := node.(type) {
	case Compare:
		return n.Path
	case In:
		return n.Path
	case Match:
		return n.Path
	}
	return ""
}
