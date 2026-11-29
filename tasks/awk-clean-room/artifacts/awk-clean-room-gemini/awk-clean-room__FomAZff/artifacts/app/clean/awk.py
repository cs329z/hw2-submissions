#!/usr/bin/env python3
import sys
import os
import re
import math
import subprocess

# ---------------------------------------------------------
# Global Configuration & Safe Mode
# ---------------------------------------------------------
SAFE_MODE = False
CSV_MODE = False
DEBUG_MODE = 0
CURRENT_SOURCE_LINE = 1

def error_exit(msg, lineno=None):
    if lineno is None:
        lineno = CURRENT_SOURCE_LINE
    sys.stderr.write(f"awk: {msg}\n source line number {lineno}\n")
    sys.exit(2)

def warning(msg, lineno=None):
    if lineno is None:
        lineno = CURRENT_SOURCE_LINE
    sys.stderr.write(f"awk: {msg}\n source line number {lineno}\n")

# ---------------------------------------------------------
# Numeric parsing and formatting helpers
# ---------------------------------------------------------
RE_NUMERIC_STR = re.compile(r'^\s*[+-]?(?:(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|inf|nan)\s*$', re.IGNORECASE)

def is_numeric_str(s):
    if not isinstance(s, str) or not s:
        return False
    s_clean = s.strip().lower()
    if s_clean.startswith("0x") or s_clean.startswith("+0x") or s_clean.startswith("-0x"):
        return False
    return bool(RE_NUMERIC_STR.match(s))

