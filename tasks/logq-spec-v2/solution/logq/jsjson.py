"""JSON the way the dashboard's TypeScript sees it (JSON.parse / JSON.stringify).

Python's json module differs from JavaScript's JSON in ways that change
output: it accepts NaN and Infinity, keeps integers exact instead of using
doubles, writes `5.0` and `1e+16` where JavaScript writes `5` and
`10000000000000000`, adds spaces after separators, and escapes non-ASCII by
default.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal


def _reject_constant(token):
    raise ValueError(f"{token} is not JSON")


def parse(line: str):
    """JSON.parse(line): every number is a double; NaN and Infinity are invalid."""
    return json.loads(line, parse_int=float, parse_constant=_reject_constant)


def number_string(x: float) -> str:
    """Number.prototype.toString() for a finite double."""
    if x == 0:
        return "0"  # also -0
    sign = "-" if x < 0 else ""
    # repr() gives the shortest digits that round-trip, as JavaScript does.
    _, raw, exponent = Decimal(repr(abs(x))).as_tuple()
    n = len(raw) + exponent  # value = 0.<raw digits> x 10^n
    digits = "".join(map(str, raw)).rstrip("0")
    k = len(digits)
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    mantissa = digits[0] + ("." + digits[1:] if k > 1 else "")
    return f"{sign}{mantissa}e{'+' if n - 1 >= 0 else '-'}{abs(n - 1)}"


def _is_array_index(key: str) -> bool:
    return key.isascii() and key.isdigit() and (key == "0" or key[0] != "0") and int(key) < 2**32 - 1


def _ordered_keys(obj: dict) -> list:
    index = sorted((k for k in obj if _is_array_index(k)), key=int)
    return index + [k for k in obj if not _is_array_index(k)]


_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def _quote(text: str) -> str:
    out = []
    for ch in text:
        if ch in _ESCAPES:
            out.append(_ESCAPES[ch])
        elif ord(ch) < 0x20:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def stringify(value) -> str:
    """JSON.stringify(value) with no indentation."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        x = float(value)
        return "null" if math.isinf(x) or math.isnan(x) else number_string(x)
    if isinstance(value, str):
        return _quote(value)
    if isinstance(value, list):
        return "[" + ",".join(stringify(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(_quote(k) + ":" + stringify(value[k]) for k in _ordered_keys(value)) + "}"
    return "null"


def js_string(value) -> str:
    """String(value)."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        x = float(value)
        if math.isinf(x):
            return "Infinity" if x > 0 else "-Infinity"
        return number_string(x)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ",".join("" if v is None else js_string(v) for v in value)
    return "[object Object]"
