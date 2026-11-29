import sys

class Token:
    __slots__ = ('type', 'val', 'line', 'col')
    def __init__(self, type, val, line, col):
        self.type = type
        self.val = val
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.type}, {self.val!r}, line={self.line})"

KEYWORDS = {
    'BEGIN': 'BEGIN',
    'END': 'END',
    'if': 'IF',
    'else': 'ELSE',
    'while': 'WHILE',
    'for': 'FOR',
    'do': 'DO',
    'in': 'IN',
    'break': 'BREAK',
    'continue': 'CONTINUE',
    'next': 'NEXT',
    'nextfile': 'NEXTFILE',
    'exit': 'EXIT',
    'return': 'RETURN',
    'delete': 'DELETE',
    'print': 'PRINT',
    'printf': 'PRINTF',
    'function': 'FUNCTION',
    'getline': 'GETLINE',
}

class LexerError(Exception):
    def __init__(self, msg, line, col=0):
        super().__init__(msg)
        self.msg = msg
        self.line = line
        self.col = col

def parse_escape_char(s, idx):
    # s[idx] is the char after '\\'
    if idx >= len(s):
        return '', idx
    c = s[idx]
    if c == 'a': return '\a', idx + 1
    if c == 'b': return '\b', idx + 1
    if c == 'f': return '\f', idx + 1
    if c == 'n': return '\n', idx + 1
    if c == 'r': return '\r', idx + 1
    if c == 't': return '\t', idx + 1
    if c == 'v': return '\v', idx + 1
    if c == '\\': return '\\', idx + 1
    if c == '"': return '"', idx + 1
    if c == "'": return "'", idx + 1
    if c in '01234567':
        # octal 1 to 3 digits
        end = idx
        while end < len(s) and end < idx + 3 and s[end] in '01234567':
            end += 1
        return chr(int(s[idx:end], 8)), end
    if c == 'x':
        # hex 1 or 2 digits
        end = idx + 1
        while end < len(s) and end < idx + 3 and s[end] in '0123456789abcdefABCDEF':
            end += 1
        if end > idx + 1:
            return chr(int(s[idx+1:end], 16)), end
        return 'x', idx + 1
    return c, idx + 1

def expand_escapes(s):
    res = []
    i = 0
    n = len(s)
    while i < n:
        if s[i] == '\\' and i + 1 < n:
            ch, i = parse_escape_char(s, i + 1)
            res.append(ch)
        else:
            res.append(s[i])
            i += 1
    return ''.join(res)

