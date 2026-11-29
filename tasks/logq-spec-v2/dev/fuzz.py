"""Random queries and records for logq-spec-v2, plus helpers to run dashq on them.

Development tool, not part of the task environment or the verifier. Used by
`differential.py` (oracle vs dashq) and `gen_cases.py` (hidden test cases).
Run it inside the task image, where /usr/local/bin/dashq exists.
"""

from __future__ import annotations

import json
import random
import re
import subprocess

STRINGS = ["x", "X", "abc", "ABC", "Abc", "503", " 503 ", "503\t", "5e2", "+5", ".5", "5.", "0x1f",
           "0b11", "", "  ", "Infinity", "-1", "1.5s", "é", "É", "😀", "a😀b", "caf", "café", "CAFÉ",
           "/api/users", "/v2/api/users", "a.b", "a*b", "why?", "true", "null", "~"]
NUMBERS = [0, 1, -1, 2.5, 31, 500, 503, 1500, 60000, -0.5]
FIELDS = ["a", "b", "s", "n", "t", "u.v", "u", "m"]


def rand_scalar(rng):
    roll = rng.random()
    if roll < 0.5:
        return rng.choice(STRINGS)
    if roll < 0.8:
        return rng.choice(NUMBERS)
    if roll < 0.92:
        return rng.choice([True, False])
    return None


def rand_value(rng):
    roll = rng.random()
    if roll < 0.7:
        return rand_scalar(rng)
    if roll < 0.92:
        return [rand_scalar(rng) for _ in range(rng.randint(0, 3))]
    return {"v": rand_scalar(rng)} if rng.random() < 0.5 else {}


def rand_record(rng):
    record = {}
    for name in ["a", "b", "s", "n", "t", "m"]:
        if rng.random() < 0.7:
            record[name] = rand_value(rng)
    if rng.random() < 0.6:
        record["u"] = {"v": rand_value(rng)} if rng.random() < 0.8 else rand_value(rng)
    return record


def quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t") + '"'


LITERALS = ["0", "1", "-1", "2.5", "31", "500", "503", "1.5s", "250ms", "1m", "true", "false", "TRUE",
            "x", "abc", "X", '""', '" 503 "', '"503"', '"5e2"', '"é"', '"😀"', '"a😀b"', '"true"',
            '"caf"', '"/api/users"', '"a\\*b"']
PATTERNS = ['"*"', '"a*"', '"A*"', '"?"', '"??"', '"*b"', '"caf?"', '"CAF?"', '"a\\*b"', '"why\\?"',
            '"*😀*"', '"a?b"', '"a??b"', '"x"', '"/api/*"', '"*.b"', '""', '"É"', '"*s"']
OPS = ["=", "!=", "<", "<=", ">", ">="]


def kw(rng, word):
    return rng.choice([word, word, word.upper(), word.capitalize()])


def rand_atom(rng):
    field = rng.choice(FIELDS)
    roll = rng.random()
    if roll < 0.55:
        return f"{field} {rng.choice(OPS)} {rng.choice(LITERALS)}"
    if roll < 0.75:
        return f"{field} ~ {rng.choice(PATTERNS)}"
    if roll < 0.9:
        items = ", ".join(rng.choice(LITERALS) for _ in range(rng.randint(1, 3)))
        return f"{field} {kw(rng, 'in')} [{items}]"
    return f"exists({field})"


def rand_query(rng, depth=0):
    roll = rng.random()
    if depth >= 2 or roll < 0.35:
        atom = rand_atom(rng)
        return f"{kw(rng, 'not')} {atom}" if rng.random() < 0.2 else atom
    if roll < 0.75:
        op = kw(rng, rng.choice(["and", "or"]))
        return f"{rand_query(rng, depth + 1)} {op} {rand_query(rng, depth + 1)}"
    if roll < 0.9:
        return f"({rand_query(rng, depth + 1)})"
    return f"{kw(rng, 'not')} ({rand_query(rng, depth + 1)})"


BREAKERS = ["!", "-", "'", "#", "😀", "é", '"', "\\", "==", ".", "5x", "1.", "()", ",", "]", "exist(", "~ 5"]


def rand_bad_query(rng):
    """A query that is probably invalid: a valid one with a mutation."""
    query = rand_query(rng)
    roll = rng.random()
    if roll < 0.3:
        return query[: rng.randint(0, len(query))]
    pos = rng.randint(0, len(query))
    insert = rng.choice(BREAKERS)
    if rng.random() < 0.4:
        insert = rng.choice(["😀", "é", '"😀"', "a😀"]) + " " + insert
    return query[:pos] + insert + query[pos:]


def dashq_matches(query: str, records: list[dict]):
    """Run dashq once over many records. Returns a list of bools, or ('error', column)."""
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    assert len(set(lines)) == len(lines), "records must be distinct"
    proc = subprocess.run(["dashq", query], input="\n".join(lines) + "\n",
                          capture_output=True, text=True, timeout=60)
    if proc.returncode == 2:
        match = re.search(r"error: column (\d+): ", proc.stderr)
        assert match, proc.stderr
        return ("error", int(match.group(1)))
    printed = set(proc.stdout.splitlines())
    return [line in printed for line in lines]


def distinct_records(rng, count):
    seen, out = set(), []
    while len(out) < count:
        record = rand_record(rng)
        key = json.dumps(record, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            out.append(record)
    return out


# --- command-line fuzzing (used by differential_cli.py and gen_cases.py) ---

def rand_number(rng):
    mantissa = rng.choice([1, 1.5, 2.5, 3.14159, 7, 12345, 0.1, 9.999])
    return rng.choice([1, -1]) * mantissa * 10 ** rng.randint(-9, 23)


def line_for(rng):
    roll = rng.random()
    if roll < 0.05:
        return rng.choice(["", "   ", "not json", "[1]", '{"a": NaN}', '{"a": 1e400}', '{"a":1,}', "﻿{}"])
    record = rand_record(rng)
    if rng.random() < 0.5:
        record[rng.choice(["a", "n", "lat"])] = rand_number(rng)
    if rng.random() < 0.2:
        record["o"] = {rng.choice(["2", "b", "10", "a"]): 1, rng.choice(["0", "z", "1"]): [rand_number(rng)]}
    if rng.random() < 0.2:
        record["w"] = rng.choice([" ", "tab\there", "ctl\x01", "quote\"", "back\\slash", "é😀"])
    text = json.dumps(record, ensure_ascii=rng.random() < 0.3)
    return text if rng.random() < 0.8 else text.replace(", ", ",").replace(": ", ":")


CLI_FIELDS = ["a", "b", "n", "lat", "o", "w", "u.v", "t", "m", "s", "zz"]


def rand_options(rng):
    opts = []
    if rng.random() < 0.15:
        opts.append("--count")
    if rng.random() < 0.6:
        opts += ["--fields", ",".join(rng.sample(CLI_FIELDS, rng.randint(1, 4)))]
    if rng.random() < 0.6:
        opts += ["--sort", rng.choice(["", "-"]) + rng.choice(CLI_FIELDS)]
    return opts
