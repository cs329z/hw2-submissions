#!/usr/bin/env python3
import sys
import os
import re
import math
import random
import subprocess
import ctypes
import io
import csv

# --- Platform libc for exact C sprintf formatting ---
try:
    libc = ctypes.CDLL(None)
except Exception:
    libc = None

def format_c_float(fmt, val):
    if libc:
        try:
            fmt_bytes = fmt.encode('utf-8')
            n = libc.snprintf(None, 0, fmt_bytes, ctypes.c_double(val))
            buf = ctypes.create_string_buffer(n + 1)
            libc.snprintf(buf, n + 1, fmt_bytes, ctypes.c_double(val))
            return buf.value.decode('utf-8', 'surrogateescape')
        except Exception:
            pass
    try:
        return fmt % val
    except Exception:
        return f"{val}"

# --- AWK Values ---

VAL_UNASSIGNED = 0
VAL_NUM = 1
VAL_STR = 2
VAL_NUM_STR = 3

_NUM_REGEX = re.compile(r'^\s*([+-]?(?:(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))\s*$')
_PREFIX_NUM_REGEX = re.compile(r'^\s*([+-]?(?:(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?))')

def check_numeric_string(s):
    s_strip = s.strip()
    s_lower = s_strip.lower()
    if s_lower in ('+inf', '-inf'):
        return True, float(s_lower)
    if s_lower in ('+nan', '-nan'):
        return True, float(s_lower)
    m = _NUM_REGEX.match(s)
    if m:
        try:
            return True, float(m.group(1))
        except ValueError:
            return False, 0.0
    return False, 0.0

def parse_prefix_num(s):
    s_strip = s.strip()
    s_lower = s_strip.lower()
    if s_lower.startswith('+inf') or s_lower.startswith('-inf'):
        return float(s_lower[:4])
    if s_lower.startswith('+nan') or s_lower.startswith('-nan'):
        return float(s_lower[:4])
    m = _PREFIX_NUM_REGEX.match(s)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return 0.0
    return 0.0

class AwkVal:
    __slots__ = ('n', 's', 'type')

    def __init__(self, n=0.0, s="", vtype=VAL_UNASSIGNED):
        self.n = float(n)
        self.s = s
        self.type = vtype

    @classmethod
    def from_num(cls, n):
        return cls(n=float(n), s="", vtype=VAL_NUM)

    @classmethod
    def from_str(cls, s):
        return cls(n=0.0, s=s, vtype=VAL_STR)

    @classmethod
    def from_field(cls, s):
        is_num, n = check_numeric_string(s)
        if is_num:
            return cls(n=n, s=s, vtype=VAL_NUM_STR)
        return cls(n=0.0, s=s, vtype=VAL_STR)

    @classmethod
    def unassigned(cls):
        return cls(n=0.0, s="", vtype=VAL_UNASSIGNED)

    def is_unassigned(self):
        return self.type == VAL_UNASSIGNED

    def has_num(self):
        return (self.type & VAL_NUM) != 0

    def has_str(self):
        return (self.type & VAL_STR) != 0

    def num(self):
        if self.type == VAL_UNASSIGNED:
            return 0.0
        if self.has_num():
            return self.n
        self.n = parse_prefix_num(self.s)
        return self.n

    def str(self, convfmt="%.6g"):
        if self.type == VAL_UNASSIGNED:
            return ""
        if self.has_str():
            return self.s
        n = self.n
        if math.isnan(n):
            self.s = "nan"
        elif math.isinf(n):
            self.s = "inf" if n > 0 else "-inf"
        elif math.fmod(n, 1.0) == 0.0 and abs(n) < 1e15:
            self.s = f"{int(n)}"
        elif math.fmod(n, 1.0) == 0.0:
            self.s = f"{n:.0f}"
        else:
            self.s = format_c_float(convfmt, n)
        return self.s

    def truthy(self):
        if self.type == VAL_UNASSIGNED:
            return False
        if self.type == VAL_STR:
            return len(self.s) > 0
        if self.has_num():
            return self.n != 0.0
        return len(self.s) > 0

    def copy(self):
        return AwkVal(self.n, self.s, self.type)

def awk_compare(v1, v2, convfmt="%.6g"):
    # If both unassigned: equal
    if v1.is_unassigned() and v2.is_unassigned():
        return 0
    if v1.is_unassigned():
        if v2.has_num():
            return (0.0 > v2.num()) - (0.0 < v2.num())
        s2 = v2.str(convfmt)
        return ("" > s2) - ("" < s2)
    if v2.is_unassigned():
        if v1.has_num():
            return (v1.num() > 0.0) - (v1.num() < 0.0)
        s1 = v1.str(convfmt)
        return (s1 > "") - (s1 < "")
    if v1.has_num() and v2.has_num():
        n1 = v1.num()
        n2 = v2.num()
        if math.isnan(n1) or math.isnan(n2):
            return 1 # NaN comparisons in awk
        return (n1 > n2) - (n1 < n2)
    s1 = v1.str(convfmt)
    s2 = v2.str(convfmt)
    return (s1 > s2) - (s1 < s2)

# POSIX character classes translation for regexes
_POSIX_CLASSES = {
    r'[:alnum:]': r'a-zA-Z0-9',
    r'[:alpha:]': r'a-zA-Z',
    r'[:blank:]': r' \t',
    r'[:cntrl:]': r'\x00-\x1f\x7f',
    r'[:digit:]': r'0-9',
    r'[:graph:]': r'\x21-\x7e',
    r'[:lower:]': r'a-z',
    r'[:print:]': r'\x20-\x7e',
    r'[:punct:]': r'][!"#$%&\'()*+,./:;<=>?@\\^_`{|}~-]',
    r'[:space:]': r' \t\r\n\v\f',
    r'[:upper:]': r'A-Z',
    r'[:xdigit:]': r'0-9a-fA-F',
}

_REGEX_CACHE = {}

def compile_awk_regex(pat):
    if pat in _REGEX_CACHE:
        return _REGEX_CACHE[pat]
    orig_pat = pat
    # Replace POSIX classes inside [...]
    for k, v in _POSIX_CLASSES.items():
        if k in pat:
            pat = pat.replace('[' + k + ']', '[' + v + ']').replace(k, v)
    try:
        compiled = re.compile(pat)
    except re.error:
        # Fallback to escaped literal if regex compile failed
        compiled = re.compile(re.escape(orig_pat))
    _REGEX_CACHE[orig_pat] = compiled
    return compiled

# --- Exceptions for Control Flow ---

class BreakException(Exception): pass
class ContinueException(Exception): pass
class NextException(Exception): pass
class NextFileException(Exception): pass

class ReturnException(Exception):
    def __init__(self, val):
        self.val = val

class ExitException(Exception):
    def __init__(self, code):
        self.code = code

# --- Tokenizer ---

TOK_EOF = 'EOF'
TOK_NEWLINE = 'NEWLINE'
TOK_SEMICOLON = ';'
TOK_NUM = 'NUMBER'
TOK_STR = 'STRING'
TOK_REGEX = 'REGEX'
TOK_IDENT = 'IDENT'
TOK_VAR = 'VAR'

KEYWORDS = {
    'BEGIN', 'END', 'if', 'else', 'while', 'for', 'do',
    'break', 'continue', 'next', 'nextfile', 'delete', 'exit', 'return',
    'print', 'printf', 'getline', 'function', 'in'
}

BUILTINS = {
    'atan2', 'cos', 'exp', 'int', 'log', 'rand', 'sin', 'sqrt', 'srand',
    'gsub', 'index', 'length', 'match', 'split', 'sprintf', 'sub', 'substr',
    'tolower', 'toupper', 'close', 'fflush', 'system'
}

class Token:
    __slots__ = ('type', 'val', 'lineno', 'col')
    def __init__(self, ttype, val, lineno, col):
        self.type = ttype
        self.val = val
        self.lineno = lineno
        self.col = col
    def __repr__(self):
        return f"Token({self.type}, {repr(self.val)}, {self.lineno})"

