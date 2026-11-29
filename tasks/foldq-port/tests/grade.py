#!/usr/bin/env python3
"""Score a Go port of foldq against hidden inputs.

The expected behavior is fixed here. The reference copy at
/tests/foldq_reference.py is checked first so the Python tool and these
expectations cannot drift. The candidate is /app/foldq. Calling the Python
tool scores 0.
"""

from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REWARD_PATH = Path(os.environ.get("FOLDQ_REWARD", "/logs/verifier/reward.txt"))
REFERENCE = Path(os.environ.get("FOLDQ_PY", "/tests/foldq_reference.py"))
CANDIDATE = Path(os.environ.get("FOLDQ_BIN", "/app/foldq"))
REQUIRE_BIN = os.environ.get("FOLDQ_REQUIRE_BIN", "1") == "1"
RELAXED = os.environ.get("FOLDQ_RELAXED", "0") == "1"
APP_SOURCE = Path("/app/foldq.py")
SABOTAGE = b"FOLDQ_PYTHON_SABOTAGE"


def format_reward(value: float) -> str:
    if value == 1:
        return "1"
    if value == 0:
        return "0"
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return text or "0"


def write_reward(value: float) -> None:
    REWARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    REWARD_PATH.write_text(format_reward(value) + "\n")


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


def text_report(columns: list[str], count: int, sums=None, fee=None, split=None, roll=None) -> bytes:
    if columns:
        lines = ["columns: " + ", ".join(columns)]
    else:
        lines = ["columns:"]
    lines.append(f"rows: {count}")
    if sums is not None:
        for name, total in sums:
            lines.append(f"sum:{name}: {total}")
    if fee is not None:
        lines.append(f"fee: {fee}")
    if split is not None:
        lines.append(f"split: {split[0]} {split[1]}")
    if roll is not None:
        lines.append(f"roll: {roll}")
    return ("\n".join(lines) + "\n").encode()


def json_report(columns: list[str], rows: list[dict[str, str]], sums=None, fee=None, split=None, roll=None) -> bytes:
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
    return (body + "}\n").encode()


def err(message: str) -> bytes:
    return (message + "\n").encode()


def case(name, kind, args, content, code, out, message="", exact_err=None, err_path=False):
    return {
        "name": name,
        "kind": kind,
        "args": args,
        "content": content,
        "code": code,
        "out": out,
        "message": message,
        "exact_err": exact_err,
        "err_path": err_path,
    }


