// Tokenizer for the dashboard filter language.
//
// The dashboard is a TypeScript app, so positions are JavaScript string
// indexes: columns count UTF-16 code units (an emoji is two columns).
package main

import (
	"fmt"
	"strconv"
	"strings"
	"unicode/utf16"
)

type QueryError struct {
	Column  int
	Message string
}

func (e *QueryError) Error() string { return fmt.Sprintf("column %d: %s", e.Column, e.Message) }

type StrLit struct {
	Runes   []rune
	Literal map[int]bool // rune indexes of * and ? written as \* and \?
}

func (s StrLit) Text() string { return string(s.Runes) }

type Token struct {
	Kind   string // PATH KEYWORD NUMBER STRING OP LPAREN RPAREN LBRACKET RBRACKET COMMA EOF
	Text   string
	Num    float64
	Str    StrLit
	Column int
}

var keywords = map[string]bool{"and": true, "or": true, "not": true, "in": true, "true": true, "false": true}
var suffixes = map[string]float64{"ms": 1, "s": 1000, "m": 60000, "h": 3600000}
var punctuation = map[rune]string{'(': "LPAREN", ')': "RPAREN", '[': "LBRACKET", ']': "RBRACKET", ',': "COMMA"}

func isIdentStart(r rune) bool { return r == '_' || (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') }
func isIdentChar(r rune) bool  { return isIdentStart(r) || isDigit(r) }
func isDigit(r rune) bool      { return r >= '0' && r <= '9' }

type lexer struct {
	runes []rune
	cols  []int // cols[i] = JS column of rune i; cols[len] = one past the end
}

func newLexer(query string) *lexer {
	runes := []rune(query)
	cols := make([]int, len(runes)+1)
	col := 1
	for i, r := range runes {
		cols[i] = col
		col += len(utf16.Encode([]rune{r}))
	}
	cols[len(runes)] = col
	return &lexer{runes, cols}
}

func (lx *lexer) at(i int) rune {
	if i < len(lx.runes) {
		return lx.runes[i]
	}
	return 0
}

func tokenize(query string) ([]Token, error) {
	lx := newLexer(query)
	var tokens []Token
	n := len(lx.runes)
	i := 0
	for i < n {
		r := lx.runes[i]
		col := lx.cols[i]
		switch {
		case r == ' ' || r == '\t':
			i++
		case isIdentStart(r):
			start := i
			for i < n && isIdentChar(lx.runes[i]) {
				i++
			}
			for i+1 < n && lx.runes[i] == '.' && isIdentStart(lx.runes[i+1]) {
				i++
				for i < n && isIdentChar(lx.runes[i]) {
					i++
				}
			}
			word := string(lx.runes[start:i])
			if !strings.Contains(word, ".") && keywords[strings.ToLower(word)] {
				tokens = append(tokens, Token{Kind: "KEYWORD", Text: strings.ToLower(word), Column: col})
			} else {
				tokens = append(tokens, Token{Kind: "PATH", Text: word, Column: col})
			}
		case isDigit(r) || (r == '-' && isDigit(lx.at(i+1))):
			value, next, err := lx.number(i)
			if err != nil {
				return nil, err
			}
			tokens = append(tokens, Token{Kind: "NUMBER", Num: value, Column: col})
			i = next
		case r == '"':
			value, next, err := lx.str(i)
			if err != nil {
				return nil, err
			}
			tokens = append(tokens, Token{Kind: "STRING", Str: value, Column: col})
			i = next
		case (r == '!' || r == '<' || r == '>') && lx.at(i+1) == '=':
			tokens = append(tokens, Token{Kind: "OP", Text: string([]rune{r, '='}), Column: col})
			i += 2
		case r == '=' || r == '<' || r == '>' || r == '~':
			tokens = append(tokens, Token{Kind: "OP", Text: string(r), Column: col})
			i++
		case punctuation[r] != "":
			tokens = append(tokens, Token{Kind: punctuation[r], Text: string(r), Column: col})
			i++
		default:
			return nil, &QueryError{col, fmt.Sprintf("unexpected character %q", string(r))}
		}
	}
	tokens = append(tokens, Token{Kind: "EOF", Column: lx.cols[n]})
	return tokens, nil
}

func (lx *lexer) number(start int) (float64, int, error) {
	n := len(lx.runes)
	bad := &QueryError{lx.cols[start], "invalid number"}
	i := start
	if lx.runes[i] == '-' {
		i++
	}
	for i < n && isDigit(lx.runes[i]) {
		i++
	}
	if i < n && lx.runes[i] == '.' {
		if !isDigit(lx.at(i + 1)) {
			return 0, 0, bad
		}
		i++
		for i < n && isDigit(lx.runes[i]) {
			i++
		}
	}
	value, _ := strconv.ParseFloat(string(lx.runes[start:i]), 64)
	if i < n && isIdentChar(lx.runes[i]) {
		end := i
		for end < n && isIdentChar(lx.runes[end]) {
			end++
		}
		mult, ok := suffixes[string(lx.runes[i:end])]
		if !ok {
			return 0, 0, bad
		}
		value *= mult
		i = end
	}
	if i < n && (isIdentChar(lx.runes[i]) || lx.runes[i] == '.') {
		return 0, 0, bad
	}
	return value, i, nil
}

func (lx *lexer) str(start int) (StrLit, int, error) {
	n := len(lx.runes)
	out := StrLit{Literal: map[int]bool{}}
	i := start + 1
	for {
		if i >= n {
			return out, 0, &QueryError{lx.cols[start], "unterminated string"}
		}
		r := lx.runes[i]
		if r == '"' {
			return out, i + 1, nil
		}
		if r == '\\' {
			if i+1 >= n {
				return out, 0, &QueryError{lx.cols[start], "unterminated string"}
			}
			switch e := lx.runes[i+1]; e {
			case '"', '\\':
				out.Runes = append(out.Runes, e)
			case 'n':
				out.Runes = append(out.Runes, '\n')
			case 't':
				out.Runes = append(out.Runes, '\t')
			case '*', '?':
				out.Literal[len(out.Runes)] = true
				out.Runes = append(out.Runes, e)
			default:
				return out, 0, &QueryError{lx.cols[i], fmt.Sprintf("invalid escape '\\%c'", e)}
			}
			i += 2
			continue
		}
		out.Runes = append(out.Runes, r)
		i++
	}
}
