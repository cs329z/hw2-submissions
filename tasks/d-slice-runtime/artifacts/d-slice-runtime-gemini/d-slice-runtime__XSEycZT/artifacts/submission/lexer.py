"""D subset lexer."""

from typing import NamedTuple, Any


class Token(NamedTuple):
    type: str
    value: Any
    line: int
    col: int


KEYWORDS = {
    'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto',
    'if', 'else', 'while', 'do', 'for', 'foreach', 'foreach_reverse',
    'break', 'continue', 'return',
    'scope', 'exit',
    'delegate', 'function', 'ref',
    'cast', 'assert',
    'true', 'false', 'null',
    'module',
}

# Multi-character operators sorted by length descending
OPERATORS = [
    '<<=', '>>=',
    '==', '!=', '<=', '>=', '<<', '>>', '&&', '||',
    '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=',
    '++', '--', '..', '=>',
    '+', '-', '*', '/', '%', '&', '|', '^', '~', '!',
    '=', '<', '>', '?', ':', ',', ';', '.', '$',
    '(', ')', '[', ']', '{', '}',
]


def decode_escape(s: str, pos: int) -> tuple[int, int]:
    # s[pos] is '\'
    pos += 1
    if pos >= len(s):
        raise SyntaxError("Unterminated escape sequence in literal")
    c = s[pos]
    if c == '0':
        return 0, pos + 1
    elif c == 'n':
        return 10, pos + 1
    elif c == 'r':
        return 13, pos + 1
    elif c == 't':
        return 9, pos + 1
    elif c == '\\':
        return ord('\\'), pos + 1
    elif c == '\'':
        return ord('\''), pos + 1
    elif c == '\"':
        return ord('\"'), pos + 1
    elif c == 'x':
        hex_str = s[pos + 1 : pos + 3]
        if len(hex_str) < 2 or not all(ch in '0123456789abcdefABCDEF' for ch in hex_str):
            raise SyntaxError(f"Invalid hex escape '\\x{hex_str}'")
        return int(hex_str, 16), pos + 3
    else:
        return ord(c), pos + 1