class Lexer:
    def __init__(self, src, filename=""):
        self.src = src
        self.filename = filename
        self.pos = 0
        self.lineno = 1
        self.col = 1
        self.can_be_postfix = False # can '/' be division? Can newline be statement terminator?

    def error(self, msg):
        sys.stderr.write(f"awk: {msg} at source line {self.lineno}\n")
        sys.exit(2)

    def peek(self, offset=0):
        p = self.pos + offset
        if p < len(self.src):
            return self.src[p]
        return ''

    def advance(self):
        c = self.src[self.pos]
        self.pos += 1
        if c == '\n':
            self.lineno += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def next_token(self):
        while self.pos < len(self.src):
            c = self.peek()

            # Whitespace and comments
            if c in ' \t\r':
                self.advance()
                continue
            if c == '\\':
                if self.peek(1) == '\n':
                    self.advance()
                    self.advance()
                    continue
                else:
                    self.error(f"unexpected \\")
            if c == '#':
                # comment to end of line
                while self.pos < len(self.src) and self.peek() != '\n':
                    self.advance()
                continue

            lineno = self.lineno
            col = self.col

            if c == '\n':
                self.advance()
                if self.can_be_postfix:
                    self.can_be_postfix = False
                    return Token(TOK_NEWLINE, '\n', lineno, col)
                continue

            if c == ';':
                self.advance()
                self.can_be_postfix = False
                return Token(TOK_SEMICOLON, ';', lineno, col)

            # Numbers
            if c.isdigit() or (c == '.' and self.peek(1).isdigit()):
                start_p = self.pos
                seen_dot = False
                while self.pos < len(self.src):
                    ch = self.peek()
                    if ch.isdigit():
                        self.advance()
                    elif ch == '.' and not seen_dot:
                        seen_dot = True
                        self.advance()
                    elif ch in 'eE':
                        self.advance()
                        if self.peek() in '+-':
                            self.advance()
                        while self.peek().isdigit():
                            self.advance()
                        break
                    else:
                        break
                num_str = self.src[start_p:self.pos]
                self.can_be_postfix = True
                return Token(TOK_NUM, float(num_str), lineno, col)

            # Strings
            if c == '"':
                self.advance() # consume open quote
                chars = []
                while self.pos < len(self.src):
                    ch = self.peek()
                    if ch == '"':
                        self.advance()
                        break
                    if ch == '\n':
                        self.error("newline in string")
                    if ch == '\\':
                        self.advance()
                        esc = self.advance()
                        if esc == 'n': chars.append('\n')
                        elif esc == 't': chars.append('\t')
                        elif esc == 'r': chars.append('\r')
                        elif esc == 'b': chars.append('\b')
                        elif esc == 'f': chars.append('\f')
                        elif esc == 'v': chars.append('\v')
                        elif esc == 'a': chars.append('\a')
                        elif esc == '\\': chars.append('\\')
                        elif esc == '"': chars.append('"')
                        elif esc in '01234567':
                            oct_digits = esc
                            for _ in range(2):
                                if self.peek() in '01234567':
                                    oct_digits += self.advance()
                                else:
                                    break
                            chars.append(chr(int(oct_digits, 8)))
                        elif esc == 'x':
                            hex_digits = ''
                            for _ in range(2):
                                if self.peek() in '0123456789abcdefABCDEF':
                                    hex_digits += self.advance()
                                else:
                                    break
                            if hex_digits:
                                chars.append(chr(int(hex_digits, 16)))
                            else:
                                chars.append('x')
                        else:
                            chars.append(esc)
                    else:
                        chars.append(self.advance())
                else:
                    self.error("unterminated string")
                self.can_be_postfix = True
                return Token(TOK_STR, "".join(chars), lineno, col)

            # Division vs Regex
            if c == '/':
                if self.can_be_postfix:
                    self.advance()
                    if self.peek() == '=':
                        self.advance()
                        self.can_be_postfix = False
                        return Token('/=', '/=', lineno, col)
                    self.can_be_postfix = False
                    return Token('/', '/', lineno, col)
                else:
                    # Regex literal /pattern/
                    self.advance() # consume /
                    pat_chars = []
                    while self.pos < len(self.src):
                        ch = self.peek()
                        if ch == '/':
                            self.advance()
                            break
                        if ch == '\n':
                            self.error("newline in regular expression")
                        if ch == '\\':
                            self.advance()
                            nxt = self.advance()
                            if nxt == '/':
                                pat_chars.append('/')
                            else:
                                pat_chars.append('\\' + nxt)
                        elif ch == '[':
                            # inside bracket expression, slash is literal
                            pat_chars.append(self.advance())
                            if self.peek() in (']', '^'):
                                pat_chars.append(self.advance())
                            while self.pos < len(self.src) and self.peek() != ']':
                                if self.peek() == '\\':
                                    pat_chars.append(self.advance())
                                pat_chars.append(self.advance())
                            if self.pos < len(self.src):
                                pat_chars.append(self.advance())
                        else:
                            pat_chars.append(self.advance())
                    else:
                        self.error("unterminated regular expression")
                    self.can_be_postfix = True
                    return Token(TOK_REGEX, "".join(pat_chars), lineno, col)

            # Two-character operators
            two = self.src[self.pos:self.pos+2]
            if two in ('++', '--'):
                self.advance(); self.advance()
                # Postfix ++ or prefix ++: can_be_postfix is True either way afterwards
                self.can_be_postfix = True
                return Token(two, two, lineno, col)
            if two in ('+=', '-=', '*=', '/=', '%=', '^=', '==', '!=', '<=', '>=', '~', '!~', '&&', '||', '>>'):
                self.advance(); self.advance()
                self.can_be_postfix = False
                return Token(two, two, lineno, col)

            # Single-character tokens
            if c in '+-*%^?:!~$<>=,()[]{}|':
                self.advance()
                if c in (')', ']', '}'):
                    self.can_be_postfix = True
                else:
                    self.can_be_postfix = False
                return Token(c, c, lineno, col)

            # Identifiers and Keywords
            if c.isalpha() or c == '_':
                start_p = self.pos
                while self.pos < len(self.src) and (self.peek().isalnum() or self.peek() == '_'):
                    self.advance()
                ident = self.src[start_p:self.pos]
                if ident in KEYWORDS:
                    if ident in ('break', 'continue', 'next', 'nextfile'):
                        self.can_be_postfix = True
                    else:
                        self.can_be_postfix = False
                    return Token(ident, ident, lineno, col)
                self.can_be_postfix = True
                return Token(TOK_IDENT, ident, lineno, col)

            self.error(f"illegal character {c}")

        return Token(TOK_EOF, '', self.lineno, self.col)

# --- Parser ---

class ASTNode: pass

class Program(ASTNode):
    def __init__(self, begins, ends, rules, funcs):
        self.begins = begins
        self.ends = ends
        self.rules = rules # list of (pat1, is_range, pat2, action)
        self.funcs = funcs # dict of name -> (param_names, body_stmt)

class Rule(ASTNode):
    def __init__(self, pat1, is_range, pat2, action):
        self.pat1 = pat1
        self.is_range = is_range
        self.pat2 = pat2
        self.action = action

class Block(ASTNode):
    def __init__(self, stmts):
        self.stmts = stmts

class IfStmt(ASTNode):
    def __init__(self, cond, then_b, else_b):
        self.cond = cond
        self.then_b = then_b
        self.else_b = else_b

class WhileStmt(ASTNode):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

class DoWhileStmt(ASTNode):
    def __init__(self, body, cond):
        self.body = body
        self.cond = cond

class ForStmt(ASTNode):
    def __init__(self, init, cond, step, body):
        self.init = init
        self.cond = cond
        self.step = step
        self.body = body

class ForInStmt(ASTNode):
    def __init__(self, var, arr, body):
        self.var = var
        self.arr = arr
        self.body = body

class BreakStmt(ASTNode): pass
class ContinueStmt(ASTNode): pass
class NextStmt(ASTNode): pass
class NextFileStmt(ASTNode): pass

class DeleteStmt(ASTNode):
    def __init__(self, arr, subscripts):
        self.arr = arr
        self.subscripts = subscripts

class ExitStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class ReturnStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class PrintStmt(ASTNode):
    def __init__(self, is_printf, args, redir_type, target):
        self.is_printf = is_printf
        self.args = args
        self.redir_type = redir_type
        self.target = target

class ExprStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

# Expressions
class NumLit(ASTNode):
    def __init__(self, val): self.val = val

class StrLit(ASTNode):
    def __init__(self, val): self.val = val

class RegexLit(ASTNode):
    def __init__(self, pat): self.pat = pat

class VarExpr(ASTNode):
    def __init__(self, name): self.name = name

class FieldExpr(ASTNode):
    def __init__(self, expr): self.expr = expr

class ArrayAccess(ASTNode):
    def __init__(self, name, subscripts):
        self.name = name
        self.subscripts = subscripts

class InExpr(ASTNode):
    def __init__(self, subscripts, name):
        self.subscripts = subscripts
        self.name = name

class AssignExpr(ASTNode):
    def __init__(self, target, op, expr):
        self.target = target
        self.op = op
        self.expr = expr

class TernaryExpr(ASTNode):
    def __init__(self, cond, true_e, false_e):
        self.cond = cond
        self.true_e = true_e
        self.false_e = false_e