def awk_strtod(s):
    if not isinstance(s, str):
        try:
            return float(s)
        except:
            return 0.0
    s_stripped = s.lstrip()
    if not s_stripped:
        return 0.0
    s_lower = s_stripped.lower()
    if s_lower.startswith("+inf") or s_lower.startswith("inf"):
        return float("inf")
    if s_lower.startswith("-inf"):
        return float("-inf")
    if s_lower.startswith("+nan") or s_lower.startswith("nan"):
        return float("nan")
    if s_lower.startswith("-nan"):
        return -float("nan")
    if s_lower.startswith("0x") or s_lower.startswith("+0x") or s_lower.startswith("-0x"):
        return 0.0
    m = re.match(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', s_stripped)
    if m:
        try:
            return float(m.group(0))
        except ValueError:
            return 0.0
    return 0.0

def num_to_str(f, convfmt="%.6g"):
    if math.isnan(f):
        return "-nan" if math.copysign(1.0, f) < 0 else "+nan"
    if math.isinf(f):
        return "+inf" if f > 0 else "-inf"
    if f == 0.0:
        return "0"
    if math.floor(f) == f:
        return f"{f:.0f}"
    try:
        return format_c(convfmt, f)
    except:
        return f"{f:.6g}"

def format_c(fmt, val):
    try:
        return fmt % val
    except:
        return str(val)

# ---------------------------------------------------------
# Val: AWK Value Representation
# ---------------------------------------------------------
FLAG_NUM = 1
FLAG_STR = 2
FLAG_UNINIT = 4

class Val:
    __slots__ = ('fval', 'sval', 'flags')

    def __init__(self, fval=0.0, sval="", flags=FLAG_UNINIT):
        self.fval = fval
        self.sval = sval
        self.flags = flags

    def num(self):
        if not (self.flags & FLAG_NUM):
            self.fval = awk_strtod(self.sval)
            self.flags |= FLAG_NUM
        return self.fval

    def str(self, convfmt="%.6g"):
        if not (self.flags & FLAG_STR):
            self.sval = num_to_str(self.fval, convfmt)
            self.flags |= FLAG_STR
        return self.sval

    def is_true(self):
        if self.flags & FLAG_NUM:
            return self.fval != 0.0 and not math.isnan(self.fval)
        return len(self.sval) > 0

    def copy(self):
        return Val(self.fval, self.sval, self.flags)

def make_num(n):
    return Val(float(n), "", FLAG_NUM)

def make_str(s, is_lit=False):
    if is_lit:
        return Val(0.0, s, FLAG_STR)
    if is_numeric_str(s):
        n = awk_strtod(s)
        return Val(n, s, FLAG_NUM | FLAG_STR)
    return Val(0.0, s, FLAG_STR)

def make_uninit():
    return Val(0.0, "", FLAG_UNINIT | FLAG_NUM | FLAG_STR)

def compare_vals(v1, v2):
    if (v1.flags & FLAG_NUM) and (v2.flags & FLAG_NUM):
        n1 = v1.num()
        n2 = v2.num()
        if n1 < n2:
            return -1
        elif n1 > n2:
            return 1
        else:
            return 0
    else:
        s1 = v1.str()
        s2 = v2.str()
        if s1 < s2:
            return -1
        elif s1 > s2:
            return 1
        else:
            return 0

# ---------------------------------------------------------
# Regex Translation & Execution
# ---------------------------------------------------------
POSIX_CLASSES = {
    '[:alnum:]': 'a-zA-Z0-9',
    '[:alpha:]': 'a-zA-Z',
    '[:blank:]': ' \t',
    '[:cntrl:]': r'\x00-\x1f\x7f',
    '[:digit:]': '0-9',
    '[:graph:]': r'!-~',
    '[:lower:]': 'a-z',
    '[:print:]': r' -~',
    '[:punct:]': r'!"#$%&\'()*+,-./:;<=>?@[\\\]^_`{|}~',
    '[:space:]': r' \t\r\n\v\f',
    '[:upper:]': 'A-Z',
    '[:xdigit:]': '0-9a-fA-F',
}

_re_cache = {}

def translate_regex(pat):
    # Empty pattern matches anything
    if not pat:
        return ""
    res = []
    i = 0
    n = len(pat)
    in_bracket = False
    while i < n:
        c = pat[i]
        if c == '\\' and i + 1 < n:
            nc = pat[i+1]
            if nc == 'b':
                res.append('\x08')
                i += 2
                continue
            elif nc in ('d', 's', 'w', 'B', 'D', 'S', 'W', 'A', 'Z', 'z'):
                # In BWK awk, \d is literal 'd'
                res.append(re.escape(nc))
                i += 2
                continue
            elif nc in ('n', 't', 'r', 'f', 'v', 'a'):
                m = {'n': '\n', 't': '\t', 'r': '\r', 'f': '\f', 'v': '\v', 'a': '\a'}[nc]
                res.append(m)
                i += 2
                continue
            elif nc == 'x' and i + 3 <= n:
                try:
                    res.append(chr(int(pat[i+2:i+4], 16)))
                    i += 4
                    continue
                except ValueError:
                    pass
            elif nc in '01234567':
                # Octal escape up to 3 digits
                j = i + 1
                while j < min(i + 4, n) and pat[j] in '01234567':
                    j += 1
                res.append(chr(int(pat[i+1:j], 8)))
                i = j
                continue
            else:
                res.append('\\' + nc)
                i += 2
                continue
        elif c == '[':
            in_bracket = True
            res.append(c)
            i += 1
            # Check for POSIX class
            while in_bracket and i < n:
                if pat[i:i+2] == '[:':
                    # Find closing ':]'
                    end = pat.find(':]', i+2)
                    if end != -1:
                        pclass = pat[i:end+2]
                        if pclass in POSIX_CLASSES:
                            res.append(POSIX_CLASSES[pclass])
                            i = end + 2
                            continue
                if pat[i] == ']':
                    in_bracket = False
                    res.append(']')
                    i += 1
                    break
                elif pat[i] == '\\' and i + 1 < n:
                    res.append('\\' + pat[i+1])
                    i += 2
                else:
                    res.append(pat[i])
                    i += 1
            continue
        else:
            res.append(c)
            i += 1
    return "".join(res)

def get_compiled_re(pat):
    if pat in _re_cache:
        return _re_cache[pat]
    trans = translate_regex(pat)
    try:
        # In AWK, ^ and $ match start and end of string only, . matches newline
        cre = re.compile(trans, re.DOTALL)
        _re_cache[pat] = cre
        return cre
    except re.error as e:
        error_exit(f"regular expression error: {e}")

def awk_re_search(pat, s):
    if not pat:
        return 1, 0
    cre = get_compiled_re(pat)
    m = cre.search(s)
    if m:
        # 1-indexed
        return m.start() + 1, m.end() - m.start()
    return 0, -1

def awk_re_sub(pat, repl, s, count=1):
    cre = get_compiled_re(pat)
    num_subs = 0
    pos = 0
    result = []
    while pos <= len(s):
        m = cre.search(s, pos)
        if not m:
            result.append(s[pos:])
            break
        # Append before match
        result.append(s[pos:m.start()])
        # Process repl
        out_repl = []
        i = 0
        r_len = len(repl)
        while i < r_len:
            rc = repl[i]
            if rc == '\\' and i + 1 < r_len:
                nc = repl[i+1]
                if nc == '&':
                    out_repl.append('&')
                    i += 2
                    continue
                elif nc == '\\':
                    out_repl.append('\\')
                    i += 2
                    continue
                else:
                    out_repl.append('\\' + nc)
                    i += 2
                    continue
            elif rc == '&':
                out_repl.append(m.group(0))
                i += 1
            else:
                out_repl.append(rc)
                i += 1
        result.append("".join(out_repl))
        num_subs += 1
        # Advance pos
        match_len = m.end() - m.start()
        pos = m.end() if match_len > 0 else m.start() + 1
        if count == 1:
            result.append(s[pos:])
            break
    return "".join(result), num_subs

# ---------------------------------------------------------
# Lexer
# ---------------------------------------------------------
BUILTINS = {
    "length", "rand", "srand", "int", "substr", "index", "match", "split",
    "sub", "gsub", "sprintf", "system", "tolower", "toupper", "sin", "cos",
    "atan2", "log", "exp", "sqrt", "close", "fflush"
}

KEYWORDS = BUILTINS | {
    'BEGIN', 'END', 'if', 'else', 'while', 'for', 'do', 'break',
    'continue', 'print', 'printf', 'next', 'nextfile', 'exit',
    'delete', 'return', 'function', 'func', 'in', 'getline'
}

TOKEN_EOF = 'EOF'
TOKEN_NEWLINE = 'NEWLINE'
TOKEN_SEMICOLON = ';'
TOKEN_IDENT = 'IDENT'
TOKEN_NUMBER = 'NUMBER'
TOKEN_STRING = 'STRING'
TOKEN_REGEX = 'REGEX'

class Token:
    __slots__ = ('type', 'val', 'lineno')
    def __init__(self, type, val, lineno):
        self.type = type
        self.val = val
        self.lineno = lineno
    def __repr__(self):
        return f"Token({self.type}, {self.val!r}, L{self.lineno})"

def lex_string_literal(src, i, n, lineno):
    res = []
    while i < n:
        c = src[i]
        if c == '"':
            return "".join(res), i + 1, lineno
        elif c == '\\':
            if i + 1 >= n:
                break
            nc = src[i+1]
            if nc == 'n': res.append('\n'); i += 2
            elif nc == 't': res.append('\t'); i += 2
            elif nc == 'r': res.append('\r'); i += 2
            elif nc == 'b': res.append('\b'); i += 2
            elif nc == 'f': res.append('\f'); i += 2
            elif nc == 'v': res.append('\v'); i += 2
            elif nc == 'a': res.append('\a'); i += 2
            elif nc == '\\': res.append('\\'); i += 2
            elif nc == '"': res.append('"'); i += 2
            elif nc == '/': res.append('/'); i += 2
            elif nc == 'x' and i + 3 <= n:
                try:
                    res.append(chr(int(src[i+2:i+4], 16)))
                    i += 4
                except ValueError:
                    res.append(nc); i += 2
            elif nc in '01234567':
                j = i + 1
                while j < min(i + 4, n) and src[j] in '01234567':
                    j += 1
                res.append(chr(int(src[i+1:j], 8)))
                i = j
            else:
                res.append(nc)
                i += 2
        elif c == '\n':
            lineno += 1
            res.append(c)
            i += 1
        else:
            res.append(c)
            i += 1
    error_exit("non-terminated string", lineno)

def lex_regex_literal(src, i, n, lineno):
    res = []
    while i < n:
        c = src[i]
        if c == '/':
            return "".join(res), i + 1, lineno
        elif c == '\\':
            if i + 1 < n:
                res.append('\\' + src[i+1])
                i += 2
            else:
                res.append('\\')
                i += 1
        elif c == '\n':
            error_exit("newline in regular expression", lineno)
        else:
            res.append(c)
            i += 1
    error_exit("non-terminated regular expression", lineno)

CAN_END_EXPR = {
    TOKEN_IDENT, TOKEN_NUMBER, TOKEN_STRING, TOKEN_REGEX,
    ')', ']', '++', '--'
}

def tokenize(src):
    tokens = []
    i = 0
    n = len(src)
    lineno = 1
    
    while i < n:
        c = src[i]
        
        # Line continuation: backslash followed by newline
        if c == '\\' and i + 1 < n and src[i+1] == '\n':
            i += 2
            lineno += 1
            continue
            
        # Whitespace (not newline)
        if c in ' \t\r\v\f':
            i += 1
            continue
            
        # Comments
        if c == '#':
            while i < n and src[i] != '\n':
                i += 1
            continue
            
        # Newline
        if c == '\n':
            lineno += 1
            i += 1
            # Check if newline should be ignored (after , { ? : && || do else)
            if tokens:
                last_type = tokens[-1].type
                if last_type in (',', '{', '?', ':', '&&', '||', 'do', 'else', 'NEWLINE'):
                    continue
            tokens.append(Token(TOKEN_NEWLINE, '\n', lineno - 1))
            continue
            
        # String literal
        if c == '"':
            sval, i, lineno = lex_string_literal(src, i + 1, n, lineno)
            tokens.append(Token(TOKEN_STRING, sval, lineno))
            continue
            
        # Slash: Division vs Regex
        if c == '/':
            # Check if division or regex
            is_div = False
            if tokens and tokens[-1].type in CAN_END_EXPR:
                is_div = True
            if is_div:
                if i + 1 < n and src[i+1] == '=':
                    tokens.append(Token('/=', '/=', lineno))
                    i += 2
                else:
                    tokens.append(Token('/', '/', lineno))
                    i += 1
            else:
                # Regex literal
                rval, i, lineno = lex_regex_literal(src, i + 1, n, lineno)
                tokens.append(Token(TOKEN_REGEX, rval, lineno))
            continue
            
        # Numbers
        if c.isdigit() or (c == '.' and i + 1 < n and src[i+1].isdigit()):
            start = i
            has_dot = (c == '.')
            i += 1
            while i < n and src[i].isdigit():
                i += 1
            if not has_dot and i < n and src[i] == '.':
                has_dot = True
                i += 1
                while i < n and src[i].isdigit():
                    i += 1
            if i < n and src[i] in 'eE':
                save_i = i
                i += 1
                if i < n and src[i] in '+-':
                    i += 1
                if i < n and src[i].isdigit():
                    while i < n and src[i].isdigit():
                        i += 1
                else:
                    i = save_i # Not a valid exponent
            num_str = src[start:i]
            tokens.append(Token(TOKEN_NUMBER, float(num_str), lineno))
            continue
            
        # Identifiers and keywords
        if c.isalpha() or c == '_':
            start = i
            while i < n and (src[i].isalnum() or src[i] == '_'):
                i += 1
            word = src[start:i]
            if word in KEYWORDS:
                tokens.append(Token(word, word, lineno))
            else:
                tokens.append(Token(TOKEN_IDENT, word, lineno))
            continue
            
        # Multi-character operators
        two = src[i:i+2]
        three = src[i:i+3]
        if three == '**=':
            tokens.append(Token('^=', '^=', lineno))
            i += 3
            continue
        if two == '**':
            tokens.append(Token('^', '^', lineno))
            i += 2
            continue
        if two in ('++', '--', '+=', '-=', '*=', '/=', '%=', '^=', '==', '!=', '<=', '>=', '~', '!~', '&&', '||'):
            tokens.append(Token(two, two, lineno))
            i += 2
            continue
        if c == '!' and i + 1 < n and src[i+1] == '~':
            tokens.append(Token('!~', '!~', lineno))
            i += 2
            continue
            
        # Single-character tokens
        if c in '+-*%^?:;,()[]{}$~=|=':
            tokens.append(Token(c, c, lineno))
            i += 1
            continue
            
        if c in '<>!':
            tokens.append(Token(c, c, lineno))
            i += 1
            continue
            
        error_exit(f"illegal character '{c}'", lineno)
        
    tokens.append(Token(TOKEN_EOF, '', lineno))
    return tokens

# ---------------------------------------------------------
# Parser
# ---------------------------------------------------------
class ASTNode:
    pass

class ProgramNode(ASTNode):
    def __init__(self, rules, functions):
        self.rules = rules # List of RuleNode
        self.functions = functions # Dict of name -> FunctionNode

class RuleNode(ASTNode):
    def __init__(self, kind, pattern1, pattern2, action, lineno):
        self.kind = kind # 'BEGIN', 'END', 'RANGE', 'PATTERN', 'ACTION'
        self.pattern1 = pattern1
        self.pattern2 = pattern2
        self.action = action
        self.lineno = lineno

class FunctionNode(ASTNode):
    def __init__(self, name, params, body, lineno):
        self.name = name
        self.params = params
        self.body = body
        self.lineno = lineno

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def cur(self):
        return self.tokens[self.pos]

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self):
        t = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return t

    def match(self, *types):
        if self.cur().type in types:
            return self.advance()
        return None

    def expect(self, type_):
        t = self.match(type_)
        if not t:
            error_exit(f"syntax error, unexpected token {self.cur().val!r}, expected {type_!r}", self.cur().lineno)
        return t

    def skip_newlines(self):
        while self.match(TOKEN_NEWLINE, TOKEN_SEMICOLON):
            pass

    def parse(self):
        rules = []
        functions = {}
        self.skip_newlines()
        
        while self.cur().type != TOKEN_EOF:
            global CURRENT_SOURCE_LINE
            CURRENT_SOURCE_LINE = self.cur().lineno
            
            if self.match('function', 'func'):
                fnode = self.parse_function()
                functions[fnode.name] = fnode
            elif self.match('BEGIN'):
                self.skip_newlines()
                act = self.parse_block()
                rules.append(RuleNode('BEGIN', None, None, act, CURRENT_SOURCE_LINE))
            elif self.match('END'):
                self.skip_newlines()
                act = self.parse_block()
                rules.append(RuleNode('END', None, None, act, CURRENT_SOURCE_LINE))
            elif self.cur().type == '{':
                act = self.parse_block()
                rules.append(RuleNode('ACTION', None, None, act, CURRENT_SOURCE_LINE))
            else:
                # Pattern, Range, or Pattern + Action
                p1 = self.parse_expr()
                if self.match(','):
                    self.skip_newlines()
                    p2 = self.parse_expr()
                    if self.cur().type == '{':
                        act = self.parse_block()
                    else:
                        act = None
                    rules.append(RuleNode('RANGE', p1, p2, act, CURRENT_SOURCE_LINE))
                else:
                    if self.cur().type == '{':
                        act = self.parse_block()
                    else:
                        act = None
                    rules.append(RuleNode('PATTERN', p1, None, act, CURRENT_SOURCE_LINE))
            self.skip_newlines()
        return ProgramNode(rules, functions)

    def parse_function(self):
        lineno = self.cur().lineno
        id_tok = self.expect(TOKEN_IDENT)
        self.expect('(')
        params = []
        if self.cur().type != ')':
            params.append(self.expect(TOKEN_IDENT).val)
            while self.match(','):
                self.skip_newlines()
                params.append(self.expect(TOKEN_IDENT).val)
        self.expect(')')
        self.skip_newlines()
        body = self.parse_block()
        return FunctionNode(id_tok.val, params, body, lineno)

    def parse_block(self):
        self.expect('{')
        self.skip_newlines()
        stmts = []
        while self.cur().type != '}' and self.cur().type != TOKEN_EOF:
            stmts.append(self.parse_stmt())
            self.skip_newlines()
        self.expect('}')
        return ('block', stmts)

    def parse_stmt(self):
        self.skip_newlines()
        lineno = self.cur().lineno
        t = self.cur().type
        
        if t == '{':
            return self.parse_block()
            
        if self.match('if'):
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.skip_newlines()
            then_branch = self.parse_stmt()
            else_branch = None
            self.skip_newlines()
            if self.match('else'):
                self.skip_newlines()
                else_branch = self.parse_stmt()
            return ('if', cond, then_branch, else_branch)
            
        if self.match('while'):
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.skip_newlines()
            body = self.parse_stmt()
            return ('while', cond, body)
            
        if self.match('do'):
            self.skip_newlines()
            body = self.parse_stmt()
            self.skip_newlines()
            self.expect('while')
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.match(';', TOKEN_NEWLINE)
            return ('do_while', body, cond)
            
        if self.match('for'):
            self.expect('(')
            if self.cur().type == TOKEN_IDENT and self.peek().type == 'in':
                var_name = self.advance().val
                self.expect('in')
                arr_name = self.expect(TOKEN_IDENT).val
                self.expect(')')
                self.skip_newlines()
                body = self.parse_stmt()
                return ('for_in', var_name, arr_name, body)
            else:
                init = self.parse_expr() if self.cur().type != ';' else None
                self.expect(';')
                cond = self.parse_expr() if self.cur().type != ';' else None
                self.expect(';')
                step = self.parse_expr() if self.cur().type != ')' else None
                self.expect(')')
                self.skip_newlines()
                body = self.parse_stmt()
                return ('for', init, cond, step, body)
                
        if self.match('break'):
            self.match(';', TOKEN_NEWLINE)
            return ('break', lineno)
            
        if self.match('continue'):
            self.match(';', TOKEN_NEWLINE)
            return ('continue', lineno)
            
        if self.match('next'):
            self.match(';', TOKEN_NEWLINE)
            return ('next', lineno)
            
        if self.match('nextfile'):
            self.match(';', TOKEN_NEWLINE)
            return ('nextfile', lineno)
            
        if self.match('exit'):
            code_expr = None
            if self.cur().type not in (';', TOKEN_NEWLINE, '}', TOKEN_EOF):
                code_expr = self.parse_expr()
            self.match(';', TOKEN_NEWLINE)
            return ('exit', code_expr)
            
        if self.match('return'):
            ret_expr = None
            if self.cur().type not in (';', TOKEN_NEWLINE, '}', TOKEN_EOF):
                ret_expr = self.parse_expr()
            self.match(';', TOKEN_NEWLINE)
            return ('return', ret_expr)
            
        if self.match('delete'):
            arr_tok = self.expect(TOKEN_IDENT)
            if self.match('['):
                indices = [self.parse_expr()]
                while self.match(','):
                    indices.append(self.parse_expr())
                self.expect(']')
                self.match(';', TOKEN_NEWLINE)
                return ('delete_elem', arr_tok.val, indices)
            else:
                self.match(';', TOKEN_NEWLINE)
                return ('delete_all', arr_tok.val)
                
        if self.match('print', 'printf'):
            is_printf = (self.tokens[self.pos - 1].type == 'printf')
            # Parse expr list up to redirection or terminator
            exprs = []
            redir = None
            dest = None
            
            # Check if print has arguments
            if self.cur().type not in (';', TOKEN_NEWLINE, '}', TOKEN_EOF, '>', '>>', '|'):
                exprs.append(self.parse_expr(stop_on_redir=True))
                while self.match(','):
                    self.skip_newlines()
                    exprs.append(self.parse_expr(stop_on_redir=True))
                    
            if self.cur().type in ('>', '>>', '|'):
                redir = self.advance().type
                dest = self.parse_expr()
                
            self.match(';', TOKEN_NEWLINE)
            return ('printf' if is_printf else 'print', exprs, redir, dest)
            
        if self.match(';'):
            return ('empty',)
            
        # Expression statement
        e = self.parse_expr()
        self.match(';', TOKEN_NEWLINE)
        return ('expr_stmt', e)

    # ---------------------------------------------------------
    # Expression Parsing (Pratt Parser / Precedence Climbing)
    # ---------------------------------------------------------
    def parse_expr(self, stop_on_redir=False):
        return self.parse_assignment(stop_on_redir)

    def parse_assignment(self, stop_on_redir=False):
        expr = self.parse_ternary(stop_on_redir)
        assign_ops = ('=', '+=', '-=', '*=', '/=', '%=', '^=')
        if self.cur().type in assign_ops:
            op = self.advance().type
            rhs = self.parse_assignment(stop_on_redir)
            return ('assign', op, expr, rhs)
        return expr

    def parse_ternary(self, stop_on_redir=False):
        expr = self.parse_logical_or(stop_on_redir)
        if self.match('?'):
            self.skip_newlines()
            true_expr = self.parse_expr(stop_on_redir)
            self.expect(':')
            self.skip_newlines()
            false_expr = self.parse_ternary(stop_on_redir)
            return ('ternary', expr, true_expr, false_expr)
        return expr

    def parse_logical_or(self, stop_on_redir=False):
        expr = self.parse_logical_and(stop_on_redir)
        while self.match('||'):
            self.skip_newlines()
            rhs = self.parse_logical_and(stop_on_redir)
            expr = ('binop', '||', expr, rhs)
        return expr

    def parse_logical_and(self, stop_on_redir=False):
        expr = self.parse_in(stop_on_redir)
        while self.match('&&'):
            self.skip_newlines()
            rhs = self.parse_in(stop_on_redir)
            expr = ('binop', '&&', expr, rhs)
        return expr

    def parse_in(self, stop_on_redir=False):
        expr = self.parse_match(stop_on_redir)
        if self.match('in'):
            arr_tok = self.expect(TOKEN_IDENT)
            return ('in', expr, arr_tok.val)
        return expr

    def parse_match(self, stop_on_redir=False):
        expr = self.parse_relational(stop_on_redir)
        while self.cur().type in ('~', '!~'):
            op = self.advance().type
            rhs = self.parse_relational(stop_on_redir)
            expr = ('binop', op, expr, rhs)
        return expr

    def parse_relational(self, stop_on_redir=False):
        expr = self.parse_concat(stop_on_redir)
        rel_ops = ('==', '!=', '<=', '>=') if stop_on_redir else ('==', '!=', '<', '<=', '>', '>=')
        while self.cur().type in rel_ops:
            op = self.advance().type
            rhs = self.parse_concat(stop_on_redir)
            expr = ('binop', op, expr, rhs)
        return expr

    def parse_concat(self, stop_on_redir=False):
        parts = [self.parse_additive(stop_on_redir)]
        while True:
            # Check if next token can start an additive expression
            t = self.cur().type
            if stop_on_redir and t in ('>', '>>', '|'):
                break
            if t in (TOKEN_NUMBER, TOKEN_STRING, TOKEN_REGEX, TOKEN_IDENT, '$', '(', '!', '+', '-', '++', '--',
                     'length', 'rand', 'srand', 'int', 'substr', 'index', 'match', 'split',
                     'sub', 'gsub', 'sprintf', 'system', 'tolower', 'toupper', 'sin', 'cos',
                     'atan2', 'log', 'exp', 'sqrt', 'close', 'fflush', 'getline'):
                parts.append(self.parse_additive(stop_on_redir))
            else:
                break
        expr = parts[0] if len(parts) == 1 else ('concat', parts)
        if not stop_on_redir and self.cur().type == '|':
            if self.peek().type == 'getline':
                self.advance() # consume |
                self.advance() # consume getline
                var_name = None
                if self.cur().type == TOKEN_IDENT:
                    var_name = self.advance().val
                return ('getline', expr, var_name, None)
        return expr

    def parse_additive(self, stop_on_redir=False):
        expr = self.parse_multiplicative(stop_on_redir)
        while self.cur().type in ('+', '-'):
            op = self.advance().type
            rhs = self.parse_multiplicative(stop_on_redir)
            expr = ('binop', op, expr, rhs)
        return expr

    def parse_multiplicative(self, stop_on_redir=False):
        expr = self.parse_unary(stop_on_redir)
        while self.cur().type in ('*', '/', '%'):
            op = self.advance().type
            rhs = self.parse_unary(stop_on_redir)
            expr = ('binop', op, expr, rhs)
        return expr

    def parse_unary(self, stop_on_redir=False):
        t = self.cur().type
        if t in ('+', '-', '!'):
            op = self.advance().type
            operand = self.parse_unary(stop_on_redir)
            return ('unary', op, operand)
        if t in ('++', '--'):
            op = self.advance().type
            operand = self.parse_unary(stop_on_redir)
            return ('pre_inc', op, operand)
        return self.parse_power(stop_on_redir)

    def parse_power(self, stop_on_redir=False):
        expr = self.parse_postfix(stop_on_redir)
        if self.cur().type == '^':
            op = self.advance().type
            rhs = self.parse_unary(stop_on_redir) # Right-associative
            return ('binop', op, expr, rhs)
        return expr

    def parse_postfix(self, stop_on_redir=False):
        expr = self.parse_primary(stop_on_redir)
        while self.cur().type in ('++', '--'):
            op = self.advance().type
            expr = ('post_inc', op, expr)
        return expr

    def parse_primary(self, stop_on_redir=False):
        t = self.cur()
        
        if self.match(TOKEN_NUMBER):
            return ('num', t.val)
            
        if self.match(TOKEN_STRING):
            return ('str', t.val)
            
        if self.match(TOKEN_REGEX):
            return ('regex', t.val)
            
        if self.match('$'):
            operand = self.parse_unary(stop_on_redir)
            return ('field', operand)
            
        if self.match('('):
            exprs = [self.parse_expr()]
            while self.match(','):
                exprs.append(self.parse_expr())
            self.expect(')')
            if len(exprs) == 1:
                return exprs[0]
            # Multi-subscript (expr, expr)
            return ('tuple', exprs)
            
        if self.match('getline'):
            return self.parse_getline_expr(None)
            
        # Builtins
        builtins_list = (
            'length', 'rand', 'srand', 'int', 'substr', 'index', 'match', 'split',
            'sub', 'gsub', 'sprintf', 'system', 'tolower', 'toupper', 'sin', 'cos',
            'atan2', 'log', 'exp', 'sqrt', 'close', 'fflush'
        )
        if self.cur().type in builtins_list:
            bname = self.advance().type
            args = []
            if self.match('('):
                if self.cur().type != ')':
                    args.append(self.parse_expr())
                    while self.match(','):
                        args.append(self.parse_expr())
                self.expect(')')
            return ('builtin', bname, args)
            
        if self.match(TOKEN_IDENT):
            name = t.val
            # Check for function call
            if self.match('('):
                args = []
                if self.cur().type != ')':
                    args.append(self.parse_expr())
                    while self.match(','):
                        args.append(self.parse_expr())
                self.expect(')')
                return ('call', name, args)
            elif self.match('['):
                indices = [self.parse_expr()]
                while self.match(','):
                    indices.append(self.parse_expr())
                self.expect(']')
                return ('array_ref', name, indices)
            else:
                return ('var', name)
                
        error_exit(f"unexpected token {t.val!r}", t.lineno)

    def parse_getline_expr(self, pipe_cmd):
        var_name = None
        from_file = None
        if self.cur().type == TOKEN_IDENT:
            var_name = self.advance().val
        if self.match('<'):
            from_file = self.parse_unary()
        return ('getline', pipe_cmd, var_name, from_file)

