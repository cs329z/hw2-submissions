#!/usr/bin/env python3
"""A Lua 5.4 subset interpreter in pure Python (reference solution).

Usage: python3 lua.py SCRIPT.lua

Design: a single-pass compiler turns source into nested Python closures
(one per expression / statement); locals live in per-activation cells so
closures capture them by reference; coroutines run on threads handing
control back and forth with semaphores. Strings are Python str whose code
points are bytes (0-255), mirroring Lua byte strings.
"""

from __future__ import annotations

import math
import re
import struct
import sys
import threading
from functools import cmp_to_key

sys.setrecursionlimit(200000)
threading.stack_size(256 * 1024 * 1024)

# =============================================================== errors


class LuaError(Exception):
    def __init__(self, value, traceback=None):
        super().__init__(value)
        self.value = value


def rt_error(msg):
    raise LuaError(msg)


# =============================================================== values

MAXI = (1 << 63) - 1
MINI = -(1 << 63)


def wrap(i):
    return ((i + (1 << 63)) & 0xFFFFFFFFFFFFFFFF) - (1 << 63)


class BoolKey:
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __repr__(self):
        return f"BoolKey({self.v})"


TRUE_KEY, FALSE_KEY = BoolKey(True), BoolKey(False)


def norm_key(k):
    t = type(k)
    if t is float:
        if k.is_integer():
            if -9.223372036854776e18 <= k < 9.223372036854776e18:
                return int(k)
        elif k != k:
            rt_error("table index is NaN")
        return k
    if t is bool:
        return TRUE_KEY if k else FALSE_KEY
    return k


def unnorm_key(k):
    if type(k) is BoolKey:
        return k.v
    return k


class LuaTable:
    __slots__ = ("hash", "meta", "keys", "kidx", "border")

    def __init__(self):
        self.hash = {}
        self.meta = None
        self.keys = None
        self.kidx = None
        self.border = 0

    def rawget(self, k):
        return self.hash.get(norm_key(k))

    def rawgets(self, k):  # string key fast path
        return self.hash.get(k)

    def rawset(self, k, v):
        if k is None:
            rt_error("index is nil")
        key = norm_key(k)
        h = self.hash
        if v is None:
            if key in h:
                h[key] = None
            return
        if key not in h:
            self.keys = None
        h[key] = v

    def length(self):
        h = self.hash
        n = self.border
        if n > 0 and h.get(n) is None:
            while n > 0 and h.get(n) is None:
                n -= 1
        else:
            while h.get(n + 1) is not None:
                n += 1
        self.border = n
        return n

    def next(self, k):
        if self.keys is None:
            self.keys = list(self.hash.keys())
            self.kidx = {key: i for i, key in enumerate(self.keys)}
        if k is None:
            i = 0
        else:
            j = self.kidx.get(norm_key(k))
            if j is None:
                rt_error("invalid key to 'next'")
            i = j + 1
        keys, h = self.keys, self.hash
        while i < len(keys):
            key = keys[i]
            v = h.get(key)
            if v is not None:
                return unnorm_key(key), v
            i += 1
        return None, None


class LuaFunction:
    __slots__ = ("proto", "up")

    def __init__(self, proto, up):
        self.proto = proto
        self.up = up


class Builtin:
    __slots__ = ("fn", "name")

    def __init__(self, fn, name):
        self.fn = fn
        self.name = name


class Coroutine:
    __slots__ = ("fn", "status", "thread", "sem_in", "sem_out", "tin", "tout", "is_main")

    def __init__(self, fn, is_main=False):
        self.fn = fn
        self.status = "running" if is_main else "suspended"
        self.thread = None
        self.sem_in = threading.Semaphore(0)
        self.sem_out = threading.Semaphore(0)
        self.tin = None
        self.tout = None
        self.is_main = is_main


def ltype(v):
    if v is None:
        return "nil"
    t = type(v)
    if t is bool:
        return "boolean"
    if t is int or t is float:
        return "number"
    if t is str:
        return "string"
    if t is LuaTable:
        return "table"
    if t is LuaFunction or t is Builtin:
        return "function"
    if t is Coroutine:
        return "thread"
    return "userdata"


def isnum(v):
    t = type(v)
    return t is int or t is float


def truthy(v):
    return v is not None and v is not False


# =============================================================== numbers <-> strings

LUA_SPACE = " \t\n\v\f\r"
_RE_INT = re.compile(r"[+-]?(0[xX][0-9a-fA-F]+|[0-9]+)\Z")
_RE_DEC = re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?\Z")
_RE_HEXF = re.compile(r"([+-]?)0[xX]([0-9a-fA-F]*)(?:\.([0-9a-fA-F]*))?(?:[pP]([+-]?[0-9]+))?\Z")


def str2number(s):
    s = s.strip(LUA_SPACE)
    if not s:
        return None
    m = _RE_INT.match(s)
    if m:
        neg = s[0] == "-"
        body = m.group(1)
        if body[:2] in ("0x", "0X"):
            v = int(body, 16)
            v = wrap(-v if neg else v)
            return v
        v = int(body)
        v = -v if neg else v
        if MINI <= v <= MAXI:
            return v
        return float(v)
    if _RE_DEC.match(s):
        try:
            return float(s)
        except (ValueError, OverflowError):
            return None
    m = _RE_HEXF.match(s)
    if m and (m.group(2) or m.group(3)):
        sign, ip, fp, ex = m.group(1), m.group(2), m.group(3) or "", m.group(4)
        mant = int((ip + fp) or "0", 16)
        e = (int(ex) if ex else 0) - 4 * len(fp)
        try:
            v = math.ldexp(float(mant), e)
        except OverflowError:
            v = math.inf
        return -v if sign == "-" else v
    return None


def fmt_float(x):
    if x != x:
        return "-nan" if math.copysign(1, x) < 0 else "nan"
    if x == math.inf:
        return "inf"
    if x == -math.inf:
        return "-inf"
    s = "%.14g" % x
    if re.fullmatch(r"-?[0-9]+", s):
        s += ".0"
    return s


def num2str(v):
    if type(v) is int:
        return str(v)
    return fmt_float(v)


def tonum_arith(v):
    """Number for arithmetic: numbers, or strings convertible to numbers."""
    t = type(v)
    if t is int or t is float:
        return v
    if t is str:
        return str2number(v)
    return None


def toint_exact(v):
    """Integer for bitwise ops / integer-only contexts (no strings)."""
    t = type(v)
    if t is int:
        return v
    if t is float and v.is_integer() and -9.223372036854776e18 <= v < 9.223372036854776e18:
        return int(v)
    return None


# =============================================================== metatables

STRING_META = LuaTable()


def getmeta(v):
    t = type(v)
    if t is LuaTable:
        return v.meta
    if t is str:
        return STRING_META
    return None


def metamethod(v, name):
    mt = getmeta(v)
    if mt is None:
        return None
    return mt.hash.get(name)


def tostr(v):
    t = type(v)
    if t is str:
        return v
    if t is int:
        return str(v)
    if t is float:
        return fmt_float(v)
    if v is None:
        return "nil"
    if t is bool:
        return "true" if v else "false"
    h = metamethod(v, "__tostring")
    if h is not None:
        r = first(call(h, [v]))
        if type(r) is not str:
            if isnum(r):
                return num2str(r)
            rt_error("'__tostring' must return a string")
        return r
    name = metamethod(v, "__name")
    kind = name if type(name) is str else ltype(v)
    if t is Builtin:
        kind = "builtin"
        return f"function: builtin: 0x{id(v):012x}"
    return f"{kind}: 0x{id(v):012x}"


def first(vals):
    return vals[0] if vals else None


# =============================================================== core operations


def index(o, k):
    if type(o) is LuaTable:
        v = o.hash.get(norm_key(k))
        if v is not None:
            return v
        mt = o.meta
        if mt is None:
            return None
        h = mt.hash.get("__index")
        if h is None:
            return None
    else:
        h = metamethod(o, "__index")
        if h is None:
            rt_error(f"attempt to index a {ltype(o)} value")
    t = type(h)
    if t is LuaFunction or t is Builtin:
        return first(call(h, [o, k]))
    return index(h, k)


def setindex(o, k, v):
    if type(o) is LuaTable:
        mt = o.meta
        if mt is None:
            o.rawset(k, v)
            return
        if k is not None and o.hash.get(norm_key(k)) is not None:
            o.rawset(k, v)
            return
        h = mt.hash.get("__newindex")
        if h is None:
            o.rawset(k, v)
            return
    else:
        h = metamethod(o, "__newindex")
        if h is None:
            rt_error(f"attempt to index a {ltype(o)} value")
    t = type(h)
    if t is LuaFunction or t is Builtin:
        call(h, [o, k, v])
    else:
        setindex(h, k, v)


def call(f, args):
    t = type(f)
    if t is LuaFunction:
        return invoke(f, args)
    if t is Builtin:
        return f.fn(args)
    h = metamethod(f, "__call")
    if h is None:
        rt_error(f"attempt to call a {ltype(f)} value")
    return call(h, [f] + list(args))


def arith_mm(event, a, b, what="perform arithmetic on"):
    h = metamethod(a, event)
    if h is None:
        h = metamethod(b, event)
    if h is None:
        bad = b if isnum(tonum_arith(a)) or (what != "perform arithmetic on" and toint_exact(a) is not None) else a
        if what == "concatenate":
            bad = a if not (type(a) is str or isnum(a)) else b
        rt_error(f"attempt to {what} a {ltype(bad)} value")
    return first(call(h, [a, b]))


def fdiv(a, b):
    a = float(a)
    b = float(b)
    try:
        return a / b
    except ZeroDivisionError:
        if a != a or a == 0:
            return math.nan
        neg = (math.copysign(1, a) < 0) != (math.copysign(1, b) < 0)
        return -math.inf if neg else math.inf


def fmod_lua(a, b):
    # luai_nummod: C fmod, then adjust towards the sign of b
    if b == 0:
        return math.nan
    if math.isinf(b):
        if a != a or math.isinf(a):
            return math.nan
        m = a
    else:
        try:
            m = math.fmod(a, b)
        except ValueError:
            return math.nan
    if (m > 0 and b < 0) or (m < 0 and b != m and b > 0):
        m += b
    return m


