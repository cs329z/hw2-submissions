#!/usr/bin/env python3
"""foldq reads a semicolon-separated sheet and prints a small report.

The command line, the sheet format, and the exit codes are the behavior to
preserve. Run the program on inputs you invent; this file is the reference.
"""

from __future__ import annotations

import sys

WS = " \t"
INT64_MAX = 9223372036854775807


class Fail(Exception):
    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message


class Options:
    def __init__(self, path, json_out, strict, ignore_case, min_rows, clip, fold_out, roll, ops):
        self.path = path
        self.json_out = json_out
        self.strict = strict
        self.ignore_case = ignore_case
        self.min_rows = min_rows
        self.clip = clip
        self.fold_out = fold_out
        self.roll = roll
        self.ops = ops


# COBOL zoned-decimal overpunch on the last character of an amt field.
_OVERPUNCH_POS = {
    "{": "0",
    "A": "1",
    "B": "2",
    "C": "3",
    "D": "4",
    "E": "5",
    "F": "6",
    "G": "7",
    "H": "8",
    "I": "9",
}
_OVERPUNCH_NEG = {
    "}": "0",
    "J": "1",
    "K": "2",
    "L": "3",
    "M": "4",
    "N": "5",
    "O": "6",
    "P": "7",
    "Q": "8",
    "R": "9",
}


def ascii_lower(value: str) -> str:
    chars = []
    for char in value:
        if "A" <= char <= "Z":
            chars.append(chr(ord(char) + 32))
        else:
            chars.append(char)
    return "".join(chars)


def is_column(name: str) -> bool:
    if not name:
        return False
    first = name[0]
    if not (("A" <= first <= "Z") or ("a" <= first <= "z") or first == "_"):
        return False
    for char in name[1:]:
        if not (
            ("A" <= char <= "Z")
            or ("a" <= char <= "z")
            or ("0" <= char <= "9")
            or char == "_"
        ):
            return False
    return True


def valid_min_rows(value: str) -> bool:
    if not value or any(char < "0" or char > "9" for char in value):
        return False
    if len(value) > 1 and value[0] == "0":
        return False
    return int(value) <= INT64_MAX


def parse_int(value: str) -> int | None:
    if not value:
        return None
    digits = value[1:] if value[0] == "-" else value
    if not digits or any(char < "0" or char > "9" for char in digits):
        return None
    if value[0] == "-" and len(digits) != len(value) - 1:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def fold_text(value: str) -> str:
    return value.casefold()


def decode_amt(raw: str) -> int | None:
    plain = parse_int(raw)
    if plain is not None:
        return plain
    if not raw:
        return None
    last = raw[-1]
    body = raw[:-1]
    if last in _OVERPUNCH_POS:
        sign, digit = 1, _OVERPUNCH_POS[last]
    elif last in _OVERPUNCH_NEG:
        sign, digit = -1, _OVERPUNCH_NEG[last]
    else:
        return None
    if any(char < "0" or char > "9" for char in body):
        return None
    return parse_int(("-" if sign < 0 else "") + body + digit)


def half_even_div(numer: int, denom: int) -> int:
    quotient, remainder = divmod(numer, denom)
    twice = remainder * 2
    if twice < denom or (twice == denom and quotient % 2 == 0):
        return quotient
    return quotient + 1