# ---------------------------------------------------------
# Runtime Execution Environment
# ---------------------------------------------------------
class ReturnSignal(Exception):
    def __init__(self, val):
        self.val = val

class BreakSignal(Exception):
    pass

class ContinueSignal(Exception):
    pass

class NextSignal(Exception):
    pass

class NextfileSignal(Exception):
    pass

class ExitSignal(Exception):
    def __init__(self, code):
        self.code = code


class RecordReader:
    def __init__(self, fp):
        self.fp = fp
        self.buf = ""
        self.eof = False

    def read_record(self, rs, csv_mode):
        if csv_mode:
            # CSV mode: newline terminated unless inside quotes
            if self.eof and not self.buf:
                return None
            lines = []
            in_quote = False
            while True:
                line = self.fp.readline()
                if line == "":
                    self.eof = True
                    break
                lines.append(line)
                q_count = line.count('"')
                if in_quote:
                    if q_count % 2 != 0:
                        in_quote = False
                        break
                else:
                    if q_count % 2 != 0:
                        in_quote = True
                    else:
                        break
            if not lines:
                return None
            return "".join(lines).rstrip('\r\n')

        if rs == "\n":
            line = self.fp.readline()
            if line == "":
                return None
            return line.rstrip('\r\n')

        if rs == "":
            # Paragraph mode: records separated by one or more blank lines
            # First, skip leading newlines
            while True:
                if not self.buf and self.eof:
                    return None
                if not self.buf:
                    chunk = self.fp.read(4096)
                    if not chunk:
                        self.eof = True
                        return None
                    self.buf += chunk
                # Strip leading newlines
                stripped = self.buf.lstrip('\n')
                if stripped != self.buf:
                    self.buf = stripped
                    continue
                # Now find \n\n+
                m = re.search(r'\n\s*\n+', self.buf)
                if m:
                    rec = self.buf[:m.start()]
                    self.buf = self.buf[m.end():]
                    return rec.rstrip('\r\n')
                elif self.eof:
                    rec = self.buf
                    self.buf = ""
                    return rec.rstrip('\r\n')
                else:
                    chunk = self.fp.read(4096)
                    if not chunk:
                        self.eof = True
                    else:
                        self.buf += chunk

        # Single char or regex RS
        while True:
            if len(rs) == 1:
                idx = self.buf.find(rs)
                if idx != -1:
                    rec = self.buf[:idx]
                    self.buf = self.buf[idx + 1:]
                    return rec
            else:
                cre = get_compiled_re(rs)
                m = cre.search(self.buf)
                if m:
                    rec = self.buf[:m.start()]
                    self.buf = self.buf[m.end():]
                    return rec
                    
            if self.eof:
                if self.buf:
                    rec = self.buf
                    self.buf = ""
                    return rec
                return None
                
            chunk = self.fp.read(4096)
            if not chunk:
                self.eof = True
            else:
                self.buf += chunk