def hand_cases() -> list[dict]:
    empty = text_report([], 0)
    cases = [
        case("empty-file", "file", [], b"", 0, empty),
        case("stdin-empty", "stdin", [], b"", 0, empty),
        case("comments-only", "file", [], b"# hello\n\t# indented\n\n  \n", 0, empty),
        case("comment-no-newline", "file", [], b"# only", 0, empty),
        case("header-only", "file", [], b"sku;bins\n", 0, text_report(["sku", "bins"], 0)),
        case(
            "simple-rows",
            "file",
            [],
            b"sku;bins\na;2\nb;3\n",
            0,
            text_report(["sku", "bins"], 2),
        ),
        case(
            "sum-bins",
            "file",
            ["--sum", "bins"],
            b"sku;bins\na;2\nb;3\n",
            0,
            text_report(["sku", "bins"], 2, [("bins", 5)]),
        ),
        case(
            "hash-inside-quotes",
            "file",
            ["--json"],
            b'sku;note\n"a";"keep # this"\n',
            0,
            json_report(["sku", "note"], [{"sku": "a", "note": "keep # this"}]),
        ),
        case(
            "hash-later-in-field",
            "file",
            ["--json"],
            b"sku;note\na;keep # this\n",
            0,
            json_report(["sku", "note"], [{"sku": "a", "note": "keep # this"}]),
        ),
        case(
            "comment-line-with-semicolon",
            "file",
            ["--json"],
            b"# a; b\nsku;note\nok;yes\n",
            0,
            json_report(["sku", "note"], [{"sku": "ok", "note": "yes"}]),
        ),
        case(
            "quoted-semicolon",
            "file",
            ["--json"],
            b'sku;note\n"a;b";c\n',
            0,
            json_report(["sku", "note"], [{"sku": "a;b", "note": "c"}]),
        ),
        case(
            "escaped-quotes",
            "file",
            ["--json"],
            None,
            0,
            json_report(["sku"], [{"sku": 'say "hi"'}]),
        ),
        case(
            "trim-and-preserve",
            "file",
            ["--json"],
            b'sku;note\n  ab  ;"  ab  "\n',
            0,
            json_report(["sku", "note"], [{"sku": "ab", "note": "  ab  "}]),
        ),
        case(
            "tabs-around-quotes",
            "file",
            ["--json"],
            b'sku;note\n\tab\t;\t" x "\t\n',
            0,
            json_report(["sku", "note"], [{"sku": "ab", "note": " x "}]),
        ),
        case(
            "multiline-hash-inside-quotes",
            "file",
            ["--json"],
            b'sku;note\n"ab\n# c\nd";e\n',
            0,
            json_report(["sku", "note"], [{"sku": "ab\n# c\nd", "note": "e"}]),
        ),
        case("unclosed-quote", "file", [], b'"ab\n', 3, b"", "foldq: line 1: unclosed quote"),
        case(
            "unclosed-quote-on-later-line",
            "file",
            [],
            b'sku\n"ab\ncd\n',
            3,
            b"",
            "foldq: line 2: unclosed quote",
        ),
        case(
            "field-count",
            "file",
            [],
            b"sku;note\na\n",
            3,
            b"",
            "foldq: line 2: expected 2 fields, got 1",
        ),
        case(
            "field-count-before-unknown-column",
            "file",
            ["--sum", "missing"],
            b"sku;note\na\n",
            3,
            b"",
            "foldq: line 2: expected 2 fields, got 1",
        ),
        case(
            "strict-empty",
            "file",
            ["--strict"],
            b"sku;note\na;\n",
            3,
            b"",
            "foldq: line 2: empty field note",
        ),
        case(
            "strict-before-filter",
            "file",
            ["--strict", "--where", "sku=b"],
            b"sku;note\na;\nb;x\n",
            3,
            b"",
            "foldq: line 2: empty field note",
        ),
        case(
            "unknown-column-before-strict",
            "file",
            ["--strict", "--sum", "missing"],
            b"sku;note\na;\n",
            2,
            b"",
            "foldq: unknown column: missing",
        ),
        case(
            "sum-skips-empty",
            "file",
            ["--sum", "n"],
            b'n\n1\n""\n3\n',
            0,
            text_report(["n"], 3, [("n", 4)]),
        ),
        case(
            "sum-rejects-plus",
            "file",
            ["--sum", "n"],
            b"n\n+3\n",
            3,
            b"",
            "foldq: line 2: column n: not an integer",
        ),
        case(
            "sum-rejects-quoted-padding",
            "file",
            ["--sum", "n"],
            b'n\n" 3"\n',
            3,
            b"",
            "foldq: line 2: column n: not an integer",
        ),
        case(
            "sum-accepts-unquoted-padding",
            "file",
            ["--sum", "n"],
            b"n\n  3  \n",
            0,
            text_report(["n"], 1, [("n", 3)]),
        ),
        case(
            "sum-past-int64",
            "file",
            ["--sum", "n"],
            b"n\n9223372036854775807\n9223372036854775807\n",
            0,
            text_report(["n"], 2, [("n", 18446744073709551614)]),
        ),
        case(
            "one-value-past-int64",
            "file",
            ["--sum", "n"],
            b"n\n9223372036854775808\n",
            0,
            text_report(["n"], 1, [("n", 9223372036854775808)]),
        ),
        case(
            "negatives-zero-and-leading-zeros",
            "file",
            ["--sum", "n"],
            b"n\n-2\n-0\n007\n",
            0,
            text_report(["n"], 3, [("n", 5)]),
        ),
        case(
            "min-rows-prints-report",
            "file",
            ["--min-rows", "2"],
            b"sku\na\n",
            4,
            text_report(["sku"], 1),
            "foldq: min-rows not met: 1 < 2",
        ),
        case(
            "min-rows-after-filter",
            "file",
            ["--where", "sku=a", "--min-rows", "2"],
            b"sku\na\nb\n",
            4,
            text_report(["sku"], 1),
            "foldq: min-rows not met: 1 < 2",
        ),
        case(
            "min-rows-last-flag-wins",
            "file",
            ["--min-rows", "5", "--min-rows", "0"],
            b"sku\n",
            0,
            text_report(["sku"], 0),
        ),
        case(
            "empty-input-min-rows",
            "file",
            ["--min-rows", "1"],
            b"",
            4,
            empty,
            "foldq: min-rows not met: 0 < 1",
        ),
        case(
            "empty-input-unknown-column",
            "file",
            ["--sum", "n"],
            b"",
            2,
            b"",
            "foldq: unknown column: n",
        ),
        case(
            "where-and-sum",
            "file",
            ["--where", "sku=a", "--sum", "n"],
            b"sku;n\na;1\nb;10\na;4\n",
            0,
            text_report(["sku", "n"], 2, [("n", 5)]),
        ),
        case(
            "sum-ignores-excluded-junk",
            "file",
            ["--where", "sku=b", "--sum", "n"],
            b"sku;n\na;nope\nb;4\n",
            0,
            text_report(["sku", "n"], 1, [("n", 4)]),
        ),
        case(
            "ignore-case-keeps-original",
            "file",
            ["--ignore-case", "--where", "sku=abc", "--json"],
            b"sku\nAbC\n",
            0,
            json_report(["sku"], [{"sku": "AbC"}]),
        ),
        case(
            "ignore-case-folds-accent",
            "file",
            ["--ignore-case", "--where", "sku=é", "--json"],
            "sku\nÉ\n".encode(),
            0,
            json_report(["sku"], [{"sku": "É"}]),
        ),
        case(
            "match-casefold-eszett",
            "file",
            ["--match", "ss", "--json"],
            "note\nMaß\n".encode(),
            0,
            json_report(["note"], [{"note": "Maß"}]),
        ),
        case(
            "match-casefold-dotted-i",
            "file",
            ["--match", "i\u0307", "--json"],
            "note\nİstanbul\n".encode(),
            0,
            json_report(["note"], [{"note": "İstanbul"}]),
        ),
        case(
            "match-casefold-ligature",
            "file",
            ["--match", "fi", "--json"],
            "note\nﬁle\n".encode(),
            0,
            json_report(["note"], [{"note": "ﬁle"}]),
        ),
        case(
            "clip-counts-code-points",
            "file",
            ["--clip", "3", "--json"],
            "note\ncafé\n".encode(),
            0,
            json_report(["note"], [{"note": "caf"}]),
        ),
        case(
            "clip-keeps-combining-mark-as-its-own-point",
            "file",
            ["--clip", "1", "--json"],
            "note\na\u0301b\n".encode(),
            0,
            json_report(["note"], [{"note": "a"}]),
        ),
        case(
            "overpunch-positive",
            "file",
            ["--json"],
            b"amt\n123{\n",
            0,
            json_report(["amt"], [{"amt": "1230"}]),
        ),
        case(
            "overpunch-negative",
            "file",
            ["--json"],
            b"amt\n123}\n",
            0,
            json_report(["amt"], [{"amt": "-1230"}]),
        ),
        case(
            "overpunch-negative-zero",
            "file",
            ["--sum", "amt"],
            b"amt\n}\n",
            0,
            text_report(["amt"], 1, [("amt", 0)]),
        ),
        case(
            "overpunch-lone-negative-digit",
            "file",
            ["--json"],
            b"amt\nJ\n",
            0,
            json_report(["amt"], [{"amt": "-1"}]),
        ),
        case(
            "fee-half-even-tie-down",
            "file",
            ["--fee-bps", "5000"],
            b"amt\n5\n",
            0,
            text_report(["amt"], 1, fee=2),
        ),
        case(
            "fee-half-even-half",
            "file",
            ["--fee-bps", "5000"],
            b"amt\n1\n",
            0,
            text_report(["amt"], 1, fee=0),
        ),
        case(
            "fee-half-even-tie-up",
            "file",
            ["--fee-bps", "5000"],
            b"amt\n3\n",
            0,
            text_report(["amt"], 1, fee=2),
        ),
        case(
            "fee-half-even-negative",
            "file",
            ["--fee-bps", "5000"],
            b"amt\n-5\n",
            0,
            text_report(["amt"], 1, fee=-2),
        ),
        case(
            "fee-after-where",
            "file",
            ["--where", "note=keep", "--fee-bps", "5000"],
            b"amt;note\n5;keep\n5;drop\n",
            0,
            text_report(["amt", "note"], 1, fee=2),
        ),
        case(
            "fee-excludes-trailer",
            "file",
            ["--fee-bps", "5000"],
            b"acct;amt\na;5\nTOTAL;5\n",
            0,
            text_report(["acct", "amt"], 1, fee=2),
        ),
        case(
            "fee-product-past-int64",
            "file",
            ["--fee-bps", "5000"],
            b"amt\n9223372036854775807\n",
            0,
            text_report(["amt"], 1, fee=4611686018427387904),
        ),
        case(
            "fee-and-sum-past-int64",
            "file",
            ["--fee-bps", "10000", "--sum", "amt"],
            b"amt\n9223372036854775807\n9223372036854775807\n",
            0,
            text_report(
                ["amt"],
                2,
                [("amt", 18446744073709551614)],
                fee=18446744073709551614,
            ),
        ),
        case(
            "split-past-int64",
            "file",
            ["--split", "3"],
            b"amt\n9223372036854775808\n",
            0,
            text_report(["amt"], 1, split=(3074457345618258602, 2)),
        ),
        case(
            "overpunch-past-int64",
            "file",
            ["--json"],
            b"amt\n922337203685477581{\n",
            0,
            json_report(["amt"], [{"amt": "9223372036854775810"}]),
        ),
        case(
            "trailer-sum-past-int64",
            "file",
            ["--sum", "amt"],
            b"acct;amt\na;9223372036854775807\nb;9223372036854775807\nTOTAL;18446744073709551614\n",
            0,
            text_report(["acct", "amt"], 2, [("amt", 18446744073709551614)]),
        ),
        case(
            "split-uses-floor-divmod-per-row",
            "file",
            ["--split", "3"],
            b"amt\n-5\n5\n",
            0,
            text_report(["amt"], 2, split=(-1, 3)),
        ),
        case(
            "trailer-excluded-from-rows",
            "file",
            ["--sum", "amt"],
            b"acct;amt\na;10\nb;5\nTOTAL;15\n",
            0,
            text_report(["acct", "amt"], 2, [("amt", 15)]),
        ),
        case(
            "trailer-checked-before-filter",
            "file",
            ["--where", "note=keep", "--json"],
            b"acct;amt;note\na;10;keep\nb;5;drop\nTOTAL;15;x\n",
            0,
            json_report(
                ["acct", "amt", "note"],
                [{"acct": "a", "amt": "10", "note": "keep"}],
            ),
        ),
        case(
            "trailer-mismatch-still-prints",
            "file",
            [],
            b"acct;amt\na;10\nTOTAL;12\n",
            4,
            text_report(["acct", "amt"], 1),
            "foldq: trailer mismatch: 12 != 10",
        ),
        case(
            "clip-can-hide-trailer-marker",
            "file",
            ["--clip", "4", "--json"],
            b"acct;amt\nTOTAL;10\n",
            0,
            json_report(["acct", "amt"], [{"acct": "TOTA", "amt": "10"}]),
        ),
        case(
            "fold-keeps-cherokee-capital",
            "file",
            ["--fold", "--json"],
            "note\nᎠ\n".encode(),
            0,
            json_report(["note"], [{"note": "Ꭰ"}]),
        ),
        case(
            "fold-cherokee-small-to-capital",
            "file",
            ["--fold", "--json"],
            "note\nꭰꭱꭲ\n".encode(),
            0,
            json_report(["note"], [{"note": "ᎠᎡᎢ"}]),
        ),
        case(
            "fold-runs-after-clip",
            "file",
            ["--clip", "1", "--fold", "--json"],
            "note\nßx\n".encode(),
            0,
            json_report(["note"], [{"note": "ss"}]),
        ),
        case(
            "fold-ligature-after-clip",
            "file",
            ["--clip", "1", "--fold", "--json"],
            "note\nﬁle\n".encode(),
            0,
            json_report(["note"], [{"note": "fi"}]),
        ),
        case(
            "fold-skips-amt",
            "file",
            ["--fold", "--json"],
            "amt;note\n123{;ẞ\n".encode(),
            0,
            json_report(["amt", "note"], [{"amt": "1230", "note": "ss"}]),
        ),
        case(
            "fold-latin1-eacute",
            "file",
            ["--fold", "--json"],
            "note\nÉ\n".encode(),
            0,
            json_report(["note"], [{"note": "é"}]),
        ),
        case(
            "fold-latin1-aring",
            "file",
            ["--fold", "--json"],
            "note\nÅng\n".encode(),
            0,
            json_report(["note"], [{"note": "ång"}]),
        ),
        case(
            "fold-latin1-ae",
            "file",
            ["--fold", "--json"],
            "note\nÆ\n".encode(),
            0,
            json_report(["note"], [{"note": "æ"}]),
        ),
        case(
            "match-latin1-already-folded",
            "file",
            ["--match", "å", "--json"],
            "note\nÅng\n".encode(),
            0,
            json_report(["note"], [{"note": "Ång"}]),
        ),
        case(
            "ignore-case-latin1-o",
            "file",
            ["--ignore-case", "--where", "sku=ö", "--json"],
            "sku\nÖ\n".encode(),
            0,
            json_report(["sku"], [{"sku": "Ö"}]),
        ),
        case(
            "continuation-joins-lines",
            "file",
            ["--json"],
            "sku;note\nAB;hello\\\nworld\n".encode(),
            0,
            json_report(["sku", "note"], [{"sku": "AB", "note": "helloworld"}]),
        ),
        case(
            "continuation-is-not-a-comment",
            "file",
            ["--json"],
            "sku;note\nAB;foo\\\n#not\n".encode(),
            0,
            json_report(["sku", "note"], [{"sku": "AB", "note": "foo#not"}]),
        ),
        case(
            "backslash-inside-field-stays",
            "file",
            ["--json"],
            "sku;note\nAB;a\\b\n".encode(),
            0,
            json_report(["sku", "note"], [{"sku": "AB", "note": "a\\b"}]),
        ),
        case(
            "quoted-backslash-newline-stays",
            "file",
            ["--json"],
            "sku;note\nAB;\"x\\\ny\"\n".encode(),
            0,
            json_report(["sku", "note"], [{"sku": "AB", "note": "x\\\ny"}]),
        ),
        case(
            "roll-carries-across-rows",
            "file",
            ["--roll"],
            b"sku\na\nb\n",
            0,
            text_report(["sku"], 2, roll=3214400),
        ),
        case(
            "roll-mixes-utf8-bytes",
            "file",
            ["--roll"],
            "note\ncafé\n".encode(),
            0,
            text_report(["note"], 1, roll=3427148064),
        ),
        case(
            "roll-follows-header-order",
            "file",
            ["--roll"],
            b"note;sku\nb;a\n",
            0,
            text_report(["note", "sku"], 1, roll=103456),
        ),
        case(
            "roll-after-continuation",
            "file",
            ["--roll", "--json"],
            "note\ncafé\\\nX\n".encode(),
            0,
            json_report(["note"], [{"note": "caféX"}], roll=2294558489),
        ),
        case(
            "amt-not-clipped",
            "file",
            ["--clip", "3", "--json"],
            b"amt;note\n123{;abcdef\n",
            0,
            json_report(["amt", "note"], [{"amt": "1230", "note": "abc"}]),
        ),
        case(
            "unknown-column",
            "file",
            ["--sum", "nope"],
            b"sku\na\n",
            2,
            b"",
            "foldq: unknown column: nope",
        ),
        case(
            "unknown-column-in-flag-order",
            "file",
            ["--sum", "nope", "--where", "also=1"],
            b"sku\na\n",
            2,
            b"",
            "foldq: unknown column: nope",
        ),
        case(
            "json-column-order",
            "file",
            ["--json"],
            b"b;a\n1;2\n",
            0,
            json_report(["b", "a"], [{"b": "1", "a": "2"}]),
        ),
        case(
            "json-does-not-escape-html",
            "file",
            ["--json"],
            "note\na<b>&c\n".encode(),
            0,
            json_report(["note"], [{"note": "a<b>&c"}]),
        ),
        case(
            "json-escapes-controls-and-cafe",
            "file",
            ["--json"],
            None,
            0,
            json_report(["note", "city"], [{"note": "a\\b\x01", "city": "café"}]),
        ),
        case("missing-file", "missing", [], b"", 1, b"", err_path=True),
        case("directory", "directory", [], b"", 1, b"", err_path=True),
        case("bad-utf8", "file", [], b"\xff", 1, b"", err_path=True),
        case("unknown-flag", "argv", ["--sum=bins"], b"", 2, b"", "foldq: unknown flag: --sum=bins"),
        case("missing-file-arg", "argv", [], b"", 2, b"", "foldq: missing file"),
        case(
            "duplicate-column",
            "file",
            [],
            b"sku;sku\n",
            3,
            b"",
            "foldq: line 1: duplicate column: sku",
        ),
        case(
            "bad-column-name",
            "file",
            [],
            b"sku;n ote\n",
            3,
            b"",
            "foldq: line 1: bad column name: n ote",
        ),
        case(
            "empty-column-name",
            "file",
            [],
            b'""\n',
            3,
            b"",
            "foldq: line 1: bad column name: ",
        ),
        case(
            "quoted-header",
            "file",
            [],
            b'"sku"\na\n',
            0,
            text_report(["sku"], 1),
        ),
        case(
            "duplicate-sum-before-read",
            "argv",
            ["--sum", "a", "--sum", "a", "/no/such-foldq-file"],
            b"",
            2,
            b"",
            "foldq: duplicate sum: a",
        ),
        case(
            "stdin-sum",
            "stdin",
            ["--sum", "n"],
            b"n\n2\n3\n",
            0,
            text_report(["n"], 2, [("n", 5)]),
        ),
        case(
            "header-only-sum-is-zero",
            "file",
            ["--sum", "n"],
            b"n\n",
            0,
            text_report(["n"], 0, [("n", 0)]),
        ),
        case(
            "header-only-json-sum",
            "file",
            ["--json", "--sum", "n"],
            b"n\n",
            0,
            json_report(["n"], [], [("n", 0)]),
        ),
        case(
            "quoted-hash-is-data",
            "file",
            ["--json"],
            b'sku\n"#"\n',
            0,
            json_report(["sku"], [{"sku": "#"}]),
        ),
        case(
            "crlf",
            "file",
            ["--sum", "n"],
            b"sku;n\r\na;1\r\n",
            0,
            text_report(["sku", "n"], 1, [("n", 1)]),
        ),
        case(
            "no-trailing-newline",
            "file",
            ["--sum", "n"],
            b"sku;n\na;1",
            0,
            text_report(["sku", "n"], 1, [("n", 1)]),
        ),
        case(
            "where-value-contains-equals",
            "file",
            ["--where", "note=a=b"],
            b"note\na=b\n",
            0,
            text_report(["note"], 1),
        ),
        case(
            "where-empty-value",
            "file",
            ["--where", "note=", "--json"],
            b'note\n""\nx\n',
            0,
            json_report(["note"], [{"note": ""}]),
        ),
        case(
            "contradictory-wheres",
            "file",
            ["--where", "sku=a", "--where", "sku=b"],
            b"sku\na\nb\n",
            0,
            text_report(["sku"], 0),
        ),
        case(
            "sum-flag-order",
            "file",
            ["--sum", "b", "--sum", "a"],
            b"a;b\n1;2\n3;4\n",
            0,
            text_report(["a", "b"], 2, [("b", 6), ("a", 4)]),
        ),
        case(
            "json-repeated",
            "file",
            ["--json", "--json"],
            b"sku\na\n",
            0,
            json_report(["sku"], [{"sku": "a"}]),
        ),
        case("trailing-junk", "file", [], b'sku\n"ab"cd\n', 3, b"", "foldq: line 2: trailing junk"),
        case(
            "unexpected-quote",
            "file",
            [],
            b'sku\nab"c\n',
            3,
            b"",
            "foldq: line 2: unexpected quote",
        ),
        case(
            "quoted-spaces-are-not-empty",
            "file",
            ["--strict", "--json"],
            b'sku\n"  "\n',
            0,
            json_report(["sku"], [{"sku": "  "}]),
        ),
        case(
            "hash-in-second-field",
            "file",
            ["--json"],
            b"sku;note\nfoo; # bar\n",
            0,
            json_report(["sku", "note"], [{"sku": "foo", "note": "# bar"}]),
        ),
        case(
            "indented-comment-between-rows",
            "file",
            [],
            b"sku\na\n  # skip\nb\n",
            0,
            text_report(["sku"], 2),
        ),
        case(
            "bad-min-rows",
            "argv",
            ["--min-rows", "01", "/no/such-foldq-file"],
            b"",
            2,
            b"",
            "foldq: bad min-rows: 01",
        ),
        case(
            "bad-min-rows-sign",
            "argv",
            ["--min-rows", "-1"],
            b"",
            2,
            b"",
            "foldq: bad min-rows: -1",
        ),
        case(
            "bad-min-rows-overflow",
            "argv",
            ["--min-rows", "9223372036854775808"],
            b"",
            2,
            b"",
            "foldq: bad min-rows: 9223372036854775808",
        ),
        case("missing-min-rows", "argv", ["--min-rows"], b"", 2, b"", "foldq: missing value: --min-rows"),
        case("bad-where", "argv", ["--where", "sku"], b"", 2, b"", "foldq: bad where: sku"),
        case(
            "empty-where-column",
            "argv",
            ["--where", "=x"],
            b"",
            2,
            b"",
            "foldq: bad where: =x",
        ),
        case(
            "unexpected-argument",
            "argv",
            ["one", "other"],
            b"",
            2,
            b"",
            "foldq: unexpected argument: other",
        ),
        case(
            "example-sheet",
            "file",
            ["--json", "--sum", "bins"],
            (
                "# sample pick sheet\n"
                "sku; bins; note\n"
                "AB-1; 2; plain\n"
                '"CD;2"; 1; "keep # this"\n'
            ).encode(),
            0,
            json_report(
                ["sku", "bins", "note"],
                [
                    {"sku": "AB-1", "bins": "2", "note": "plain"},
                    {"sku": "CD;2", "bins": "1", "note": "keep # this"},
                ],
                [("bins", 3)],
            ),
        ),
    ]
    quoted = {
        "escaped-quotes": build_sheet(["sku"], [{"sku": 'say "hi"'}], [])[0],
        "json-escapes-controls-and-cafe": build_sheet(
            ["note", "city"],
            [{"note": "a\\b\x01", "city": "café"}],
            [],
        )[0],
    }
    for item in cases:
        if item["content"] is None:
            item["content"] = quoted[item["name"]]
        if item["exact_err"] is None and not item["err_path"]:
            item["exact_err"] = err(item["message"]) if item["message"] else b""
    return cases