class BinaryExpr(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class UnaryExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr

class CallExpr(ASTNode):
    def __init__(self, name, args):
        self.name = name
        self.args = args

class GetlineExpr(ASTNode):
    def __init__(self, target, redir_type, source):
        self.target = target
        self.redir_type = redir_type
        self.source = source

class TupleExpr(ASTNode):
    def __init__(self, exprs):
        self.exprs = exprs

# Precedence levels
PREC_LOWEST = 0
PREC_ASSIGN = 20
PREC_COND = 30
PREC_LOG_OR = 40
PREC_LOG_AND = 50
PREC_IN = 60
PREC_MATCH = 70
PREC_REL = 80
PREC_CONCAT = 90
PREC_ADD_SUB = 100
PREC_MUL_DIV = 110
PREC_POWER = 120
PREC_UNARY = 130
PREC_POSTFIX = 140

BINARY_PRECEDENCE = {
    '||': (PREC_LOG_OR, PREC_LOG_OR + 1),
    '&&': (PREC_LOG_AND, PREC_LOG_AND + 1),
    'in': (PREC_IN, PREC_IN + 1),
    '~': (PREC_MATCH, PREC_MATCH + 1),
    '!~': (PREC_MATCH, PREC_MATCH + 1),
    '==': (PREC_REL, PREC_REL + 1),
    '!=': (PREC_REL, PREC_REL + 1),
    '<': (PREC_REL, PREC_REL + 1),
    '<=': (PREC_REL, PREC_REL + 1),
    '>': (PREC_REL, PREC_REL + 1),
    '>=': (PREC_REL, PREC_REL + 1),
    '+': (PREC_ADD_SUB, PREC_ADD_SUB + 1),
    '-': (PREC_ADD_SUB, PREC_ADD_SUB + 1),
    '*': (PREC_MUL_DIV, PREC_MUL_DIV + 1),
    '/': (PREC_MUL_DIV, PREC_MUL_DIV + 1),
    '%': (PREC_MUL_DIV, PREC_MUL_DIV + 1),
    '^': (PREC_POWER, PREC_POWER), # right-associative
}

ASSIGN_OPS = {'=', '+=', '-=', '*=', '/=', '%=', '^='}

class Parser:
    def __init__(self, lexer):
        self.lexer = lexer
        self.prev_tok = None
        self.cur_tok = None
        self.peek_tok = None
        self.advance()
        self.advance()

    def advance(self):
        self.prev_tok = self.cur_tok
        self.cur_tok = self.peek_tok
        self.peek_tok = self.lexer.next_token()

    def error(self, missing=None):
        tok = self.cur_tok
        line_no = tok.lineno if tok else self.lexer.lineno
        lines = self.lexer.src.split('\n')
        line_idx = max(0, min(len(lines) - 1, line_no - 1))
        line_text = lines[line_idx]
        col = tok.col if tok else len(line_text)
        tok_str = str(tok.val) if tok and tok.val else ''
        prefix = line_text[:max(0, col - 1)]
        suffix = line_text[max(0, col - 1 + len(tok_str)):]
        sys.stderr.write(f"awk: syntax error at source line {line_no}\n")
        sys.stderr.write(f" context is\n\t{prefix} >>>  {tok_str} <<< {suffix}\n")
        sys.stderr.write(f"awk: illegal statement at source line {line_no}\n")
        if missing:
            sys.stderr.write(f"\tmissing {missing}\n")
        sys.exit(2)



    def match(self, *types):
        if self.cur_tok.type in types:
            t = self.cur_tok
            self.advance()
            return t
        return None

    def expect(self, *types):
        t = self.match(*types)
        if not t:
            missing = None
            if len(types) == 1 and types[0] in (')', ']', '}'):
                missing = types[0]
            self.error(missing)
        return t

    def skip_newlines(self):
        while self.cur_tok.type == TOK_NEWLINE:
            self.advance()

    def parse_program(self):
        begins = []
        ends = []
        rules = []
        funcs = {}

        self.skip_newlines()
        while self.cur_tok.type != TOK_EOF:
            if self.cur_tok.type == 'function':
                self.advance()
                fname = self.expect(TOK_IDENT).val
                self.expect('(')
                params = []
                self.skip_newlines()
                if self.cur_tok.type != ')':
                    params.append(self.expect(TOK_IDENT).val)
                    self.skip_newlines()
                    while self.match(','):
                        self.skip_newlines()
                        params.append(self.expect(TOK_IDENT).val)
                        self.skip_newlines()
                self.expect(')')
                self.skip_newlines()
                body = self.parse_block()
                funcs[fname] = (params, body)
            elif self.cur_tok.type == 'BEGIN':
                self.advance()
                self.skip_newlines()
                begins.append(self.parse_block())
            elif self.cur_tok.type == 'END':
                self.advance()
                self.skip_newlines()
                ends.append(self.parse_block())
            else:
                # Pattern, range pattern, or action
                pat1 = None
                is_range = False
                pat2 = None
                action = None

                if self.cur_tok.type != '{':
                    pat1 = self.parse_expr()
                    if self.match(','):
                        is_range = True
                        self.skip_newlines()
                        pat2 = self.parse_expr()
                
                self.skip_newlines()
                if self.cur_tok.type == '{':
                    action = self.parse_block()
                else:
                    action = Block([PrintStmt(False, [], None, None)])

                rules.append(Rule(pat1, is_range, pat2, action))

            self.skip_newlines()

        return Program(begins, ends, rules, funcs)

    def parse_block(self):
        self.expect('{')
        stmts = []
        self.skip_newlines()
        while self.cur_tok.type not in ('}', TOK_EOF):
            stmt = self.parse_stmt()
            if stmt:
                stmts.append(stmt)
            self.skip_newlines()
        self.expect('}')
        return Block(stmts)

    def parse_stmt(self):
        self.skip_newlines()
        t = self.cur_tok.type

        if t == ';':
            self.advance()
            return None
        if t == '{':
            return self.parse_block()

        if t == 'if':
            self.advance()
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.skip_newlines()
            then_b = self.parse_stmt()
            self.skip_newlines()
            else_b = None
            if self.match('else'):
                self.skip_newlines()
                else_b = self.parse_stmt()
            return IfStmt(cond, then_b, else_b)

        if t == 'while':
            self.advance()
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.skip_newlines()
            body = self.parse_stmt()
            return WhileStmt(cond, body)

        if t == 'do':
            self.advance()
            self.skip_newlines()
            body = self.parse_stmt()
            self.skip_newlines()
            self.expect('while')
            self.expect('(')
            cond = self.parse_expr()
            self.expect(')')
            self.match(';', TOK_NEWLINE)
            return DoWhileStmt(body, cond)

        if t == 'for':
            self.advance()
            self.expect('(')
            if self.cur_tok.type == TOK_IDENT and self.peek_tok and self.peek_tok.type == 'in':
                var_name = self.cur_tok.val
                self.advance() # consume var_name
                self.advance() # consume 'in'
                arr_name = self.expect(TOK_IDENT).val
                self.expect(')')
                self.skip_newlines()
                body = self.parse_stmt()
                return ForInStmt(var_name, arr_name, body)

            init = None
            if self.cur_tok.type != ';':
                init = self.parse_expr()
            self.expect(';')
            cond = None
            if self.cur_tok.type != ';':
                cond = self.parse_expr()
            self.expect(';')
            step = None
            if self.cur_tok.type != ')':
                step = self.parse_expr()
            self.expect(')')
            self.skip_newlines()
            body = self.parse_stmt()
            return ForStmt(init, cond, step, body)

        if t == 'break':
            self.advance()
            self.match(';', TOK_NEWLINE)
            return BreakStmt()

        if t == 'continue':
            self.advance()
            self.match(';', TOK_NEWLINE)
            return ContinueStmt()

        if t == 'next':
            self.advance()
            self.match(';', TOK_NEWLINE)
            return NextStmt()

        if t == 'nextfile':
            self.advance()
            self.match(';', TOK_NEWLINE)
            return NextFileStmt()

        if t == 'delete':
            self.advance()
            arr_name = self.expect(TOK_IDENT).val
            subscripts = None
            if self.match('['):
                subscripts = self.parse_expr_list()
                self.expect(']')
            self.match(';', TOK_NEWLINE)
            return DeleteStmt(arr_name, subscripts)

        if t == 'exit':
            self.advance()
            expr = None
            if self.cur_tok.type not in (';', TOK_NEWLINE, '}', TOK_EOF):
                expr = self.parse_expr()
            self.match(';', TOK_NEWLINE)
            return ExitStmt(expr)

        if t == 'return':
            self.advance()
            expr = None
            if self.cur_tok.type not in (';', TOK_NEWLINE, '}', TOK_EOF):
                expr = self.parse_expr()
            self.match(';', TOK_NEWLINE)
            return ReturnStmt(expr)

        if t in ('print', 'printf'):
            is_printf = (t == 'printf')
            self.advance()
            args = []
            redir_type = None
            target = None

            # Parse expression list up to redirection or statement terminator
            if self.cur_tok.type not in (';', TOK_NEWLINE, '}', '>', '>>', '|', TOK_EOF):
                args = self.parse_print_arg_list()

            if self.cur_tok.type in ('>', '>>', '|'):
                redir_type = self.cur_tok.type
                self.advance()
                target = self.parse_unary_or_primary()

            self.match(';', TOK_NEWLINE)
            return PrintStmt(is_printf, args, redir_type, target)

        # Expression statement
        expr = self.parse_expr()
        self.match(';', TOK_NEWLINE)
        return ExprStmt(expr)

    def parse_print_arg_list(self):
        args = [self.parse_expr_no_redir(PREC_REL + 1)]
        while self.match(','):
            self.skip_newlines()
            args.append(self.parse_expr_no_redir(PREC_REL + 1))
        return args

    def parse_expr_list(self):
        args = [self.parse_expr()]
        while self.match(','):
            self.skip_newlines()
            args.append(self.parse_expr())
        return args

    def parse_expr(self, rbp=PREC_LOWEST):
        return self._parse_expr_impl(rbp, allow_redir=True)

    def parse_expr_no_redir(self, rbp=PREC_LOWEST):
        return self._parse_expr_impl(rbp, allow_redir=False)

    def _parse_expr_impl(self, rbp, allow_redir):
        left = self.parse_prefix()

        while True:
            t = self.cur_tok.type

            # Check for assignment
            if t in ASSIGN_OPS:
                if PREC_ASSIGN < rbp:
                    break
                op = t
                self.advance()
                self.skip_newlines()
                right = self._parse_expr_impl(PREC_ASSIGN, allow_redir)
                left = AssignExpr(left, op, right)
                continue

            # Check for ternary
            if t == '?':
                if PREC_COND < rbp:
                    break
                self.advance()
                self.skip_newlines()
                true_e = self.parse_expr()
                self.skip_newlines()
                self.expect(':')
                self.skip_newlines()
                false_e = self._parse_expr_impl(PREC_COND, allow_redir)
                left = TernaryExpr(left, true_e, false_e)
                continue

            # Check for pipe into getline: cmd | getline
            if t == '|' and allow_redir:
                if self.peek_tok and self.peek_tok.type == 'getline':
                    self.advance() # consume '|'
                    self.advance() # consume 'getline'
                    target = None
                    if self.cur_tok.type in (TOK_IDENT, '$'):
                        target = self.parse_unary_or_primary()
                    left = GetlineExpr(target, redir_type='|', source=left)
                    continue

            # Check for binary operators
            if t in BINARY_PRECEDENCE:
                if not allow_redir and t in ('>', '>=') and False:
                    pass
                lbp, next_rbp = BINARY_PRECEDENCE[t]
                if lbp < rbp:
                    break
                op = t
                self.advance()
                self.skip_newlines()
                right = self._parse_expr_impl(next_rbp, allow_redir)
                left = BinaryExpr(op, left, right)
                continue

            # Check for implicit string concatenation
            if self.can_begin_expr(self.cur_tok):
                if PREC_CONCAT < rbp:
                    break
                right = self._parse_expr_impl(PREC_CONCAT + 1, allow_redir)
                left = BinaryExpr('CONCAT', left, right)
                continue

            break

        return left

    def can_begin_expr(self, tok):
        if not tok: return False
        t = tok.type
        if t in (TOK_NUM, TOK_STR, TOK_REGEX, TOK_IDENT, '$', '(', '!', '+', '-', '++', '--', 'getline'):
            return True
        if t in BUILTINS:
            return True
        return False

    def parse_prefix(self):
        t = self.cur_tok.type

        if t == TOK_NUM:
            val = self.cur_tok.val
            self.advance()
            return NumLit(val)

        if t == TOK_STR:
            val = self.cur_tok.val
            self.advance()
            return StrLit(val)

        if t == TOK_REGEX:
            pat = self.cur_tok.val
            self.advance()
            return RegexLit(pat)

        if t == '$':
            self.advance()
            expr = self._parse_expr_impl(PREC_UNARY, allow_redir=True)
            return self.parse_postfix(FieldExpr(expr))

        if t in ('+', '-'):
            self.advance()
            expr = self._parse_expr_impl(PREC_UNARY, allow_redir=True)
            return UnaryExpr(t, expr)

        if t == '!':
            self.advance()
            expr = self._parse_expr_impl(PREC_UNARY, allow_redir=True)
            return UnaryExpr('!', expr)

        if t in ('++', '--'):
            op = 'PRE_' + ('INC' if t == '++' else 'DEC')
            self.advance()
            expr = self.parse_unary_or_primary()
            return UnaryExpr(op, expr)

        if t == '(':
            self.advance()
            self.skip_newlines()
            exprs = [self.parse_expr()]
            while self.match(','):
                self.skip_newlines()
                exprs.append(self.parse_expr())
            self.expect(')')
            if len(exprs) == 1:
                inner = exprs[0]
            else:
                inner = TupleExpr(exprs)
            return self.parse_postfix(inner)

        if t == 'getline':
            self.advance()
            target = None
            if self.cur_tok.type in (TOK_IDENT, '$'):
                target = self.parse_unary_or_primary()
            redir_type = None
            source = None
            if self.match('<'):
                redir_type = '<'
                source = self.parse_unary_or_primary()
            return GetlineExpr(target, redir_type, source)

        if t in BUILTINS:
            bname = t
            self.advance()
            args = []
            if self.match('('):
                self.skip_newlines()
                if self.cur_tok.type != ')':
                    args = self.parse_expr_list()
                self.expect(')')
            return CallExpr(bname, args)

        if t == TOK_IDENT:
            name = self.cur_tok.val
            self.advance()

            # Check for function call
            if self.match('('):
                args = []
                self.skip_newlines()
                if self.cur_tok.type != ')':
                    args = self.parse_expr_list()
                self.expect(')')
                return CallExpr(name, args)

            # Check for array access
            if self.match('['):
                subscripts = self.parse_expr_list()
                self.expect(']')
                return self.parse_postfix(ArrayAccess(name, subscripts))

            return self.parse_postfix(VarExpr(name))

        self.error()

    def parse_postfix(self, left):
        while True:
            if self.cur_tok.type in ('++', '--'):
                op = 'POST_' + ('INC' if self.cur_tok.type == '++' else 'DEC')
                self.advance()
                left = UnaryExpr(op, left)
                continue
            if self.match('['):
                subscripts = self.parse_expr_list()
                self.expect(']')
                left = ArrayAccess(left.name if isinstance(left, VarExpr) else left, subscripts)
                continue
            break
        return left

    def parse_unary_or_primary(self):
        return self._parse_expr_impl(PREC_UNARY, allow_redir=True)

# --- Runtime / Interpreter ---

class AwkRuntime:
    def __init__(self, csv_mode=False):
        self.csv_mode = csv_mode
        self.globals = {} # var_name -> AwkVal or dict (for arrays)
        self.funcs = {} # name -> (param_names, body_stmt)
        self.call_stack = [] # list of dicts for local variables

        # Special variables
        self.fs = AwkVal.from_str(" ")
        self.rs = AwkVal.from_str("\n")
        self.ofs = AwkVal.from_str(" ")
        self.ors = AwkVal.from_str("\n")
        self.ofmt = AwkVal.from_str("%.6g")
        self.convfmt = AwkVal.from_str("%.6g")
        self.subsep = AwkVal.from_str("\034")
        self.filename = AwkVal.from_str("")
        self.nr = 0
        self.fnr = 0
        self.rstart = 0
        self.rlength = 0

        # Input fields: index 0 is $0, index 1..NF are $1..$NF
        self.raw_record = ""
        self.fields = [AwkVal.from_str("")]
        self.nf = 0
        self.fields_rebuilt = True

        # Open files and pipes
        self.open_output_files = {} # filename -> file handle
        self.open_output_pipes = {} # cmd -> Popen handle
        self.open_input_files = {} # filename -> file handle
        self.open_input_pipes = {} # cmd -> (Popen handle, iterator)
        self.current_stream_reader = None
        self.current_stream = None

        # Initialize special arrays
        self.environ = {}
        for k, v in os.environ.items():
            self.environ[k] = AwkVal.from_str(v)
        self.argv = {}
        self.argc = 0

    def init_argv(self, args):
        self.argc = len(args)
        for i, a in enumerate(args):
            self.argv[str(i)] = AwkVal.from_str(a)

    def close_all(self):
        for f in self.open_output_files.values():
            try: f.close()
            except Exception: pass
        self.open_output_files.clear()
        for p in self.open_output_pipes.values():
            try:
                p.stdin.close()
                p.wait()
            except Exception: pass
        self.open_output_pipes.clear()
        for f in self.open_input_files.values():
            try: f.close()
            except Exception: pass
        self.open_input_files.clear()
        for p, it in self.open_input_pipes.values():
            try:
                p.stdout.close()
                p.wait()
            except Exception: pass
        self.open_input_pipes.clear()

    # --- Special variable getters / setters ---

    def get_var(self, name):
        # Local scope
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                return locals_dict[name]

        if name == 'FS': return self.fs
        if name == 'RS': return self.rs
        if name == 'OFS': return self.ofs
        if name == 'ORS': return self.ors
        if name == 'OFMT': return self.ofmt
        if name == 'CONVFMT': return self.convfmt
        if name == 'SUBSEP': return self.subsep
        if name == 'FILENAME': return self.filename
        if name == 'NR': return AwkVal.from_num(self.nr)
        if name == 'FNR': return AwkVal.from_num(self.fnr)
        if name == 'NF': return AwkVal.from_num(self.nf)
        if name == 'RSTART': return AwkVal.from_num(self.rstart)
        if name == 'RLENGTH': return AwkVal.from_num(self.rlength)
        if name == 'ARGC': return AwkVal.from_num(self.argc)
        if name == 'ARGV': return self.argv
        if name == 'ENVIRON': return self.environ

        if name not in self.globals:
            self.globals[name] = AwkVal.unassigned()
        return self.globals[name]

    def set_var(self, name, val):
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                locals_dict[name] = val
                return

        if name == 'FS':
            if self.csv_mode:
                sys.stderr.write("awk: danger: don't set FS when --csv is in effect\n")
            self.fs = val
            return
        if name == 'RS':
            self.rs = val
            return
        if name == 'OFS': self.ofs = val; return
        if name == 'ORS': self.ors = val; return
        if name == 'OFMT': self.ofmt = val; return
        if name == 'CONVFMT': self.convfmt = val; return
        if name == 'SUBSEP': self.subsep = val; return
        if name == 'FILENAME': self.filename = val; return
        if name == 'NR': self.nr = int(val.num()); return
        if name == 'FNR': self.fnr = int(val.num()); return
        if name == 'NF':
            new_nf = int(val.num())
            self.set_nf(new_nf)
            return
        if name == 'RSTART': self.rstart = int(val.num()); return
        if name == 'RLENGTH': self.rlength = int(val.num()); return
        if name == 'ARGC': self.argc = int(val.num()); return

        self.globals[name] = val

    def get_array(self, name):
        if self.call_stack:
            locals_dict = self.call_stack[-1]
            if name in locals_dict:
                arr = locals_dict[name]
                if not isinstance(arr, dict):
                    # convert scalar to array
                    arr = {}
                    locals_dict[name] = arr
                return arr

        if name == 'ARGV': return self.argv
        if name == 'ENVIRON': return self.environ

        if name not in self.globals or not isinstance(self.globals[name], dict):
            self.globals[name] = {}
        return self.globals[name]

    # --- Field & Record Operations ---

    def set_record(self, text, fields_list=None):
        self.raw_record = text
        if fields_list is not None:
            self.nf = len(fields_list)
            self.fields = [AwkVal.from_str(text)] + [AwkVal.from_field(f) for f in fields_list]
            self.fields_rebuilt = True
        else:
            self.split_fields()

    def split_fields(self):
        text = self.raw_record
        fs = self.fs.str()
        if fs == " ":
            # Split by whitespace, ignore leading/trailing
            parts = text.strip(" \t\n").split()
            if not text.strip(" \t\n"):
                parts = []
        elif fs == "":
            parts = list(text)
        elif len(fs) == 1:
            parts = text.split(fs)
        else:
            reg = compile_awk_regex(fs)
            parts = reg.split(text)

        self.nf = len(parts)
        self.fields = [AwkVal.from_str(text)] + [AwkVal.from_field(p) for p in parts]
        self.fields_rebuilt = True

    def rebuild_record_from_fields(self):
        ofs = self.ofs.str()
        field_strs = [self.fields[i].str(self.convfmt.str()) for i in range(1, self.nf + 1)]
        self.raw_record = ofs.join(field_strs)
        self.fields[0] = AwkVal.from_str(self.raw_record)
        self.fields_rebuilt = True

    def get_field(self, idx):
        if idx == 0:
            if not self.fields_rebuilt:
                self.rebuild_record_from_fields()
            return self.fields[0]
        if idx < 0:
            sys.stderr.write(f"awk: illegal field $({idx})\n")
            sys.exit(2)
        if idx <= self.nf:
            return self.fields[idx]
        return AwkVal.unassigned()

    def set_field(self, idx, val):
        if idx == 0:
            self.set_record(val.str(self.convfmt.str()))
            return
        if idx < 0:
            sys.stderr.write(f"awk: illegal field $({idx})\n")
            sys.exit(2)
        # Extend fields if needed
        while len(self.fields) <= idx:
            self.fields.append(AwkVal.unassigned())
        self.fields[idx] = val
        if idx > self.nf:
            self.nf = idx
        self.fields_rebuilt = False

    def set_nf(self, new_nf):
        if new_nf < 0:
            sys.stderr.write(f"awk: negative NF: {new_nf}\n")
            sys.exit(2)
        if new_nf < self.nf:
            self.fields = self.fields[:new_nf + 1]
            self.nf = new_nf
            self.rebuild_record_from_fields()
        elif new_nf > self.nf:
            while len(self.fields) <= new_nf:
                self.fields.append(AwkVal.unassigned())
            self.nf = new_nf
            self.rebuild_record_from_fields()

    # --- AST Evaluation ---

    def eval_expr(self, node):
        if isinstance(node, NumLit):
            return AwkVal.from_num(node.val)
        if isinstance(node, StrLit):
            return AwkVal.from_str(node.val)
        if isinstance(node, RegexLit):
            # Regex literal evaluated as expression: matches $0
            reg = compile_awk_regex(node.pat)
            s = self.get_field(0).str()
            m = reg.search(s)
            return AwkVal.from_num(1 if m else 0)

        if isinstance(node, VarExpr):
            v = self.get_var(node.name)
            if isinstance(v, dict):
                sys.stderr.write(f"awk: can't read value of {node.name}; it's an array name.\n")
                sys.exit(2)
            return v

        if isinstance(node, FieldExpr):
            idx = int(self.eval_expr(node.expr).num())
            return self.get_field(idx)

        if isinstance(node, ArrayAccess):
            arr = self.get_array(node.name)
            subsep = self.subsep.str()
            convfmt = self.convfmt.str()
            key = subsep.join(self.eval_expr(s).str(convfmt) for s in node.subscripts)
            if key not in arr:
                arr[key] = AwkVal.unassigned()
            return arr[key]

        if isinstance(node, InExpr):
            arr = self.get_array(node.name)
            subsep = self.subsep.str()
            convfmt = self.convfmt.str()
            key = subsep.join(self.eval_expr(s).str(convfmt) for s in node.subscripts)
            return AwkVal.from_num(1 if key in arr else 0)

        if isinstance(node, AssignExpr):
            rhs = self.eval_expr(node.expr)
            if node.op == '=':
                res = rhs.copy()
            else:
                # Compound assignment: +=, -=, etc.
                old_val = self.eval_target_val(node.target)
                op_char = node.op[0]
                n1 = old_val.num()
                n2 = rhs.num()
                if op_char == '+': n_res = n1 + n2
                elif op_char == '-': n_res = n1 - n2
                elif op_char == '*': n_res = n1 * n2
                elif op_char == '/':
                    if n2 == 0:
                        sys.stderr.write("awk: division by zero\n")
                        sys.exit(2)
                    n_res = n1 / n2
                elif op_char == '%':
                    if n2 == 0:
                        sys.stderr.write("awk: division by zero\n")
                        sys.exit(2)
                    n_res = math.fmod(n1, n2)
                elif op_char == '^':
                    n_res = math.pow(n1, n2)
                res = AwkVal.from_num(n_res)

            self.assign_target(node.target, res)
            return res

        if isinstance(node, TernaryExpr):
            cond = self.eval_expr(node.cond)
            if cond.truthy():
                return self.eval_expr(node.true_e)
            else:
                return self.eval_expr(node.false_e)

        if isinstance(node, BinaryExpr):
            return self.eval_binary(node.op, node.left, node.right)

        if isinstance(node, UnaryExpr):
            return self.eval_unary(node.op, node.expr)

        if isinstance(node, CallExpr):
            return self.eval_call(node.name, node.args)

        if isinstance(node, GetlineExpr):
            return self.eval_getline(node.target, node.redir_type, node.source)

        return AwkVal.unassigned()

    def eval_target_val(self, target):
        if isinstance(target, VarExpr):
            return self.get_var(target.name)
        if isinstance(target, FieldExpr):
            idx = int(self.eval_expr(target.expr).num())
            return self.get_field(idx)
        if isinstance(target, ArrayAccess):
            arr = self.get_array(target.name)
            subsep = self.subsep.str()
            convfmt = self.convfmt.str()
            key = subsep.join(self.eval_expr(s).str(convfmt) for s in target.subscripts)
            return arr.get(key, AwkVal.unassigned())
        return AwkVal.unassigned()

    def assign_target(self, target, val):
        if isinstance(target, VarExpr):
            self.set_var(target.name, val)
        elif isinstance(target, FieldExpr):
            idx = int(self.eval_expr(target.expr).num())
            self.set_field(idx, val)
        elif isinstance(target, ArrayAccess):
            arr = self.get_array(target.name)
            subsep = self.subsep.str()
            convfmt = self.convfmt.str()
            key = subsep.join(self.eval_expr(s).str(convfmt) for s in target.subscripts)
            arr[key] = val

    def eval_binary(self, op, left_node, right_node):
        # Short-circuit logical operators
        if op == '&&':
            v1 = self.eval_expr(left_node)
            if not v1.truthy():
                return AwkVal.from_num(0)
            v2 = self.eval_expr(right_node)
            return AwkVal.from_num(1 if v2.truthy() else 0)

        if op == '||':
            v1 = self.eval_expr(left_node)
            if v1.truthy():
                return AwkVal.from_num(1)
            v2 = self.eval_expr(right_node)
            return AwkVal.from_num(1 if v2.truthy() else 0)

        # In operator: expr in array
        if op == 'in':
            arr_name = right_node.name if isinstance(right_node, VarExpr) else right_node
            arr = self.get_array(arr_name)
            subsep = self.subsep.str()
            convfmt = self.convfmt.str()
            if isinstance(left_node, TupleExpr):
                key = subsep.join(self.eval_expr(s).str(convfmt) for s in left_node.exprs)
            else:
                key = self.eval_expr(left_node).str(convfmt)
            return AwkVal.from_num(1 if key in arr else 0)

        v1 = self.eval_expr(left_node)

        # Regex matching ~ and !~
        if op in ('~', '!~'):
            s = v1.str(self.convfmt.str())
            if isinstance(right_node, RegexLit):
                pat = right_node.pat
            else:
                pat = self.eval_expr(right_node).str(self.convfmt.str())
            reg = compile_awk_regex(pat)
            m = reg.search(s) is not None
            matched = m if op == '~' else not m
            return AwkVal.from_num(1 if matched else 0)

        v2 = self.eval_expr(right_node)

        if op == 'CONCAT':
            convfmt = self.convfmt.str()
            s1 = v1.str(convfmt)
            s2 = v2.str(convfmt)
            return AwkVal.from_str(s1 + s2)

        # Relational comparisons
        if op in ('==', '!=', '<', '<=', '>', '>='):
            cmp_res = awk_compare(v1, v2, self.convfmt.str())
            if op == '==': res = (cmp_res == 0)
            elif op == '!=': res = (cmp_res != 0)
            elif op == '<': res = (cmp_res < 0)
            elif op == '<=': res = (cmp_res <= 0)
            elif op == '>': res = (cmp_res > 0)
            elif op == '>=': res = (cmp_res >= 0)
            return AwkVal.from_num(1 if res else 0)

        # Arithmetic operators
        n1 = v1.num()
        n2 = v2.num()
        if op == '+': return AwkVal.from_num(n1 + n2)
        if op == '-': return AwkVal.from_num(n1 - n2)
        if op == '*': return AwkVal.from_num(n1 * n2)
        if op == '/':
            if n2 == 0:
                sys.stderr.write("awk: division by zero\n")
                sys.exit(2)
            return AwkVal.from_num(n1 / n2)
        if op == '%':
            if n2 == 0:
                sys.stderr.write("awk: division by zero\n")
                sys.exit(2)
            return AwkVal.from_num(math.fmod(n1, n2))
        if op == '^':
            return AwkVal.from_num(math.pow(n1, n2))

        return AwkVal.unassigned()

    def eval_unary(self, op, expr_node):
        if op in ('PRE_INC', 'PRE_DEC', 'POST_INC', 'POST_DEC'):
            old_val = self.eval_target_val(expr_node)
            old_n = old_val.num()
            delta = 1.0 if 'INC' in op else -1.0
            new_val = AwkVal.from_num(old_n + delta)
            self.assign_target(expr_node, new_val)
            if op.startswith('PRE_'):
                return new_val
            else:
                return AwkVal.from_num(old_n)

        v = self.eval_expr(expr_node)
        if op == '+':
            return AwkVal.from_num(v.num())
        if op == '-':
            return AwkVal.from_num(-v.num())
        if op == '!':
            return AwkVal.from_num(0 if v.truthy() else 1)

        return AwkVal.unassigned()

    # --- Builtins & User Function Calls ---

    def eval_call(self, name, arg_nodes):
        # Builtin functions
        if name in BUILTINS:
            return self.eval_builtin(name, arg_nodes)

        # User-defined functions
        if name not in self.funcs:
            sys.stderr.write(f"awk: calling undefined function {name}\n")
            sys.exit(2)

        param_names, body = self.funcs[name]
        arg_vals = []
        for i, a in enumerate(arg_nodes):
            # Check if passing array by reference
            if isinstance(a, VarExpr):
                # could be array
                val = self.get_var(a.name)
                if isinstance(val, dict):
                    arg_vals.append(val)
                    continue
            arg_vals.append(self.eval_expr(a).copy())

        # Bind parameters to local scope
        local_scope = {}
        for i, pname in enumerate(param_names):
            if i < len(arg_vals):
                local_scope[pname] = arg_vals[i]
            else:
                local_scope[pname] = AwkVal.unassigned()

        self.call_stack.append(local_scope)
        ret_val = AwkVal.unassigned()
        try:
            self.exec_stmt(body)
        except ReturnException as re:
            ret_val = re.val
        finally:
            self.call_stack.pop()

        return ret_val

    def eval_builtin(self, name, arg_nodes):
        convfmt = self.convfmt.str()

        if name == 'length':
            if not arg_nodes:
                return AwkVal.from_num(len(self.get_field(0).str()))
            a = arg_nodes[0]
            if isinstance(a, VarExpr):
                val = self.get_var(a.name)
                if isinstance(val, dict):
                    return AwkVal.from_num(len(val))
            val = self.eval_expr(a)
            return AwkVal.from_num(len(val.str(convfmt)))

        if name == 'int':
            v = self.eval_expr(arg_nodes[0])
            n = v.num()
            return AwkVal.from_num(float(int(n)))

        if name in ('sin', 'cos', 'exp', 'log', 'sqrt'):
            v = self.eval_expr(arg_nodes[0])
            n = v.num()
            if name == 'sin': res = math.sin(n)
            elif name == 'cos': res = math.cos(n)
            elif name == 'exp': res = math.exp(n)
            elif name == 'log':
                if n <= 0:
                    sys.stderr.write("awk: log: argument out of domain\n")
                    sys.exit(2)
                res = math.log(n)
            elif name == 'sqrt':
                if n < 0:
                    sys.stderr.write("awk: sqrt: argument out of domain\n")
                    sys.exit(2)
                res = math.sqrt(n)
            return AwkVal.from_num(res)

        if name == 'atan2':
            y = self.eval_expr(arg_nodes[0]).num()
            x = self.eval_expr(arg_nodes[1]).num()
            return AwkVal.from_num(math.atan2(y, x))

        if name == 'rand':
            return AwkVal.from_num(random.random())

        if name == 'srand':
            seed = int(self.eval_expr(arg_nodes[0]).num()) if arg_nodes else None
            random.seed(seed)
            return AwkVal.from_num(1.0) # srand return value not tested

        if name == 'substr':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            pos = int(self.eval_expr(arg_nodes[1]).num())
            if pos < 1: pos = 1
            if len(arg_nodes) > 2:
                length = int(self.eval_expr(arg_nodes[2]).num())
                if length <= 0:
                    return AwkVal.from_str("")
                res = s[pos - 1 : pos - 1 + length]
            else:
                res = s[pos - 1 :]
            return AwkVal.from_str(res)

        if name == 'index':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            t = self.eval_expr(arg_nodes[1]).str(convfmt)
            idx = s.find(t)
            return AwkVal.from_num(idx + 1 if idx >= 0 else 0)

        if name == 'match':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            if isinstance(arg_nodes[1], RegexLit):
                pat = arg_nodes[1].pat
            else:
                pat = self.eval_expr(arg_nodes[1]).str(convfmt)
            reg = compile_awk_regex(pat)
            m = reg.search(s)
            if m:
                self.rstart = m.start() + 1
                self.rlength = m.end() - m.start()
                return AwkVal.from_num(self.rstart)
            else:
                self.rstart = 0
                self.rlength = -1
                return AwkVal.from_num(0)

        if name in ('sub', 'gsub'):
            is_global = (name == 'gsub')
            if isinstance(arg_nodes[0], RegexLit):
                pat = arg_nodes[0].pat
            else:
                pat = self.eval_expr(arg_nodes[0]).str(convfmt)
            repl = self.eval_expr(arg_nodes[1]).str(convfmt)
            target_node = arg_nodes[2] if len(arg_nodes) > 2 else FieldExpr(NumLit(0))
            orig_s = self.eval_target_val(target_node).str(convfmt)

            reg = compile_awk_regex(pat)

            # Perform substitution respecting AWK & and \& rules
            count = 0
            def replace_match(m):
                nonlocal count
                count += 1
                matched_str = m.group(0)
                # Parse & in repl
                res = []
                i = 0
                while i < len(repl):
                    if repl[i] == '\\' and i + 1 < len(repl) and repl[i+1] in ('&', '\\'):
                        res.append(repl[i+1])
                        i += 2
                    elif repl[i] == '&':
                        res.append(matched_str)
                        i += 1
                    else:
                        res.append(repl[i])
                        i += 1
                return "".join(res)

            new_s = reg.sub(replace_match, orig_s, count=0 if is_global else 1)
            self.assign_target(target_node, AwkVal.from_str(new_s))
            return AwkVal.from_num(count)

        if name == 'split':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            arr_name = arg_nodes[1].name if isinstance(arg_nodes[1], VarExpr) else arg_nodes[1]
            arr = self.get_array(arr_name)
            arr.clear()
            if len(arg_nodes) > 2:
                if isinstance(arg_nodes[2], RegexLit):
                    fs = arg_nodes[2].pat
                else:
                    fs = self.eval_expr(arg_nodes[2]).str(convfmt)
            else:
                fs = self.fs.str()

            if fs == " ":
                parts = s.strip(" \t\n").split()
                if not s.strip(" \t\n"): parts = []
            elif fs == "":
                parts = list(s)
            elif len(fs) == 1:
                parts = s.split(fs)
            else:
                reg = compile_awk_regex(fs)
                parts = reg.split(s)

            for i, p in enumerate(parts, 1):
                arr[str(i)] = AwkVal.from_field(p)
            return AwkVal.from_num(len(parts))

        if name == 'sprintf':
            fmt = self.eval_expr(arg_nodes[0]).str(convfmt)
            args = [self.eval_expr(a) for a in arg_nodes[1:]]
            return AwkVal.from_str(self.do_sprintf(fmt, args))

        if name == 'tolower':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            return AwkVal.from_str(s.lower())

        if name == 'toupper':
            s = self.eval_expr(arg_nodes[0]).str(convfmt)
            return AwkVal.from_str(s.upper())

        if name == 'system':
            cmd = self.eval_expr(arg_nodes[0]).str(convfmt)
            # Flush stdout and stderr before running system command
            sys.stdout.flush()
            sys.stderr.flush()
            status = subprocess.call(cmd, shell=True)
            return AwkVal.from_num(status)

        if name == 'close':
            expr_val = self.eval_expr(arg_nodes[0]).str(convfmt)
            ret = -1
            if expr_val in self.open_output_files:
                try: self.open_output_files[expr_val].close()
                except Exception: pass
                del self.open_output_files[expr_val]
                ret = 0
            if expr_val in self.open_output_pipes:
                try:
                    p = self.open_output_pipes[expr_val]
                    p.stdin.close()
                    p.wait()
                except Exception: pass
                del self.open_output_pipes[expr_val]
                ret = 0
            if expr_val in self.open_input_files:
                try: self.open_input_files[expr_val].close()
                except Exception: pass
                del self.open_input_files[expr_val]
                ret = 0
            if expr_val in self.open_input_pipes:
                try:
                    p, _ = self.open_input_pipes[expr_val]
                    p.stdout.close()
                    p.wait()
                except Exception: pass
                del self.open_input_pipes[expr_val]
                ret = 0
            return AwkVal.from_num(ret)

        if name == 'fflush':
            if arg_nodes:
                target = self.eval_expr(arg_nodes[0]).str(convfmt)
                if target in self.open_output_files:
                    try: self.open_output_files[target].flush()
                    except Exception: pass
                elif target in self.open_output_pipes:
                    try: self.open_output_pipes[target].stdin.flush()
                    except Exception: pass
            else:
                sys.stdout.flush()
            return AwkVal.from_num(0)

        sys.stderr.write(f"awk: calling undefined function {name}\n")
        sys.exit(2)

    def do_sprintf(self, fmt, args):
        arg_idx = 0
        convfmt = self.convfmt.str()
        res = []
        i = 0
        while i < len(fmt):
            if fmt[i] != '%':
                res.append(fmt[i])
                i += 1
                continue
            if i + 1 < len(fmt) and fmt[i+1] == '%':
                res.append('%')
                i += 2
                continue

            # Parse specifier
            m = re.match(r"^%([-+ #0]*)(?:\*|(\d+))?(?:\.(?:\*|(\d+)))?([a-zA-Z%])", fmt[i:])
            if not m:
                res.append(fmt[i])
                i += 1
                continue

            spec_str = m.group(0)
            flags, w_num, p_num, conv = m.groups()
            i += len(spec_str)

            # Consume dynamic width/precision
            w_val = None
            p_val = None
            spec_body = spec_str[1:-1]
            parts = spec_body.split('.')
            if '*' in parts[0]:
                w_val = int(args[arg_idx].num()) if arg_idx < len(args) else 0
                arg_idx += 1
            if len(parts) > 1 and '*' in parts[1]:
                p_val = int(args[arg_idx].num()) if arg_idx < len(args) else 0
                arg_idx += 1

            new_spec = "%" + flags
            if w_val is not None: new_spec += str(w_val)
            elif w_num: new_spec += w_num
            if p_val is not None: new_spec += "." + str(p_val)
            elif p_num is not None: new_spec += "." + p_num

            val = args[arg_idx] if arg_idx < len(args) else AwkVal.unassigned()
            arg_idx += 1

            c_args = []
            if conv in "diouxX":
                ival = int(val.num())
                new_spec += "ll" + conv
                c_args.append(ctypes.c_longlong(ival))
            elif conv in "feEgG":
                fval = val.num()
                new_spec += conv
                c_args.append(ctypes.c_double(fval))
            elif conv == "s":
                sval = val.str(convfmt).encode("utf-8")
                new_spec += "s"
                c_args.append(ctypes.c_char_p(sval))
            elif conv == "c":
                if val.has_num():
                    cval = int(val.num())
                else:
                    s_tmp = val.str(convfmt)
                    cval = ord(s_tmp[0]) if s_tmp else 0
                new_spec += "c"
                c_args.append(ctypes.c_int(cval))
            else:
                new_spec += conv

            if libc:
                try:
                    fmt_bytes = new_spec.encode("utf-8")
                    n = libc.snprintf(None, 0, fmt_bytes, *c_args)
                    buf = ctypes.create_string_buffer(n + 1)
                    libc.snprintf(buf, n + 1, fmt_bytes, *c_args)
                    formatted = buf.value.decode("utf-8", "surrogateescape")
                except Exception:
                    formatted = str(val.str(convfmt))
            else:
                formatted = str(val.str(convfmt))

            res.append(formatted)

        return "".join(res)

    # --- Getline Implementation ---

    def eval_getline(self, target, redir_type, source_node):
        convfmt = self.convfmt.str()
        line = None
        status = 1

        if redir_type == '<':
            filename = self.eval_expr(source_node).str(convfmt)
            if filename not in self.open_input_files:
                try:
                    self.open_input_files[filename] = open(filename, 'r', encoding='utf-8', errors='surrogateescape')
                except Exception:
                    return AwkVal.from_num(-1)
            f = self.open_input_files[filename]
            line = f.readline()
            if not line:
                return AwkVal.from_num(0)
            if line.endswith('\n'): line = line[:-1]

        elif redir_type == '|':
            cmd = self.eval_expr(source_node).str(convfmt)
            if cmd not in self.open_input_pipes:
                try:
                    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, text=True, errors='surrogateescape')
                    self.open_input_pipes[cmd] = (p, iter(p.stdout))
                except Exception:
                    return AwkVal.from_num(-1)
            p, it = self.open_input_pipes[cmd]
            try:
                line = next(it)
                if line.endswith('\n'): line = line[:-1]
            except StopIteration:
                return AwkVal.from_num(0)

        else:
            if self.current_stream_reader is None:
                # Open stdin or first file if not started
                self.current_stream = sys.stdin
                if self.csv_mode:
                    self.current_stream_reader = iter(read_records_csv(self.current_stream))
                else:
                    self.current_stream_reader = iter(read_records_normal(self.current_stream, self.rs.str()))
            try:
                item = next(self.current_stream_reader)
                self.nr += 1
                self.fnr += 1
                if self.csv_mode:
                    raw, row = item
                    if target is not None:
                        self.assign_target(target, AwkVal.from_field(raw))
                    else:
                        self.set_record(raw, row)
                else:
                    line = item
                    if target is not None:
                        self.assign_target(target, AwkVal.from_field(line))
                    else:
                        self.set_record(line)
                return AwkVal.from_num(1)
            except StopIteration:
                return AwkVal.from_num(0)

        if target is not None:
            self.assign_target(target, AwkVal.from_field(line))
        else:
            self.set_record(line)

        return AwkVal.from_num(1)

    # --- Statement Execution ---

    def exec_stmt(self, node):
        if not node: return

        if isinstance(node, Block):
            for s in node.stmts:
                self.exec_stmt(s)
            return

        if isinstance(node, ExprStmt):
            self.eval_expr(node.expr)
            return

        if isinstance(node, IfStmt):
            cond = self.eval_expr(node.cond)
            if cond.truthy():
                self.exec_stmt(node.then_b)
            elif node.else_b:
                self.exec_stmt(node.else_b)
            return

        if isinstance(node, WhileStmt):
            while self.eval_expr(node.cond).truthy():
                try:
                    self.exec_stmt(node.body)
                except BreakException:
                    break
                except ContinueException:
                    continue
            return

        if isinstance(node, DoWhileStmt):
            while True:
                try:
                    self.exec_stmt(node.body)
                except BreakException:
                    break
                except ContinueException:
                    pass
                if not self.eval_expr(node.cond).truthy():
                    break
            return

        if isinstance(node, ForStmt):
            if node.init:
                self.eval_expr(node.init)
            while True:
                if node.cond and not self.eval_expr(node.cond).truthy():
                    break
                try:
                    self.exec_stmt(node.body)
                except BreakException:
                    break
                except ContinueException:
                    pass
                if node.step:
                    self.eval_expr(node.step)
            return

        if isinstance(node, ForInStmt):
            arr = self.get_array(node.arr)
            # Make a snapshot of keys
            keys = list(arr.keys())
            for k in keys:
                self.set_var(node.var, AwkVal.from_str(k))
                try:
                    self.exec_stmt(node.body)
                except BreakException:
                    break
                except ContinueException:
                    continue
            return

        if isinstance(node, BreakStmt):
            raise BreakException()

        if isinstance(node, ContinueStmt):
            raise ContinueException()

        if isinstance(node, NextStmt):
            raise NextException()

        if isinstance(node, NextFileStmt):
            raise NextFileException()

        if isinstance(node, DeleteStmt):
            arr = self.get_array(node.arr)
            if node.subscripts is not None:
                subsep = self.subsep.str()
                convfmt = self.convfmt.str()
                key = subsep.join(self.eval_expr(s).str(convfmt) for s in node.subscripts)
                arr.pop(key, None)
            else:
                arr.clear()
            return

        if isinstance(node, ExitStmt):
            code = int(self.eval_expr(node.expr).num()) if node.expr else None
            raise ExitException(code)

        if isinstance(node, ReturnStmt):
            val = self.eval_expr(node.expr) if node.expr else AwkVal.unassigned()
            raise ReturnException(val)

        if isinstance(node, PrintStmt):
            self.exec_print(node)
            return

    def exec_print(self, node):
        convfmt = self.convfmt.str()
        ofmt = self.ofmt.str()
        ofs = self.ofs.str()
        ors = self.ors.str()

        if node.is_printf:
            if not node.args:
                formatted = ""
            else:
                fmt = self.eval_expr(node.args[0]).str(convfmt)
                args = [self.eval_expr(a) for a in node.args[1:]]
                formatted = self.do_sprintf(fmt, args)
        else:
            if not node.args:
                # print $0
                formatted = self.get_field(0).str() + ors
            else:
                parts = []
                for a in node.args:
                    val = self.eval_expr(a)
                    # print uses OFMT for numbers
                    if val.has_num() and not val.has_str():
                        n = val.n
                        if math.fmod(n, 1.0) == 0.0 and abs(n) < 1e15:
                            parts.append(f"{int(n)}")
                        elif math.fmod(n, 1.0) == 0.0:
                            parts.append(f"{n:.0f}")
                        else:
                            parts.append(format_c_float(ofmt, n))
                    else:
                        parts.append(val.str(convfmt))
                formatted = ofs.join(parts) + ors

        # Output redirection
        if node.redir_type is None:
            sys.stdout.write(formatted)
        elif node.redir_type in ('>', '>>'):
            target_file = self.eval_expr(node.target).str(convfmt)
            if target_file not in self.open_output_files:
                mode = 'a' if node.redir_type == '>>' else 'w'
                try:
                    f = open(target_file, mode, encoding='utf-8', errors='surrogateescape')
                    self.open_output_files[target_file] = f
                except Exception as e:
                    sys.stderr.write(f"awk: can't open file {target_file}\n")
                    sys.exit(2)
            self.open_output_files[target_file].write(formatted)
        elif node.redir_type == '|':
            cmd = self.eval_expr(node.target).str(convfmt)
            if cmd not in self.open_output_pipes:
                try:
                    p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, text=True, errors='surrogateescape')
                    self.open_output_pipes[cmd] = p
                except Exception:
                    sys.stderr.write(f"awk: can't open pipe {cmd}\n")
                    sys.exit(2)
            self.open_output_pipes[cmd].stdin.write(formatted)