class Runtime:
    def __init__(self, program, argv):
        self.program = program
        self.argv = argv
        self.globals = {}
        self.arrays = {}
        self.open_files = {} # path -> file handle
        self.open_pipes = {} # cmd -> popen object
        self.fields = []
        self.raw_record = ""
        self.fields_dirty = False
        self.record_dirty = False
        self.range_active = [False] * len(program.rules)
        self.exit_code = 0
        self.call_stack = []
        self.cur_input_fp = None
        self.cur_file_args = None
        self.cur_file_idx = 0

        self.init_special_vars()

    def init_special_vars(self):
        self.set_var("FS", make_str(" ", True))
        self.set_var("RS", make_str("\n", True))
        self.set_var("OFS", make_str(" ", True))
        self.set_var("ORS", make_str("\n", True))
        self.set_var("OFMT", make_str("%.6g", True))
        self.set_var("CONVFMT", make_str("%.6g", True))
        self.set_var("FILENAME", make_str("", True))
        self.set_var("NF", make_num(0))
        self.set_var("NR", make_num(0))
        self.set_var("FNR", make_num(0))
        self.set_var("SUBSEP", make_str("\034", True))
        self.set_var("RSTART", make_num(0))
        self.set_var("RLENGTH", make_num(0))
        self.set_var("ARGC", make_num(len(self.argv)))

        # Setup ARGV array
        argv_arr = {}
        for idx, arg in enumerate(self.argv):
            argv_arr[str(idx)] = make_str(arg, False)
        self.arrays["ARGV"] = argv_arr

        # Setup ENVIRON array
        environ_arr = {}
        for k, v in os.environ.items():
            environ_arr[k] = make_str(v, False)
        self.arrays["ENVIRON"] = environ_arr

    def get_var(self, name):
        # Check local frame
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame:
                return frame[name]
        if name == "SYMTAB":
            return self.get_symtab_val()
        if name not in self.globals:
            self.globals[name] = make_uninit()
        return self.globals[name]

    def set_var(self, name, val):
        if CSV_MODE and name in ("FS", "RS"):
            warning(f"danger: don't set {name} when --csv is in effect")
        if name == "NF":
            target_nf = int(val.num())
            if self.fields_dirty:
                self.split_fields()
            if target_nf < len(self.fields):
                self.fields = self.fields[:target_nf]
            else:
                while len(self.fields) < target_nf:
                    self.fields.append(make_str("", False))
            self.record_dirty = True
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame:
                frame[name] = val
                return val
        self.globals[name] = val
        return val

    def get_array(self, name):
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame and isinstance(frame[name], dict):
                return frame[name]
        if name not in self.arrays:
            self.arrays[name] = {}
        return self.arrays[name]

    def get_convfmt(self):
        return self.get_var("CONVFMT").str()

    def get_ofmt(self):
        return self.get_var("OFMT").str()

    def get_ofs(self):
        return self.get_var("OFS").str()

    def get_ors(self):
        return self.get_var("ORS").str()

    def get_fs(self):
        return self.get_var("FS").str()

    def get_rs(self):
        return self.get_var("RS").str()

    def get_subsep(self):
        return self.get_var("SUBSEP").str()

    # ---------------------------------------------------------
    # Field & Record Management
    # ---------------------------------------------------------
    def set_record(self, text):
        self.raw_record = text
        self.record_dirty = False
        self.split_fields()

    def get_record(self):
        if self.record_dirty:
            ofs = self.get_ofs()
            self.raw_record = ofs.join(f.str(self.get_convfmt()) for f in self.fields)
            self.record_dirty = False
        return self.raw_record

    def split_fields(self):
        text = self.raw_record
        if CSV_MODE:
            self.fields = self.parse_csv_fields(text)
        else:
            fs = self.get_fs()
            rs = self.get_rs()
            if rs == "":
                if fs == " ":
                    raw_fields = text.strip().split()
                elif fs == "\n":
                    raw_fields = text.split("\n")
                else:
                    fs_pat = re.escape(fs) if len(fs) == 1 else translate_regex(fs)
                    cre = re.compile(f"(?:{fs_pat}|\n)", re.DOTALL)
                    raw_fields = cre.split(text)
            else:
                if fs == " ":
                    raw_fields = text.strip().split()
                elif len(fs) == 0:
                    raw_fields = list(text)
                elif len(fs) == 1:
                    raw_fields = text.split(fs)
                else:
                    cre = get_compiled_re(fs)
                    raw_fields = cre.split(text)
            self.fields = [make_str(f, False) for f in raw_fields]
            
        self.set_var("NF", make_num(len(self.fields)))
        self.fields_dirty = False

    def parse_csv_fields(self, line):
        fields = []
        i = 0
        n = len(line)
        while i < n:
            if line[i] == '"':
                # Quoted field
                i += 1
                f = []
                while i < n:
                    if line[i] == '"':
                        if i + 1 < n and line[i+1] == '"':
                            f.append('"')
                            i += 2
                        else:
                            i += 1
                            break
                    else:
                        f.append(line[i])
                        i += 1
                fields.append(make_str("".join(f), False))
                if i < n and line[i] == ',':
                    i += 1
            else:
                # Unquoted field
                comma_pos = line.find(',', i)
                if comma_pos == -1:
                    fields.append(make_str(line[i:], False))
                    break
                else:
                    fields.append(make_str(line[i:comma_pos], False))
                    i = comma_pos + 1
        if line.endswith(','):
            fields.append(make_str("", False))
        return fields

    def get_field(self, idx):
        if idx == 0:
            return make_str(self.get_record(), False)
        if idx < 0:
            error_exit(f"trying to access out of range field {idx}")
        if self.fields_dirty:
            self.split_fields()
        if 1 <= idx <= len(self.fields):
            return self.fields[idx - 1]
        return make_str("", False)

    def set_field(self, idx, val):
        if idx == 0:
            self.set_record(val.str(self.get_convfmt()))
            return val
        if idx < 0:
            error_exit(f"trying to access out of range field {idx}")
        if self.fields_dirty:
            self.split_fields()
        while len(self.fields) < idx:
            self.fields.append(make_str("", False))
        self.fields[idx - 1] = val
        self.record_dirty = True
        self.set_var("NF", make_num(len(self.fields)))
        return val

    # ---------------------------------------------------------
    # Redirection & IO Management
    # ---------------------------------------------------------
    def get_output_stream(self, redir, dest):
        if SAFE_MODE:
            error_exit("print > is unsafe" if redir in ('>', '>>') else "print | is unsafe")
        if redir == '>':
            if dest not in self.open_files:
                try:
                    self.open_files[dest] = open(dest, "w", encoding="utf-8")
                except OSError as e:
                    error_exit(f"can't open file {dest}")
            return self.open_files[dest]
        elif redir == '>>':
            if dest not in self.open_files:
                try:
                    self.open_files[dest] = open(dest, "a", encoding="utf-8")
                except OSError as e:
                    error_exit(f"can't open file {dest}")
            return self.open_files[dest]
        elif redir == '|':
            if dest not in self.open_pipes:
                try:
                    p = subprocess.Popen(dest, shell=True, stdin=subprocess.PIPE, text=True, bufsize=1)
                    self.open_pipes[dest] = p
                except OSError as e:
                    error_exit(f"can't open pipe {dest}")
            return self.open_pipes[dest].stdin
        return sys.stdout

    def close_target(self, target):
        closed = False
        if target in self.open_files:
            try:
                self.open_files[target].close()
                del self.open_files[target]
                closed = True
            except:
                pass
        if target in self.open_pipes:
            p = self.open_pipes[target]
            try:
                if p.stdin:
                    p.stdin.close()
                p.wait()
                del self.open_pipes[target]
                return 0
            except:
                return -1
        return 0 if closed else -1

    def flush_target(self, target):
        if target in self.open_files:
            self.open_files[target].flush()
        elif target in self.open_pipes:
            self.open_pipes[target].stdin.flush()
        else:
            sys.stdout.flush()

    def close_all(self):
        for f in list(self.open_files.values()):
            try:
                f.close()
            except:
                pass
        self.open_files.clear()
        for p in list(self.open_pipes.values()):
            try:
                if p.stdin:
                    p.stdin.close()
                p.wait()
            except:
                pass
        self.open_pipes.clear()

    # ---------------------------------------------------------
    # Evaluation
    # ---------------------------------------------------------
    def eval_expr(self, node):
        kind = node[0]
        
        if kind == 'num':
            return make_num(node[1])
            
        if kind == 'str':
            return make_str(node[1], is_lit=True)
            
        if kind == 'regex':
            # Isolated regex matches $0
            matched, _ = awk_re_search(node[1], self.get_record())
            return make_num(1 if matched > 0 else 0)
            
        if kind == 'var':
            return self.get_var(node[1])
            
        if kind == 'field':
            idx = int(self.eval_expr(node[1]).num())
            return self.get_field(idx)
            
        if kind == 'array_ref':
            arr = self.get_array(node[1])
            subsep = self.get_subsep()
            key = subsep.join(self.eval_expr(i).str(self.get_convfmt()) for i in node[2])
            if key not in arr:
                arr[key] = make_uninit()
            return arr[key]
            
        if kind == 'in':
            arr = self.get_array(node[2])
            subsep = self.get_subsep()
            sub_node = node[1]
            if sub_node[0] == 'tuple':
                key = subsep.join(self.eval_expr(i).str(self.get_convfmt()) for i in sub_node[1])
            else:
                key = self.eval_expr(sub_node).str(self.get_convfmt())
            return make_num(1 if key in arr else 0)
            
        if kind == 'assign':
            op = node[1]
            lhs = node[2]
            rhs_val = self.eval_expr(node[3])
            
            if op == '=':
                new_val = rhs_val.copy()
            else:
                cur_val = self.eval_expr(lhs)
                c_num = cur_val.num()
                r_num = rhs_val.num()
                if op == '+=': res = c_num + r_num
                elif op == '-=': res = c_num - r_num
                elif op == '*=': res = c_num * r_num
                elif op == '/=':
                    if r_num == 0: error_exit("division by zero")
                    res = c_num / r_num
                elif op == '%=':
                    if r_num == 0: error_exit("division by zero in mod")
                    res = math.fmod(c_num, r_num)
                elif op == '^=':
                    res = c_num ** r_num
                new_val = make_num(res)
                
            if lhs[0] == 'var':
                self.set_var(lhs[1], new_val)
            elif lhs[0] == 'field':
                idx = int(self.eval_expr(lhs[1]).num())
                self.set_field(idx, new_val)
            elif lhs[0] == 'array_ref':
                arr = self.get_array(lhs[1])
                subsep = self.get_subsep()
                key = subsep.join(self.eval_expr(i).str(self.get_convfmt()) for i in lhs[2])
                arr[key] = new_val
            return new_val

        if kind == 'pre_inc' or kind == 'post_inc':
            op = node[1]
            target = node[2]
            cur_val = self.eval_expr(target)
            old_num = cur_val.num()
            new_num = old_num + 1 if op == '++' else old_num - 1
            new_val = make_num(new_num)
            
            if target[0] == 'var':
                self.set_var(target[1], new_val)
            elif target[0] == 'field':
                idx = int(self.eval_expr(target[1]).num())
                self.set_field(idx, new_val)
            elif target[0] == 'array_ref':
                arr = self.get_array(target[1])
                subsep = self.get_subsep()
                key = subsep.join(self.eval_expr(i).str(self.get_convfmt()) for i in target[2])
                arr[key] = new_val
                
            return new_val if kind == 'pre_inc' else make_num(old_num)

        if kind == 'unary':
            op = node[1]
            val = self.eval_expr(node[2])
            if op == '+':
                return make_num(val.num())
            elif op == '-':
                return make_num(-val.num())
            elif op == '!':
                return make_num(0 if val.is_true() else 1)

        if kind == 'binop':
            op = node[1]
            if op == '&&':
                l = self.eval_expr(node[2])
                if not l.is_true(): return make_num(0)
                r = self.eval_expr(node[3])
                return make_num(1 if r.is_true() else 0)
            elif op == '||':
                l = self.eval_expr(node[2])
                if l.is_true(): return make_num(1)
                r = self.eval_expr(node[3])
                return make_num(1 if r.is_true() else 0)
                
            v1 = self.eval_expr(node[2])
            v2 = self.eval_expr(node[3])
            
            if op in ('==', '!=', '<', '<=', '>', '>='):
                cmp = compare_vals(v1, v2)
                if op == '==': res = (cmp == 0)
                elif op == '!=': res = (cmp != 0)
                elif op == '<': res = (cmp < 0)
                elif op == '<=': res = (cmp <= 0)
                elif op == '>': res = (cmp > 0)
                elif op == '>=': res = (cmp >= 0)
                return make_num(1 if res else 0)
                
            if op in ('~', '!~'):
                s = v1.str(self.get_convfmt())
                pat = v2.str(self.get_convfmt()) if v2.flags & FLAG_STR else node[3][1]
                pos, _ = awk_re_search(pat, s)
                matched = (pos > 0)
                return make_num(1 if (matched if op == '~' else not matched) else 0)
                
            # Arithmetic
            n1 = v1.num()
            n2 = v2.num()
            if op == '+': return make_num(n1 + n2)
            if op == '-': return make_num(n1 - n2)
            if op == '*': return make_num(n1 * n2)
            if op == '/':
                if n2 == 0: error_exit("division by zero")
                return make_num(n1 / n2)
            if op == '%':
                if n2 == 0: error_exit("division by zero in mod")
                return make_num(math.fmod(n1, n2))
            if op == '^': return make_num(n1 ** n2)

        if kind == 'concat':
            res = "".join(self.eval_expr(p).str(self.get_convfmt()) for p in node[1])
            return make_str(res, is_lit=False)

        if kind == 'ternary':
            cond = self.eval_expr(node[1])
            return self.eval_expr(node[2]) if cond.is_true() else self.eval_expr(node[3])

        if kind == 'call':
            return self.eval_call(node[1], node[2])

        if kind == 'builtin':
            return self.eval_builtin(node[1], node[2])

        if kind == 'getline':
            return self.eval_getline(node[1], node[2], node[3])

        error_exit(f"unknown expr kind {kind}")

    def eval_call(self, name, arg_nodes):
        if name not in self.program.functions:
            error_exit(f"calling undefined function {name}")
        fn = self.program.functions[name]
        
        args = []
        arg_names = []
        for an in arg_nodes:
            if an[0] == 'var':
                arg_names.append(an[1])
                # If it is in arrays or not yet defined as scalar
                if an[1] in self.arrays or (an[1] not in self.globals and (not self.call_stack or an[1] not in self.call_stack[-1])):
                    args.append(self.get_array(an[1]))
                else:
                    args.append(self.eval_expr(an))
            else:
                arg_names.append(None)
                args.append(self.eval_expr(an))
                
        # Bind parameters
        frame = {}
        for idx, param in enumerate(fn.params):
            if idx < len(args):
                frame[param] = args[idx]
            else:
                frame[param] = make_uninit()
                
        self.call_stack.append(frame)
        ret_val = make_str("", True)
        try:
            self.eval_stmt(fn.body)
        except ReturnSignal as rs:
            ret_val = rs.val
        finally:
            self.call_stack.pop()
        return ret_val

    def eval_builtin(self, name, arg_nodes):
        convfmt = self.get_convfmt()
        
        if name == 'length':
            if not arg_nodes:
                return make_num(len(self.get_record()))
            # Could be array or string
            first = arg_nodes[0]
            if first[0] == 'var' and first[1] in self.arrays:
                return make_num(len(self.get_array(first[1])))
            s = self.eval_expr(first).str(convfmt)
            return make_num(len(s))

        if name == 'rand':
            import random
            return make_num(random.random())

        if name == 'srand':
            import random
            import time
            seed = int(self.eval_expr(arg_nodes[0]).num()) if arg_nodes else int(time.time())
            random.seed(seed)
            return make_num(1)

        if name == 'int':
            val = self.eval_expr(arg_nodes[0]) if arg_nodes else self.get_field(0)
            return make_num(int(val.num()))

        if name in ('tolower', 'toupper'):
            val = self.eval_expr(arg_nodes[0]) if arg_nodes else self.get_field(0)
            s = val.str(convfmt)
            return make_str(s.lower() if name == 'tolower' else s.upper(), is_lit=False)

        if name == 'substr':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            m = int(self.eval_expr(arg_nodes[1]).num())
            if m < 1: m = 1
            if len(arg_nodes) > 2:
                n = int(self.eval_expr(arg_nodes[2]).num())
                if n <= 0: return make_str("", True)
                res = s[m-1:m-1+n]
            else:
                res = s[m-1:]
            return make_str(res, is_lit=True)

        if name == 'index':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            t = self.eval_expr(arg_nodes[1]).str(convfmt)
            pos = s.find(t)
            return make_num(pos + 1 if pos != -1 else 0)

        if name == 'match':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            pat = arg_nodes[1][1] if arg_nodes[1][0] == 'regex' else self.eval_expr(arg_nodes[1]).str(convfmt)
            start, length = awk_re_search(pat, s)
            self.set_var("RSTART", make_num(start))
            self.set_var("RLENGTH", make_num(length))
            return make_num(start)

        if name == 'split':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            arr_name = arg_nodes[1][1]
            arr = self.get_array(arr_name)
            arr.clear()
            if len(arg_nodes) > 2:
                if arg_nodes[2][0] == 'regex':
                    fs = arg_nodes[2][1]
                else:
                    fs = self.eval_expr(arg_nodes[2]).str(convfmt)
            else:
                fs = self.get_fs()
            
            if fs == " ":
                elems = s.strip().split()
            elif len(fs) == 0:
                elems = list(s)
            elif len(fs) == 1:
                elems = s.split(fs)
            else:
                cre = get_compiled_re(fs)
                elems = cre.split(s)
                
            for idx, e in enumerate(elems, 1):
                arr[str(idx)] = make_str(e, False)
            return make_num(len(elems))

        if name in ('sub', 'gsub'):
            pat = arg_nodes[0][1] if arg_nodes[0][0] == 'regex' else self.eval_expr(arg_nodes[0]).str(convfmt)
            repl = self.eval_expr(arg_nodes[1]).str(convfmt)
            count = 1 if name == 'sub' else 0
            
            if len(arg_nodes) > 2:
                target = arg_nodes[2]
                val = self.eval_expr(target)
                new_s, num_subs = awk_re_sub(pat, repl, val.str(convfmt), count)
                new_val = make_str(new_s, is_lit=False)
                if target[0] == 'var':
                    self.set_var(target[1], new_val)
                elif target[0] == 'field':
                    idx = int(self.eval_expr(target[1]).num())
                    self.set_field(idx, new_val)
                elif target[0] == 'array_ref':
                    arr = self.get_array(target[1])
                    subsep = self.get_subsep()
                    key = subsep.join(self.eval_expr(i).str(convfmt) for i in target[2])
                    arr[key] = new_val
            else:
                new_s, num_subs = awk_re_sub(pat, repl, self.get_record(), count)
                self.set_record(new_s)
            return make_num(num_subs)

        if name == 'sprintf':
            return make_str(self.do_sprintf(arg_nodes), is_lit=True)

        if name == 'system':
            if SAFE_MODE: error_exit("system is unsafe")
            cmd = self.eval_expr(arg_nodes[0]).str(convfmt)
            ret = os.system(cmd)
            # Normal exit status
            return make_num(os.waitstatus_to_exitcode(ret))

        if name in ('sin', 'cos', 'exp', 'log', 'sqrt'):
            x = self.eval_expr(arg_nodes[0]).num()
            fn = {'sin': math.sin, 'cos': math.cos, 'exp': math.exp, 'log': math.log, 'sqrt': math.sqrt}[name]
            return make_num(fn(x))

        if name == 'atan2':
            y = self.eval_expr(arg_nodes[0]).num()
            x = self.eval_expr(arg_nodes[1]).num()
            return make_num(math.atan2(y, x))

        if name == 'close':
            target = self.eval_expr(arg_nodes[0]).str(convfmt)
            return make_num(self.close_target(target))

        if name == 'fflush':
            target = self.eval_expr(arg_nodes[0]).str(convfmt) if arg_nodes else ""
            self.flush_target(target)
            return make_num(0)

        error_exit(f"unknown builtin {name}")

    def do_sprintf(self, arg_nodes):
        fmt = self.eval_expr(arg_nodes[0]).str(self.get_convfmt())
        args = [self.eval_expr(an) for an in arg_nodes[1:]]
        arg_idx = 0
        
        res = []
        i = 0
        n = len(fmt)
        
        while i < n:
            if fmt[i] != '%':
                res.append(fmt[i])
                i += 1
                continue
            if i + 1 < n and fmt[i+1] == '%':
                res.append('%')
                i += 2
                continue
            # Parse format specifier
            start = i
            i += 1
            # Flags
            while i < n and fmt[i] in '-+ #0':
                i += 1
            # Width
            star_args = []
            if i < n and fmt[i] == '*':
                if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                w = int(args[arg_idx].num())
                star_args.append(w)
                arg_idx += 1
                i += 1
            else:
                while i < n and fmt[i].isdigit():
                    i += 1
            # Precision
            if i < n and fmt[i] == '.':
                i += 1
                if i < n and fmt[i] == '*':
                    if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                    p = int(args[arg_idx].num())
                    star_args.append(p)
                    arg_idx += 1
                    i += 1
                else:
                    while i < n and fmt[i].isdigit():
                        i += 1
            if i >= n:
                res.append(fmt[start:])
                break
            spec = fmt[i]
            i += 1
            cur_fmt = fmt[start:i]
            
            if spec in 'diouxX':
                if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                val = int(args[arg_idx].num())
                if spec == 'u' and val < 0: val = 0
                arg_idx += 1
                v_tuple = tuple(star_args + [val]) if star_args else val
                res.append(cur_fmt % v_tuple)
            elif spec in 'feEgG':
                if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                val = args[arg_idx].num()
                arg_idx += 1
                v_tuple = tuple(star_args + [val]) if star_args else val
                res.append(cur_fmt % v_tuple)
            elif spec == 's':
                if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                val = args[arg_idx].str(self.get_convfmt())
                arg_idx += 1
                v_tuple = tuple(star_args + [val]) if star_args else val
                res.append(cur_fmt % v_tuple)
            elif spec == 'c':
                if arg_idx >= len(args): error_exit(f"not enough args in printf({fmt})")
                v = args[arg_idx]
                if v.flags & FLAG_NUM:
                    val = chr(int(v.num()) & 0xFF)
                else:
                    s_str = v.str()
                    val = s_str[0] if s_str else ""
                arg_idx += 1
                v_tuple = tuple(star_args + [val]) if star_args else val
                res.append(cur_fmt % v_tuple)
            else:
                warning("weird printf conversion %")
                res.append(cur_fmt)
        return "".join(res)

    def eval_getline(self, pipe_cmd, var_name, from_file):
        if SAFE_MODE and pipe_cmd:
            error_exit("cmd | getline is unsafe")
            
        line = None
        if pipe_cmd:
            # cmd | getline
            cmd_str = self.eval_expr(pipe_cmd).str(self.get_convfmt())
            if cmd_str not in self.open_pipes:
                try:
                    p = subprocess.Popen(cmd_str, shell=True, stdout=subprocess.PIPE, text=True)
                    self.open_pipes[cmd_str] = p
                except:
                    return make_num(-1)
            line = self.open_pipes[cmd_str].stdout.readline()
        elif from_file:
            fname = self.eval_expr(from_file).str(self.get_convfmt())
            if fname not in self.open_files:
                try:
                    self.open_files[fname] = open(fname, "r", encoding="utf-8")
                except:
                    return make_num(-1)
            line = self.open_files[fname].readline()
        else:
            # getline from current input stream
            line = self.read_next_input_record()
            
        if line is None or line == "":
            return make_num(0) # EOF
            
        line = line.rstrip('\r\n')
        if not pipe_cmd and not from_file:
            # Main input stream: update NR and FNR
            nr = int(self.get_var("NR").num()) + 1
            fnr = int(self.get_var("FNR").num()) + 1
            self.set_var("NR", make_num(nr))
            self.set_var("FNR", make_num(fnr))
            
        if var_name:
            self.set_var(var_name, make_str(line, False))
        else:
            self.set_record(line)
        return make_num(1)

    def get_file_args(self):
        if self.cur_file_args is None:
            argc = int(self.get_var("ARGC").num())
            argv_arr = self.get_array("ARGV")
            self.cur_file_args = []
            for i in range(1, argc):
                k = str(i)
                if k in argv_arr:
                    val = argv_arr[k].str()
                    if val:
                        self.cur_file_args.append(val)
            if not self.cur_file_args:
                self.cur_file_args = ["-"]
            self.cur_file_idx = 0
        return self.cur_file_args

    def read_next_input_record(self):
        files = self.get_file_args()
        while True:
            if self.cur_input_fp is None:
                if self.cur_file_idx >= len(files):
                    return None
                arg = files[self.cur_file_idx]
                self.cur_file_idx += 1
                if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*=', arg):
                    vname, vval = arg.split("=", 1)
                    self.set_var(vname, make_str(vval, False))
                    continue
                if arg == "-":
                    self.set_var("FILENAME", make_str("", True))
                    self.cur_input_fp = sys.stdin
                else:
                    self.set_var("FILENAME", make_str(arg, True))
                    try:
                        self.cur_input_fp = open(arg, "r", encoding="utf-8", errors="surrogateescape")
                    except OSError:
                        error_exit(f"can't open file {arg}")
                self.set_var("FNR", make_num(0))
                
            if not hasattr(self, "cur_reader") or self.cur_reader is None or self.cur_reader.fp != self.cur_input_fp:
                self.cur_reader = RecordReader(self.cur_input_fp)
            line = self.cur_reader.read_record(self.get_rs(), CSV_MODE)
            if line is None:
                # EOF on this file
                if self.cur_input_fp is not sys.stdin:
                    self.cur_input_fp.close()
                self.cur_input_fp = None
                self.cur_reader = None
                continue
            return line

    def eval_stmt(self, stmt):
        kind = stmt[0]
        
        if kind == 'empty':
            return
            
        if kind == 'block':
            for s in stmt[1]:
                self.eval_stmt(s)
            return
            
        if kind == 'expr_stmt':
            self.eval_expr(stmt[1])
            return
            
        if kind == 'if':
            cond = self.eval_expr(stmt[1])
            if cond.is_true():
                self.eval_stmt(stmt[2])
            elif stmt[3] is not None:
                self.eval_stmt(stmt[3])
            return
            
        if kind == 'while':
            while self.eval_expr(stmt[1]).is_true():
                try:
                    self.eval_stmt(stmt[2])
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
            return
            
        if kind == 'do_while':
            while True:
                try:
                    self.eval_stmt(stmt[1])
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if not self.eval_expr(stmt[2]).is_true():
                    break
            return
            
        if kind == 'for':
            init, cond, step, body = stmt[1], stmt[2], stmt[3], stmt[4]
            if init: self.eval_expr(init)
            while cond is None or self.eval_expr(cond).is_true():
                try:
                    self.eval_stmt(body)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if step: self.eval_expr(step)
            return
            
        if kind == 'for_in':
            var_name, arr_name, body = stmt[1], stmt[2], stmt[3]
            arr = self.get_array(arr_name)
            # Keys snapshot
            keys = list(arr.keys())
            for k in keys:
                self.set_var(var_name, make_str(k, False))
                try:
                    self.eval_stmt(body)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
            return
            
        if kind == 'break':
            raise BreakSignal()
            
        if kind == 'continue':
            raise ContinueSignal()
            
        if kind == 'next':
            raise NextSignal()
            
        if kind == 'nextfile':
            raise NextfileSignal()
            
        if kind == 'exit':
            code = int(self.eval_expr(stmt[1]).num()) if stmt[1] else self.exit_code
            raise ExitSignal(code)
            
        if kind == 'return':
            val = self.eval_expr(stmt[1]) if stmt[1] else make_str("", True)
            raise ReturnSignal(val)
            
        if kind == 'delete_elem':
            arr = self.get_array(stmt[1])
            subsep = self.get_subsep()
            key = subsep.join(self.eval_expr(i).str(self.get_convfmt()) for i in stmt[2])
            arr.pop(key, None)
            return
            
        if kind == 'delete_all':
            arr = self.get_array(stmt[1])
            arr.clear()
            return
            
        if kind == 'print':
            exprs = stmt[1]
            redir = stmt[2]
            dest = self.eval_expr(stmt[3]).str(self.get_convfmt()) if stmt[3] else None
            out = self.get_output_stream(redir, dest)
            ofs = self.get_ofs()
            ors = self.get_ors()
            
            if not exprs:
                out.write(self.get_record() + ors)
            else:
                out_vals = []
                for e in exprs:
                    v = self.eval_expr(e)
                    if v.flags & FLAG_NUM:
                        out_vals.append(num_to_str(v.fval, self.get_ofmt()))
                    else:
                        out_vals.append(v.str(self.get_convfmt()))
                out.write(ofs.join(out_vals) + ors)
            return
            
        if kind == 'printf':
            exprs = stmt[1]
            redir = stmt[2]
            dest = self.eval_expr(stmt[3]).str(self.get_convfmt()) if stmt[3] else None
            out = self.get_output_stream(redir, dest)
            s = self.do_sprintf(exprs)
            out.write(s)
            return

    # ---------------------------------------------------------
    # Main Execution Loop
    # ---------------------------------------------------------
    def run(self):
        # Run BEGIN blocks
        try:
            for rule in self.program.rules:
                if rule.kind == 'BEGIN':
                    self.eval_stmt(rule.action)
        except ExitSignal as es:
            self.exit_code = es.code
            self.run_end_blocks()
            self.close_all()
            return self.exit_code

        # Check if there are pattern rules or END blocks
        has_pattern_rules = any(r.kind in ('RANGE', 'PATTERN', 'ACTION') for r in self.program.rules)
        has_end_blocks = any(r.kind == 'END' for r in self.program.rules)
        
        if has_pattern_rules or has_end_blocks:
            try:
                self.run_input_loop()
            except ExitSignal as es:
                self.exit_code = es.code

        self.run_end_blocks()
        self.close_all()
        return self.exit_code

    def run_end_blocks(self):
        try:
            for rule in self.program.rules:
                if rule.kind == 'END':
                    self.eval_stmt(rule.action)
        except ExitSignal as es:
            self.exit_code = es.code

    def run_input_loop(self):
        argc = int(self.get_var("ARGC").num())
        argv_arr = self.get_array("ARGV")
        
        file_args = []
        for i in range(1, argc):
            k = str(i)
            if k in argv_arr:
                val = argv_arr[k].str()
                if val:
                    file_args.append(val)
                    
        if not file_args:
            file_args = ["-"]
            
        for arg in file_args:
            # Check for var=val assignment
            if re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*=', arg):
                var_name, val_str = arg.split('=', 1)
                self.set_var(var_name, make_str(val_str, False))
                continue
                
            # It is a filename
            self.set_var("FILENAME", make_str(arg, True))
            self.set_var("FNR", make_num(0))
            
            if arg == "-":
                self.set_var("FILENAME", make_str("", True))
                fp = sys.stdin
            else:
                try:
                    fp = open(arg, "r", encoding="utf-8", errors="surrogateescape")
                except OSError:
                    error_exit(f"can't open file {arg}")
                    
            try:
                self.process_file(fp)
            finally:
                if fp is not sys.stdin:
                    fp.close()

    def process_file(self, fp):
        reader = RecordReader(fp)
        nr = int(self.get_var("NR").num())
        fnr = int(self.get_var("FNR").num())
        
        while True:
            rs = self.get_rs()
            rec_text = reader.read_record(rs, CSV_MODE)
            if rec_text is None:
                break
                
            nr += 1
            fnr += 1
            self.set_var("NR", make_num(nr))
            self.set_var("FNR", make_num(fnr))
            self.set_record(rec_text)
            
            try:
                for idx, rule in enumerate(self.program.rules):
                    if rule.kind == "BEGIN" or rule.kind == "END":
                        continue
                    if rule.kind == "ACTION":
                        if rule.action:
                            self.eval_stmt(rule.action)
                        else:
                            print(self.get_record())
                    elif rule.kind == "PATTERN":
                        matched = self.eval_expr(rule.pattern1).is_true()
                        if matched:
                            if rule.action:
                                self.eval_stmt(rule.action)
                            else:
                                print(self.get_record())
                    elif rule.kind == "RANGE":
                        if not self.range_active[idx]:
                            if self.eval_expr(rule.pattern1).is_true():
                                self.range_active[idx] = True
                                if rule.action:
                                    self.eval_stmt(rule.action)
                                else:
                                    print(self.get_record())
                                if self.eval_expr(rule.pattern2).is_true():
                                    self.range_active[idx] = False
                        else:
                            if rule.action:
                                self.eval_stmt(rule.action)
                            else:
                                print(self.get_record())
                            if self.eval_expr(rule.pattern2).is_true():
                                self.range_active[idx] = False
            except NextSignal:
                continue
            except NextfileSignal:
                break