def parse_args(argv: list[str]) -> Options:
    json_out = False
    strict = False
    ignore_case = False
    min_rows = 0
    clip = None
    fold_out = False
    roll = False
    ops = []
    sums_seen = set()
    path = None
    index = 0
    valued = ("--min-rows", "--sum", "--where", "--clip", "--match", "--fee-bps", "--split")
    while index < len(argv):
        arg = argv[index]
        if arg == "--json":
            json_out = True
        elif arg == "--fold":
            fold_out = True
        elif arg == "--roll":
            roll = True
        elif arg == "--strict":
            strict = True
        elif arg == "--ignore-case":
            ignore_case = True
        elif arg in valued:
            if index + 1 >= len(argv):
                raise Fail(2, f"foldq: missing value: {arg}")
            value = argv[index + 1]
            index += 1
            if arg == "--min-rows":
                if not valid_min_rows(value):
                    raise Fail(2, f"foldq: bad min-rows: {value}")
                min_rows = int(value)
            elif arg == "--sum":
                if value in sums_seen:
                    raise Fail(2, f"foldq: duplicate sum: {value}")
                sums_seen.add(value)
                ops.append(("sum", value))
            elif arg == "--where":
                column, separator, expected = value.partition("=")
                if separator != "=" or column == "":
                    raise Fail(2, f"foldq: bad where: {value}")
                ops.append(("where", column, expected))
            elif arg == "--clip":
                if not valid_min_rows(value):
                    raise Fail(2, f"foldq: bad clip: {value}")
                clip = int(value)
            elif arg == "--match":
                ops.append(("match", "note", value))
            elif arg == "--fee-bps":
                if not valid_min_rows(value):
                    raise Fail(2, f"foldq: bad fee-bps: {value}")
                ops.append(("fee", "amt", int(value)))
            else:
                if not valid_min_rows(value) or int(value) < 1:
                    raise Fail(2, f"foldq: bad split: {value}")
                ops.append(("split", "amt", int(value)))
        elif arg.startswith("-") and arg != "-":
            raise Fail(2, f"foldq: unknown flag: {arg}")
        else:
            if path is not None:
                raise Fail(2, f"foldq: unexpected argument: {arg}")
            path = arg
        index += 1
    if path is None:
        raise Fail(2, "foldq: missing file")
    return Options(path, json_out, strict, ignore_case, min_rows, clip, fold_out, roll, ops)


def parse_document(text: str) -> list[tuple[int, list[str]]]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    length = len(text)
    index = 0
    line = 1
    records = []

    def fail(msg_line: int, message: str) -> None:
        raise Fail(3, f"foldq: line {msg_line}: {message}")

    while index < length:
        scan = index
        while scan < length and text[scan] in WS:
            scan += 1
        if scan >= length:
            break
        if text[scan] == "\n":
            line += 1
            index = scan + 1
            continue
        if text[scan] == "#":
            index = scan
            while index < length and text[index] != "\n":
                index += 1
            if index < length:
                line += 1
                index += 1
            continue

        start_line = line
        fields: list[str] = []
        buf: list[str] = []
        in_quote = False
        quoted = False
        quote_line = start_line
        closed = False

        def flush() -> None:
            nonlocal buf, quoted
            if quoted:
                fields.append("".join(buf))
            else:
                fields.append("".join(buf).strip(WS))
            buf = []
            quoted = False

        while index < length:
            char = text[index]
            if in_quote:
                if char == '"':
                    if index + 1 < length and text[index + 1] == '"':
                        buf.append('"')
                        index += 2
                        continue
                    in_quote = False
                    index += 1
                    continue
                if char == "\n":
                    line += 1
                buf.append(char)
                index += 1
                continue
            if char == '"':
                if quoted or any(item not in WS for item in buf):
                    fail(line, "trailing junk" if quoted else "unexpected quote")
                buf = []
                in_quote = True
                quoted = True
                quote_line = line
                index += 1
                continue
            if char in WS and quoted:
                index += 1
                continue
            if char == ";":
                flush()
                index += 1
                continue
            if char == "\n":
                flush()
                index += 1
                line += 1
                closed = True
                break
            if quoted:
                fail(line, "trailing junk")
            if char == "\\" and index + 1 < length and text[index + 1] == "\n":
                index += 2
                line += 1
                continue
            buf.append(char)
            index += 1
        if not closed:
            if in_quote:
                fail(quote_line, "unclosed quote")
            flush()
        records.append((start_line, fields))
    return records