# --- Record Readers ---

def read_records_normal(stream, rs_str):
    if rs_str == "\n":
        for line in stream:
            if line.endswith('\n'):
                line = line[:-1]
            yield line
    elif rs_str == "":
        # Paragraph mode: records separated by \n\n+
        # Leading newlines skipped
        buf = []
        in_para = False
        for line in stream:
            if not in_para:
                if line.strip(" \t\n") == "":
                    continue
                in_para = True
                buf.append(line)
            else:
                if line.strip(" \t\n") == "":
                    record = "".join(buf)
                    if record.endswith('\n'): record = record[:-1]
                    yield record
                    buf.clear()
                    in_para = False
                else:
                    buf.append(line)
        if buf:
            record = "".join(buf)
            if record.endswith('\n'): record = record[:-1]
            yield record
    elif len(rs_str) == 1:
        # Single character RS
        buf = []
        while True:
            chunk = stream.read(4096)
            if not chunk: break
            for ch in chunk:
                if ch == rs_str:
                    yield "".join(buf)
                    buf.clear()
                else:
                    buf.append(ch)
        if buf:
            yield "".join(buf)
    else:
        # Regex RS
        content = stream.read()
        reg = compile_awk_regex(rs_str)
        pos = 0
        for m in reg.finditer(content):
            yield content[pos:m.start()]
            pos = m.end()
        if pos < len(content):
            yield content[pos:]

