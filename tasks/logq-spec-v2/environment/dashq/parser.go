// Parser: not > and > or. The whole query is tokenized before parsing.
package main

import "fmt"

type Node interface{}

type Compare struct {
	Path  string
	Op    string
	Value interface{} // float64, string or bool
}
type Match struct {
	Path    string
	Pattern StrLit
}
type In struct {
	Path   string
	Values []interface{}
}
type Exists struct{ Path string }
type Not struct{ Operand Node }
type And struct{ Left, Right Node }
type Or struct{ Left, Right Node }

var comparisonOps = map[string]bool{"=": true, "!=": true, "<": true, "<=": true, ">": true, ">=": true}

type parser struct {
	tokens []Token
	i      int
}

func parse(query string) (Node, error) {
	tokens, err := tokenize(query)
	if err != nil {
		return nil, err
	}
	p := &parser{tokens: tokens}
	node, err := p.or()
	if err != nil {
		return nil, err
	}
	if p.cur().Kind != "EOF" {
		return nil, p.unexpected(p.cur())
	}
	return node, nil
}

func (p *parser) cur() Token { return p.tokens[p.i] }
func (p *parser) peek() Token {
	if p.i+1 < len(p.tokens) {
		return p.tokens[p.i+1]
	}
	return p.tokens[len(p.tokens)-1]
}
func (p *parser) advance() Token {
	t := p.tokens[p.i]
	if t.Kind != "EOF" {
		p.i++
	}
	return t
}
func (p *parser) isKeyword(w string) bool { return p.cur().Kind == "KEYWORD" && p.cur().Text == w }

func (p *parser) unexpected(t Token) error {
	if t.Kind == "EOF" {
		return &QueryError{t.Column, "unexpected end of query"}
	}
	return &QueryError{t.Column, "unexpected token"}
}

func (p *parser) expect(kind string) (Token, error) {
	if p.cur().Kind != kind {
		return Token{}, p.unexpected(p.cur())
	}
	return p.advance(), nil
}

func (p *parser) or() (Node, error) {
	left, err := p.and()
	if err != nil {
		return nil, err
	}
	for p.isKeyword("or") {
		p.advance()
		right, err := p.and()
		if err != nil {
			return nil, err
		}
		left = Or{left, right}
	}
	return left, nil
}

func (p *parser) and() (Node, error) {
	left, err := p.not()
	if err != nil {
		return nil, err
	}
	for p.isKeyword("and") {
		p.advance()
		right, err := p.not()
		if err != nil {
			return nil, err
		}
		left = And{left, right}
	}
	return left, nil
}

func (p *parser) not() (Node, error) {
	if p.isKeyword("not") {
		p.advance()
		operand, err := p.not()
		if err != nil {
			return nil, err
		}
		return Not{operand}, nil
	}
	return p.primary()
}

func (p *parser) primary() (Node, error) {
	t := p.cur()
	switch t.Kind {
	case "LPAREN":
		p.advance()
		node, err := p.or()
		if err != nil {
			return nil, err
		}
		if _, err := p.expect("RPAREN"); err != nil {
			return nil, err
		}
		return node, nil
	case "PATH":
		if p.peek().Kind == "LPAREN" {
			return p.function()
		}
		return p.comparison()
	}
	return nil, p.unexpected(t)
}

func (p *parser) function() (Node, error) {
	name := p.advance()
	if name.Text != "exists" {
		return nil, &QueryError{name.Column, fmt.Sprintf("unknown function %q", name.Text)}
	}
	p.advance() // (
	path, err := p.expect("PATH")
	if err != nil {
		return nil, err
	}
	if _, err := p.expect("RPAREN"); err != nil {
		return nil, err
	}
	return Exists{path.Text}, nil
}

func (p *parser) comparison() (Node, error) {
	path := p.advance().Text
	t := p.cur()
	switch {
	case t.Kind == "OP" && comparisonOps[t.Text]:
		p.advance()
		v, err := p.value()
		if err != nil {
			return nil, err
		}
		return Compare{path, t.Text, v}, nil
	case t.Kind == "OP" && t.Text == "~":
		p.advance()
		pat := p.cur()
		if pat.Kind == "EOF" {
			return nil, p.unexpected(pat)
		}
		if pat.Kind != "STRING" {
			return nil, &QueryError{pat.Column, "pattern must be a string"}
		}
		p.advance()
		return Match{path, pat.Str}, nil
	case p.isKeyword("in"):
		p.advance()
		if _, err := p.expect("LBRACKET"); err != nil {
			return nil, err
		}
		var values []interface{}
		for {
			v, err := p.value()
			if err != nil {
				return nil, err
			}
			values = append(values, v)
			if p.cur().Kind != "COMMA" {
				break
			}
			p.advance()
		}
		if _, err := p.expect("RBRACKET"); err != nil {
			return nil, err
		}
		return In{path, values}, nil
	}
	return nil, p.unexpected(t)
}

func (p *parser) value() (interface{}, error) {
	t := p.cur()
	switch {
	case t.Kind == "NUMBER":
		p.advance()
		return t.Num, nil
	case t.Kind == "STRING":
		p.advance()
		return t.Str.Text(), nil
	case t.Kind == "KEYWORD" && (t.Text == "true" || t.Text == "false"):
		p.advance()
		return t.Text == "true", nil
	case t.Kind == "PATH" && !containsDot(t.Text):
		p.advance()
		return t.Text, nil
	}
	return nil, p.unexpected(t)
}

func containsDot(s string) bool {
	for _, r := range s {
		if r == '.' {
			return true
		}
	}
	return false
}