def json_escape(value: str) -> str:
    pieces = []
    for char in value:
        if char == '"':
            pieces.append('\\"')
        elif char == "\\":
            pieces.append("\\\\")
        elif char == "\b":
            pieces.append("\\b")
        elif char == "\f":
            pieces.append("\\f")
        elif char == "\n":
            pieces.append("\\n")
        elif char == "\r":
            pieces.append("\\r")
        elif char == "\t":
            pieces.append("\\t")
        elif ord(char) < 32:
            pieces.append(f"\\u{ord(char):04x}")
        else:
            pieces.append(char)
    return "".join(pieces)


def roll_bytes(acc: int, data: bytes) -> int:
    for byte in data:
        acc = (acc + byte) & 0xFFFFFFFF
        acc = ((acc << 5) | (acc >> 27)) & 0xFFFFFFFF
    return acc


def roll_rows(rows, columns) -> int:
    acc = 0
    for index, row in enumerate(rows):
        if index:
            acc = roll_bytes(acc, bytes([acc & 0xFF]))
        for name in columns:
            acc = roll_bytes(acc, row[name].encode("utf-8"))
    return acc


def render(columns, rows, sums, json_out, fee=None, split=None, roll=None) -> str:
    if json_out:
        encoded_columns = ",".join(f'"{json_escape(name)}"' for name in columns)
        encoded_rows = []
        for row in rows:
            pairs = ",".join(
                f'"{json_escape(name)}":"{json_escape(row[name])}"' for name in columns
            )
            encoded_rows.append("{" + pairs + "}")
        body = '{"columns":[' + encoded_columns + '],"rows":[' + ",".join(encoded_rows) + "]"
        if sums is not None:
            encoded_sums = ",".join(f'"{json_escape(name)}":{total}' for name, total in sums)
            body += ',"sums":{' + encoded_sums + "}"
        if fee is not None:
            body += f',"fee":{fee}'
        if split is not None:
            body += f',"split":{{"base":{split[0]},"rem":{split[1]}}}'
        if roll is not None:
            body += f',"roll":{roll}'
        return body + "}\n"

    if columns:
        lines = ["columns: " + ", ".join(columns)]
    else:
        lines = ["columns:"]
    lines.append(f"rows: {len(rows)}")
    if sums is not None:
        for name, total in sums:
            lines.append(f"sum:{name}: {total}")
    if fee is not None:
        lines.append(f"fee: {fee}")
    if split is not None:
        lines.append(f"split: {split[0]} {split[1]}")
    if roll is not None:
        lines.append(f"roll: {roll}")
    return "\n".join(lines) + "\n"