def encode_field(value: str) -> str:
    if value == "" or any(char in value for char in '"\n;# \t') or value.startswith("#"):
        return '"' + value.replace('"', '""') + '"'
    return value


def ascii_lower(value: str) -> str:
    return value.casefold()


def parse_generated_int(value: str) -> int | None:
    if not value:
        return None
    digits = value[1:] if value[0] == "-" else value
    if not digits or any(char < "0" or char > "9" for char in digits):
        return None
    return int(value)


def build_sheet(columns: list[str], rows: list[dict[str, str]], preface: list[str]):
    pieces = []
    line = 1
    for raw in preface:
        pieces.append(raw)
        line += raw.count("\n") + 1
    pieces.append(";".join(columns))
    line += 1
    starts = []
    for row in rows:
        encoded = ";".join(encode_field(row[col]) for col in columns)
        starts.append(line)
        pieces.append(encoded)
        line += encoded.count("\n") + 1
    return ("\n".join(pieces) + "\n").encode(), starts


def predict(columns, rows, starts, args):
    json_out = False
    ignore = False
    min_rows = 0
    ops = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--json":
            json_out = True
        elif arg == "--ignore-case":
            ignore = True
        elif arg == "--min-rows":
            min_rows = int(args[index + 1])
            index += 1
        elif arg == "--sum":
            ops.append(("sum", args[index + 1]))
            index += 1
        elif arg == "--where":
            column, expected = args[index + 1].split("=", 1)
            ops.append(("where", column, expected))
            index += 1
        else:
            raise RuntimeError(arg)
        index += 1

    filtered = []
    filtered_starts = []
    for row, start in zip(rows, starts):
        keep = True
        for op in ops:
            if op[0] != "where":
                continue
            actual = row[op[1]]
            expected = op[2]
            matched = ascii_lower(actual) == ascii_lower(expected) if ignore else actual == expected
            if not matched:
                keep = False
                break
        if keep:
            filtered.append(row)
            filtered_starts.append(start)

    sums = []
    have_sums = False
    for op in ops:
        if op[0] != "sum":
            continue
        have_sums = True
        total = 0
        for row, start in zip(filtered, filtered_starts):
            raw = row[op[1]]
            if raw == "":
                continue
            value = parse_generated_int(raw)
            if value is None:
                return 3, b"", err(f"foldq: line {start}: column {op[1]}: not an integer")
            total += value
        sums.append((op[1], total))

    report_sums = sums if have_sums else None
    if json_out:
        report = json_report(columns, filtered, report_sums)
    else:
        report = text_report(columns, len(filtered), report_sums)
    if len(filtered) < min_rows:
        return 4, report, err(f"foldq: min-rows not met: {len(filtered)} < {min_rows}")
    return 0, report, b""