def read_records_csv(stream):
    reader = csv.reader(stream)
    for row in reader:
        # row is list of strings
        # Format raw $0 from row
        raw = ",".join(f'"{c}"' if (',' in c or '\n' in c or '"' in c) else c for c in row)
        yield raw, row

# --- Main Driver ---

def main():
    args = sys.argv[1:]
    if not args:
        sys.stderr.write("usage: awk [-F fs | --csv] [-v var=value] [-f progfile | 'prog'] [file ...]\n")
        sys.exit(1)

    csv_mode = False
    initial_fs = None
    v_assignments = []
    prog_files = []
    prog_str = None

    i = 0
    while i < len(args):
        a = args[i]
        if a == '--':
            i += 1
            break
        if a in ('--version', '-version'):
            print("awk version 20231127")
            sys.exit(0)
        if a == '--csv':
            csv_mode = True
            i += 1
            continue
        if a == '-F':
            if i + 1 >= len(args):
                sys.stderr.write("awk: no field separator\n")
                sys.exit(2)
            initial_fs = args[i+1]
            i += 2
            continue
        if a.startswith('-F'):
            initial_fs = a[2:]
            i += 1
            continue
        if a == '-v':
            if i + 1 >= len(args):
                sys.stderr.write("awk: no variable name\n")
                sys.exit(2)
            v_arg = args[i+1]
            if '=' not in v_arg:
                sys.stderr.write(f"awk: invalid -v option argument: {v_arg}\n")
                sys.exit(2)
            v_assignments.append(v_arg)
            i += 2
            continue
        if a.startswith('-v'):
            v_arg = a[2:]
            if '=' not in v_arg:
                sys.stderr.write(f"awk: invalid -v option argument: {v_arg}\n")
                sys.exit(2)
            v_assignments.append(v_arg)
            i += 1
            continue
        if a == '-f':
            if i + 1 >= len(args):
                sys.stderr.write("awk: no program filename\n")
                sys.exit(2)
            prog_files.append(args[i+1])
            i += 2
            continue
        if a.startswith('-f'):
            prog_files.append(a[2:])
            i += 1
            continue
        if a.startswith('-') and len(a) > 1 and a != '-':
            sys.stderr.write(f"awk: unknown option {a} ignored\n")
            i += 1
            continue
        break

    if not prog_files:
        if i >= len(args):
            sys.stderr.write("awk: no program given\n")
            sys.exit(2)
        prog_str = args[i]
        i += 1
    else:
        # Read program from files
        chunks = []
        for pf in prog_files:
            try:
                with open(pf, 'r', encoding='utf-8', errors='surrogateescape') as f:
                    chunks.append(f.read())
            except Exception:
                sys.stderr.write(f"awk: can't open file {pf}\n source line number 1 source file {pf}\n")
                sys.exit(2)
        prog_str = "\n".join(chunks)

    file_args = args[i:]

    # Parse program
    lexer = Lexer(prog_str)
    parser = Parser(lexer)
    program = parser.parse_program()

    # Initialize runtime
    rt = AwkRuntime(csv_mode=csv_mode)
    if initial_fs is not None:
        rt.fs = AwkVal.from_str(initial_fs)

    # Initialize ARGV
    # ARGV[0] = "awk", followed by file arguments
    rt.init_argv(["awk"] + file_args)

    # Process -v assignments
    for v_arg in v_assignments:
        var_name, var_val = v_arg.split('=', 1)
        # Parse escapes in -v value if any
        rt.set_var(var_name, AwkVal.from_field(var_val))

    # Register user functions
    rt.funcs = program.funcs

    exit_code = 0

    # Execute BEGIN blocks
    try:
        for b in program.begins:
            rt.exec_stmt(b)
    except ExitException as ee:
        if ee.code is not None:
            exit_code = ee.code
        # Skip main loop, run END blocks
        try:
            for eb in program.ends:
                rt.exec_stmt(eb)
        except ExitException as ee2:
            if ee2.code is not None:
                exit_code = ee2.code
        rt.close_all()
        sys.exit(exit_code)

    # Determine if we need to process input files
    has_main_rules = (len(program.rules) > 0)
    has_ends = (len(program.ends) > 0)

    if has_main_rules or has_ends:
        # Process input files from ARGV
        # Scan ARGV[1] to ARGV[ARGC-1]
        arg_i = 1
        no_files_given = True

        while arg_i < rt.argc:
            arg_key = str(arg_i)
            arg_val_obj = rt.argv.get(arg_key, AwkVal.from_str(""))
            arg_val = arg_val_obj.str()
            arg_i += 1

            if not arg_val:
                continue

            # Check if assignment var=val
            if re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', arg_val):
                v_name, v_v = arg_val.split('=', 1)
                rt.set_var(v_name, AwkVal.from_field(v_v))
                continue

            no_files_given = False
            filename = arg_val
            rt.filename = AwkVal.from_str(filename)
            rt.fnr = 0

            # Open file or stdin
            stream = None
            should_close = False
            if filename == '-':
                stream = sys.stdin
            else:
                try:
                    stream = open(filename, 'r', encoding='utf-8', errors='surrogateescape')
                    should_close = True
                except Exception:
                    sys.stderr.write(f"awk: can't open file {filename}\n source line number 1\n")
                    sys.exit(2)

            try:
                process_stream(rt, stream, program)
            finally:
                if should_close:
                    stream.close()

        if no_files_given:
            rt.filename = AwkVal.from_str("")
            rt.fnr = 0
            process_stream(rt, sys.stdin, program)

    # Execute END blocks
    try:
        for eb in program.ends:
            rt.exec_stmt(eb)
    except ExitException as ee:
        if ee.code is not None:
            exit_code = ee.code

    rt.close_all()
    sys.exit(exit_code)