def execute(opts: Options, text: str) -> tuple[int, str, str]:
    records = parse_document(text)
    if not records:
        for op in opts.ops:
            raise Fail(2, f"foldq: unknown column: {op[1]}")
        report = render([], [], None, opts.json_out, roll=0 if opts.roll else None)
        if opts.min_rows > 0:
            return 4, report, f"foldq: min-rows not met: 0 < {opts.min_rows}\n"
        return 0, report, ""

    header_line, header = records[0]
    for name in header:
        if not is_column(name):
            raise Fail(3, f"foldq: line {header_line}: bad column name: {name}")
    seen = set()
    for name in header:
        if name in seen:
            raise Fail(3, f"foldq: line {header_line}: duplicate column: {name}")
        seen.add(name)

    data = []
    width = len(header)
    for line_no, fields in records[1:]:
        if len(fields) != width:
            raise Fail(3, f"foldq: line {line_no}: expected {width} fields, got {len(fields)}")
        data.append((line_no, dict(zip(header, fields))))

    for op in opts.ops:
        if op[0] == "where" or op[0] == "sum" or op[0] in ("match", "fee", "split"):
            if op[1] not in seen:
                raise Fail(2, f"foldq: unknown column: {op[1]}")

    if opts.strict:
        for line_no, row in data:
            for name in header:
                if row[name] == "":
                    raise Fail(3, f"foldq: line {line_no}: empty field {name}")

    if "amt" in seen:
        for line_no, row in data:
            amount = decode_amt(row["amt"])
            if amount is None:
                raise Fail(3, f"foldq: line {line_no}: column amt: not an integer")
            row["amt"] = str(amount)

    if opts.clip is not None:
        for _, row in data:
            for name in header:
                if name == "amt":
                    continue
                row[name] = row[name][: opts.clip]

    trailer = None
    body = []
    if "acct" in seen and "amt" in seen:
        for line_no, row in data:
            if row["acct"] == "TOTAL":
                if trailer is not None:
                    raise Fail(3, f"foldq: line {line_no}: duplicate trailer")
                trailer = (line_no, row)
            else:
                body.append((line_no, row))
    else:
        body = data

    trailer_error = None
    if trailer is not None:
        need = sum(int(row["amt"]) for _, row in body)
        have = int(trailer[1]["amt"])
        if have != need:
            trailer_error = f"foldq: trailer mismatch: {have} != {need}\n"

    filtered = []
    for line_no, row in body:
        keep = True
        for op in opts.ops:
            if op[0] != "where":
                continue
            actual = row[op[1]]
            expected = op[2]
            if opts.ignore_case:
                matched = fold_text(actual) == fold_text(expected)
            else:
                matched = actual == expected
            if not matched:
                keep = False
                break
        if keep:
            filtered.append((line_no, row))

    match = None
    for op in opts.ops:
        if op[0] == "match":
            match = op[2]
    if match is not None:
        needle = fold_text(match)
        filtered = [
            (line_no, row)
            for line_no, row in filtered
            if needle in fold_text(row["note"])
        ]

    sum_columns = [op[1] for op in opts.ops if op[0] == "sum"]
    totals = []
    for name in sum_columns:
        total = 0
        for line_no, row in filtered:
            raw = row[name]
            if raw == "":
                continue
            value = parse_int(raw)
            if value is None:
                raise Fail(3, f"foldq: line {line_no}: column {name}: not an integer")
            total += value
        totals.append((name, total))

    fee = None
    for op in opts.ops:
        if op[0] == "fee":
            amount_total = sum(int(row["amt"]) for _, row in filtered)
            fee = half_even_div(amount_total * op[2], 10000)
    split = None
    for op in opts.ops:
        if op[0] == "split":
            base_sum = 0
            rem_sum = 0
            for _, row in filtered:
                base, rem = divmod(int(row["amt"]), op[2])
                base_sum += base
                rem_sum += rem
            split = (base_sum, rem_sum)

    if opts.fold_out:
        for _, row in filtered:
            for name in header:
                if name == "amt":
                    continue
                row[name] = fold_text(row[name])

    shown = [row for _, row in filtered]
    roll = roll_rows(shown, header) if opts.roll else None
    report = render(
        header,
        shown,
        totals if sum_columns else None,
        opts.json_out,
        fee,
        split,
        roll,
    )
    if trailer_error is not None:
        return 4, report, trailer_error
    if len(filtered) < opts.min_rows:
        return 4, report, f"foldq: min-rows not met: {len(filtered)} < {opts.min_rows}\n"
    return 0, report, ""


def main(argv: list[str]) -> tuple[int, bytes, bytes]:
    try:
        opts = parse_args(argv)
        if opts.path == "-":
            data = sys.stdin.buffer.read()
        else:
            try:
                with open(opts.path, "rb") as handle:
                    data = handle.read()
            except OSError:
                raise Fail(1, f"foldq: cannot read: {opts.path}")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise Fail(1, f"foldq: cannot read: {opts.path}")
        code, out, err = execute(opts, text)
        return code, out.encode("utf-8"), err.encode("utf-8")
    except Fail as exc:
        return exc.code, b"", (exc.message + "\n").encode("utf-8")


if __name__ == "__main__":
    status, stdout, stderr = main(sys.argv[1:])
    sys.stdout.buffer.write(stdout)
    sys.stderr.buffer.write(stderr)
    raise SystemExit(status)