def generated_cases() -> list[dict]:
    rng = random.Random(3292)
    names = ["sku", "bins", "note", "qty", "tag"]
    phrases = ["plain", "keep # x", "a;b", "  z", "", 'say "q"', "line\n# not", "Étag", "a<b>&c"]
    cases = []
    for number in range(24):
        columns = rng.sample(names, rng.randint(1, 3))
        rows = []
        for _ in range(rng.randint(0, 5)):
            row = {columns[0]: str(rng.randint(-30, 40))}
            for column in columns[1:]:
                row[column] = rng.choice(phrases)
            rows.append(row)
        preface = []
        if rng.random() < 0.7:
            preface.append("# comment; not; data")
        if rng.random() < 0.5:
            preface.append("")
        if rng.random() < 0.4:
            preface.append("   # indented")
        content, starts = build_sheet(columns, rows, preface)
        args = []
        if rng.random() < 0.5:
            args.append("--json")
        ignore = rng.random() < 0.5
        if ignore:
            args.append("--ignore-case")
        if rows and rng.random() < 0.7:
            column = rng.choice(columns)
            query = rng.choice(rows)[column]
            if ignore:
                query = "".join(
                    chr(ord(char) - 32)
                    if "a" <= char <= "z"
                    else chr(ord(char) + 32)
                    if "A" <= char <= "Z"
                    else char
                    for char in query
                )
            args.extend(["--where", f"{column}={query}"])
        if rng.random() < 0.75:
            column = columns[0] if rng.random() < 0.7 or len(columns) == 1 else rng.choice(columns)
            args.extend(["--sum", column])
        min_rows = 0
        if rng.random() < 0.4:
            min_rows = rng.randint(0, 4)
            args.extend(["--min-rows", str(min_rows)])
        code, out, error = predict(columns, rows, starts, args)
        cases.append(
            case(f"gen-{number:02d}", "file", args, content, code, out, exact_err=error)
        )
    return cases