def pow_lua(a, b):
    a = float(a)
    b = float(b)
    try:
        return math.pow(a, b)
    except OverflowError:
        if a < 0 and b.is_integer() and int(b) % 2 == 1:
            return -math.inf
        return math.inf
    except ValueError:
        return math.nan


def arith(op, a, b):
    ta, tb = type(a), type(b)
    if not ((ta is int or ta is float) and (tb is int or tb is float)):
        na, nb = tonum_arith(a), tonum_arith(b)
        if na is None or nb is None or ta is bool or tb is bool:
            return arith_mm(EVENTS[op], a, b)
        a, b, ta, tb = na, nb, type(na), type(nb)
    if op == "+":
        if ta is int and tb is int:
            return wrap(a + b)
        return float(a) + float(b)
    if op == "-":
        if ta is int and tb is int:
            return wrap(a - b)
        return float(a) - float(b)
    if op == "*":
        if ta is int and tb is int:
            return wrap(a * b)
        return float(a) * float(b)
    if op == "/":
        return fdiv(a, b)
    if op == "%":
        if ta is int and tb is int:
            if b == 0:
                rt_error("attempt to perform 'n%%0'")
            return wrap(a % b)
        return fmod_lua(float(a), float(b))
    if op == "//":
        if ta is int and tb is int:
            if b == 0:
                rt_error("attempt to perform 'n//0'")
            return wrap(a // b)
        q = fdiv(a, b)
        if math.isinf(q) or q != q:
            return q
        return float(math.floor(q))
    if op == "^":
        return pow_lua(a, b)
    raise AssertionError(op)


EVENTS = {"+": "__add", "-": "__sub", "*": "__mul", "/": "__div", "%": "__mod", "//": "__idiv", "^": "__pow",
          "&": "__band", "|": "__bor", "~": "__bxor", "<<": "__shl", ">>": "__shr"}


def shift_left(x, n):
    if n <= -64 or n >= 64:
        return 0
    if n >= 0:
        return wrap(x << n)
    return wrap((x & 0xFFFFFFFFFFFFFFFF) >> (-n))


def bitop(op, a, b):
    ia, ib = toint_exact(a), toint_exact(b)
    if ia is None or ib is None or type(a) is bool or type(b) is bool:
        h = metamethod(a, EVENTS[op]) or metamethod(b, EVENTS[op])
        if h is not None:
            return first(call(h, [a, b]))
        bad = a if toint_exact(a) is None else b
        if isnum(bad):
            rt_error("number has no integer representation")
        rt_error(f"attempt to perform bitwise operation on a {ltype(bad)} value")
    if op == "&":
        return ia & ib
    if op == "|":
        return ia | ib
    if op == "~":
        return wrap(ia ^ ib)
    if op == "<<":
        return shift_left(ia, ib)
    if op == ">>":
        return shift_left(ia, -ib) if ib != MINI else 0
    raise AssertionError(op)


def concat(a, b):
    ta, tb = type(a), type(b)
    if (ta is str or ta is int or ta is float) and (tb is str or tb is int or tb is float):
        return (a if ta is str else num2str(a)) + (b if tb is str else num2str(b))
    return arith_mm("__concat", a, b, "concatenate")


def lua_eq(a, b):
    ta, tb = type(a), type(b)
    if a is b and ta is not float:
        return True
    if ta is bool or tb is bool:
        return ta is tb and a == b
    if (ta is int or ta is float) and (tb is int or tb is float):
        return a == b
    if ta is not tb:
        return False
    if ta is str:
        return a == b
    if ta is LuaTable:
        h = metamethod(a, "__eq") or metamethod(b, "__eq")
        if h is None:
            return False
        return truthy(first(call(h, [a, b])))
    return False


def cmp_error(a, b):
    t1, t2 = ltype(a), ltype(b)
    if t1 == t2:
        rt_error(f"attempt to compare two {t1} values")
    rt_error(f"attempt to compare {t1} with {t2}")


def lua_lt(a, b):
    ta, tb = type(a), type(b)
    if (ta is int or ta is float) and (tb is int or tb is float):
        return a < b
    if ta is str and tb is str:
        return a < b
    h = metamethod(a, "__lt") or metamethod(b, "__lt")
    if h is None:
        cmp_error(a, b)
    return truthy(first(call(h, [a, b])))


def lua_le(a, b):
    ta, tb = type(a), type(b)
    if (ta is int or ta is float) and (tb is int or tb is float):
        return a <= b
    if ta is str and tb is str:
        return a <= b
    h = metamethod(a, "__le") or metamethod(b, "__le")
    if h is not None:
        return truthy(first(call(h, [a, b])))
    # Lua 5.4 built with LUA_COMPAT_5_3 (the default): a <= b is not (b < a)
    h = metamethod(b, "__lt") or metamethod(a, "__lt")
    if h is None:
        cmp_error(a, b)
    return not truthy(first(call(h, [b, a])))


def lua_len(v):
    t = type(v)
    if t is str:
        return len(v)
    h = metamethod(v, "__len")
    if h is not None:
        return first(call(h, [v]))
    if t is LuaTable:
        return v.length()
    rt_error(f"attempt to get length of a {ltype(v)} value")


def lua_unm(v):
    t = type(v)
    if t is int:
        return wrap(-v)
    if t is float:
        return -v
    n = tonum_arith(v) if t is str else None
    if n is not None:
        return lua_unm(n)
    h = metamethod(v, "__unm")
    if h is None:
        rt_error(f"attempt to perform arithmetic on a {ltype(v)} value")
    return first(call(h, [v, v]))


def lua_bnot(v):
    i = toint_exact(v)
    if i is not None and type(v) is not bool:
        return wrap(~i)
    h = metamethod(v, "__bnot")
    if h is None:
        if isnum(v):
            rt_error("number has no integer representation")
        rt_error(f"attempt to perform bitwise operation on a {ltype(v)} value")
    return first(call(h, [v, v]))


# =============================================================== lexer

KEYWORDS = {"and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto", "if", "in",
            "local", "nil", "not", "or", "repeat", "return", "then", "true", "until", "while"}
SYMBOLS3 = ["..."]
SYMBOLS2 = ["..", "==", "~=", "<=", ">=", "<<", ">>", "//", "::"]
SYMBOLS1 = set("+-*/%^#&~|<>=(){}[];:,.")
_RE_NUM = re.compile(
    r"0[xX](?:[0-9a-fA-F]*\.?[0-9a-fA-F]*)(?:[pP][+-]?[0-9]+)?|(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


class Token:
    __slots__ = ("kind", "value", "line")

    def __init__(self, kind, value, line):
        self.kind = kind  # 'name', 'number', 'string', 'eof', or the symbol/keyword itself
        self.value = value
        self.line = line


def lex(src, chunk="?"):
    toks = []
    i, n, line = 0, len(src), 1

    def err(msg):
        raise LuaError(f"{chunk}:{line}: {msg}")

    def long_bracket_level(j):
        # src[j] == '['; return level if long bracket opens here, else -1
        k = j + 1
        while k < n and src[k] == "=":
            k += 1
        if k < n and src[k] == "[":
            return k - j - 1
        return -1

    def read_long(j, level):
        nonlocal line
        start = j + level + 2
        if start < n and src[start] == "\r":
            start += 1
            if start < n and src[start] == "\n":
                start += 1
        elif start < n and src[start] == "\n":
            start += 1
            if start < n and src[start] == "\r":
                start += 1
        close = "]" + "=" * level + "]"
        end = src.find(close, start)
        if end < 0:
            err("unfinished long string/comment")
        text = src[start:end]
        line += src.count("\n", j, end + len(close))
        return text, end + len(close)

    while True:
        while i < n:
            c = src[i]
            if c == "\n":
                line += 1
                i += 1
            elif c in " \t\r\v\f":
                i += 1
            elif c == "-" and src.startswith("--", i):
                i += 2
                if i < n and src[i] == "[":
                    lvl = long_bracket_level(i)
                    if lvl >= 0:
                        _, i = read_long(i, lvl)
                        continue
                while i < n and src[i] != "\n":
                    i += 1
            else:
                break
        if i >= n:
            toks.append(Token("eof", None, line))
            return toks
        c = src[i]
        if c.isalpha() or c == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_") and ord(src[j]) < 128:
                j += 1
            word = src[i:j]
            toks.append(Token(word if word in KEYWORDS else "name", word, line))
            i = j
            continue
        if c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit()):
            m = _RE_NUM.match(src, i)
            text = m.group(0)
            j = m.end()
            while j < n and (src[j].isalnum() or src[j] in "._"):
                j += 1
                text = src[i:j]
            v = str2number(text)
            if v is None:
                err(f"malformed number near '{text}'")
            toks.append(Token("number", v, line))
            i = j
            continue
        if c == '"' or c == "'":
            q = c
            j = i + 1
            buf = []
            while True:
                if j >= n:
                    err("unfinished string")
                ch = src[j]
                if ch == q:
                    j += 1
                    break
                if ch == "\n":
                    err("unfinished string")
                if ch == "\\":
                    j += 1
                    e = src[j] if j < n else ""
                    simple = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v",
                              "\\": "\\", '"': '"', "'": "'"}
                    if e in simple:
                        buf.append(simple[e])
                        j += 1
                    elif e == "\n" or e == "\r":
                        line += 1
                        buf.append("\n")
                        j += 1
                        if j < n and src[j] in "\r\n" and src[j] != e:
                            j += 1
                    elif e == "x":
                        h = src[j + 1:j + 3]
                        if len(h) < 2 or not all(x in "0123456789abcdefABCDEF" for x in h):
                            err("hexadecimal digit expected")
                        buf.append(chr(int(h, 16)))
                        j += 3
                    elif e == "z":
                        j += 1
                        while j < n and src[j] in " \t\r\n\v\f":
                            if src[j] == "\n":
                                line += 1
                            j += 1
                    elif e.isdigit():
                        k = j
                        while k < n and k < j + 3 and src[k].isdigit():
                            k += 1
                        v = int(src[j:k])
                        if v > 255:
                            err("decimal escape too large")
                        buf.append(chr(v))
                        j = k
                    elif e == "u":
                        if j + 1 >= n or src[j + 1] != "{":
                            err("missing '{' in \\u{xxxx}")
                        k = src.find("}", j + 2)
                        v = int(src[j + 2:k], 16)
                        buf.append(utf8_encode(v))
                        j = k + 1
                    else:
                        err("invalid escape sequence")
                else:
                    buf.append(ch)
                    j += 1
            toks.append(Token("string", "".join(buf), line))
            i = j
            continue
        if c == "[":
            lvl = long_bracket_level(i)
            if lvl >= 0:
                text, i = read_long(i, lvl)
                toks.append(Token("string", text, line))
                continue
        if src.startswith("...", i):
            toks.append(Token("...", None, line))
            i += 3
            continue
        two = src[i:i + 2]
        if two in SYMBOLS2:
            toks.append(Token(two, None, line))
            i += 2
            continue
        if c in SYMBOLS1:
            toks.append(Token(c, None, line))
            i += 1
            continue
        err(f"unexpected symbol near '{c}'")