def tokenize(source: str) -> list[Token]:
    tokens = []
    pos = 0
    line = 1
    col = 1
    length = len(source)

    while pos < length:
        ch = source[pos]

        # Whitespace
        if ch == '\n':
            line += 1
            col = 1
            pos += 1
            continue
        if ch in ' \t\r':
            col += 1
            pos += 1
            continue

        # Comments
        if ch == '/' and pos + 1 < length:
            next_ch = source[pos + 1]
            if next_ch == '/':
                # Line comment
                pos += 2
                col += 2
                while pos < length and source[pos] != '\n':
                    pos += 1
                    col += 1
                continue
            elif next_ch == '*':
                # Block comment
                start_line, start_col = line, col
                pos += 2
                col += 2
                closed = False
                while pos + 1 < length:
                    if source[pos] == '\n':
                        line += 1
                        col = 1
                        pos += 1
                    elif source[pos] == '*' and source[pos + 1] == '/':
                        pos += 2
                        col += 2
                        closed = True
                        break
                    else:
                        pos += 1
                        col += 1
                if not closed:
                    raise SyntaxError(f"Unclosed /* comment at line {start_line}, col {start_col}")
                continue
            elif next_ch == '+':
                # Nested comment /+ ... +/
                start_line, start_col = line, col
                pos += 2
                col += 2
                depth = 1
                while pos < length and depth > 0:
                    if pos + 1 < length and source[pos] == '/' and source[pos + 1] == '+':
                        depth += 1
                        pos += 2
                        col += 2
                    elif pos + 1 < length and source[pos] == '+' and source[pos + 1] == '/':
                        depth -= 1
                        pos += 2
                        col += 2
                    elif source[pos] == '\n':
                        line += 1
                        col = 1
                        pos += 1
                    else:
                        pos += 1
                        col += 1
                if depth > 0:
                    raise SyntaxError(f"Unclosed /+ comment at line {start_line}, col {start_col}")
                continue

        # String literals
        if ch == '"':
            start_line, start_col = line, col
            pos += 1
            col += 1
            str_bytes = bytearray()
            closed = False
            while pos < length:
                c = source[pos]
                if c == '"':
                    pos += 1
                    col += 1
                    closed = True
                    break
                elif c == '\\':
                    b_val, pos = decode_escape(source, pos)
                    str_bytes.append(b_val)
                    col += 2 # approximation
                elif c == '\n':
                    line += 1
                    col = 1
                    pos += 1
                    str_bytes.extend(b'\n')
                else:
                    str_bytes.extend(c.encode('utf-8'))
                    pos += 1
                    col += 1
            if not closed:
                raise SyntaxError(f"Unclosed string literal at line {start_line}, col {start_col}")
            # Check for optional 'c' suffix e.g. "abc"c
            if pos < length and source[pos] in 'cwd':
                pos += 1
                col += 1
            tokens.append(Token('STRING_LITERAL', str_bytes, start_line, start_col))
            continue

        if ch == '`' or (ch == 'r' and pos + 1 < length and source[pos + 1] == '"'):
            # Wysiwyg / raw string
            start_line, start_col = line, col
            delim = '`' if ch == '`' else '"'
            pos += 1 if delim == '`' else 2
            col += 1 if delim == '`' else 2
            str_bytes = bytearray()
            closed = False
            while pos < length:
                c = source[pos]
                if c == delim:
                    pos += 1
                    col += 1
                    closed = True
                    break
                elif c == '\n':
                    line += 1
                    col = 1
                    pos += 1
                    str_bytes.extend(b'\n')
                else:
                    str_bytes.extend(c.encode('utf-8'))
                    pos += 1
                    col += 1
            if not closed:
                raise SyntaxError(f"Unclosed raw string literal at line {start_line}, col {start_col}")
            tokens.append(Token('STRING_LITERAL', str_bytes, start_line, start_col))
            continue

        # Character literal
        if ch == '\'':
            start_line, start_col = line, col
            pos += 1
            col += 1
            if pos >= length:
                raise SyntaxError(f"Unclosed char literal at line {start_line}, col {start_col}")
            if source[pos] == '\\':
                char_val, pos = decode_escape(source, pos)
                col += 2
            else:
                c = source[pos]
                char_val = ord(c)
                pos += 1
                col += 1
            if pos >= length or source[pos] != '\'':
                raise SyntaxError(f"Unclosed char literal at line {start_line}, col {start_col}")
            pos += 1
            col += 1
            tokens.append(Token('CHAR_LITERAL', char_val, start_line, start_col))
            continue

        # Numbers
        if ch.isdigit():
            start_line, start_col = line, col
            start_pos = pos
            if ch == '0' and pos + 1 < length and source[pos + 1] in 'xX':
                # Hex
                pos += 2
                col += 2
                while pos < length and (source[pos].isdigit() or source[pos] in 'abcdefABCDEF_'):
                    pos += 1
                    col += 1
                raw = source[start_pos:pos].replace('_', '')
                num_val = int(raw, 16)
            elif ch == '0' and pos + 1 < length and source[pos + 1] in 'bB':
                # Binary
                pos += 2
                col += 2
                while pos < length and (source[pos] in '01_'):
                    pos += 1
                    col += 1
                raw = source[start_pos:pos].replace('_', '')
                num_val = int(raw, 2)
            else:
                # Decimal
                while pos < length and (source[pos].isdigit() or source[pos] == '_'):
                    pos += 1
                    col += 1
                raw = source[start_pos:pos].replace('_', '')
                num_val = int(raw, 10)
            # Suffixes: L, u, U, etc.
            while pos < length and source[pos] in 'uULl':
                pos += 1
                col += 1
            tokens.append(Token('INT_LITERAL', num_val, start_line, start_col))
            continue

        # Identifiers and keywords
        if ch.isalpha() or ch == '_':
            start_line, start_col = line, col
            start_pos = pos
            while pos < length and (source[pos].isalnum() or source[pos] == '_'):
                pos += 1
                col += 1
            ident = source[start_pos:pos]
            if ident in KEYWORDS:
                tokens.append(Token(ident.upper(), ident, start_line, start_col))
            else:
                tokens.append(Token('IDENTIFIER', ident, start_line, start_col))
            continue

        # Multi-character or single-character operators
        matched_op = None
        for op in OPERATORS:
            if source.startswith(op, pos):
                matched_op = op
                break

        if matched_op:
            tokens.append(Token(matched_op, matched_op, line, col))
            pos += len(matched_op)
            col += len(matched_op)
            continue

        raise SyntaxError(f"Unexpected character '{ch}' at line {line}, col {col}")

    tokens.append(Token('EOF', '', line, col))
    return tokens