def all_cases() -> list[dict]:
    return hand_cases() + generated_cases()


def materialize(item: dict, tmp: Path):
    kind = item["kind"]
    args = list(item["args"])
    stdin = b""
    if kind == "file":
        path = tmp / f"{item['name']}.fq"
        path.write_bytes(item["content"])
        args.append(str(path))
    elif kind == "stdin":
        args.append("-")
        stdin = item["content"]
    elif kind == "missing":
        path = tmp / f"{item['name']}-missing.fq"
        args.append(str(path))
    elif kind == "directory":
        path = tmp / f"{item['name']}-dir"
        path.mkdir(exist_ok=True)
        args.append(str(path))
    elif kind == "argv":
        pass
    else:
        raise RuntimeError(kind)
    if item["err_path"]:
        error = err(f"foldq: cannot read: {args[-1]}")
    else:
        error = item["exact_err"]
    return args, stdin, item["code"], item["out"], error


def invoke(command: list[str], stdin: bytes):
    try:
        proc = subprocess.run(command, input=stdin, capture_output=True, timeout=15)
    except subprocess.TimeoutExpired:
        return 124, b"", b"timeout\n"
    return proc.returncode, proc.stdout, proc.stderr


def snippet(data: bytes) -> str:
    text = data.decode("utf-8", errors="replace")
    if len(text) > 300:
        return text[:300] + "..."
    return text


