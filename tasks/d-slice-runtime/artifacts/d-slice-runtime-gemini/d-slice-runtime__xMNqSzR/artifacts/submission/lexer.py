import re

class Token:
    def __init__(self, type, value, pos):
        self.type = type
        self.value = value
        self.pos = pos

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, {self.pos})"

KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'true', 'false', 'null', 'if', 'else', 'while', 'do', 'for',
    'foreach', 'foreach_reverse', 'break', 'continue', 'return',
    'scope', 'delegate', 'ref', 'cast', 'assert', 'module', 'exit'
}

def tokenize(source: str):
    tokens = []
    i = 0
    n = len(source)
    while i < n:
        c = source[i]
        # Whitespace
        if c in ' \t\r\n':
            i += 1
            continue

        # Comments
        if c == '/' and i + 1 < n:
            c2 = source[i + 1]
            if c2 == '/':  # Line comment
                i += 2
                while i < n and source[i] != '\n':
                    i += 1
                continue
            elif c2 == '*':  # Block comment /* ... */
                i += 2
                while i + 1 < n and not (source[i] == '*' and source[i + 1] == '/'):
                    i += 1
                if i + 1 >= n:
                    raise SyntaxError(f"Unterminated /* comment at {i}")
                i += 2
                continue
            elif c2 == '+':  # Nested comment /+ ... +/
                i += 2
                depth = 1
                while i + 1 < n and depth > 0:
                    if source[i] == '/' and source[i + 1] == '+':
                        depth += 1
                        i += 2
                    elif source[i] == '*' and source[i + 1] == '/':
                        # Note: inside /+ +/, */ doesn't close it, only +/ closes it!
                        i += 1
                    elif source[i] == '+' and source[i + 1] == '/':
                        depth -= 1
                        i += 2
                    else:
                        i += 1
                if depth > 0:
                    raise SyntaxError("Unterminated /+ comment")
                continue

        # String literals: " ... " or ` ... ` (wysiwyg)
        if c == '"':
            start = i
            i += 1
            chars = []
            while i < n and source[i] != '"':
                if source[i] == '\\':
                    i += 1
                    if i >= n:
                        raise SyntaxError("Unterminated escape sequence in string")
                    esc = source[i]
                    if esc == '0':
                        chars.append('\0')
                    elif esc == 'n':
                        chars.append('\n')
                    elif esc == 'r':
                        chars.append('\r')
                    elif esc == 't':
                        chars.append('\t')
                    elif esc == '\\':
                        chars.append('\\')
                    elif esc == '"':
                        chars.append('"')
                    elif esc == '\'':
                        chars.append('\'')
                    elif esc == 'x':
                        # hex escape \xHH
                        hex_str = source[i+1:i+3]
                        if len(hex_str) < 2:
                            raise SyntaxError("Invalid hex escape")
                        chars.append(chr(int(hex_str, 16)))
                        i += 2
                    else:
                        chars.append(esc)
                    i += 1
                else:
                    chars.append(source[i])
                    i += 1
            if i >= n:
                raise SyntaxError("Unterminated string literal")
            i += 1 # skip closing quote
            # string suffix like 'c' optional in D, ignore if present
            s_val = "".join(chars)
            tokens.append(Token('STRING_LITERAL', s_val, start))
            continue

        if c == '`':
            start = i
            i += 1
            chars = []
            while i < n and source[i] != '`':
                chars.append(source[i])
                i += 1
            if i >= n:
                raise SyntaxError("Unterminated wysiwyg string literal")
            i += 1
            tokens.append(Token('STRING_LITERAL', "".join(chars), start))
            continue

        # Character literal: ' ... '
        if c == '\'':
            start = i
            i += 1
            if i >= n:
                raise SyntaxError("Unterminated char literal")
            if source[i] == '\\':
                i += 1
                esc = source[i]
                if esc == '0': ch = '\0'
                elif esc == 'n': ch = '\n'
                elif esc == 'r': ch = '\r'
                elif esc == 't': ch = '\t'
                elif esc == '\\': ch = '\\'
                elif esc == '\'': ch = '\''
                elif esc == '"': ch = '"'
                elif esc == 'x':
                    ch = chr(int(source[i+1:i+3], 16))
                    i += 2
                else: ch = esc
                i += 1
            else:
                ch = source[i]
                i += 1
            if i >= n or source[i] != '\'':
                raise SyntaxError("Unterminated char literal")
            i += 1
            tokens.append(Token('CHAR_LITERAL', ch, start))
            continue

        # Numbers: hex or decimal
        if c.isdigit():
            start = i
            if c == '0' and i + 1 < n and source[i+1] in 'xX':
                i += 2
                while i < n and (source[i].isdigit() or source[i] in 'abcdefABCDEF_'):
                    i += 1
                num_str = source[start+2:i].replace('_', '')
                val = int(num_str, 16)
            else:
                while i < n and (source[i].isdigit() or source[i] == '_'):
                    i += 1
                num_str = source[start:i].replace('_', '')
                val = int(num_str, 10)
            # Suffixes: L, u, U, uL, Lu etc.
            while i < n and source[i] in 'uULl':
                i += 1
            tokens.append(Token('INT_LITERAL', val, start))
            continue

        # Identifiers or keywords
        if c.isalpha() or c == '_':
            start = i
            while i < n and (source[i].isalnum() or source[i] == '_'):
                i += 1
            ident = source[start:i]
            if ident in KEYWORDS:
                tokens.append(Token(ident.upper(), ident, start))
            else:
                tokens.append(Token('IDENT', ident, start))
            continue

        # Multi-character operators
        # Check 3-char operators
        op3 = source[i:i+3]
        if op3 in ('<<=', '>>=', '>>>'):
            tokens.append(Token(op3, op3, i))
            i += 3
            continue

        # Check 2-char operators
        op2 = source[i:i+2]
        if op2 in ('..', '=>', '==', '!=', '<=', '>=', '&&', '||',
                   '++', '--', '<<', '>>', '+=', '-=', '*=', '/=',
                   '%=', '&=', '|=', '^=', '~=', '~'):
            # note '~' is 1-char, '~=' is 2-char
            tokens.append(Token(op2, op2, i))
            i += 2
            continue

        # 1-char operators and punctuation
        if c in '+-*/%&|^~!=<>?:;,.()[]{}':
            tokens.append(Token(c, c, i))
            i += 1
            continue

        if c == '$':
            tokens.append(Token('$', '$', i))
            i += 1
            continue

        raise SyntaxError(f"Unexpected character {repr(c)} at index {i}")

    tokens.append(Token('EOF', '', n))
    return tokens