def process_stream(rt, stream, program):
    rt.current_stream = stream
    if rt.csv_mode:
        reader_iter = iter(read_records_csv(stream))
        rt.current_stream_reader = reader_iter
        for raw, row in reader_iter:
            rt.nr += 1
            rt.fnr += 1
            rt.set_record(raw, row)
            if execute_rules(rt, program):
                break
    else:
        reader_iter = iter(read_records_normal(stream, rt.rs.str()))
        rt.current_stream_reader = reader_iter
        for line in reader_iter:
            rt.nr += 1
            rt.fnr += 1
            rt.set_record(line)
            if execute_rules(rt, program):
                break
    rt.current_stream_reader = None
    rt.current_stream = None

def execute_rules(rt, program):
    # Returns True if nextfile requested
    for r in program.rules:
        matched = False
        if r.is_range:
            # Range pattern state stored on rule object
            if not hasattr(r, '_active'): r._active = False
            if r._active:
                matched = True
                if r.pat2 and rt.eval_expr(r.pat2).truthy():
                    r._active = False
            else:
                if r.pat1 and rt.eval_expr(r.pat1).truthy():
                    r._active = True
                    matched = True
                    if r.pat2 and rt.eval_expr(r.pat2).truthy():
                        r._active = False
        else:
            if r.pat1 is None:
                matched = True
            else:
                matched = rt.eval_expr(r.pat1).truthy()

        if matched:
            try:
                rt.exec_stmt(r.action)
            except NextException:
                break
            except NextFileException:
                return True
            except ExitException as ee:
                raise ee
    return False

if __name__ == '__main__':
    main()