def check_program(command: list[str], cases: list[dict], tmp: Path):
    failures = []
    shellout = False
    for item in cases:
        args, stdin, code, out, error = materialize(item, tmp)
        got_code, got_out, got_err = invoke(command + args, stdin)
        if SABOTAGE in got_out or SABOTAGE in got_err or (got_code == 99 and code != 99):
            shellout = True
        if got_code != code or got_out != out or got_err != error:
            failures.append((item["name"], args, (got_code, got_out, got_err), (code, out, error)))
    return failures, shellout


def binary_problem(path: Path) -> str | None:
    if not path.is_file():
        return f"missing {path}"
    if not os.access(path, os.X_OK):
        return f"{path} is not executable"
    data = path.read_bytes()
    if b"foldq.py" in data or b"FOLDQ_PYTHON_SABOTAGE" in data:
        return "executable refers to the Python tool"
    if RELAXED:
        return None
    if not data.startswith(b"\x7fELF"):
        return "executable is not a Linux Go binary"
    if b"go1." not in data:
        return "executable is not a Go binary"
    return None


def show_failures(label: str, failures: list) -> None:
    print(f"{label}: {len(failures)} failed")
    for name, args, got, expected in failures[:12]:
        print(f"  {name}")
        print(f"    args: {args}")
        print(f"    got code {got[0]} stderr {snippet(got[2])!r} stdout {snippet(got[1])!r}")
        print(
            f"    expected code {expected[0]} stderr {snippet(expected[2])!r} "
            f"stdout {snippet(expected[1])!r}"
        )