def utf8_encode(v):
    if v < 0x80:
        return chr(v)
    out = []
    if v < 0x800:
        bs = [0xC0 | (v >> 6), 0x80 | (v & 0x3F)]
    elif v < 0x10000:
        bs = [0xE0 | (v >> 12), 0x80 | ((v >> 6) & 0x3F), 0x80 | (v & 0x3F)]
    elif v < 0x200000:
        bs = [0xF0 | (v >> 18), 0x80 | ((v >> 12) & 0x3F), 0x80 | ((v >> 6) & 0x3F), 0x80 | (v & 0x3F)]
    elif v < 0x4000000:
        bs = [0xF8 | (v >> 24), 0x80 | ((v >> 18) & 0x3F), 0x80 | ((v >> 12) & 0x3F), 0x80 | ((v >> 6) & 0x3F),
              0x80 | (v & 0x3F)]
    else:
        bs = [0xFC | (v >> 30), 0x80 | ((v >> 24) & 0x3F), 0x80 | ((v >> 18) & 0x3F), 0x80 | ((v >> 12) & 0x3F),
              0x80 | ((v >> 6) & 0x3F), 0x80 | (v & 0x3F)]
    out.extend(chr(b) for b in bs)
    return "".join(out)


# =============================================================== compiler (single pass, to closures)


class Frame:
    __slots__ = ("c", "up", "va")

    def __init__(self, n, up, va):
        self.c = [None] * n
        self.up = up
        self.va = va


class Proto:
    __slots__ = ("nslots", "params", "vararg", "body", "updesc", "name")

    def __init__(self):
        self.nslots = 0
        self.params = []
        self.vararg = False
        self.body = None
        self.updesc = []
        self.name = "?"


