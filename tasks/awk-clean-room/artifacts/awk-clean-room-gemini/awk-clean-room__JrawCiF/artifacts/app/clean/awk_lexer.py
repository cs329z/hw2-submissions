import re

# Token types
T_EOF = "EOF"
T_NEWLINE = "NEWLINE"
T_SEMI = ";"
T_COMMA = ","
T_LBRACE = "{"
T_RBRACE = "}"
T_LPAREN = "("
T_RPAREN = ")"
T_LBRACKET = "["
T_RBRACKET = "]"

# Keywords
T_BEGIN = "BEGIN"
T_END = "END"
T_IF = "if"
T_ELSE = "else"
T_WHILE = "while"
T_FOR = "for"
T_DO = "do"
T_BREAK = "break"
T_CONTINUE = "continue"
T_NEXT = "next"
T_NEXTFILE = "nextfile"
T_EXIT = "exit"
T_RETURN = "return"
T_DELETE = "delete"
T_PRINT = "print"
T_PRINTF = "printf"
T_FUNCTION = "function"
T_IN = "in"
T_GETLINE = "getline"

# Built-in functions
BUILTINS = {
    "atan2", "cos", "exp", "int", "log", "rand", "sin", "sqrt", "srand",
    "gsub", "index", "length", "match", "split", "sprintf", "sub", "substr",
    "tolower", "toupper", "close", "fflush", "system"
}
T_BUILTIN = "BUILTIN"

# Literals and identifiers
T_NAME = "NAME"
T_NUMBER = "NUMBER"
T_STRING = "STRING"
T_REGEX = "REGEX"

# Operators
T_ASSIGN = "="
T_ADD_ASSIGN = "+="
T_SUB_ASSIGN = "-="
T_MUL_ASSIGN = "*="
T_DIV_ASSIGN = "/="
T_MOD_ASSIGN = "%="
T_POW_ASSIGN = "^="
T_COND = "?"
T_COLON = ":"
T_OR = "||"
T_AND = "&&"
T_MATCH = "~"
T_NOMATCH = "!~"
T_EQ = "=="
T_NE = "!="
T_LE = "<="
T_GE = ">="
T_LT = "<"
T_GT = ">"
T_APPEND = ">>"
T_PIPE = "|"
T_CONCAT = "CONCAT"
T_ADD = "+"
T_SUB = "-"
T_MUL = "*"
T_DIV = "/"
T_MOD = "%"
T_POW = "^"
T_NOT = "!"
T_INC = "++"
T_DEC = "--"
T_FIELD = "$"

KEYWORDS = {
    "BEGIN": T_BEGIN,
    "END": T_END,
    "if": T_IF,
    "else": T_ELSE,
    "while": T_WHILE,
    "for": T_FOR,
    "do": T_DO,
    "break": T_BREAK,
    "continue": T_CONTINUE,
    "next": T_NEXT,
    "nextfile": T_NEXTFILE,
    "exit": T_EXIT,
    "return": T_RETURN,
    "delete": T_DELETE,
    "print": T_PRINT,
    "printf": T_PRINTF,
    "function": T_FUNCTION,
    "func": T_FUNCTION,
    "in": T_IN,
    "getline": T_GETLINE,
}

class Token:
    __slots__ = ('type', 'val', 'line', 'col', 'start_pos', 'end_pos')

    def __init__(self, type_, val, line, col, start_pos=0, end_pos=0):
        self.type = type_
        self.val = val
        self.line = line
        self.col = col
        self.start_pos = start_pos
        self.end_pos = end_pos

    def __repr__(self):
        return f"Token({self.type}, {self.val!r}, L{self.line}:{self.col})"

def decode_string_escapes(s):
    res = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == '\\' and i + 1 < n:
            c = s[i+1]
            if c == 'n': res.append('\n'); i += 2
            elif c == 't': res.append('\t'); i += 2
            elif c == 'r': res.append('\r'); i += 2
            elif c == 'b': res.append('\b'); i += 2
            elif c == 'f': res.append('\f'); i += 2
            elif c == 'v': res.append('\v'); i += 2
            elif c == 'a': res.append('\a'); i += 2
            elif c == '\\': res.append('\\'); i += 2
            elif c == '"': res.append('"'); i += 2
            elif c == "'": res.append("'"); i += 2
            elif c in '01234567':
                # Octal up to 3 digits
                oct_str = c
                i += 2
                while i < n and len(oct_str) < 3 and s[i] in '01234567':
                    oct_str += s[i]
                    i += 1
                res.append(chr(int(oct_str, 8)))
            elif c in 'xX':
                # Hex up to 2 digits
                i += 2
                hex_str = ""
                while i < n and len(hex_str) < 2 and s[i] in '0123456789abcdefABCDEF':
                    hex_str += s[i]
                    i += 1
                if hex_str:
                    res.append(chr(int(hex_str, 16)))
                else:
                    res.append('x')
            elif c == '\n':
                # Escaped newline
                i += 2
            else:
                res.append(c)
                i += 2
        else:
            res.append(s[i])
            i += 1
    return "".join(res)