def main():
    args = sys.argv[1:]
    
    prog_files = []
    prog_strings = []
    var_assigns = []
    fs_val = None
    
    i = 0
    n = len(args)
    
    global SAFE_MODE, CSV_MODE, DEBUG_MODE
    
    while i < n:
        arg = args[i]
        if arg == '--':
            i += 1
            break
        elif arg == '--version' or arg == '-version':
            sys.stdout.write("awk version 20231127\n")
            sys.exit(0)
        elif arg == '--csv':
            CSV_MODE = True
            i += 1
        elif arg == '-safe':
            SAFE_MODE = True
            i += 1
        elif arg.startswith('-d'):
            sys.stdout.write("awk version 20231127\n")
            sys.exit(0)
        elif arg == '-F':
            if i + 1 >= n:
                sys.stderr.write("awk: no field separator\n")
                sys.exit(2)
            fs_val = args[i+1]
            i += 2
        elif arg.startswith('-F'):
            fs_val = arg[2:]
            i += 1
        elif arg == '-v':
            if i + 1 >= n:
                sys.stderr.write("awk: no variable name\n")
                sys.exit(2)
            var_assigns.append(args[i+1])
            i += 2
        elif arg.startswith('-v'):
            var_assigns.append(arg[2:])
            i += 1
        elif arg == '-f':
            if i + 1 >= n:
                sys.stderr.write("awk: no program filename\n")
                sys.exit(2)
            prog_files.append(args[i+1])
            i += 2
        elif arg.startswith('-f'):
            prog_files.append(arg[2:])
            i += 1
        elif arg.startswith('-'):
            sys.stderr.write(f"awk: unknown option {arg} ignored\n")
            i += 1
        else:
            break
            
    if prog_files:
        prog_sources = []
        for pf in prog_files:
            try:
                with open(pf, "r", encoding="utf-8") as f:
                    prog_sources.append(f.read())
            except OSError:
                sys.stderr.write(f"awk: can't open file {pf}\n source line number 1 source file {pf}\n")
                sys.exit(2)
        prog_src = "\n".join(prog_sources)
        awk_argv = ["awk"] + args[i:]
    else:
        if i >= n:
            sys.stderr.write("awk: no program given\n")
            sys.exit(2)
        prog_src = args[i]
        awk_argv = ["awk"] + args[i+1:]
        
    # Lex & Parse
    tokens = tokenize(prog_src)
    parser = Parser(tokens)
    program = parser.parse()
    
    runtime = Runtime(program, awk_argv)
    
    # Apply -F
    if fs_val is not None:
        # Unescape escapes in fs_val
        fs_unescaped = bytes(fs_val, "utf-8").decode("unicode_escape")
        runtime.set_var("FS", make_str(fs_unescaped, False))
        
    # Apply -v
    for va in var_assigns:
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*=', va):
            sys.stderr.write(f"awk: invalid -v option argument: {va}\n")
            sys.exit(2)
        vname, vval = va.split('=', 1)
        vval_unescaped = bytes(vval, "utf-8").decode("unicode_escape")
        runtime.set_var(vname, make_str(vval_unescaped, False))
        
    code = runtime.run()
    sys.exit(code)

if __name__ == "__main__":
    main()
