import re

class Token:
    __slots__ = ('type', 'val', 'pos', 'line')
    def __init__(self, type, val, pos=0, line=1):
        self.type = type
        self.val = val
        self.pos = pos
        self.line = line

    def __repr__(self):
        return f"Token({self.type}, {self.val!r}, line={self.line})"

KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'if', 'else', 'while', 'do', 'for', 'foreach', 'foreach_reverse',
    'break', 'continue', 'return', 'scope', 'exit', 'assert',
    'cast', 'ref', 'delegate', 'function', 'true', 'false', 'null', 'module', 'is'
}

MULTI_SYMBOLS = [
    '>>>=', '>>=', '<<=', '~=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=',
    '==', '!=', '<=', '>=', '&&', '||', '<<', '>>', '++', '--', '..', '=>',
    '=', '<', '>', '!', '~', '&', '|', '^', '+', '-', '*', '/', '%',
    '{', '}', '(', ')', '[', ']', ';', ',', '.', '?', ':', '$'
]

# Sort multi-symbols by descending length so longest match wins
MULTI_SYMBOLS.sort(key=len, reverse=True)

def lex(source: str):
    tokens = []
    i = 0
    n = len(source)
    line = 1

    while i < n:
        ch = source[i]

        # Newlines
        if ch == '\n':
            line += 1
            i += 1
            continue
        if ch in ' \t\r\v\f':
            i += 1
            continue

        # Line comment: //
        if ch == '/' and i + 1 < n and source[i + 1] == '/':
            i += 2
            while i < n and source[i] != '\n':
                i += 1
            continue

        # Block comment: /* ... */
        if ch == '/' and i + 1 < n and source[i + 1] == '*':
            i += 2
            while i + 1 < n and not (source[i] == '*' and source[i + 1] == '/'):
                if source[i] == '\n':
                    line += 1
                i += 1
            if i + 1 >= n:
                raise SyntaxError(f"Unclosed block comment at line {line}")
            i += 2
            continue

        # Nesting block comment: /+ ... +/
        if ch == '/' and i + 1 < n and source[i + 1] == '+':
            i += 2
            nest = 1
            while i + 1 < n and nest > 0:
                if source[i] == '/' and source[i + 1] == '+':
                    nest += 1
                    i += 2
                elif source[i] == '+' and source[i + 1] == '/':
                    nest -= 1
                    i += 2
                else:
                    if source[i] == '\n':
                        line += 1
                    i += 1
            if nest > 0:
                raise SyntaxError(f"Unclosed nesting block comment at line {line}")
            continue

        # String literal: "..."
        if ch == '"':
            start_pos = i
            start_line = line
            i += 1
            res = bytearray()
            while i < n and source[i] != '"':
                if source[i] == '\n':
                    line += 1
                if source[i] == '\\':
                    i += 1
                    if i >= n:
                        raise SyntaxError(f"Unterminated string escape at line {line}")
                    esc = source[i]
                    i += 1
                    if esc == '0':
                        res.append(0)
                    elif esc == 'n':
                        res.append(ord('\n'))
                    elif esc == 't':
                        res.append(ord('\t'))
                    elif esc == 'r':
                        res.append(ord('\r'))
                    elif esc == '\\':
                        res.append(ord('\\'))
                    elif esc == '"':
                        res.append(ord('"'))
                    elif esc == "'":
                        res.append(ord("'"))
                    elif esc == 'a':
                        res.append(7)
                    elif esc == 'b':
                        res.append(8)
                    elif esc == 'v':
                        res.append(11)
                    elif esc == 'f':
                        res.append(12)
                    elif esc == 'x':
                        hex_str = source[i:i+2]
                        if len(hex_str) < 2:
                            raise SyntaxError(f"Invalid hex escape at line {line}")
                        res.append(int(hex_str, 16))
                        i += 2
                    else:
                        res.extend(esc.encode('utf-8'))
                else:
                    res.extend(source[i].encode('utf-8'))
                    i += 1
            if i >= n:
                raise SyntaxError(f"Unclosed string literal at line {start_line}")
            i += 1 # skip closing quote
            tokens.append(Token('STRING_LIT', bytes(res), start_pos, start_line))
            continue

        # Character literal: '...'
        if ch == "'":
            start_pos = i
            start_line = line
            i += 1
            if i >= n:
                raise SyntaxError(f"Unclosed char literal at line {start_line}")
            if source[i] == '\\':
                i += 1
                if i >= n:
                    raise SyntaxError(f"Unterminated char escape at line {line}")
                esc = source[i]
                i += 1
                if esc == '0':
                    val = 0
                elif esc == 'n':
                    val = 10
                elif esc == 't':
                    val = 9
                elif esc == 'r':
                    val = 13
                elif esc == '\\':
                    val = ord('\\')
                elif esc == "'":
                    val = ord("'")
                elif esc == '"':
                    val = ord('"')
                elif esc == 'a':
                    val = 7
                elif esc == 'b':
                    val = 8
                elif esc == 'v':
                    val = 11
                elif esc == 'f':
                    val = 12
                elif esc == 'x':
                    hex_str = source[i:i+2]
                    if len(hex_str) < 2:
                        raise SyntaxError(f"Invalid hex escape at line {line}")
                    val = int(hex_str, 16)
                    i += 2
                else:
                    val = ord(esc)
            else:
                val = ord(source[i])
                i += 1
            if i >= n or source[i] != "'":
                raise SyntaxError(f"Unclosed char literal at line {start_line}")
            i += 1 # skip closing quote
            tokens.append(Token('CHAR_LIT', val, start_pos, start_line))
            continue

        # Numbers
        if ch.isdigit():
            start_pos = i
            start_line = line
            if ch == '0' and i + 1 < n and source[i + 1] in 'xX':
                # Hex
                i += 2
                hex_start = i
                while i < n and (source[i] in '0123456789abcdefABCDEF_'):
                    i += 1
                hex_str = source[hex_start:i].replace('_', '')
                if not hex_str:
                    raise SyntaxError(f"Invalid hex literal at line {line}")
                val = int(hex_str, 16)
            else:
                # Decimal
                dec_start = i
                while i < n and (source[i].isdigit() or source[i] == '_'):
                    i += 1
                dec_str = source[dec_start:i].replace('_', '')
                val = int(dec_str, 10)
            # Suffixes: L, u, U, etc.
            while i < n and source[i] in 'uUlL':
                i += 1
            tokens.append(Token('INT_LIT', val, start_pos, start_line))
            continue

        # Identifiers & Keywords
        if ch.isalpha() or ch == '_':
            start_pos = i
            start_line = line
            while i < n and (source[i].isalnum() or source[i] == '_'):
                i += 1
            word = source[start_pos:i]
            if word in KEYWORDS:
                tokens.append(Token(word.upper(), word, start_pos, start_line))
            else:
                tokens.append(Token('IDENT', word, start_pos, start_line))
            continue

        # Multi-character or single-character symbols
        matched = False
        for sym in MULTI_SYMBOLS:
            if source.startswith(sym, i):
                tokens.append(Token(sym, sym, i, line))
                i += len(sym)
                matched = True
                break

        if matched:
            continue

        raise SyntaxError(f"Unexpected character {ch!r} at line {line}, col {i}")

    tokens.append(Token('EOF', '', i, line))
    return tokens