class FuncState:
    def __init__(self, parent):
        self.parent = parent
        self.proto = Proto()
        self.scopes = [{}]
        self.upmap = {}

    def declare(self, name):
        slot = self.proto.nslots
        self.proto.nslots += 1
        self.scopes[-1][name] = slot
        return slot

    def find_local(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def find_up(self, name):
        if name in self.upmap:
            return self.upmap[name]
        if self.parent is None:
            return None
        slot = self.parent.find_local(name)
        if slot is not None:
            desc = (True, slot)
        else:
            idx = self.parent.find_up(name)
            if idx is None:
                return None
            desc = (False, idx)
        self.proto.updesc.append(desc)
        idx = len(self.proto.updesc) - 1
        self.upmap[name] = idx
        return idx


BREAK = object()


def invoke(fn, args):
    p = fn.proto
    params = p.params
    np = len(params)
    na = len(args)
    fr = Frame(p.nslots, fn.up, None)
    c = fr.c
    for i in range(np):
        c[params[i]] = [args[i] if i < na else None]
    if p.vararg:
        fr.va = list(args[np:]) if na > np else []
    r = p.body(fr)
    if r is None or r is BREAK:
        return []
    return r


class Expr:
    """Compiled expression. ev: frame -> value. mv: frame -> list (multi) or None.
    kind: 'local' (slot), 'up' (idx), 'global' (name), 'index' (obj ev, key ev), other."""
    __slots__ = ("ev", "mv", "kind", "a", "b", "const", "isconst")

    def __init__(self, ev, mv=None, kind="other", a=None, b=None):
        self.ev = ev
        self.mv = mv
        self.kind = kind
        self.a = a
        self.b = b
        self.isconst = False
        self.const = None


def const_expr(v):
    e = Expr(lambda fr, v=v: v)
    e.isconst = True
    e.const = v
    return e


UNARY_PRI = 12
BINPRI = {"or": (1, 1), "and": (2, 2), "<": (3, 3), ">": (3, 3), "<=": (3, 3), ">=": (3, 3), "~=": (3, 3),
          "==": (3, 3), "|": (4, 4), "~": (5, 5), "&": (6, 6), "<<": (7, 7), ">>": (7, 7), "..": (9, 8),
          "+": (10, 10), "-": (10, 10), "*": (11, 11), "/": (11, 11), "//": (11, 11), "%": (11, 11),
          "^": (14, 13)}


class Parser:
    def __init__(self, toks, chunk, G):
        self.toks = toks
        self.p = 0
        self.chunk = chunk
        self.G = G
        self.fs = None

    # ---- token helpers
    @property
    def tok(self):
        return self.toks[self.p]

    def peek(self, k=1):
        return self.toks[min(self.p + k, len(self.toks) - 1)]

    def advance(self):
        t = self.toks[self.p]
        self.p += 1
        return t

    def check(self, kind):
        return self.tok.kind == kind

    def accept(self, kind):
        if self.tok.kind == kind:
            self.p += 1
            return True
        return False

    def expect(self, kind, what=None):
        if self.tok.kind != kind:
            self.error(f"'{kind}' expected near '{self.tok.value if self.tok.value is not None else self.tok.kind}'")
        return self.advance()

    def error(self, msg):
        raise LuaError(f"{self.chunk}:{self.tok.line}: {msg}")

    def name(self):
        return self.expect("name").value

    # ---- variables
    def var_expr(self, name):
        fs = self.fs
        slot = fs.find_local(name)
        if slot is not None:
            e = Expr(lambda fr, s=slot: fr.c[s][0], kind="local", a=slot)
            return e
        idx = fs.find_up(name)
        if idx is not None:
            return Expr(lambda fr, i=idx: fr.up[i][0], kind="up", a=idx)
        G = self.G
        h = G.hash

        def ev(fr, name=name):
            v = h.get(name)
            if v is None and G.meta is not None:
                return index(G, name)
            return v
        return Expr(ev, kind="global", a=name)

    # ---- entry
    def main_chunk(self):
        fs = FuncState(None)
        fs.proto.vararg = True
        fs.proto.name = "main chunk"
        self.fs = fs
        body = self.block()
        if not self.check("eof"):
            self.error(f"'<eof>' expected near '{self.tok.kind}'")
        fs.proto.body = body
        return LuaFunction(fs.proto, [])

    # ---- blocks & statements
    def block_follow(self, with_until=True):
        k = self.tok.kind
        return k in ("else", "elseif", "end", "eof") or (with_until and k == "until")

    def block(self, open_scope=True):
        if open_scope:
            self.fs.scopes.append({})
        stmts = []
        while not self.block_follow():
            if self.check("return"):
                stmts.append(self.retstat())
                break
            st = self.statement()
            if st is not None:
                stmts.append(st)
        if open_scope:
            self.fs.scopes.pop()
        return make_block(stmts)

    def retstat(self):
        self.advance()
        if self.block_follow() or self.check(";"):
            self.accept(";")
            return lambda fr: []
        exps = self.explist()
        self.accept(";")
        mv = self.multi(exps)
        return mv

    def statement(self):
        k = self.tok.kind
        if k == ";":
            self.advance()
            return None
        if k == "if":
            return self.ifstat()
        if k == "while":
            return self.whilestat()
        if k == "do":
            self.advance()
            b = self.block()
            self.expect("end")
            return b
        if k == "for":
            return self.forstat()
        if k == "repeat":
            return self.repeatstat()
        if k == "function":
            return self.funcstat()
        if k == "local":
            self.advance()
            if self.accept("function"):
                return self.localfunc()
            return self.localstat()
        if k == "return":
            self.error("'return' must be the last statement")
        if k == "break":
            self.advance()
            return lambda fr: BREAK
        if k == "goto" or k == "::":
            self.error("goto is not supported")
        return self.exprstat()

    def ifstat(self):
        conds, blocks = [], []
        self.advance()
        conds.append(self.expr().ev)
        self.expect("then")
        blocks.append(self.block())
        else_block = None
        while True:
            if self.accept("elseif"):
                conds.append(self.expr().ev)
                self.expect("then")
                blocks.append(self.block())
            elif self.accept("else"):
                else_block = self.block()
                self.expect("end")
                break
            else:
                self.expect("end")
                break
        pairs = list(zip(conds, blocks))

        def run(fr):
            for cond, blk in pairs:
                v = cond(fr)
                if v is not None and v is not False:
                    return blk(fr)
            if else_block is not None:
                return else_block(fr)
            return None
        return run

    def whilestat(self):
        self.advance()
        cond = self.expr().ev
        self.expect("do")
        body = self.block()
        self.expect("end")

        def run(fr):
            while True:
                v = cond(fr)
                if v is None or v is False:
                    return None
                r = body(fr)
                if r is not None:
                    if r is BREAK:
                        return None
                    return r
        return run

    def repeatstat(self):
        self.advance()
        fs = self.fs
        fs.scopes.append({})
        stmts = []
        while not self.block_follow():
            if self.check("return"):
                stmts.append(self.retstat())
                break
            st = self.statement()
            if st is not None:
                stmts.append(st)
        self.expect("until")
        cond = self.expr().ev
        fs.scopes.pop()
        body = make_block(stmts)

        def run(fr):
            while True:
                r = body(fr)
                if r is not None:
                    if r is BREAK:
                        return None
                    return r
                v = cond(fr)
                if v is not None and v is not False:
                    return None
        return run

    def forstat(self):
        self.advance()
        n1 = self.name()
        if self.check("="):
            self.advance()
            e1 = self.expr().ev
            self.expect(",")
            e2 = self.expr().ev
            e3 = self.expr().ev if self.accept(",") else None
            self.expect("do")
            fs = self.fs
            fs.scopes.append({})
            slot = fs.declare(n1)
            body = self.block()
            fs.scopes.pop()
            self.expect("end")
            return make_numfor(e1, e2, e3, slot, body)
        names = [n1]
        while self.accept(","):
            names.append(self.name())
        self.expect("in")
        exps = self.explist()
        self.expect("do")
        fs = self.fs
        fs.scopes.append({})
        slots = [fs.declare(nm) for nm in names]
        body = self.block()
        fs.scopes.pop()
        self.expect("end")
        init = self.multi(exps)
        return make_genfor(init, slots, body)

    def funcstat(self):
        self.advance()
        n = self.name()
        target = self.var_expr(n)
        fullname = n
        is_method = False
        keys = []
        while self.check(".") or self.check(":"):
            sep = self.advance().kind
            key = self.name()
            fullname += sep + key
            keys.append(key)
            if sep == ":":
                is_method = True
                break
        f = self.funcbody(is_method, fullname)
        if not keys:
            return self.assign_stmt([target], [f])
        obj = target
        for k in keys[:-1]:
            obj = self.index_expr(obj, const_expr(k))
        tgt = self.index_expr(obj, const_expr(keys[-1]))
        return self.assign_stmt([tgt], [f])

    def localfunc(self):
        n = self.name()
        slot = self.fs.declare(n)
        f = self.funcbody(False, n).ev

        def run(fr):
            cell = [None]
            fr.c[slot] = cell
            cell[0] = f(fr)
        return run

    def localstat(self):
        names = []
        while True:
            names.append(self.name())
            if self.accept("<"):
                self.name()
                self.expect(">")
            if not self.accept(","):
                break
        exps = self.explist() if self.accept("=") else []
        slots = [self.fs.declare(nm) for nm in names]
        nn = len(names)
        if len(exps) == 1 and nn == 1 and exps[0].mv is None:
            ev = exps[0].ev
            s0 = slots[0]

            def run1(fr):
                fr.c[s0] = [ev(fr)]
            return run1
        mv = self.multi(exps) if exps else (lambda fr: [])

        def run(fr):
            vals = mv(fr)
            nv = len(vals)
            c = fr.c
            for i in range(nn):
                c[slots[i]] = [vals[i] if i < nv else None]
        return run

    def exprstat(self):
        e = self.suffixedexp()
        if self.check("=") or self.check(","):
            targets = [e]
            while self.accept(","):
                targets.append(self.suffixedexp())
            self.expect("=")
            exps = self.explist()
            for t in targets:
                if t.kind not in ("local", "up", "global", "index"):
                    self.error("syntax error near '='")
            return self.assign_stmt(targets, exps)
        if e.kind != "call":
            self.error("syntax error")
        mv = e.mv

        def run(fr):
            mv(fr)
        return run

    def assign_stmt(self, targets, exps):
        # Evaluate target prefixes/keys, then values, then store (right to left).
        if len(targets) == 1 and len(exps) == 1:
            t = targets[0]
            ev = exps[0].ev
            if t.kind == "local":
                s = t.a

                def run(fr):
                    fr.c[s][0] = ev(fr)
                return run
            if t.kind == "up":
                i = t.a

                def run(fr):
                    fr.up[i][0] = ev(fr)
                return run
            if t.kind == "global":
                name = t.a
                G = self.G

                def run(fr):
                    v = ev(fr)
                    if G.meta is None:
                        G.rawset(name, v)
                    else:
                        setindex(G, name, v)
                return run
            obj, key = t.a, t.b

            def run(fr):
                o = obj(fr)
                k = key(fr)
                setindex(o, k, ev(fr))
            return run
        preps = []
        for t in targets:
            if t.kind == "index":
                preps.append(("index", t.a, t.b))
            else:
                preps.append((t.kind, t.a, None))
        mv = self.multi(exps)
        nt = len(targets)
        G = self.G

        def run(fr):
            places = []
            for kind, a, b in preps:
                if kind == "index":
                    places.append((a(fr), b(fr)))
                else:
                    places.append(None)
            vals = mv(fr)
            nv = len(vals)
            for i in range(nt - 1, -1, -1):
                v = vals[i] if i < nv else None
                kind, a, _ = preps[i]
                if kind == "local":
                    fr.c[a][0] = v
                elif kind == "up":
                    fr.up[a][0] = v
                elif kind == "global":
                    setindex(G, a, v)
                else:
                    o, k = places[i]
                    setindex(o, k, v)
        return run

    # ---- functions
    def funcbody(self, is_method, name):
        parent = self.fs
        fs = FuncState(parent)
        fs.proto.name = name
        self.fs = fs
        if is_method:
            fs.proto.params.append(fs.declare("self"))
        self.expect("(")
        if not self.check(")"):
            while True:
                if self.accept("..."):
                    fs.proto.vararg = True
                    break
                fs.proto.params.append(fs.declare(self.name()))
                if not self.accept(","):
                    break
        self.expect(")")
        fs.proto.body = self.block(open_scope=False)
        self.expect("end")
        self.fs = parent
        proto = fs.proto
        updesc = proto.updesc

        def ev(fr):
            return LuaFunction(proto, [fr.c[i] if from_local else fr.up[i] for from_local, i in updesc])
        return Expr(ev)

    # ---- expressions
    def explist(self):
        exps = [self.expr()]
        while self.accept(","):
            exps.append(self.expr())
        return exps

    def multi(self, exps):
        """frame -> list of values; the last expression is expanded if multi-valued."""
        if not exps:
            return lambda fr: []
        last = exps[-1]
        if last.mv is None:
            evs = [e.ev for e in exps]
            if len(evs) == 1:
                e0 = evs[0]
                return lambda fr: [e0(fr)]
            return lambda fr: [ev(fr) for ev in evs]
        evs = [e.ev for e in exps[:-1]]
        lm = last.mv
        if not evs:
            return lm
        return lambda fr: [ev(fr) for ev in evs] + lm(fr)

    def expr(self, limit=0):
        k = self.tok.kind
        if k in ("not", "-", "#", "~"):
            self.advance()
            operand = self.expr(UNARY_PRI)
            e = self.unary(k, operand)
        else:
            e = self.simpleexp()
        while True:
            op = self.tok.kind
            pri = BINPRI.get(op)
            if pri is None or pri[0] <= limit:
                break
            self.advance()
            rhs = self.expr(pri[1])
            e = self.binary(op, e, rhs)
        return e

    def unary(self, op, e):
        ev = e.ev
        if op == "not":
            return Expr(lambda fr: (lambda v: v is None or v is False)(ev(fr)))
        if op == "-":
            if e.isconst and isnum(e.const):
                return const_expr(lua_unm(e.const))
            return Expr(lambda fr: lua_unm(ev(fr)))
        if op == "#":
            return Expr(lambda fr: lua_len(ev(fr)))
        return Expr(lambda fr: lua_bnot(ev(fr)))

    def binary(self, op, l, r):
        a, b = l.ev, r.ev
        if op == "and":
            def ev(fr):
                v = a(fr)
                if v is None or v is False:
                    return v
                return b(fr)
            return Expr(ev)
        if op == "or":
            def ev(fr):
                v = a(fr)
                if v is not None and v is not False:
                    return v
                return b(fr)
            return Expr(ev)
        if op == "+":
            def ev(fr):
                x, y = a(fr), b(fr)
                if type(x) is int and type(y) is int:
                    return wrap(x + y)
                return arith("+", x, y)
            return Expr(ev)
        if op == "-":
            def ev(fr):
                x, y = a(fr), b(fr)
                if type(x) is int and type(y) is int:
                    return wrap(x - y)
                return arith("-", x, y)
            return Expr(ev)
        if op in ("*", "/", "%", "//", "^"):
            return Expr(lambda fr: arith(op, a(fr), b(fr)))
        if op in ("&", "|", "~", "<<", ">>"):
            return Expr(lambda fr: bitop(op, a(fr), b(fr)))
        if op == "..":
            return Expr(lambda fr: concat(a(fr), b(fr)))
        if op == "==":
            return Expr(lambda fr: lua_eq(a(fr), b(fr)))
        if op == "~=":
            return Expr(lambda fr: not lua_eq(a(fr), b(fr)))
        if op == "<":
            return Expr(lambda fr: lua_lt(a(fr), b(fr)))
        if op == "<=":
            return Expr(lambda fr: lua_le(a(fr), b(fr)))
        if op == ">":
            def ev(fr):
                x, y = a(fr), b(fr)
                return lua_lt(y, x)
            return Expr(ev)
        if op == ">=":
            def ev(fr):
                x, y = a(fr), b(fr)
                return lua_le(y, x)
            return Expr(ev)
        raise AssertionError(op)

    def simpleexp(self):
        t = self.tok
        k = t.kind
        if k == "number":
            self.advance()
            return const_expr(t.value)
        if k == "string":
            self.advance()
            return const_expr(t.value)
        if k == "nil":
            self.advance()
            return const_expr(None)
        if k == "true":
            self.advance()
            return const_expr(True)
        if k == "false":
            self.advance()
            return const_expr(False)
        if k == "...":
            self.advance()
            if not self.fs.proto.vararg:
                self.error("cannot use '...' outside a vararg function")

            def mv(fr):
                return list(fr.va)

            def ev(fr):
                va = fr.va
                return va[0] if va else None
            return Expr(ev, mv, kind="vararg")
        if k == "{":
            return self.tablecons()
        if k == "function":
            self.advance()
            return self.funcbody(False, "anonymous")
        return self.suffixedexp()

    def primaryexp(self):
        t = self.tok
        if t.kind == "name":
            self.advance()
            return self.var_expr(t.value)
        if t.kind == "(":
            self.advance()
            e = self.expr()
            self.expect(")")
            ev = e.ev
            return Expr(ev)  # parenthesised: single value, not assignable
        self.error(f"unexpected symbol near '{t.value if t.value is not None else t.kind}'")

    def index_expr(self, obj, key):
        oe, ke = obj.ev, key.ev
        if key.isconst and type(key.const) is str:
            kc = key.const

            def ev(fr):
                o = oe(fr)
                if type(o) is LuaTable:
                    v = o.hash.get(kc)
                    if v is not None or o.meta is None:
                        return v
                return index(o, kc)
        else:
            def ev(fr):
                return index(oe(fr), ke(fr))
        return Expr(ev, kind="index", a=oe, b=ke)

    def suffixedexp(self):
        e = self.primaryexp()
        while True:
            k = self.tok.kind
            if k == ".":
                self.advance()
                e = self.index_expr(e, const_expr(self.name()))
            elif k == "[":
                self.advance()
                key = self.expr()
                self.expect("]")
                e = self.index_expr(e, key)
            elif k == ":":
                self.advance()
                mname = self.name()
                args = self.callargs()
                e = self.method_call(e, mname, args)
            elif k in ("(", "string", "{"):
                args = self.callargs()
                e = self.func_call(e, args)
            else:
                return e

    def callargs(self):
        t = self.tok
        if t.kind == "string":
            self.advance()
            return [const_expr(t.value)]
        if t.kind == "{":
            return [self.tablecons()]
        self.expect("(")
        if self.accept(")"):
            return []
        exps = self.explist()
        self.expect(")")
        return exps

    def func_call(self, fe, args):
        f = fe.ev
        margs = self.multi(args)

        def mv(fr):
            fn = f(fr)
            a = margs(fr)
            if type(fn) is LuaFunction:
                return invoke(fn, a)
            return call(fn, a)

        def ev(fr):
            r = mv(fr)
            return r[0] if r else None
        return Expr(ev, mv, kind="call")

    def method_call(self, oe, mname, args):
        o_ev = oe.ev
        margs = self.multi(args)

        def mv(fr):
            o = o_ev(fr)
            fn = index(o, mname)
            a = margs(fr)
            return call(fn, [o] + a)

        def ev(fr):
            r = mv(fr)
            return r[0] if r else None
        return Expr(ev, mv, kind="call")

    def tablecons(self):
        self.expect("{")
        items = []  # ('pos', expr) | ('key', kexpr, vexpr)
        while not self.check("}"):
            if self.check("["):
                self.advance()
                k = self.expr()
                self.expect("]")
                self.expect("=")
                items.append(("key", k.ev, self.expr().ev))
            elif self.check("name") and self.peek().kind == "=":
                k = self.advance().value
                self.advance()
                items.append(("key", (lambda fr, k=k: k), self.expr().ev))
            else:
                items.append(("pos", self.expr()))
            if not (self.accept(",") or self.accept(";")):
                break
        self.expect("}")
        npos = sum(1 for it in items if it[0] == "pos")
        last_multi = items and items[-1][0] == "pos" and items[-1][1].mv is not None
        plan = []
        for idx, it in enumerate(items):
            if it[0] == "pos":
                is_last = idx == len(items) - 1
                if is_last and last_multi:
                    plan.append(("multi", it[1].mv))
                else:
                    plan.append(("pos", it[1].ev))
            else:
                plan.append(("key", it[1], it[2]))

        def ev(fr):
            # Like Lua's SETLIST: positional values are buffered and stored in
            # batches of 50 (and at the end), after keyed fields seen so far.
            t = LuaTable()
            pending = []
            nextpos = [1]

            def flush():
                i = nextpos[0]
                for v in pending:
                    t.rawset(i, v)
                    i += 1
                nextpos[0] = i
                pending.clear()
            for item in plan:
                kind = item[0]
                if kind == "pos":
                    pending.append(item[1](fr))
                    if len(pending) == 50:
                        flush()
                elif kind == "key":
                    k = item[1](fr)
                    v = item[2](fr)
                    if k is None:
                        rt_error("table index is nil")
                    t.rawset(k, v)
                else:
                    pending.extend(item[1](fr))
            flush()
            return t
        return Expr(ev)


def make_block(stmts):
    if not stmts:
        return lambda fr: None
    if len(stmts) == 1:
        return stmts[0]
    stmts = tuple(stmts)

    def run(fr):
        for st in stmts:
            r = st(fr)
            if r is not None:
                return r
        return None
    return run


def make_numfor(e1, e2, e3, slot, body):
    def run(fr):
        v1 = e1(fr)
        v2 = e2(fr)
        v3 = e3(fr) if e3 is not None else 1
        for v, what in ((v1, "initial"), (v2, "limit"), (v3, "step")):
            if not isnum(v):
                rt_error(f"'for' {what} value must be a number")
        c = fr.c
        if type(v1) is int and type(v3) is int:
            if v3 == 0:
                rt_error("'for' step is zero")
            # integer loop; float limit is floored/ceiled
            if type(v2) is float:
                if v2 != v2:
                    return None
                if v3 > 0:
                    lim = math.floor(v2) if not math.isinf(v2) else (MAXI if v2 > 0 else MINI - 1)
                else:
                    lim = math.ceil(v2) if not math.isinf(v2) else (MINI if v2 < 0 else MAXI + 1)
                lim = max(min(lim, MAXI), MINI) if MINI <= lim <= MAXI else lim
            else:
                lim = v2
            i = v1
            if (v3 > 0 and i > lim) or (v3 < 0 and i < lim):
                return None
            count = (lim - i) // v3
            for _ in range(count + 1):
                c[slot] = [i]
                r = body(fr)
                if r is not None:
                    if r is BREAK:
                        return None
                    return r
                i += v3
            return None
        i, lim, step = float(v1), float(v2), float(v3)
        if step == 0:
            rt_error("'for' step is zero")
        while (step > 0 and i <= lim) or (step < 0 and i >= lim):
            c[slot] = [i]
            r = body(fr)
            if r is not None:
                if r is BREAK:
                    return None
                return r
            i += step
        return None
    return run


def make_genfor(init, slots, body):
    nv = len(slots)

    def run(fr):
        vals = init(fr)
        f = vals[0] if vals else None
        s = vals[1] if len(vals) > 1 else None
        ctl = vals[2] if len(vals) > 2 else None
        c = fr.c
        while True:
            if type(f) is LuaFunction:
                rs = invoke(f, [s, ctl])
            else:
                rs = call(f, [s, ctl])
            v0 = rs[0] if rs else None
            if v0 is None:
                return None
            ctl = v0
            nr = len(rs)
            for i in range(nv):
                c[slots[i]] = [rs[i] if i < nr else None]
            r = body(fr)
            if r is not None:
                if r is BREAK:
                    return None
                return r
    return run


# =============================================================== standard library

OUT = []


def out_write(s):
    OUT.append(s)
    if len(OUT) > 512:
        flush_out()


def flush_out():
    if OUT:
        sys.stdout.buffer.write("".join(OUT).encode("latin-1"))
        OUT.clear()
    sys.stdout.buffer.flush()


def arg(args, i):
    return args[i] if i < len(args) else None


def argerror(i, fname, msg):
    rt_error(f"bad argument #{i + 1} to '{fname}' ({msg})")


def check_table(args, i, fname):
    v = arg(args, i)
    if type(v) is not LuaTable:
        argerror(i, fname, f"table expected, got {typename_for_arg(args, i)}")
    return v


def typename_for_arg(args, i):
    return "no value" if i >= len(args) else ltype(args[i])


def check_int(args, i, fname, default=None):
    v = arg(args, i)
    if v is None and default is not None:
        return default
    t = type(v)
    if t is int:
        return v
    if t is float:
        iv = toint_exact(v)
        if iv is None:
            argerror(i, fname, "number has no integer representation")
        return iv
    if t is str:
        n = str2number(v)
        if n is not None:
            iv = toint_exact(n)
            if iv is None:
                argerror(i, fname, "number has no integer representation")
            return iv
    argerror(i, fname, f"number expected, got {typename_for_arg(args, i)}")


def check_num(args, i, fname):
    v = arg(args, i)
    t = type(v)
    if t is int or t is float:
        return v
    if t is str:
        n = str2number(v)
        if n is not None:
            return n
    argerror(i, fname, f"number expected, got {typename_for_arg(args, i)}")


def check_str(args, i, fname, default=None):
    v = arg(args, i)
    if v is None and default is not None:
        return default
    t = type(v)
    if t is str:
        return v
    if t is int or t is float:
        return num2str(v)
    argerror(i, fname, f"string expected, got {typename_for_arg(args, i)}")


def make_lib(G):
    def reg(table, name, fn):
        table.rawset(name, Builtin(fn, name))

    # ---------------- basic
    def l_print(args):
        out_write("\t".join(tostr(a) for a in args) + "\n")
        return []

    def l_type(args):
        if not args:
            argerror(0, "type", "value expected")
        return [ltype(args[0])]

    def l_tostring(args):
        return [tostr(arg(args, 0))]

    def l_tonumber(args):
        v = arg(args, 0)
        base = arg(args, 1)
        if base is None:
            if isnum(v):
                return [v]
            if type(v) is str:
                return [str2number(v)]
            if not args:
                argerror(0, "tonumber", "value expected")
            return [None]
        b = check_int(args, 1, "tonumber")
        s = v if type(v) is str else None
        if s is None:
            argerror(0, "tonumber", f"string expected, got {ltype(v)}")
        s = s.strip(LUA_SPACE).lower()
        neg = False
        if s.startswith("-"):
            neg, s = True, s[1:]
        if not s:
            return [None]
        n = 0
        for ch in s:
            if ch.isdigit():
                d = ord(ch) - 48
            elif "a" <= ch <= "z":
                d = ord(ch) - 87
            else:
                return [None]
            if d >= b:
                return [None]
            n = n * b + d
        return [wrap(-n if neg else n)]

    def l_ipairs(args):
        t = arg(args, 0)
        if t is None:
            argerror(0, "ipairs", "table expected, got no value")

        def it(a):
            i = a[1] + 1
            v = index(a[0], i)
            if v is None:
                return [None]
            return [i, v]
        f = Builtin(it, "ipairs_iter")
        return [f, t, 0]

    def l_next(args):
        t = check_table(args, 0, "next")
        k, v = t.next(arg(args, 1))
        if k is None:
            return [None]
        return [k, v]

    nextf = Builtin(l_next, "next")

    def l_pairs(args):
        t = arg(args, 0)
        h = metamethod(t, "__pairs")
        if h is not None:
            r = call(h, [t])
            return (r + [None, None, None])[:3]
        check_table(args, 0, "pairs")
        return [nextf, t, None]

    def l_select(args):
        n = arg(args, 0)
        if n == "#":
            return [len(args) - 1]
        i = check_int(args, 0, "select")
        if i < 0:
            i = len(args) - 1 + i
            if i < 0:
                argerror(0, "select", "index out of range")
            return list(args[1 + i:])
        if i == 0:
            argerror(0, "select", "index out of range")
        return list(args[i:])

    def l_rawget(args):
        return [check_table(args, 0, "rawget").rawget(arg(args, 1))]

    def l_rawset(args):
        t = check_table(args, 0, "rawset")
        t.rawset(arg(args, 1), arg(args, 2))
        return [t]

    def l_rawequal(args):
        a, b = arg(args, 0), arg(args, 1)
        if a is b:
            return [True]
        ta, tb = type(a), type(b)
        if ta is bool or tb is bool:
            return [ta is tb and a == b]
        if isnum(a) and isnum(b):
            return [a == b]
        if ta is str and tb is str:
            return [a == b]
        return [False]

    def l_rawlen(args):
        v = arg(args, 0)
        if type(v) is LuaTable:
            return [v.length()]
        if type(v) is str:
            return [len(v)]
        argerror(0, "rawlen", "table or string expected")

    def l_setmetatable(args):
        t = check_table(args, 0, "setmetatable")
        mt = arg(args, 1)
        if mt is not None and type(mt) is not LuaTable:
            argerror(1, "setmetatable", "nil or table expected")
        if t.meta is not None and t.meta.hash.get("__metatable") is not None:
            rt_error("cannot change a protected metatable")
        t.meta = mt
        return [t]

    def l_getmetatable(args):
        mt = getmeta(arg(args, 0))
        if mt is None:
            return [None]
        protected = mt.hash.get("__metatable")
        if protected is not None:
            return [protected]
        return [mt]

    def l_assert(args):
        if not args:
            argerror(0, "assert", "value expected")
        if truthy(args[0]):
            return list(args)
        if len(args) > 1:
            raise LuaError(args[1])
        rt_error("assertion failed!")

    def l_error(args):
        v = arg(args, 0)
        level = arg(args, 1)
        if type(v) is str and level != 0:
            v = "input:?: " + v if False else v
        raise LuaError(v)

    def l_pcall(args):
        if not args:
            argerror(0, "pcall", "value expected")
        try:
            return [True] + list(call(args[0], list(args[1:])))
        except LuaError as e:
            return [False, e.value]
        except RecursionError:
            return [False, "stack overflow"]

    for name, fn in [("print", l_print), ("type", l_type), ("tostring", l_tostring), ("tonumber", l_tonumber),
                     ("ipairs", l_ipairs), ("pairs", l_pairs), ("select", l_select),
                     ("rawget", l_rawget), ("rawset", l_rawset), ("rawequal", l_rawequal), ("rawlen", l_rawlen),
                     ("setmetatable", l_setmetatable), ("getmetatable", l_getmetatable), ("assert", l_assert),
                     ("error", l_error), ("pcall", l_pcall)]:
        reg(G, name, fn)
    G.rawset("next", nextf)
    G.rawset("_G", G)
    G.rawset("_VERSION", "Lua 5.4")

    # ---------------- string
    S = LuaTable()
    G.rawset("string", S)
    STRING_META.rawset("__index", S)

    def posrelat_start(pos, ln):
        if pos > 0:
            return pos
        if pos == 0:
            return 1
        if pos < -ln:
            return 1
        return ln + pos + 1

    def getendpos(pos, ln):
        if pos > ln:
            return ln
        if pos >= 0:
            return pos
        if pos < -ln:
            return 0
        return ln + pos + 1

    def s_len(args):
        return [len(check_str(args, 0, "len"))]

    def s_sub(args):
        s = check_str(args, 0, "sub")
        ln = len(s)
        i = posrelat_start(check_int(args, 1, "sub", 1), ln)
        j = getendpos(check_int(args, 2, "sub", -1), ln)
        if i > j:
            return [""]
        return [s[i - 1:j]]

    def s_upper(args):
        s = check_str(args, 0, "upper")
        return ["".join(chr(ord(c) - 32) if "a" <= c <= "z" else c for c in s)]

    def s_lower(args):
        s = check_str(args, 0, "lower")
        return ["".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)]

    def s_rep(args):
        s = check_str(args, 0, "rep")
        n = check_int(args, 1, "rep")
        sep = check_str(args, 2, "rep", "")
        if n <= 0:
            return [""]
        return [sep.join([s] * n)]

    def s_reverse(args):
        return [check_str(args, 0, "reverse")[::-1]]

    def s_byte(args):
        s = check_str(args, 0, "byte")
        ln = len(s)
        pi = posrelat_start(check_int(args, 1, "byte", 1), ln)
        pe = getendpos(check_int(args, 2, "byte", pi), ln)
        if pi > pe:
            return []
        return [ord(c) for c in s[pi - 1:pe]]

    def s_char(args):
        out = []
        for i in range(len(args)):
            c = check_int(args, i, "char")
            if not 0 <= c <= 255:
                argerror(i, "char", "value out of range")
            out.append(chr(c))
        return ["".join(out)]

    # ---- patterns (port of lstrlib.c)
    CAP_UNF, CAP_POS = -1, -2
    SPECIALS = set("^$*+?.([%-")

    def class_match(c, cl):
        o = ord(c)
        lo = cl.lower()
        if lo == "a":
            r = ("a" <= c <= "z") or ("A" <= c <= "Z")
        elif lo == "c":
            r = o < 32 or o == 127
        elif lo == "d":
            r = "0" <= c <= "9"
        elif lo == "g":
            r = 33 <= o <= 126
        elif lo == "l":
            r = "a" <= c <= "z"
        elif lo == "p":
            r = 33 <= o <= 126 and not (c.isalnum() and o < 128)
        elif lo == "s":
            r = c in " \t\n\r\f\v"
        elif lo == "u":
            r = "A" <= c <= "Z"
        elif lo == "w":
            r = ("a" <= c <= "z") or ("A" <= c <= "Z") or ("0" <= c <= "9")
        elif lo == "x":
            r = ("0" <= c <= "9") or ("a" <= c <= "f") or ("A" <= c <= "F")
        else:
            return cl == c
        if cl.isupper():
            return not r
        return r

    class MS:
        __slots__ = ("src", "pat", "cap")

        def __init__(self, src, pat):
            self.src = src
            self.pat = pat
            self.cap = []

    def class_end(ms, p):
        pat = ms.pat
        pl = len(pat)
        c = pat[p]
        p += 1
        if c == "%":
            if p >= pl:
                rt_error("malformed pattern (ends with '%')")
            return p + 1
        if c == "[":
            if p < pl and pat[p] == "^":
                p += 1
            while True:
                if p >= pl:
                    rt_error("malformed pattern (missing ']')")
                cc = pat[p]
                p += 1
                if cc == "%" and p < pl:
                    p += 1
                if p < pl and pat[p] == "]":
                    break
                if p >= pl:
                    rt_error("malformed pattern (missing ']')")
            return p + 1
        return p

    def bracket_match(ms, c, p, ec):
        pat = ms.pat
        sig = True
        if pat[p + 1] == "^":
            sig = False
            p += 1
        p += 1
        while p < ec:
            if pat[p] == "%":
                p += 1
                if class_match(c, pat[p]):
                    return sig
                p += 1
            elif p + 2 < ec and pat[p + 1] == "-":
                if pat[p] <= c <= pat[p + 2]:
                    return sig
                p += 3
            else:
                if pat[p] == c:
                    return sig
                p += 1
        return not sig

    def single_match(ms, s, p, ep):
        if s >= len(ms.src):
            return False
        c = ms.src[s]
        pc = ms.pat[p]
        if pc == ".":
            return True
        if pc == "%":
            return class_match(c, ms.pat[p + 1])
        if pc == "[":
            return bracket_match(ms, c, p, ep - 1)
        return pc == c

    def do_match(ms, s, p):
        pat = ms.pat
        pl = len(pat)
        src = ms.src
        while True:
            if p == pl:
                return s
            c = pat[p]
            if c == "(":
                if p + 1 < pl and pat[p + 1] == ")":
                    ms.cap.append([s, CAP_POS])
                    r = do_match(ms, s, p + 2)
                    if r is None:
                        ms.cap.pop()
                    return r
                ms.cap.append([s, CAP_UNF])
                r = do_match(ms, s, p + 1)
                if r is None:
                    ms.cap.pop()
                return r
            if c == ")":
                l = -1
                for idx in range(len(ms.cap) - 1, -1, -1):
                    if ms.cap[idx][1] == CAP_UNF:
                        l = idx
                        break
                if l < 0:
                    rt_error("invalid pattern capture")
                ms.cap[l][1] = s - ms.cap[l][0]
                r = do_match(ms, s, p + 1)
                if r is None:
                    ms.cap[l][1] = CAP_UNF
                return r
            if c == "$" and p + 1 == pl:
                return s if s == len(src) else None
            if c == "%" and p + 1 < pl:
                nc = pat[p + 1]
                if nc == "b":
                    if p + 3 >= pl:
                        rt_error("malformed pattern (missing arguments to '%b')")
                    if s >= len(src) or src[s] != pat[p + 2]:
                        return None
                    b, e = pat[p + 2], pat[p + 3]
                    cont = 1
                    i = s + 1
                    found = None
                    while i < len(src):
                        ch = src[i]
                        if ch == e:
                            cont -= 1
                            if cont == 0:
                                found = i + 1
                                break
                        elif ch == b:
                            cont += 1
                        i += 1
                    if found is None:
                        return None
                    s = found
                    p += 4
                    continue
                if nc == "f":
                    p += 2
                    if p >= pl or pat[p] != "[":
                        rt_error("missing '[' after '%f' in pattern")
                    ep = class_end(ms, p)
                    prev = src[s - 1] if s > 0 else "\0"
                    cur = src[s] if s < len(src) else "\0"
                    if not bracket_match(ms, prev, p, ep - 1) and bracket_match(ms, cur, p, ep - 1):
                        p = ep
                        continue
                    return None
                if nc.isdigit():
                    l = ord(nc) - ord("1")
                    if l < 0 or l >= len(ms.cap) or ms.cap[l][1] == CAP_UNF:
                        rt_error(f"invalid capture index %{l + 1}")
                    st, ln = ms.cap[l]
                    cap = src[st:st + ln]
                    if src.startswith(cap, s):
                        s += len(cap)
                        p += 2
                        continue
                    return None
            ep = class_end(ms, p)
            epc = pat[ep] if ep < pl else ""
            if not single_match(ms, s, p, ep):
                if epc in ("*", "?", "-"):
                    p = ep + 1
                    continue
                return None
            if epc == "?":
                r = do_match(ms, s + 1, ep + 1)
                if r is not None:
                    return r
                p = ep + 1
                continue
            if epc == "+" or epc == "*":
                i = 1 if epc == "+" else 0
                base = s if epc == "*" else s + 1
                i = 0
                while single_match(ms, base + i, p, ep):
                    i += 1
                while i >= 0:
                    r = do_match(ms, base + i, ep + 1)
                    if r is not None:
                        return r
                    i -= 1
                return None
            if epc == "-":
                while True:
                    r = do_match(ms, s, ep + 1)
                    if r is not None:
                        return r
                    if single_match(ms, s, p, ep):
                        s += 1
                    else:
                        return None
            s += 1
            p = ep

    def get_capture(ms, i, s, e):
        if i >= len(ms.cap):
            if i == 0:
                return ms.src[s:e]
            rt_error(f"invalid capture index %{i + 1}")
        st, ln = ms.cap[i]
        if ln == CAP_UNF:
            rt_error("unfinished capture")
        if ln == CAP_POS:
            return st + 1
        return ms.src[st:st + ln]

    def push_captures(ms, s, e, whole):
        n = len(ms.cap) if (ms.cap or not whole) else 1
        return [get_capture(ms, i, s, e) for i in range(n)]

    def str_find_aux(args, find):
        fname = "find" if find else "match"
        s = check_str(args, 0, fname)
        p = check_str(args, 1, fname)
        ls = len(s)
        init = posrelat_start(check_int(args, 2, fname, 1), ls)
        if init > ls + 1:
            return [None]
        if find and (truthy(arg(args, 3)) or not any(ch in SPECIALS for ch in p)):
            idx = s.find(p, init - 1)
            if idx < 0:
                return [None]
            return [idx + 1, idx + len(p)]
        anchor = p.startswith("^")
        pstart = 1 if anchor else 0
        s1 = init - 1
        while True:
            ms = MS(s, p)
            e = do_match(ms, s1, pstart)
            if e is not None:
                if find:
                    return [s1 + 1, e] + push_captures(ms, None, 0, False)
                return push_captures(ms, s1, e, True)
            s1 += 1
            if anchor or s1 > ls:
                return [None]

    def s_find(args):
        return str_find_aux(args, True)

    def s_match(args):
        return str_find_aux(args, False)

    def s_gmatch(args):
        s = check_str(args, 0, "gmatch")
        p = check_str(args, 1, "gmatch")
        ls = len(s)
        init = posrelat_start(check_int(args, 2, "gmatch", 1), ls)
        state = {"src": init - 1 if init <= ls + 1 else ls + 1, "last": None}

        def it(_):
            src = state["src"]
            while src <= ls:
                ms = MS(s, p)
                e = do_match(ms, src, 0)
                if e is not None and e != state["last"]:
                    state["src"] = state["last"] = e
                    return push_captures(ms, src, e, True)
                src += 1
            state["src"] = src
            return []
        return [Builtin(it, "gmatch_iter")]

    def s_gsub(args):
        src = check_str(args, 0, "gsub")
        p = check_str(args, 1, "gsub")
        repl = arg(args, 2)
        tr = ltype(repl)
        if tr not in ("number", "string", "table", "function"):
            argerror(2, "gsub", f"string/function/table expected, got {typename_for_arg(args, 2)}")
        ls = len(src)
        max_s = check_int(args, 3, "gsub", ls + 1) if arg(args, 3) is not None else ls + 1
        anchor = p.startswith("^")
        pstart = 1 if anchor else 0
        out = []
        s = 0
        n = 0
        last = None
        if tr == "number":
            repl = num2str(repl)
            tr = "string"
        while n < max_s:
            ms = MS(src, p)
            e = do_match(ms, s, pstart)
            if e is not None and e != last:
                n += 1
                whole = src[s:e]
                if tr == "string":
                    i = 0
                    buf = []
                    while i < len(repl):
                        ch = repl[i]
                        if ch == "%":
                            i += 1
                            d = repl[i] if i < len(repl) else ""
                            if d == "%":
                                buf.append("%")
                            elif d.isdigit():
                                if d == "0":
                                    buf.append(whole)
                                else:
                                    v = get_capture(ms, int(d) - 1, s, e)
                                    buf.append(v if type(v) is str else num2str(v))
                            else:
                                rt_error("invalid use of '%' in replacement string")
                        else:
                            buf.append(ch)
                        i += 1
                    out.append("".join(buf))
                else:
                    caps = push_captures(ms, s, e, True)
                    if tr == "table":
                        v = index(repl, caps[0])
                    else:
                        v = first(call(repl, caps))
                    if v is None or v is False:
                        out.append(whole)
                    elif type(v) is str:
                        out.append(v)
                    elif isnum(v):
                        out.append(num2str(v))
                    else:
                        rt_error(f"invalid replacement value (a {ltype(v)})")
                s = last = e
            elif s < ls:
                out.append(src[s])
                s += 1
            else:
                break
            if anchor:
                break
        out.append(src[s:])
        return ["".join(out), n]

    # ---- format
    _RE_FMT = re.compile(r"%([-+ #0]*)(\d*)(?:\.(\d*))?([diouxXeEfFgGqsaAc%])")

    def fmt_q(v):
        if type(v) is str:
            buf = ['"']
            for i, ch in enumerate(v):
                if ch == '"':
                    buf.append('\\"')
                elif ch == "\\":
                    buf.append("\\\\")
                elif ch == "\n":
                    buf.append("\\\n")
                elif ch == "\r":
                    buf.append("\\r")
                elif ch == "\0":
                    nxt = v[i + 1] if i + 1 < len(v) else ""
                    buf.append("\\000" if nxt.isdigit() else "\\0")
                elif ord(ch) < 32 or ord(ch) == 127:
                    nxt = v[i + 1] if i + 1 < len(v) else ""
                    buf.append(f"\\{ord(ch):03d}" if nxt.isdigit() else f"\\{ord(ch)}")
                else:
                    buf.append(ch)
            buf.append('"')
            return "".join(buf)
        if type(v) is int:
            return str(v)
        if type(v) is float:
            if v == math.inf:
                return "1e9999"
            if v == -math.inf:
                return "-1e9999"
            if v != v:
                return "(0/0)"
            if v.is_integer():
                return "%dE0" % int(v) if False else hexfloat(v)
            return hexfloat(v)
        return tostr(v)

    def hexfloat(x):
        if x == 0:
            return "-0x0p+0" if math.copysign(1, x) < 0 else "0x0p+0"
        h = float.hex(x)  # e.g. 0x1.8000000000000p+1
        sign = ""
        if h.startswith("-"):
            sign, h = "-", h[1:]
        mant, exp = h[2:].split("p")
        if "." in mant:
            ip, fp = mant.split(".")
            fp = fp.rstrip("0")
            mant = ip + ("." + fp if fp else "")
        e = int(exp)
        return f"{sign}0x{mant}p{'+' if e >= 0 else '-'}{abs(e)}"

    def s_format(args):
        fmt = check_str(args, 0, "format")
        out = []
        ai = 1
        pos = 0
        while True:
            j = fmt.find("%", pos)
            if j < 0:
                out.append(fmt[pos:])
                break
            out.append(fmt[pos:j])
            m = _RE_FMT.match(fmt, j)
            if not m:
                rt_error(f"invalid conversion '{fmt[j:j + 2]}' to 'format'")
            flags, width, prec, conv = m.groups()
            pos = m.end()
            if conv == "%":
                out.append("%")
                continue
            if ai >= len(args):
                argerror(ai, "format", "no value")
            spec = "%" + flags + width + ("." + prec if prec is not None else "")
            v = args[ai]
            if conv in "di":
                iv = check_int(args, ai, "format")
                out.append((spec + "d") % iv)
            elif conv in "xXo":
                iv = check_int(args, ai, "format")
                if iv < 0:
                    iv += 1 << 64
                if conv == "o" and "#" in flags:
                    body = ("%" + flags.replace("#", "") + ("." + prec if prec is not None else "") + "o") % iv
                    if not body.lstrip(" ").startswith("0"):
                        body = "0" + body.lstrip(" ") if not body.startswith(" ") else body
                    out.append(("%" + flags.replace("#", "").replace("0", "") + width + "s") % body)
                else:
                    out.append((spec + conv) % iv)
            elif conv == "c":
                out.append((spec + "c") % chr(check_int(args, ai, "format")))
            elif conv in "eEfFgG":
                out.append((spec + conv) % float(check_num(args, ai, "format")))
            elif conv in "aA":
                s = hexfloat(float(check_num(args, ai, "format")))
                if conv == "A":
                    s = s.upper()
                out.append(("%" + flags + width + "s") % s)
            elif conv == "q":
                out.append(fmt_q(v))
            elif conv == "s":
                out.append((spec + "s") % tostr(v))
            else:
                rt_error(f"invalid conversion '%{conv}' to 'format'")
            ai += 1
        return ["".join(out)]

    for name, fn in [("len", s_len), ("sub", s_sub), ("upper", s_upper), ("lower", s_lower), ("rep", s_rep),
                     ("reverse", s_reverse), ("byte", s_byte), ("char", s_char), ("find", s_find),
                     ("match", s_match), ("gmatch", s_gmatch), ("gsub", s_gsub), ("format", s_format)]:
        reg(S, name, fn)

    # ---------------- table
    T = LuaTable()
    G.rawset("table", T)

    def t_insert(args):
        t = check_table(args, 0, "insert")
        n = lua_len(t)
        if len(args) == 2:
            setindex(t, n + 1, args[1])
            return []
        if len(args) != 3:
            rt_error("wrong number of arguments to 'insert'")
        pos = check_int(args, 1, "insert")
        if pos < 1 or pos > n + 1:
            argerror(1, "insert", "position out of bounds")
        for i in range(n, pos - 1, -1):
            setindex(t, i + 1, index(t, i))
        setindex(t, pos, args[2])
        return []

    def t_remove(args):
        t = check_table(args, 0, "remove")
        n = lua_len(t)
        if len(args) < 2:
            pos = n
        else:
            pos = check_int(args, 1, "remove")
            if n + 1 == pos:
                v = index(t, pos)
                setindex(t, pos, None)
                return [v]
            if n == 0 and pos in (0, n):
                pass
            elif pos < 1 or pos > n + 1:
                argerror(1, "remove", "position out of bounds")
        if n == 0 and len(args) < 2:
            return [None]
        v = index(t, pos)
        for i in range(pos, n):
            setindex(t, i, index(t, i + 1))
        if pos <= n:
            setindex(t, n, None)
        return [v]

    def t_concat(args):
        t = check_table(args, 0, "concat")
        sep = check_str(args, 1, "concat", "")
        i = check_int(args, 2, "concat", 1)
        j = check_int(args, 3, "concat", None) if arg(args, 3) is not None else lua_len(t)
        parts = []
        for k in range(i, j + 1):
            v = index(t, k)
            if type(v) is str:
                parts.append(v)
            elif isnum(v):
                parts.append(num2str(v))
            else:
                rt_error(f"invalid value (at index {k}) in table for 'concat'")
        return [sep.join(parts)]

    def t_unpack(args):
        t = arg(args, 0)
        i = check_int(args, 1, "unpack", 1)
        j = check_int(args, 2, "unpack", None) if arg(args, 2) is not None else lua_len(t)
        if i > j:
            return []
        return [index(t, k) for k in range(i, j + 1)]

    def t_pack(args):
        t = LuaTable()
        for i, v in enumerate(args, start=1):
            t.rawset(i, v)
        t.rawset("n", len(args))
        return [t]

    def t_sort(args):
        t = check_table(args, 0, "sort")
        n = lua_len(t)
        cmp = arg(args, 1)
        if cmp is not None and ltype(cmp) != "function":
            argerror(1, "sort", "function expected")
        items = [index(t, i) for i in range(1, n + 1)]
        if cmp is None:
            def less(a, b):
                return lua_lt(a, b)
        else:
            def less(a, b):
                return truthy(first(call(cmp, [a, b])))

        def compare(a, b):
            if less(a, b):
                return -1
            if less(b, a):
                return 1
            return 0
        items.sort(key=cmp_to_key(compare))
        for i, v in enumerate(items, start=1):
            setindex(t, i, v)
        return []

    for name, fn in [("insert", t_insert), ("remove", t_remove), ("concat", t_concat), ("unpack", t_unpack),
                     ("pack", t_pack), ("sort", t_sort)]:
        reg(T, name, fn)

    # ---------------- math
    M = LuaTable()
    G.rawset("math", M)

    def float_to_int_result(d):
        if d.is_integer() and -9.223372036854776e18 <= d < 9.223372036854776e18:
            return int(d)
        return d

    def m_floor(args):
        v = check_num(args, 0, "floor")
        if type(v) is int:
            return [v]
        if math.isinf(v) or v != v:
            return [v]
        return [float_to_int_result(float(math.floor(v)))]

    def m_ceil(args):
        v = check_num(args, 0, "ceil")
        if type(v) is int:
            return [v]
        if math.isinf(v) or v != v:
            return [v]
        return [float_to_int_result(float(math.ceil(v)))]

    def m_abs(args):
        v = check_num(args, 0, "abs")
        if type(v) is int:
            return [wrap(abs(v))]
        return [abs(v)]

    def m_max(args):
        best = check_num(args, 0, "max")
        for i in range(1, len(args)):
            v = check_num(args, i, "max")
            if lua_lt(best, v):
                best = v
        return [best]

    def m_min(args):
        best = check_num(args, 0, "min")
        for i in range(1, len(args)):
            v = check_num(args, i, "min")
            if lua_lt(v, best):
                best = v
        return [best]

    def m_fmod(args):
        a = check_num(args, 0, "fmod")
        b = check_num(args, 1, "fmod")
        if type(a) is int and type(b) is int:
            if b == 0:
                argerror(1, "fmod", "zero")
            if b == -1:
                return [0]
            r = abs(a) % abs(b)
            return [-r if a < 0 else r]
        try:
            return [math.fmod(float(a), float(b))]
        except ValueError:
            return [math.nan]

    def m_modf(args):
        v = check_num(args, 0, "modf")
        if type(v) is int:
            return [v, 0.0]
        if math.isinf(v):
            return [v, 0.0]
        if v != v:
            return [v, v]
        ip = float(math.floor(v)) if v >= 0 else float(math.ceil(v))
        return [float_to_int_result(ip), 0.0 if v == ip else v - ip]

    def m_sqrt(args):
        v = float(check_num(args, 0, "sqrt"))
        return [math.sqrt(v) if v >= 0 else math.nan]

    def m_exp(args):
        try:
            return [math.exp(float(check_num(args, 0, "exp")))]
        except OverflowError:
            return [math.inf]

    def m_log(args):
        x = float(check_num(args, 0, "log"))
        b = arg(args, 1)

        def ln(v):
            if v == 0:
                return -math.inf
            if v < 0:
                return math.nan
            return math.log(v)
        if b is None:
            return [ln(x)]
        b = float(check_num(args, 1, "log"))
        if b == 2.0:
            return [math.log2(x) if x > 0 else ln(x)]
        if b == 10.0:
            return [math.log10(x) if x > 0 else ln(x)]
        return [ln(x) / ln(b)]

    def m_sin(args):
        return [math.sin(float(check_num(args, 0, "sin")))]

    def m_cos(args):
        return [math.cos(float(check_num(args, 0, "cos")))]

    def m_tan(args):
        return [math.tan(float(check_num(args, 0, "tan")))]

    def m_tointeger(args):
        v = arg(args, 0)
        if type(v) is int:
            return [v]
        if type(v) is float:
            return [toint_exact(v)]
        if type(v) is str:
            n = str2number(v)
            if n is not None:
                return [toint_exact(n) if type(n) is float else n]
        return [None]

    def m_type(args):
        if not args:
            argerror(0, "type", "value expected")
        v = args[0]
        if type(v) is int:
            return ["integer"]
        if type(v) is float:
            return ["float"]
        return [None]

    def m_ult(args):
        a = check_int(args, 0, "ult")
        b = check_int(args, 1, "ult")
        return [(a & 0xFFFFFFFFFFFFFFFF) < (b & 0xFFFFFFFFFFFFFFFF)]

    for name, fn in [("floor", m_floor), ("ceil", m_ceil), ("abs", m_abs), ("max", m_max), ("min", m_min),
                     ("fmod", m_fmod), ("modf", m_modf), ("sqrt", m_sqrt), ("exp", m_exp), ("log", m_log),
                     ("sin", m_sin), ("cos", m_cos), ("tan", m_tan), ("tointeger", m_tointeger),
                     ("type", m_type), ("ult", m_ult)]:
        reg(M, name, fn)
    M.rawset("pi", math.pi)
    M.rawset("huge", math.inf)
    M.rawset("maxinteger", MAXI)
    M.rawset("mininteger", MINI)

    # ---------------- io
    IO = LuaTable()
    G.rawset("io", IO)

    def io_write(args):
        for i in range(len(args)):
            v = args[i]
            if type(v) is float:
                out_write("%.14g" % v if not (math.isinf(v) or v != v) else fmt_float(v))
            else:
                out_write(check_str(args, i, "write"))
        return []
    reg(IO, "write", io_write)

    # ---------------- coroutine
    C = LuaTable()
    G.rawset("coroutine", C)
    state = {"current": MAIN}

    def co_create(args):
        f = arg(args, 0)
        if ltype(f) != "function":
            argerror(0, "create", "function expected")
        return [Coroutine(f)]

    def resume(co, vals):
        if co.status == "dead":
            return [False, "cannot resume dead coroutine"]
        if co.status != "suspended":
            return [False, "cannot resume non-suspended coroutine"]
        prev = state["current"]
        prev.status = "normal"
        co.status = "running"
        state["current"] = co
        co.tin = list(vals)
        if co.thread is None:
            def body():
                try:
                    res = call(co.fn, co.tin)
                    co.tout = ("return", list(res))
                except LuaError as e:
                    co.tout = ("error", e.value)
                except RecursionError:
                    co.tout = ("error", "stack overflow")
                except BaseException as e:  # noqa: BLE001
                    co.tout = ("error", f"internal error: {e!r}")
                co.sem_out.release()
            co.thread = threading.Thread(target=body, daemon=True)
            co.thread.start()
        else:
            co.sem_in.release()
        co.sem_out.acquire()
        state["current"] = prev
        prev.status = "running"
        kind, v = co.tout
        if kind == "yield":
            co.status = "suspended"
            return [True] + v
        co.status = "dead"
        if kind == "return":
            return [True] + v
        return [False, v]

    def co_resume(args):
        co = arg(args, 0)
        if type(co) is not Coroutine:
            argerror(0, "resume", "coroutine expected")
        return resume(co, args[1:])

    def co_yield(args):
        co = state["current"]
        if co.is_main:
            rt_error("attempt to yield from outside a coroutine")
        co.tout = ("yield", list(args))
        co.sem_out.release()
        co.sem_in.acquire()
        return co.tin

    def co_status(args):
        co = arg(args, 0)
        if type(co) is not Coroutine:
            argerror(0, "status", "coroutine expected")
        return [co.status]

    def co_wrap(args):
        co = co_create(args)[0]

        def w(a):
            r = resume(co, a)
            if r[0]:
                return r[1:]
            raise LuaError(r[1])
        return [Builtin(w, "wrap")]

    def co_isyieldable(args):
        return [not state["current"].is_main]

    def co_running(args):
        cur = state["current"]
        return [cur, cur.is_main]

    for name, fn in [("create", co_create), ("resume", co_resume), ("yield", co_yield), ("status", co_status),
                     ("wrap", co_wrap), ("isyieldable", co_isyieldable), ("running", co_running)]:
        reg(C, name, fn)


MAIN = Coroutine(None, is_main=True)


def run_file(path):
    with open(path, "rb") as f:
        src = f.read().decode("latin-1")
    if src.startswith("#"):
        src = "--" + src
    chunk = path.rsplit("/", 1)[-1]
    G = LuaTable()
    make_lib(G)
    toks = lex(src, chunk)
    fn = Parser(toks, chunk, G).main_chunk()
    call(fn, [])


def main():
    if len(sys.argv) != 2:
        sys.stderr.write("usage: lua.py SCRIPT.lua\n")
        return 1
    result = {"code": 0}

    def target():
        try:
            run_file(sys.argv[1])
        except LuaError as e:
            flush_out()
            v = e.value
            sys.stderr.write(f"lua: {tostr(v) if type(v) in (str, int, float) else '(error object is a ' + ltype(v) + ' value)'}\n")
            result["code"] = 1
        except RecursionError:
            flush_out()
            sys.stderr.write("lua: stack overflow\n")
            result["code"] = 1
        finally:
            flush_out()

    t = threading.Thread(target=target)
    t.start()
    t.join()
    sys.stdout.flush()
    return result["code"]


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    import os
    os._exit(code)