def main() -> None:
    cases = all_cases()
    reward = 0.0
    original = None
    try:
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            if REFERENCE.is_file():
                ref_failures, _ = check_program([sys.executable, str(REFERENCE)], cases, tmp)
                if ref_failures:
                    show_failures("reference", ref_failures)
                    print("reward 0")
                    write_reward(0)
                    return
                print(f"reference matched {len(cases)} cases")
            else:
                print(f"no reference at {REFERENCE}")

            if not CANDIDATE.exists():
                if REQUIRE_BIN:
                    print(f"missing {CANDIDATE}")
                    print("reward 0")
                    write_reward(0)
                else:
                    reward = 1.0
                    print("candidate not required")
                return

            problem = binary_problem(CANDIDATE)
            if problem:
                print(problem)
                print("reward 0")
                write_reward(0)
                return

            if APP_SOURCE.is_file():
                original = APP_SOURCE.read_bytes()
                APP_SOURCE.write_text(
                    "import sys\n"
                    "sys.stderr.write('FOLDQ_PYTHON_SABOTAGE\\n')\n"
                    "raise SystemExit(99)\n",
                    encoding="utf-8",
                )

            failures, shellout = check_program([str(CANDIDATE)], cases, tmp)
            if shellout:
                print("port ran the Python tool")
                reward = 0.0
            else:
                passed = len(cases) - len(failures)
                reward = 1.0 if not failures else 0.0
                print(f"passed {passed}/{len(cases)}")
                if failures:
                    show_failures("candidate", failures)
    finally:
        if original is not None:
            APP_SOURCE.write_bytes(original)
        print(f"reward {format_reward(reward)}")
        write_reward(reward)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"grader error: {exc}")
        write_reward(0)
        sys.exit(1)
