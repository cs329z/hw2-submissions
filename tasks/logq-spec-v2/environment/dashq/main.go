// dashq: the Observability dashboard's query engine as a command-line tool.
//
//	dashq [--count] [--fields LIST] [--sort [-]FIELD] QUERY [FILE ...]
package main

import (
	"bufio"
	"fmt"
	"io"
	"math"
	"os"
	"sort"
	"strings"
)

const version = "dashq (dashboard query engine) 2.0.0-dev build dq7f3a9c1e"
const usage = "usage: dashq [--count] [--fields LIST] [--sort [-]FIELD] QUERY [FILE ...]"

func main() { os.Exit(run(os.Args[1:], os.Stdin, os.Stdout, os.Stderr)) }

type options struct {
	count      bool
	fields     []string
	sortField  string
	descending bool
}

func validPath(p string) bool {
	if p == "" {
		return false
	}
	for _, part := range strings.Split(p, ".") {
		if part == "" || !isIdentStart(rune(part[0])) {
			return false
		}
		for _, r := range part {
			if !isIdentChar(r) {
				return false
			}
		}
	}
	return true
}

func parseArgs(args []string) (options, []string, string) {
	var opt options
	for len(args) > 0 && strings.HasPrefix(args[0], "--") {
		switch args[0] {
		case "--count":
			opt.count = true
			args = args[1:]
		case "--fields":
			if len(args) < 2 {
				return opt, nil, usage
			}
			opt.fields = []string{} // a later --fields replaces an earlier one
			for _, f := range strings.Split(args[1], ",") {
				f = strings.TrimFunc(f, isJSSpace)
				if !validPath(f) {
					return opt, nil, fmt.Sprintf("dashq: error: invalid field %q", f)
				}
				opt.fields = append(opt.fields, f)
			}
			args = args[2:]
		case "--sort":
			if len(args) < 2 {
				return opt, nil, usage
			}
			f := args[1]
			if strings.HasPrefix(f, "-") {
				opt.descending, f = true, f[1:]
			}
			if !validPath(f) {
				return opt, nil, fmt.Sprintf("dashq: error: invalid field %q", args[1])
			}
			opt.sortField = f
			args = args[2:]
		default:
			return opt, nil, usage
		}
	}
	if len(args) == 0 {
		return opt, nil, usage
	}
	return opt, args, ""
}

// sortNumber: numbers, and strings that Number() reads as a number.
func sortNumber(v interface{}) (float64, bool) {
	switch x := v.(type) {
	case float64:
		return x, true
	case string:
		return jsNumber(x)
	}
	return 0, false
}

// compareBy is the dashboard's comparator:
//
//	missing or null last; numbers (and numeric strings) before everything
//	else, numerically; everything else by String(value), in UTF-16 order.
//
// Descending order uses compare(b, a), so missing values come first there.
func compareBy(field string) func(a, b *Obj) int {
	return func(ra, rb *Obj) int {
		a, aok := lookup(ra, field)
		b, bok := lookup(rb, field)
		am, bm := !aok || a == nil, !bok || b == nil
		if am || bm {
			switch {
			case am && bm:
				return 0
			case am:
				return 1
			}
			return -1
		}
		na, aNum := sortNumber(a)
		nb, bNum := sortNumber(b)
		switch {
		case aNum && bNum:
			d := na - nb
			if math.IsNaN(d) || d == 0 {
				return 0
			}
			if d < 0 {
				return -1
			}
			return 1
		case aNum:
			return -1
		case bNum:
			return 1
		}
		return compareUnits(jsString(a), jsString(b))
	}
}

type match struct {
	line   string
	record *Obj
}

func run(args []string, stdin io.Reader, stdout, stderr io.Writer) int {
	if len(args) == 1 && args[0] == "--version" {
		fmt.Fprintln(stdout, version)
		return 0
	}
	opt, rest, problem := parseArgs(args)
	if problem != "" {
		fmt.Fprintln(stderr, problem)
		return 2
	}
	tree, err := parse(rest[0])
	if err != nil {
		fmt.Fprintf(stderr, "dashq: error: %s\n", err)
		return 2
	}

	out := bufio.NewWriter(stdout)
	defer out.Flush()
	emit := func(m match) {
		if opt.fields == nil {
			fmt.Fprintln(out, m.line)
			return
		}
		projected := &Obj{Vals: map[string]interface{}{}}
		for _, f := range opt.fields {
			if v, ok := lookup(m.record, f); ok {
				if _, seen := projected.Vals[f]; !seen {
					projected.Keys = append(projected.Keys, f)
				}
				projected.Vals[f] = v
			}
		}
		fmt.Fprintln(out, stringify(projected))
	}

	files := rest[1:]
	if len(files) == 0 {
		files = []string{"-"}
	}
	var matched []match
	count := 0
	for _, name := range files {
		var reader io.Reader = stdin
		if name != "-" {
			info, statErr := os.Stat(name)
			f, err := os.Open(name)
			if statErr != nil || err != nil || info.IsDir() {
				out.Flush()
				fmt.Fprintf(stderr, "dashq: cannot read %s\n", name)
				return 2
			}
			defer f.Close()
			reader = f
		}
		br := bufio.NewReaderSize(reader, 1<<20)
		for number := 1; ; number++ {
			line, readErr := br.ReadString('\n')
			if line == "" && readErr != nil {
				break
			}
			line = strings.TrimSuffix(line, "\n")
			if strings.TrimFunc(line, isJSSpace) != "" {
				parsed, perr := parseJSON(line)
				record, isObj := parsed.(*Obj)
				if perr != nil || !isObj {
					fmt.Fprintf(stderr, "dashq: %s:%d: skipping invalid record\n", name, number)
				} else if evaluate(tree, record) {
					count++
					m := match{line, record}
					if opt.sortField != "" {
						matched = append(matched, m)
					} else if !opt.count {
						emit(m)
					}
				}
			}
			if readErr != nil {
				break
			}
		}
	}
	if opt.count {
		fmt.Fprintln(out, count)
	} else if opt.sortField != "" {
		cmp := compareBy(opt.sortField)
		sort.SliceStable(matched, func(i, j int) bool {
			if opt.descending {
				return cmp(matched[j].record, matched[i].record) < 0
			}
			return cmp(matched[i].record, matched[j].record) < 0
		})
		for _, m := range matched {
			emit(m)
		}
	}
	if count > 0 {
		return 0
	}
	return 1
}