class Lexer:
    def __init__(self, source, filename=""):
        self.src = source
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens = []

    def tokenize(self):
        n = len(self.src)
        last_tok_type = None

        while self.pos < n:
            ch = self.src[self.pos]

            # Line continuation
            if ch == '\\' and self.pos + 1 < n and self.src[self.pos + 1] == '\n':
                self.pos += 2
                self.line += 1
                self.col = 1
                continue

            # Whitespace (not newline)
            if ch in ' \t\r\v\f':
                self.pos += 1
                self.col += 1
                continue

            # Comments
            if ch == '#':
                while self.pos < n and self.src[self.pos] != '\n':
                    self.pos += 1
                continue

            # Newline
            if ch == '\n':
                start_line = self.line
                self.pos += 1
                self.line += 1
                self.col = 1
                # Check if newline should be ignored
                if last_tok_type in (None, 'NEWLINE', 'SEMI', 'COMMA', 'LBRACE', 'LPAREN', 'LBRACKET',
                                     'AND', 'OR', 'NOT', 'QUESTION', 'COLON', 'DO', 'ELSE',
                                     'PLUS', 'MINUS', 'MUL', 'DIV', 'MOD', 'POW',
                                     'ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN', 'DIV_ASSIGN',
                                     'MOD_ASSIGN', 'POW_ASSIGN', 'MATCH', 'NOT_MATCH'):
                    continue
                self.tokens.append(Token('NEWLINE', '\n', start_line, 1))
                last_tok_type = 'NEWLINE'
                continue

            tok_line = self.line
            tok_col = self.col

            # Multi-char operators
            two = self.src[self.pos:self.pos+2]
            if two == '++':
                self.tokens.append(Token('INCR', '++', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'INCR'; continue
            if two == '--':
                self.tokens.append(Token('DECR', '--', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'DECR'; continue
            if two == '+=':
                self.tokens.append(Token('ADD_ASSIGN', '+=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'ADD_ASSIGN'; continue
            if two == '-=':
                self.tokens.append(Token('SUB_ASSIGN', '-=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'SUB_ASSIGN'; continue
            if two == '*=':
                self.tokens.append(Token('MUL_ASSIGN', '*=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'MUL_ASSIGN'; continue
            if two == '/=':
                # Disambiguation: if regex context, this is a regex starting with /=
                if last_tok_type in (None, 'NEWLINE', 'SEMI', 'COMMA', 'LBRACE', 'LPAREN', 'LBRACKET',
                                     'AND', 'OR', 'NOT', 'QUESTION', 'COLON',
                                     'PRINT', 'PRINTF', 'RETURN', 'MATCH', 'NOT_MATCH', 'ASSIGN',
                                     'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN', 'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN'):
                    pass # handle as regex below
                else:
                    self.tokens.append(Token('DIV_ASSIGN', '/=', tok_line, tok_col))
                    self.pos += 2; self.col += 2; last_tok_type = 'DIV_ASSIGN'; continue
            if two == '%=':
                self.tokens.append(Token('MOD_ASSIGN', '%=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'MOD_ASSIGN'; continue
            if two == '^=':
                self.tokens.append(Token('POW_ASSIGN', '^=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'POW_ASSIGN'; continue
            if two == '==':
                self.tokens.append(Token('EQ', '==', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'EQ'; continue
            if two == '!=':
                self.tokens.append(Token('NE', '!=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'NE'; continue
            if two == '<=':
                self.tokens.append(Token('LE', '<=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'LE'; continue
            if two == '>=':
                self.tokens.append(Token('GE', '>=', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'GE'; continue
            if two == '>>':
                self.tokens.append(Token('APPEND', '>>', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'APPEND'; continue
            if two == '&&':
                self.tokens.append(Token('AND', '&&', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'AND'; continue
            if two == '||':
                self.tokens.append(Token('OR', '||', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'OR'; continue
            if two == '!~':
                self.tokens.append(Token('NOT_MATCH', '!~', tok_line, tok_col))
                self.pos += 2; self.col += 2; last_tok_type = 'NOT_MATCH'; continue

            # Regex vs Division
            if ch == '/':
                is_regex = (last_tok_type in (None, 'NEWLINE', 'SEMI', 'COMMA', 'LBRACE', 'LPAREN', 'LBRACKET',
                                             'AND', 'OR', 'NOT', 'QUESTION', 'COLON', 'PRINT', 'PRINTF',
                                             'RETURN', 'MATCH', 'NOT_MATCH', 'ASSIGN',
                                             'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN', 'DIV_ASSIGN',
                                             'MOD_ASSIGN', 'POW_ASSIGN', 'DO', 'ELSE',
                                             'PLUS', 'MINUS', 'MUL', 'DIV', 'MOD', 'POW', 'LT', 'LE', 'GT', 'GE', 'EQ', 'NE'))
                if is_regex:
                    # Scan regex literal
                    self.pos += 1 # skip leading /
                    self.col += 1
                    r_chars = []
                    closed = False
                    while self.pos < n:
                        rc = self.src[self.pos]
                        if rc == '\n':
                            break
                        if rc == '\\':
                            if self.pos + 1 < n:
                                r_chars.append(self.src[self.pos:self.pos+2])
                                self.pos += 2
                                self.col += 2
                                continue
                        if rc == '/':
                            self.pos += 1
                            self.col += 1
                            closed = True
                            break
                        r_chars.append(rc)
                        self.pos += 1
                        self.col += 1
                    if not closed:
                        raise LexerError(f"non-terminated regular expression at source line {tok_line}", tok_line, tok_col)
                    regex_str = ''.join(r_chars)
                    self.tokens.append(Token('REGEX', regex_str, tok_line, tok_col))
                    last_tok_type = 'REGEX'
                    continue
                else:
                    self.tokens.append(Token('DIV', '/', tok_line, tok_col))
                    self.pos += 1; self.col += 1; last_tok_type = 'DIV'; continue

            # String literal
            if ch == '"':
                self.pos += 1
                self.col += 1
                s_chars = []
                closed = False
                while self.pos < n:
                    sc = self.src[self.pos]
                    if sc == '"':
                        self.pos += 1
                        self.col += 1
                        closed = True
                        break
                    if sc == '\n':
                        raise LexerError(f"non-terminated string at source line {tok_line}", tok_line, tok_col)
                    if sc == '\\':
                        if self.pos + 1 < n:
                            if self.src[self.pos + 1] == '\n':
                                # line continuation
                                self.pos += 2
                                self.line += 1
                                self.col = 1
                                continue
                            else:
                                esc_ch, next_pos = parse_escape_char(self.src, self.pos + 1)
                                s_chars.append(esc_ch)
                                self.col += (next_pos - self.pos)
                                self.pos = next_pos
                                continue
                    s_chars.append(sc)
                    self.pos += 1
                    self.col += 1
                if not closed:
                    raise LexerError(f"non-terminated string at source line {tok_line}", tok_line, tok_col)
                self.tokens.append(Token('STRING', ''.join(s_chars), tok_line, tok_col))
                last_tok_type = 'STRING'
                continue

            # Number
            if ch.isdigit() or (ch == '.' and self.pos + 1 < n and self.src[self.pos + 1].isdigit()):
                start_p = self.pos
                has_dot = False
                has_exp = False
                while self.pos < n:
                    c = self.src[self.pos]
                    if c.isdigit():
                        self.pos += 1
                    elif c == '.' and not has_dot and not has_exp:
                        has_dot = True
                        self.pos += 1
                    elif c in 'eE' and not has_exp:
                        has_exp = True
                        self.pos += 1
                        if self.pos < n and self.src[self.pos] in '+-':
                            self.pos += 1
                    else:
                        break
                num_str = self.src[start_p:self.pos]
                self.col += len(num_str)
                val = float(num_str)
                self.tokens.append(Token('NUMBER', val, tok_line, tok_col))
                last_tok_type = 'NUMBER'
                continue

            # Identifier or Keyword
            if ch.isalpha() or ch == '_':
                start_p = self.pos
                while self.pos < n and (self.src[self.pos].isalnum() or self.src[self.pos] == '_'):
                    self.pos += 1
                word = self.src[start_p:self.pos]
                self.col += len(word)
                if word in KEYWORDS:
                    ktype = KEYWORDS[word]
                    self.tokens.append(Token(ktype, word, tok_line, tok_col))
                    last_tok_type = ktype
                else:
                    self.tokens.append(Token('NAME', word, tok_line, tok_col))
                    last_tok_type = 'NAME'
                continue

            # Single char tokens
            single_map = {
                ';': 'SEMI',
                ',': 'COMMA',
                '(': 'LPAREN',
                ')': 'RPAREN',
                '[': 'LBRACKET',
                ']': 'RBRACKET',
                '{': 'LBRACE',
                '}': 'RBRACE',
                '$': 'DOLLAR',
                '+': 'PLUS',
                '-': 'MINUS',
                '*': 'MUL',
                '%': 'MOD',
                '^': 'POW',
                '=': 'ASSIGN',
                '<': 'LT',
                '>': 'GT',
                '!': 'NOT',
                '~': 'MATCH',
                '?': 'QUESTION',
                ':': 'COLON',
                '|': 'PIPE',
            }

            if ch in single_map:
                ttype = single_map[ch]
                self.tokens.append(Token(ttype, ch, tok_line, tok_col))
                self.pos += 1
                self.col += 1
                last_tok_type = ttype
                continue

            raise LexerError(f"illegal character '{ch}' at source line {tok_line}", tok_line, tok_col)

        self.tokens.append(Token('EOF', '', self.line, self.col))
        return self.tokens
