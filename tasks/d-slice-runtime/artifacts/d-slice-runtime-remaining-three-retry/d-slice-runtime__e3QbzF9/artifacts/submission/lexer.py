import re

class LexerError(Exception):
    pass

class Token:
    def __init__(self, type_, value, line, col):
        self.type = type_
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, {self.line}:{self.col})"

KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'true', 'false', 'null', 'cast', 'ref', 'module',
    'if', 'else', 'while', 'do', 'for', 'break', 'continue', 'return',
    'foreach', 'foreach_reverse', 'scope', 'exit', 'assert', 'delegate', 'function'
}

def tokenize(source: str):
    tokens = []
    i = 0
    n = len(source)
    line = 1
    col = 1

    while i < n:
        c = source[i]

        # Whitespace
        if c in ' \t\r\n':
            if c == '\n':
                line += 1
                col = 1
            else:
                col += 1
            i += 1
            continue

        # Comments
        if c == '/' and i + 1 < n:
            c2 = source[i + 1]
            if c2 == '/':
                # Line comment
                i += 2
                col += 2
                while i < n and source[i] != '\n':
                    i += 1
                    col += 1
                continue
            elif c2 == '*':
                # Block comment /* ... */
                i += 2
                col += 2
                while i < n:
                    if source[i] == '*' and i + 1 < n and source[i + 1] == '/':
                        i += 2
                        col += 2
                        break
                    if source[i] == '\n':
                        line += 1
                        col = 1
                    else:
                        col += 1
                    i += 1
                else:
                    raise LexerError(f"Unterminated block comment at line {line}:{col}")
                continue
            elif c2 == '+':
                # Nested comment /+ ... +/
                i += 2
                col += 2
                depth = 1
                while i < n and depth > 0:
                    if source[i] == '/' and i + 1 < n and source[i + 1] == '+':
                        depth += 1
                        i += 2
                        col += 2
                    elif source[i] == '+' and i + 1 < n and source[i + 1] == '/':
                        depth -= 1
                        i += 2
                        col += 2
                    else:
                        if source[i] == '\n':
                            line += 1
                            col = 1
                        else:
                            col += 1
                        i += 1
                if depth > 0:
                    raise LexerError(f"Unterminated nested comment at line {line}:{col}")
                continue

        tok_line = line
        tok_col = col

        # String literal
        if c == '"':
            i += 1
            col += 1
            res = bytearray()
            while i < n and source[i] != '"':
                sc = source[i]
                if sc == '\\':
                    i += 1
                    col += 1
                    if i >= n:
                        raise LexerError(f"Unfinished escape sequence in string at {line}:{col}")
                    esc = source[i]
                    if esc == '0': res.append(0)
                    elif esc == 'n': res.append(ord('\n'))
                    elif esc == 'r': res.append(ord('\r'))
                    elif esc == 't': res.append(ord('\t'))
                    elif esc == '\\': res.append(ord('\\'))
                    elif esc == '"': res.append(ord('"'))
                    elif esc == '\'': res.append(ord('\''))
                    elif esc == 'x':
                        # \xHH
                        if i + 2 >= n:
                            raise LexerError(f"Invalid \\x escape at {line}:{col}")
                        hex_str = source[i+1:i+3]
                        res.append(int(hex_str, 16))
                        i += 2
                        col += 2
                    else:
                        res.append(ord(esc))
                    i += 1
                    col += 1
                elif sc == '\n':
                    line += 1
                    col = 1
                    res.extend(b'\n')
                    i += 1
                else:
                    # UTF-8 encode character
                    res.extend(sc.encode('utf-8'))
                    i += 1
                    col += 1
            if i >= n:
                raise LexerError(f"Unterminated string literal at {tok_line}:{tok_col}")
            i += 1 # skip closing "
            col += 1
            tokens.append(Token('STRING', bytes(res), tok_line, tok_col))
            continue

        # Character literal
        if c == '\'':
            i += 1
            col += 1
            if i >= n:
                raise LexerError(f"Unterminated char literal at {tok_line}:{tok_col}")
            if source[i] == '\\':
                i += 1
                col += 1
                esc = source[i]
                if esc == '0': val = 0
                elif esc == 'n': val = ord('\n')
                elif esc == 'r': val = ord('\r')
                elif esc == 't': val = ord('\t')
                elif esc == '\\': val = ord('\\')
                elif esc == '\'': val = ord('\'')
                elif esc == '"': val = ord('"')
                elif esc == 'x':
                    hex_str = source[i+1:i+3]
                    val = int(hex_str, 16)
                    i += 2
                    col += 2
                else:
                    val = ord(esc)
                i += 1
                col += 1
            else:
                val = ord(source[i])
                i += 1
                col += 1
            if i >= n or source[i] != '\'':
                raise LexerError(f"Unterminated char literal at {tok_line}:{tok_col}")
            i += 1
            col += 1
            tokens.append(Token('CHAR', val, tok_line, tok_col))
            continue

        # Number literal: hex or dec
        if c.isdigit():
            start_i = i
            is_hex = False
            if c == '0' and i + 1 < n and source[i + 1] in 'xX':
                is_hex = True
                i += 2
                col += 2
                while i < n and (source[i].isdigit() or source[i] in 'abcdefABCDEF_'):
                    i += 1
                    col += 1
            else:
                while i < n and (source[i].isdigit() or source[i] == '_'):
                    i += 1
                    col += 1
            # Suffix L or u/U/UL etc.
            while i < n and source[i] in 'uUlL':
                i += 1
                col += 1
            raw = source[start_i:i].replace('_', '')
            raw_clean = raw.rstrip('uUlL')
            val = int(raw_clean, 16 if is_hex else 10)
            tokens.append(Token('INT', val, tok_line, tok_col))
            continue

        # Identifiers and keywords
        if c.isalpha() or c == '_':
            start_i = i
            while i < n and (source[i].isalnum() or source[i] == '_'):
                i += 1
                col += 1
            ident = source[start_i:i]
            if ident in KEYWORDS:
                tokens.append(Token(ident.upper(), ident, tok_line, tok_col))
            else:
                tokens.append(Token('ID', ident, tok_line, tok_col))
            continue

        # Multi-character symbols
        # 3 chars: <<=, >>=
        if i + 2 < n:
            s3 = source[i:i+3]
            if s3 in ('<<=', '>>='):
                tokens.append(Token(s3, s3, tok_line, tok_col))
                i += 3
                col += 3
                continue

        # 2 chars: =>, ==, !=, <=, >=, &&, ||, ++, --, <<, >>, +=, -=, *=, /=, %=, &=, |=, ^=, ~=, ..
        if i + 1 < n:
            s2 = source[i:i+2]
            if s2 in ('=>', '==', '!=', '<=', '>=', '&&', '||', '++', '--',
                      '<<', '>>', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '..'):
                tokens.append(Token(s2, s2, tok_line, tok_col))
                i += 2
                col += 2
                continue

        # 1 char symbols: + - * / % & | ^ ~ < > ! = ( ) [ ] { } ; , . ? : $
        if c in '+-*/%&|^~<>!=()[]{};,.?:$':
            tokens.append(Token(c, c, tok_line, tok_col))
            i += 1
            col += 1
            continue

        raise LexerError(f"Unexpected character {c!r} at {tok_line}:{tok_col}")

    tokens.append(Token('EOF', '', line, col))
    return tokens
