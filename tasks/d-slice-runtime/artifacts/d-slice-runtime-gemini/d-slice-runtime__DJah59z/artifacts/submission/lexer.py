import re

class LexerError(Exception):
    pass

class Token:
    def __init__(self, type_, value, pos):
        self.type = type_
        self.value = value
        self.pos = pos

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, {self.pos})"

KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'true', 'false', 'null',
    'cast', 'ref', 'assert', 'delegate', 'function',
    'if', 'else', 'while', 'do', 'for', 'foreach', 'foreach_reverse',
    'break', 'continue', 'return',
    'scope', 'exit', 'module'
}

# Multi-character symbols ordered by length descending
SYMBOLS = [
    '>>>=', '>>>',
    '<<=', '>>=', '&&', '||', '==', '!=', '<=', '>=',
    '++', '--', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '=>', '..',
    '+', '-', '*', '/', '%', '&', '|', '^', '~', '<<', '>>',
    '!', '?', ':', '=', '<', '>', ';', ',', '(', ')', '[', ']', '{', '}', '.', '$'
]

def strip_comments_and_tokenize(source: str):
    tokens = []
    i = 0
    n = len(source)

    while i < n:
        # Whitespace
        if source[i].isspace():
            i += 1
            continue

        # Single line comment //
        if source[i:i+2] == '//':
            i += 2
            while i < n and source[i] != '\n':
                i += 1
            continue

        # Block comment /* ... */
        if source[i:i+2] == '/*':
            start_pos = i
            i += 2
            while i < n and source[i:i+2] != '*/':
                i += 1
            if i >= n:
                raise LexerError(f"Unclosed block comment at {start_pos}")
            i += 2
            continue

        # Nested block comment /+ ... +/
        if source[i:i+2] == '/+':
            start_pos = i
            i += 2
            depth = 1
            while i < n and depth > 0:
                if source[i:i+2] == '/+':
                    depth += 1
                    i += 2
                elif source[i:i+2] == '+/':
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth > 0:
                raise LexerError(f"Unclosed nested comment at {start_pos}")
            continue

        pos = i

        # String literal "..."
        if source[i] == '"':
            i += 1
            chars = []
            while i < n and source[i] != '"':
                if source[i] == '\\':
                    i += 1
                    if i >= n:
                        raise LexerError(f"Unfinished escape in string at {pos}")
                    esc = source[i]
                    if esc == '0':
                        chars.append('\0')
                    elif esc == 'n':
                        chars.append('\n')
                    elif esc == 't':
                        chars.append('\t')
                    elif esc == 'r':
                        chars.append('\r')
                    elif esc == '\\':
                        chars.append('\\')
                    elif esc == '"':
                        chars.append('"')
                    elif esc == "'":
                        chars.append("'")
                    elif esc == 'x': # hex escape \xHH
                        hex_str = source[i+1:i+3]
                        if len(hex_str) < 2 or not all(c in '0123456789abcdefABCDEF' for c in hex_str):
                            raise LexerError(f"Invalid hex escape in string at {i}")
                        chars.append(chr(int(hex_str, 16)))
                        i += 2
                    else:
                        chars.append(esc)
                    i += 1
                else:
                    chars.append(source[i])
                    i += 1
            if i >= n:
                raise LexerError(f"Unclosed string literal at {pos}")
            i += 1 # skip closing quote
            # Check for 'c' suffix or similar if needed, else plain string
            tokens.append(Token('STRING', "".join(chars), pos))
            continue

        # Character literal '.'
        if source[i] == "'":
            i += 1
            if i >= n:
                raise LexerError(f"Unclosed char literal at {pos}")
            if source[i] == '\\':
                i += 1
                if i >= n:
                    raise LexerError(f"Unfinished escape in char at {pos}")
                esc = source[i]
                if esc == '0':
                    ch = '\0'
                elif esc == 'n':
                    ch = '\n'
                elif esc == 't':
                    ch = '\t'
                elif esc == 'r':
                    ch = '\r'
                elif esc == '\\':
                    ch = '\\'
                elif esc == '"':
                    ch = '"'
                elif esc == "'":
                    ch = "'"
                elif esc == 'x':
                    hex_str = source[i+1:i+3]
                    if len(hex_str) < 2 or not all(c in '0123456789abcdefABCDEF' for c in hex_str):
                        raise LexerError(f"Invalid hex escape in char at {i}")
                    ch = chr(int(hex_str, 16))
                    i += 2
                else:
                    ch = esc
                i += 1
            else:
                ch = source[i]
                i += 1
            if i >= n or source[i] != "'":
                raise LexerError(f"Unclosed char literal at {pos}")
            i += 1
            tokens.append(Token('CHAR', ch, pos))
            continue

        # Hexadecimal integer literal: 0x... or 0X...
        if source[i:i+2].lower() == '0x':
            start = i
            i += 2
            while i < n and (source[i] in '0123456789abcdefABCDEF_'):
                i += 1
            s = source[start:i].replace('_', '')
            val = int(s, 16)
            # check suffix L, u, U, Lu, etc.
            is_long = False
            while i < n and source[i] in 'uULl':
                if source[i] in 'Ll':
                    is_long = True
                i += 1
            tokens.append(Token('INT', (val, is_long), pos))
            continue

        # Decimal integer literal
        if source[i].isdigit():
            start = i
            while i < n and (source[i].isdigit() or source[i] == '_'):
                i += 1
            s = source[start:i].replace('_', '')
            val = int(s, 10)
            is_long = False
            while i < n and source[i] in 'uULl':
                if source[i] in 'Ll':
                    is_long = True
                i += 1
            tokens.append(Token('INT', (val, is_long), pos))
            continue

        # Identifier or Keyword
        if source[i].isalpha() or source[i] == '_':
            start = i
            while i < n and (source[i].isalnum() or source[i] == '_'):
                i += 1
            ident = source[start:i]
            if ident in KEYWORDS:
                tokens.append(Token(ident.upper(), ident, pos))
            else:
                tokens.append(Token('IDENT', ident, pos))
            continue

        # Symbols
        matched = False
        for sym in SYMBOLS:
            if source[i:i+len(sym)] == sym:
                tokens.append(Token(sym, sym, pos))
                i += len(sym)
                matched = True
                break
        if matched:
            continue

        raise LexerError(f"Unexpected character {repr(source[i])} at position {i}")

    tokens.append(Token('EOF', '', n))
    return tokens
