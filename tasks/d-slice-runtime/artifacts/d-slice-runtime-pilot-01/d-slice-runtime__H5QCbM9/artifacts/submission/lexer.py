import re

class Token:
    __slots__ = ('type', 'value', 'pos')
    def __init__(self, type, value, pos):
        self.type = type
        self.value = value
        self.pos = pos

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, {self.pos})"

KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'true', 'false', 'null', 'cast', 'ref', 'module', 'assert',
    'if', 'else', 'while', 'do', 'for', 'break', 'continue', 'return',
    'foreach', 'foreach_reverse', 'scope', 'delegate', 'function'
}

OPS = [
    '>>>=', '>>>',
    '<<=', '>>=', '&&', '||', '==', '!=', '<=', '>=',
    '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=',
    '++', '--', '..', '=>',
    '+', '-', '*', '/', '%', '&', '|', '^', '~', '!',
    '<<', '>>', '?', ':', '=', '<', '>',
    '(', ')', '[', ']', '{', '}', ';', ',', '.', '$'
]

def tokenize(source: str):
    tokens = []
    i = 0
    n = len(source)
    while i < n:
        c = source[i]
        if c.isspace():
            i += 1
            continue
        if source.startswith('//', i):
            i += 2
            while i < n and source[i] != '\n':
                i += 1
            continue
        if source.startswith('/*', i):
            i += 2
            while i < n and not source.startswith('*/', i):
                i += 1
            if i >= n:
                raise SyntaxError("Unclosed block comment")
            i += 2
            continue
        if source.startswith('/+', i):
            i += 2
            depth = 1
            while i < n and depth > 0:
                if source.startswith('/+', i):
                    depth += 1
                    i += 2
                elif source.startswith('+/', i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth > 0:
                raise SyntaxError("Unclosed nested comment")
            continue

        # Double quoted string
        if c == '"':
            start = i
            i += 1
            res = bytearray()
            while i < n and source[i] != '"':
                if source[i] == '\\':
                    i += 1
                    if i >= n:
                        raise SyntaxError("Unfinished escape in string")
                    esc = source[i]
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
                    elif esc == '\'':
                        res.append(ord('\''))
                    elif esc == 'x':
                        hex_str = source[i+1:i+3]
                        if len(hex_str) < 2:
                            raise SyntaxError("Incomplete hex escape")
                        res.append(int(hex_str, 16))
                        i += 2
                    else:
                        raise SyntaxError(f"Unsupported escape \\{esc}")
                    i += 1
                else:
                    res.extend(source[i].encode('utf-8'))
                    i += 1
            if i >= n:
                raise SyntaxError("Unclosed string literal")
            i += 1 # skip ending "
            tokens.append(Token('STRING_LIT', bytes(res), start))
            continue

        # Char literal
        if c == '\'':
            start = i
            i += 1
            val = None
            if i >= n:
                raise SyntaxError("Unclosed char literal")
            if source[i] == '\\':
                i += 1
                if i >= n:
                    raise SyntaxError("Unfinished escape in char")
                esc = source[i]
                if esc == '0':
                    val = 0
                elif esc == 'n':
                    val = ord('\n')
                elif esc == 't':
                    val = ord('\t')
                elif esc == 'r':
                    val = ord('\r')
                elif esc == '\\':
                    val = ord('\\')
                elif esc == '\'':
                    val = ord('\'')
                elif esc == '"':
                    val = ord('"')
                elif esc == 'x':
                    hex_str = source[i+1:i+3]
                    if len(hex_str) < 2:
                        raise SyntaxError("Incomplete hex escape in char")
                    val = int(hex_str, 16)
                    i += 2
                else:
                    raise SyntaxError(f"Unsupported char escape \\{esc}")
                i += 1
            else:
                b = source[i].encode('utf-8')
                if len(b) > 1:
                    raise SyntaxError("Char literal must be single UTF-8 code unit")
                val = b[0]
                i += 1
            if i >= n or source[i] != '\'':
                raise SyntaxError("Unclosed char literal")
            i += 1
            tokens.append(Token('CHAR_LIT', val, start))
            continue

        # Numbers
        if c.isdigit():
            start = i
            if source.startswith(('0x', '0X'), i):
                i += 2
                while i < n and (source[i].isdigit() or source[i] in 'abcdefABCDEF_'):
                    i += 1
                num_str = source[start+2:i].replace('_', '')
                val = int(num_str, 16)
            elif source.startswith(('0b', '0B'), i):
                i += 2
                while i < n and (source[i] in '01_'):
                    i += 1
                num_str = source[start+2:i].replace('_', '')
                val = int(num_str, 2)
            else:
                while i < n and (source[i].isdigit() or source[i] == '_'):
                    i += 1
                num_str = source[start:i].replace('_', '')
                val = int(num_str, 10)
            while i < n and source[i] in 'uUL':
                i += 1
            tokens.append(Token('INT_LIT', val, start))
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

        # Operators
        matched = False
        for op in OPS:
            if source.startswith(op, i):
                tokens.append(Token(op, op, i))
                i += len(op)
                matched = True
                break
        if not matched:
            raise SyntaxError(f"Unexpected character {c!r} at pos {i}")

    tokens.append(Token('EOF', '', n))
    return tokens
