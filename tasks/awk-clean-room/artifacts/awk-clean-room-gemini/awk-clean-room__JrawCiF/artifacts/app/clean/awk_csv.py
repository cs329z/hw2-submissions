def parse_csv_record(s):
    """
    Splits a CSV record string s into fields.
    Handles quoted fields with doubled quotes, embedded commas, newlines.
    """
    if not s:
        return []
    fields = []
    i = 0
    n = len(s)
    # Strip trailing \r\n or \n if present
    if s.endswith('\r\n'):
        s = s[:-2]
        n -= 2
    elif s.endswith('\n') or s.endswith('\r'):
        s = s[:-1]
        n -= 1

    if n == 0:
        return [""]

    while i < n:
        if s[i] == '"':
            # Quoted field
            i += 1
            field_chars = []
            while i < n:
                if s[i] == '"':
                    if i + 1 < n and s[i+1] == '"':
                        field_chars.append('"')
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    field_chars.append(s[i])
                    i += 1
            fields.append("".join(field_chars))
            # Next char should be comma or end
            if i < n and s[i] == ',':
                i += 1
            elif i < n:
                # Malformed CSV, skip to next comma
                while i < n and s[i] != ',':
                    i += 1
                if i < n and s[i] == ',':
                    i += 1
        else:
            # Unquoted field
            start = i
            while i < n and s[i] != ',':
                i += 1
            fields.append(s[start:i])
            if i < n and s[i] == ',':
                i += 1

    # If line ended with a comma, there is a trailing empty field
    if s and s[-1] == ',':
        fields.append("")

    return fields

def read_csv_record(stream):
    """
    Reads one complete CSV record from stream (which may span multiple lines if quoted).
    Returns (raw_record_string, eof_bool).
    """
    chars = []
    in_quotes = False
    while True:
        ch = stream.read(1)
        if not ch:
            if not chars:
                return "", True
            return "".join(chars), False
        chars.append(ch)
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == '\n' and not in_quotes:
            return "".join(chars), False
