import re
from awk_types import AwkFatalError

KEYWORDS = {
    'BEGIN', 'END', 'if', 'else', 'while', 'for', 'do',
    'break', 'continue', 'next', 'nextfile', 'exit', 'return',
    'delete', 'function', 'in', 'print', 'printf', 'getline'
}

BUILTINS = {
    'atan2', 'cos', 'exp', 'log', 'sin', 'sqrt', 'int',
    'rand', 'srand', 'substr', 'index', 'match', 'split',
    'sub', 'gsub', 'sprintf', 'system', 'tolower', 'toupper',
    'close', 'fflush', 'length'
}

class Token:
    __slots__ = ('type', 'val', 'lineno', 'col')
    def __init__(self, type_: str, val, lineno: int, col: int = 1):
        self.type = type_
        self.val = val
        self.lineno = lineno
        self.col = col

    def __repr__(self):
        return f"Token({self.type}, {self.val!r}, L{self.lineno})"

class Lexer:
    def __init__(self, text: str, source: str = ""):
        self.text = text
        self.source = source
        self.n = len(text)
        self.pos = 0
        self.lineno = 1
        self.col = 1
        self.tokens = []
        self._last_token_type = None

    def tokenize(self):
        while self.pos < self.n:
            ch = self.text[self.pos]

            # Whitespace (not newline)
            if ch in ' \t\r\f\v':
                self.pos += 1
                self.col += 1
                continue

            # Backslash line continuation
            if ch == '\\' and self.pos + 1 < self.n and self.text[self.pos + 1] == '\n':
                self.pos += 2
                self.lineno += 1
                self.col = 1
                continue

            # Comments
            if ch == '#':
                while self.pos < self.n and self.text[self.pos] != '\n':
                    self.pos += 1
                continue

            # Newline
            if ch == '\n':
                lineno = self.lineno
                self.pos += 1
                self.lineno += 1
                self.col = 1
                # Check if newline should be ignored
                if self._can_ignore_newline():
                    continue
                # Collapse multiple NLs
                if self._last_token_type not in (None, 'NL', 'SEMI', 'LBRACE'):
                    tok = Token('NL', '\n', lineno)
                    self.tokens.append(tok)
                    self._last_token_type = 'NL'
                continue

            # Semicolon
            if ch == ';':
                tok = Token('SEMI', ';', self.lineno, self.col)
                self.tokens.append(tok)
                self._last_token_type = 'SEMI'
                self.pos += 1
                self.col += 1
                continue

            # Strings
            if ch == '"':
                tok = self._lex_string()
                self.tokens.append(tok)
                self._last_token_type = 'STRING'
                continue

            # Regex literal or division
            if ch == '/':
                if self._can_be_regex():
                    tok = self._lex_regex()
                    self.tokens.append(tok)
                    self._last_token_type = 'REGEX'
                    continue
                else:
                    # Division or /=
                    if self.pos + 1 < self.n and self.text[self.pos + 1] == '=':
                        tok = Token('DIV_ASSIGN', '/=', self.lineno, self.col)
                        self.pos += 2
                        self.col += 2
                    else:
                        tok = Token('DIV', '/', self.lineno, self.col)
                        self.pos += 1
                        self.col += 1
                    self.tokens.append(tok)
                    self._last_token_type = tok.type
                    continue

            # Numbers: digits or . followed by digit
            if ch.isdigit() or (ch == '.' and self.pos + 1 < self.n and self.text[self.pos + 1].isdigit()):
                tok = self._lex_number()
                self.tokens.append(tok)
                self._last_token_type = 'NUMBER'
                continue

            # Identifiers and Keywords
            if ch.isalpha() or ch == '_':
                tok = self._lex_ident()
                self.tokens.append(tok)
                self._last_token_type = tok.type
                continue

            # Two-character operators
            two = self.text[self.pos:self.pos + 2]
            if two == '++':
                self.tokens.append(Token('INC', '++', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'INC'
                continue
            elif two == '--':
                self.tokens.append(Token('DEC', '--', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'DEC'
                continue
            elif two == '==':
                self.tokens.append(Token('EQ', '==', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'EQ'
                continue
            elif two == '!=':
                self.tokens.append(Token('NE', '!=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'NE'
                continue
            elif two == '<=':
                self.tokens.append(Token('LE', '<=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'LE'
                continue
            elif two == '>=':
                self.tokens.append(Token('GE', '>=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'GE'
                continue
            elif two == '&&':
                self.tokens.append(Token('AND', '&&', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'AND'
                continue
            elif two == '||':
                self.tokens.append(Token('OR', '||', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'OR'
                continue
            elif two == '!~':
                self.tokens.append(Token('NOMATCH', '!~', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'NOMATCH'
                continue
            elif two == '+=':
                self.tokens.append(Token('ADD_ASSIGN', '+=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'ASSIGN'
                continue
            elif two == '-=':
                self.tokens.append(Token('SUB_ASSIGN', '-=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'ASSIGN'
                continue
            elif two == '*=':
                self.tokens.append(Token('MUL_ASSIGN', '*=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'ASSIGN'
                continue
            elif two == '%=':
                self.tokens.append(Token('MOD_ASSIGN', '%=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'ASSIGN'
                continue
            elif two == '^=':
                self.tokens.append(Token('POW_ASSIGN', '^=', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'ASSIGN'
                continue
            elif two == '>>':
                self.tokens.append(Token('APPEND', '>>', self.lineno, self.col))
                self.pos += 2; self.col += 2
                self._last_token_type = 'APPEND'
                continue

            # Single-character operators and punctuation
            single_map = {
                '+': 'PLUS', '-': 'MINUS', '*': 'MUL', '%': 'MOD', '^': 'POW',
                '<': 'LT', '>': 'GT', '=': 'ASSIGN', '~': 'MATCH', '!': 'NOT',
                '?': 'QUESTION', ':': 'COLON', ',': 'COMMA',
                '{': 'LBRACE', '}': 'RBRACE', '(': 'LPAREN', ')': 'RPAREN',
                '[': 'LBRACKET', ']': 'RBRACKET', '$': 'DOLLAR', '|': 'PIPE'
            }
            if ch in single_map:
                tt = single_map[ch]
                self.tokens.append(Token(tt, ch, self.lineno, self.col))
                self.pos += 1; self.col += 1
                self._last_token_type = tt
                continue

            raise AwkFatalError(f"syntax error: unexpected character {ch!r}", self.lineno)

        # Append EOF
        self.tokens.append(Token('EOF', '', self.lineno, self.col))
        return self.tokens

    def _can_ignore_newline(self) -> bool:
        return self._last_token_type in (
            'COMMA', 'LBRACE', 'AND', 'OR', 'ELSE', 'DO'
        )

    def _can_be_regex(self) -> bool:
        if self._last_token_type in (
            None, 'NL', 'SEMI', 'LBRACE', 'LPAREN', 'LBRACKET',
            'COMMA', 'QUESTION', 'COLON', 'AND', 'OR', 'NOT',
            'MATCH', 'NOMATCH', 'ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN',
            'MUL_ASSIGN', 'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN',
            'PLUS', 'MINUS', 'MUL', 'DIV', 'MOD', 'POW',
            'EQ', 'NE', 'LT', 'LE', 'GT', 'GE',
            'PRINT', 'PRINTF', 'RETURN', 'WHILE', 'IF', 'DO'
        ):
            return True
        return False

    def _lex_string(self) -> Token:
        start_lineno = self.lineno
        start_col = self.col
        self.pos += 1 # skip opening "
        self.col += 1
        res = []
        while self.pos < self.n:
            ch = self.text[self.pos]
            if ch == '"':
                self.pos += 1
                self.col += 1
                return Token('STRING', "".join(res), start_lineno, start_col)
            elif ch == '\n':
                raise AwkFatalError("newline in string", start_lineno)
            elif ch == '\\':
                self.pos += 1
                self.col += 1
                if self.pos >= self.n:
                    break
                esc = self.text[self.pos]
                if esc == 'n': res.append('\n')
                elif esc == 't': res.append('\t')
                elif esc == 'r': res.append('\r')
                elif esc == 'b': res.append('\x08')
                elif esc == 'f': res.append('\x0c')
                elif esc == 'v': res.append('\x0b')
                elif esc == 'a': res.append('\x07')
                elif esc == '\\': res.append('\\')
                elif esc == '"': res.append('"')
                elif '0' <= esc <= '7':
                    # Octal escape
                    oct_digits = [esc]
                    j = self.pos + 1
                    while j < self.n and len(oct_digits) < 3 and '0' <= self.text[j] <= '7':
                        oct_digits.append(self.text[j])
                        j += 1
                    val = int("".join(oct_digits), 8) & 0xFF
                    res.append(chr(val))
                    self.pos = j - 1
                    self.col += len(oct_digits) - 1
                elif esc == 'x':
                    # Hex escape
                    j = self.pos + 1
                    hex_digits = []
                    while j < self.n and len(hex_digits) < 2 and (
                        '0' <= self.text[j] <= '9' or
                        'a' <= self.text[j].lower() <= 'f'
                    ):
                        hex_digits.append(self.text[j])
                        j += 1
                    if hex_digits:
                        val = int("".join(hex_digits), 16) & 0xFF
                        res.append(chr(val))
                        self.pos = j - 1
                        self.col += len(hex_digits)
                    else:
                        res.append('x')
                else:
                    res.append(esc)
                self.pos += 1
                self.col += 1
            else:
                res.append(ch)
                self.pos += 1
                self.col += 1
        raise AwkFatalError("non-terminated string", start_lineno)

    def _lex_regex(self) -> Token:
        start_lineno = self.lineno
        start_col = self.col
        self.pos += 1 # skip opening /
        self.col += 1
        res = []
        while self.pos < self.n:
            ch = self.text[self.pos]
            if ch == '/':
                self.pos += 1
                self.col += 1
                return Token('REGEX', "".join(res), start_lineno, start_col)
            elif ch == '\n':
                raise AwkFatalError("newline in regular expression", start_lineno)
            elif ch == '\\':
                res.append('\\')
                self.pos += 1
                self.col += 1
                if self.pos < self.n:
                    res.append(self.text[self.pos])
                    self.pos += 1
                    self.col += 1
            else:
                res.append(ch)
                self.pos += 1
                self.col += 1
        raise AwkFatalError("non-terminated regular expression", start_lineno)

    def _lex_number(self) -> Token:
        start_lineno = self.lineno
        start_col = self.col
        start = self.pos
        while self.pos < self.n and (self.text[self.pos].isdigit() or self.text[self.pos] == '.'):
            self.pos += 1
        # Check exponent [eE][+-]?[0-9]+
        if self.pos < self.n and self.text[self.pos] in 'eE':
            saved_pos = self.pos
            self.pos += 1
            if self.pos < self.n and self.text[self.pos] in '+-':
                self.pos += 1
            exp_start = self.pos
            while self.pos < self.n and self.text[self.pos].isdigit():
                self.pos += 1
            if self.pos == exp_start:
                # No digits after e/E, backtrack
                self.pos = saved_pos
        s = self.text[start:self.pos]
        self.col += len(s)
        try:
            n = float(s)
        except ValueError:
            n = 0.0
        return Token('NUMBER', (n, s), start_lineno, start_col)

    def _lex_ident(self) -> Token:
        start_lineno = self.lineno
        start_col = self.col
        start = self.pos
        while self.pos < self.n and (self.text[self.pos].isalnum() or self.text[self.pos] == '_'):
            self.pos += 1
        s = self.text[start:self.pos]
        self.col += len(s)
        if s in KEYWORDS:
            return Token(s.upper(), s, start_lineno, start_col)
        if s in BUILTINS:
            return Token('BUILTIN', s, start_lineno, start_col)
        return Token('IDENT', s, start_lineno, start_col)