class Lexer:
    def __init__(self, src, filename=""):
        self.src = src
        self.n = len(src)
        self.pos = 0
        self.line = 1
        self.col = 1
        self.filename = filename
        self.last_token = None
        self.paren_depth = 0
        self.bracket_depth = 0

    def peek(self, offset=0):
        p = self.pos + offset
        if p < self.n:
            return self.src[p]
        return '\0'

    def advance(self):
        ch = self.src[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def can_start_regex(self):
        if self.last_token is None:
            return True
        t = self.last_token.type
        if t in (
            T_NEWLINE, T_SEMI, T_LBRACE, T_COMMA, T_LPAREN, T_LBRACKET,
            T_ASSIGN, T_ADD_ASSIGN, T_SUB_ASSIGN, T_MUL_ASSIGN, T_DIV_ASSIGN,
            T_MOD_ASSIGN, T_POW_ASSIGN,
            T_MATCH, T_NOMATCH, T_EQ, T_NE, T_LT, T_LE, T_GT, T_GE,
            T_OR, T_AND, T_NOT, T_COND, T_COLON, T_FIELD,
            T_PRINT, T_PRINTF, T_RETURN, T_IN, T_IF, T_WHILE, T_DO
        ):
            return True
        return False

    def next_token(self):
        tok = self._next_token()
        self.last_token = tok
        if tok.type == T_LPAREN:
            self.paren_depth += 1
        elif tok.type == T_RPAREN and self.paren_depth > 0:
            self.paren_depth -= 1
        elif tok.type == T_LBRACKET:
            self.bracket_depth += 1
        elif tok.type == T_RBRACKET and self.bracket_depth > 0:
            self.bracket_depth -= 1
        return tok

    def _next_token(self):
        while self.pos < self.n:
            ch = self.src[self.pos]

            # Line continuation: \ followed by \n
            if ch == '\\' and self.peek(1) == '\n':
                self.advance()
                self.advance()
                continue

            # Comments
            if ch == '#':
                while self.pos < self.n and self.src[self.pos] != '\n':
                    self.advance()
                continue

            # Whitespace (spaces, tabs, \r)
            if ch in ' \t\r\v\f':
                self.advance()
                continue

            # Newlines
            if ch == '\n':
                start_line = self.line
                start_col = self.col
                start_p = self.pos
                self.advance()
                # Ignore newlines inside () or []
                if self.paren_depth > 0 or self.bracket_depth > 0:
                    continue
                # Ignore newline if preceded by , && || do else
                if self.last_token and self.last_token.type in (
                    T_COMMA, T_AND, T_OR, T_DO, T_ELSE, T_NEWLINE, T_SEMI, T_LBRACE
                ):
                    continue
                # Also ignore newlines at the very beginning
                if self.last_token is None:
                    continue
                return Token(T_NEWLINE, "\n", start_line, start_col, start_p, self.pos)

            start_line = self.line
            start_col = self.col
            start_p = self.pos

            # Strings
            if ch == '"':
                self.advance() # Skip opening quote
                s_chars = []
                while self.pos < self.n:
                    c = self.src[self.pos]
                    if c == '"':
                        self.advance()
                        break
                    elif c == '\\':
                        s_chars.append(self.advance())
                        if self.pos < self.n:
                            s_chars.append(self.advance())
                    elif c == '\n':
                        # Newline inside string without \ is syntax error in awk
                        break
                    else:
                        s_chars.append(self.advance())
                raw_str = "".join(s_chars)
                decoded = decode_string_escapes(raw_str)
                return Token(T_STRING, decoded, start_line, start_col, start_p, self.pos)

            # Regex literals /.../
            if ch == '/' and self.can_start_regex():
                self.advance() # Skip /
                re_chars = []
                while self.pos < self.n:
                    c = self.src[self.pos]
                    if c == '/':
                        self.advance()
                        break
                    elif c == '\\':
                        re_chars.append(self.advance())
                        if self.pos < self.n:
                            re_chars.append(self.advance())
                    elif c == '\n':
                        break
                    else:
                        re_chars.append(self.advance())
                re_str = "".join(re_chars)
                return Token(T_REGEX, re_str, start_line, start_col, start_p, self.pos)

            # Numbers
            if ch.isdigit() or (ch == '.' and self.peek(1).isdigit()):
                num_chars = []
                while self.pos < self.n and (self.src[self.pos].isdigit() or self.src[self.pos] == '.'):
                    num_chars.append(self.advance())
                if self.pos < self.n and self.src[self.pos] in 'eE':
                    num_chars.append(self.advance())
                    if self.pos < self.n and self.src[self.pos] in '+-':
                        num_chars.append(self.advance())
                    while self.pos < self.n and self.src[self.pos].isdigit():
                        num_chars.append(self.advance())
                s_num = "".join(num_chars)
                try:
                    val = float(s_num)
                except ValueError:
                    val = 0.0
                return Token(T_NUMBER, val, start_line, start_col, start_p, self.pos)

            # Identifiers and keywords
            if ch.isalpha() or ch == '_':
                ident_chars = []
                while self.pos < self.n and (self.src[self.pos].isalnum() or self.src[self.pos] == '_'):
                    ident_chars.append(self.advance())
                ident = "".join(ident_chars)
                if ident in KEYWORDS:
                    return Token(KEYWORDS[ident], ident, start_line, start_col, start_p, self.pos)
                if ident in BUILTINS:
                    return Token(T_BUILTIN, ident, start_line, start_col, start_p, self.pos)
                return Token(T_NAME, ident, start_line, start_col, start_p, self.pos)

            # Multi-character operators
            p1 = self.peek(1)
            p2 = self.peek(2)
            two = ch + p1
            three = ch + p1 + p2

            if three == "**=":
                self.advance(); self.advance(); self.advance()
                return Token(T_POW_ASSIGN, "**=", start_line, start_col, start_p, self.pos)

            if two == "++":
                self.advance(); self.advance()
                return Token(T_INC, "++", start_line, start_col, start_p, self.pos)
            if two == "--":
                self.advance(); self.advance()
                return Token(T_DEC, "--", start_line, start_col, start_p, self.pos)
            if two == "+=":
                self.advance(); self.advance()
                return Token(T_ADD_ASSIGN, "+=", start_line, start_col, start_p, self.pos)
            if two == "-=":
                self.advance(); self.advance()
                return Token(T_SUB_ASSIGN, "-=", start_line, start_col, start_p, self.pos)
            if two == "*=":
                self.advance(); self.advance()
                return Token(T_MUL_ASSIGN, "*=", start_line, start_col, start_p, self.pos)
            if two == "/=":
                self.advance(); self.advance()
                return Token(T_DIV_ASSIGN, "/=", start_line, start_col, start_p, self.pos)
            if two == "%=":
                self.advance(); self.advance()
                return Token(T_MOD_ASSIGN, "%=", start_line, start_col, start_p, self.pos)
            if two == "^=":
                self.advance(); self.advance()
                return Token(T_POW_ASSIGN, "^=", start_line, start_col, start_p, self.pos)
            if two == "**":
                self.advance(); self.advance()
                return Token(T_POW, "**", start_line, start_col, start_p, self.pos)
            if two == "==":
                self.advance(); self.advance()
                return Token(T_EQ, "==", start_line, start_col, start_p, self.pos)
            if two == "!=":
                self.advance(); self.advance()
                return Token(T_NE, "!=", start_line, start_col, start_p, self.pos)
            if two == "<=":
                self.advance(); self.advance()
                return Token(T_LE, "<=", start_line, start_col, start_p, self.pos)
            if two == ">=":
                self.advance(); self.advance()
                return Token(T_GE, ">=", start_line, start_col, start_p, self.pos)
            if two == ">>":
                self.advance(); self.advance()
                return Token(T_APPEND, ">>", start_line, start_col, start_p, self.pos)
            if two == "&&":
                self.advance(); self.advance()
                return Token(T_AND, "&&", start_line, start_col, start_p, self.pos)
            if two == "||":
                self.advance(); self.advance()
                return Token(T_OR, "||", start_line, start_col, start_p, self.pos)
            if two == "!~":
                self.advance(); self.advance()
                return Token(T_NOMATCH, "!~", start_line, start_col, start_p, self.pos)

            # Single character operators and punctuation
            self.advance()
            char_map = {
                ';': T_SEMI,
                ',': T_COMMA,
                '{': T_LBRACE,
                '}': T_RBRACE,
                '(': T_LPAREN,
                ')': T_RPAREN,
                '[': T_LBRACKET,
                ']': T_RBRACKET,
                '+': T_ADD,
                '-': T_SUB,
                '*': T_MUL,
                '/': T_DIV,
                '%': T_MOD,
                '^': T_POW,
                '$': T_FIELD,
                '?': T_COND,
                ':': T_COLON,
                '~': T_MATCH,
                '!': T_NOT,
                '<': T_LT,
                '>': T_GT,
                '=': T_ASSIGN,
                '|': T_PIPE,
            }
            ttype = char_map.get(ch, ch)
            return Token(ttype, ch, start_line, start_col, start_p, self.pos)

        return Token(T_EOF, "", self.line, self.col, self.pos, self.pos)
