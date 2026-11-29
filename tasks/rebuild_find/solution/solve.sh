#!/bin/bash
# Oracle: install the reference reimplementation (same as solution/myfind.py).
set -euo pipefail

cat > /app/myfind.py <<'PYEOF'
#!/usr/bin/env python3
"""A reimplementation of the GNU find 4.9.0 subset described in instruction.md."""

import errno
import os
import re
import stat
import subprocess
import sys
import time

OUT = sys.stdout.buffer
STATUS = [0]
UNITS = {"c": 1, "w": 2, "b": 512, "k": 1024, "M": 1024 ** 2, "G": 1024 ** 3}


def warn(msg):
    sys.stderr.write(f"find: {msg}\n")


def fail(msg):
    warn(msg)
    STATUS[0] = 1


def die(msg):
    warn(msg)
    sys.exit(1)


def q(path):
    return "‘" + os.fsdecode(path) + "’"


class Quit(Exception):
    pass


# --------------------------------------------------------------------------- globs
CLASSES = {
    "alpha": str.isalpha, "digit": str.isdigit, "alnum": str.isalnum, "upper": str.isupper,
    "lower": str.islower, "space": str.isspace, "blank": lambda c: c in " \t",
    "punct": lambda c: c.isprintable() and not c.isalnum() and not c.isspace(),
    "xdigit": lambda c: c in "0123456789abcdefABCDEF", "cntrl": lambda c: ord(c) < 32 or ord(c) == 127,
    "print": str.isprintable, "graph": lambda c: c.isprintable() and not c.isspace(),
}


def compile_glob(pat, fold):
    """Pattern -> list of tokens: ('c', ch) | ('?',) | ('*',) | ('[', negate, items)."""
    toks, i, n = [], 0, len(pat)
    while i < n:
        ch = pat[i]
        if ch == "\\" and i + 1 < n:
            toks.append(("c", pat[i + 1]))
            i += 2
        elif ch == "*":
            toks.append(("*",))
            i += 1
        elif ch == "?":
            toks.append(("?",))
            i += 1
        elif ch == "[":
            j = i + 1
            negate = j < n and pat[j] in "!^"
            if negate:
                j += 1
            items, first = [], True
            while j < n and (first or pat[j] != "]"):
                first = False
                if pat[j] == "[" and pat.startswith(":", j + 1):
                    end = pat.find(":]", j + 2)
                    if end != -1 and pat[j + 2:end] in CLASSES:
                        items.append(("class", pat[j + 2:end]))
                        j = end + 2
                        continue
                c = pat[j]
                if c == "\\" and j + 1 < n:
                    j += 1
                    c = pat[j]
                if j + 2 < n and pat[j + 1] == "-" and pat[j + 2] != "]":
                    hi = pat[j + 2]
                    if hi == "\\" and j + 3 < n:
                        hi = pat[j + 3]
                        j += 1
                    items.append(("range", c, hi))
                    j += 3
                else:
                    items.append(("range", c, c))
                    j += 1
            if j < n:  # found the closing ]
                toks.append(("[", negate, items))
                i = j + 1
            else:  # unterminated: '[' is literal
                toks.append(("c", "["))
                i += 1
        else:
            toks.append(("c", ch))
            i += 1
    if fold:
        toks = [("c", t[1].lower()) if t[0] == "c" else t for t in toks]
    return toks


def in_set(ch, items, fold):
    for item in items:
        if item[0] == "class":
            if CLASSES[item[1]](ch):
                return True
        else:
            lo, hi = item[1], item[2]
            if fold:
                lo, hi = lo.lower(), hi.lower()
            if lo <= ch <= hi:
                return True
    return False


def glob_match(toks, s, fold):
    if fold:
        s = s.lower()
    memo = {}

    def m(ti, si):
        key = (ti, si)
        if key in memo:
            return memo[key]
        if ti == len(toks):
            r = si == len(s)
        else:
            t = toks[ti]
            if t[0] == "*":
                r = m(ti + 1, si) or (si < len(s) and m(ti, si + 1))
            elif si == len(s):
                r = False
            elif t[0] == "?":
                r = m(ti + 1, si + 1)
            elif t[0] == "c":
                r = s[si] == t[1] and m(ti + 1, si + 1)
            else:
                r = (in_set(s[si], t[2], fold) != t[1]) and m(ti + 1, si + 1)
        memo[key] = r
        return r

    return m(0, 0)


# --------------------------------------------------------------------------- entries
class Entry:
    """One file being visited. `st` follows links per -P/-L, `lst` never does."""

    def __init__(self, path, start, depth, st, lst):
        self.path, self.start, self.depth, self.st, self.lst = path, start, depth, st, lst

    def base(self):
        """Last component without trailing slashes (what -name matches)."""
        p = self.path.rstrip(b"/") or b"/"
        return p.rsplit(b"/", 1)[-1] if p != b"/" else b"/"

    def base_printf(self):
        """%f: like base(), but trailing slashes of the name are kept."""
        stripped = self.path.rstrip(b"/")
        if not stripped:
            return self.path
        cut = stripped.rfind(b"/")
        return self.path[cut + 1:]

    def head(self):
        p = self.path.rstrip(b"/")
        if b"/" not in p:
            return b"."
        h = p.rsplit(b"/", 1)[0]
        return h or b"/"

    def rel(self):
        if self.depth == 0:
            return b""
        r = self.path[len(self.start):]
        return r.lstrip(b"/")


def type_char(mode):
    for test, ch in ((stat.S_ISREG, "f"), (stat.S_ISDIR, "d"), (stat.S_ISLNK, "l"), (stat.S_ISFIFO, "p"),
                     (stat.S_ISSOCK, "s"), (stat.S_ISCHR, "c"), (stat.S_ISBLK, "b")):
        if test(mode):
            return ch
    return "U"


def target_type(e):
    """%Y: type of what a symlink points to (N = broken, L = loop)."""
    if not stat.S_ISLNK(e.lst.st_mode):
        return type_char(e.st.st_mode)
    try:
        return type_char(os.stat(e.path).st_mode)
    except OSError as exc:
        return "L" if exc.errno == errno.ELOOP else "N"


# --------------------------------------------------------------------------- -printf
ESCAPES = {"a": b"\a", "b": b"\b", "f": b"\f", "n": b"\n", "r": b"\r", "t": b"\t", "v": b"\v",
           "\\": b"\\", "0": b"\0"}


def compile_printf(fmt):
    """Return a list of segments: bytes literals or (flags, width, precision, directive)."""
    segs, i, n, lit = [], 0, len(fmt), bytearray()
    raw = os.fsencode(fmt)
    fmt = raw.decode("latin-1")  # work byte-wise
    n = len(fmt)
    while i < n:
        ch = fmt[i]
        if ch == "\\" and i + 1 < n:
            nxt = fmt[i + 1]
            if nxt in "01234567":
                j = i + 1
                while j < n and j < i + 4 and fmt[j] in "01234567":
                    j += 1
                lit.append(int(fmt[i + 1:j], 8) & 0xFF)
                i = j
                continue
            if nxt == "c":
                segs.append(bytes(lit))
                segs.append("STOP")
                return segs
            if nxt in ESCAPES:
                lit += ESCAPES[nxt]
            else:
                warn(f"warning: unrecognized escape `\\{nxt}'")
                lit += ("\\" + nxt).encode("latin-1")
            i += 2
        elif ch == "%" and i + 1 < n:
            if fmt[i + 1] == "%":
                lit.append(ord("%"))
                i += 2
                continue
            m = re.compile(r"([-+ #0]*)(\d*)(?:\.(\d*))?").match(fmt, i + 1)
            flags, width, prec = m.group(1), m.group(2), m.group(3)
            j = m.end()
            if j >= n:
                lit += fmt[i:].encode("latin-1")
                break
            d = fmt[j]
            if d in "ACT" and j + 1 < n:
                d = fmt[j:j + 2]
                j += 1
            segs.append(bytes(lit))
            lit = bytearray()
            segs.append((flags, int(width) if width else 0, None if prec is None else int(prec or 0), d))
            i = j + 1
        else:
            lit += ch.encode("latin-1")
            i += 1
    segs.append(bytes(lit))
    return segs


def fmt_time(ts_ns, k):
    secs, frac = divmod(ts_ns, 10 ** 9)
    if k == "@":
        return f"{secs}.{frac:09d}0"
    tm = time.localtime(secs)
    if k == "S":
        return f"{tm.tm_sec:02d}.{frac:09d}0"
    if k == "+":
        return time.strftime("%Y-%m-%d+%H:%M:", tm) + f"{tm.tm_sec:02d}.{frac:09d}0"
    return time.strftime("%" + k, tm)


def directive(e, d):
    st = e.st
    if d == "p":
        return e.path, False
    if d == "f":
        return e.base_printf(), False
    if d == "h":
        return e.head(), False
    if d == "P":
        return e.rel(), False
    if d == "H":
        return e.start, False
    if d == "s":
        return str(st.st_size).encode(), True
    if d == "d":
        return str(e.depth).encode(), True
    if d == "m":
        return format(st.st_mode & 0o7777, "o").encode(), True
    if d == "M":
        return stat.filemode(st.st_mode).encode(), False
    if d == "y":
        return type_char(st.st_mode).encode(), False
    if d == "Y":
        return target_type(e).encode(), False
    if d == "l":
        return (os.readlink(e.path) if stat.S_ISLNK(st.st_mode) else b""), False
    if d == "n":
        return str(st.st_nlink).encode(), True
    if d == "i":
        return str(st.st_ino).encode(), True
    if len(d) == 2 and d[0] in "ACT":
        ns = {"A": st.st_atime_ns, "C": st.st_ctime_ns, "T": st.st_mtime_ns}[d[0]]
        return fmt_time(ns, d[1]).encode(), False
    return ("%" + d).encode(), False


def render_printf(segs, e):
    out = bytearray()
    for seg in segs:
        if seg == "STOP":
            break
        if isinstance(seg, bytes):
            out += seg
            continue
        flags, width, prec, d = seg
        value, numeric = directive(e, d)
        if prec is not None and not numeric:
            value = value[:prec]
        if len(value) < width:
            pad = width - len(value)
            if "-" in flags:
                value = value + b" " * pad
            elif "0" in flags and numeric:
                value = b"0" * pad + value
            else:
                value = b" " * pad + value
        out += value
    return bytes(out)


# --------------------------------------------------------------------------- expression
class Ctx:
    follow = "P"
    maxdepth = None
    mindepth = 0
    depth_first = False
    batches = []


def parse_num(arg, name):
    m = re.fullmatch(r"([+-]?)(\d+)", arg)
    if not m:
        die(f"invalid argument `{arg}' to `{name}'")
    return m.group(1), int(m.group(2))


def compare(sign, have, want):
    return have > want if sign == "+" else have < want if sign == "-" else have == want


class Parser:
    def __init__(self, toks, ctx):
        self.toks, self.i, self.ctx, self.has_action = toks, 0, ctx, False

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self, what):
        if self.i >= len(self.toks):
            die(f"missing argument to `{what}'")
        self.i += 1
        return self.toks[self.i - 1]

    def parse(self):
        if self.peek() is None:
            return lambda e: True
        node = self.parse_or()
        if self.peek() is not None:
            die(f"unexpected `{self.peek()}'")
        return node

    def parse_or(self):
        left = self.parse_and()
        while self.peek() in ("-o", "-or"):
            self.i += 1
            right = self.parse_and()
            left = (lambda a, b: lambda e: a(e) or b(e))(left, right)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.peek() is not None and self.peek() not in (")", "-o", "-or", ","):
            if self.peek() in ("-a", "-and"):
                self.i += 1
            right = self.parse_not()
            left = (lambda a, b: lambda e: a(e) and b(e))(left, right)
        return left

    def parse_not(self):
        if self.peek() in ("!", "-not"):
            self.i += 1
            inner = self.parse_not()
            return lambda e: not inner(e)
        return self.parse_primary()

    def parse_primary(self):
        tok = self.take("expression")
        ctx = self.ctx
        if tok == "(":
            node = self.parse_or()
            if self.peek() != ")":
                die("invalid expression; I was expecting to find a ')' somewhere but did not see one.")
            self.i += 1
            return node
        if tok in ("-maxdepth", "-mindepth"):
            _, n = parse_num(self.take(tok), tok)
            setattr(ctx, tok[1:], n)
            return lambda e: True
        if tok == "-depth":
            ctx.depth_first = True
            return lambda e: True
        if tok == "-true":
            return lambda e: True
        if tok == "-false":
            return lambda e: False
        if tok in ("-name", "-iname"):
            fold = tok == "-iname"
            toks = compile_glob(self.take(tok), fold)
            return lambda e: glob_match(toks, os.fsdecode(e.base()), fold)
        if tok in ("-path", "-wholename", "-ipath", "-iwholename"):
            fold = tok.startswith("-i")
            toks = compile_glob(self.take(tok), fold)
            return lambda e: glob_match(toks, os.fsdecode(e.path), fold)
        if tok in ("-type", "-xtype"):
            kinds = set(self.take(tok).split(","))
            if tok == "-type":
                return lambda e: type_char(e.st.st_mode) in kinds
            return lambda e: xtype(e) in kinds
        if tok == "-empty":
            return is_empty
        if tok == "-size":
            arg = self.take(tok)
            m = re.fullmatch(r"([+-]?)(\d+)([cwbkMG]?)", arg)
            if not m:
                die(f"invalid -size type `{arg}'")
            sign, n, unit = m.group(1), int(m.group(2)), UNITS[m.group(3) or "b"]
            return lambda e: compare(sign, -(-e.st.st_size // unit), n)
        if tok == "-perm":
            arg = self.take(tok)
            kind = arg[0] if arg[:1] in ("-", "/") else "="
            mode = int(arg.lstrip("-/"), 8)
            if kind == "-":
                return lambda e: (e.st.st_mode & mode) == mode
            if kind == "/":
                return lambda e: mode == 0 or (e.st.st_mode & mode) != 0
            return lambda e: (e.st.st_mode & 0o7777) == mode
        if tok == "-newer":
            ref = self.take(tok)
            try:
                rst = os.stat(ref) if ctx.follow in ("L", "H") else os.lstat(ref)
            except OSError as exc:
                die(f"{q(os.fsencode(ref))}: {exc.strerror}")
            t = rst.st_mtime_ns
            return lambda e: e.st.st_mtime_ns > t
        if tok == "-links":
            sign, n = parse_num(self.take(tok), tok)
            return lambda e: compare(sign, e.st.st_nlink, n)
        if tok == "-prune":
            def prune(e):
                if not ctx.depth_first:
                    e.pruned = True
                return True
            return prune
        if tok == "-print":
            self.has_action = True
            return do_print
        if tok == "-print0":
            self.has_action = True
            return lambda e: OUT.write(e.path + b"\0") or True
        if tok == "-printf":
            self.has_action = True
            segs = compile_printf(self.take(tok))
            return lambda e: OUT.write(render_printf(segs, e)) or True
        if tok == "-quit":
            self.has_action = True

            def quit_now(e):
                raise Quit()
            return quit_now
        if tok == "-exec":
            self.has_action = True
            args = []
            while True:
                a = self.take("-exec")
                if a == ";":
                    return exec_single(args)
                if a == "+" and args and args[-1] == "{}":
                    batch = {"cmd": args[:-1], "paths": []}
                    ctx.batches.append(batch)
                    return lambda e: batch["paths"].append(e.path) or True
                args.append(a)
        die(f"unknown predicate `{tok}'")


def do_print(e):
    OUT.write(e.path + b"\n")
    return True


def xtype(e):
    if Ctx.follow == "L":
        return type_char(e.lst.st_mode)
    if not stat.S_ISLNK(e.lst.st_mode):
        return type_char(e.lst.st_mode)
    try:
        return type_char(os.stat(e.path).st_mode)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            fail(f"{q(e.path)}: {exc.strerror}")
            return None
        return "l"


def is_empty(e):
    mode = e.st.st_mode
    if stat.S_ISREG(mode):
        return e.st.st_size == 0
    if stat.S_ISDIR(mode):
        try:
            with os.scandir(e.path) as it:
                return next(it, None) is None
        except OSError:
            return False
    return False


def run(argv):
    OUT.flush()
    try:
        return subprocess.run(argv).returncode
    except OSError as exc:
        fail(f"{q(os.fsencode(argv[0]))}: {exc.strerror}")
        return 127


def exec_single(args):
    def node(e):
        p = os.fsdecode(e.path)
        return run([a.replace("{}", p) for a in args]) == 0
    return node


def flush_batches():
    for batch in Ctx.batches:
        if batch["paths"]:
            if run(batch["cmd"] + [os.fsdecode(p) for p in batch["paths"]]) != 0:
                STATUS[0] = 1
            batch["paths"] = []


# --------------------------------------------------------------------------- traversal
def visit(expr, path, start, depth, ancestors):
    ctx = Ctx
    try:
        lst = os.lstat(path)
    except OSError as exc:
        fail(f"{q(path)}: {exc.strerror}")
        return
    st = lst
    if stat.S_ISLNK(lst.st_mode) and (ctx.follow == "L" or (ctx.follow == "H" and depth == 0)):
        try:
            st = os.stat(path)
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                fail(f"{q(path)}: {exc.strerror}")
                return
            st = lst  # broken link: treat it as the link itself
    e = Entry(path, start, depth, st, lst)
    e.pruned = False
    is_dir = stat.S_ISDIR(st.st_mode)
    can_descend = is_dir and (ctx.maxdepth is None or depth < ctx.maxdepth)
    key = (st.st_dev, st.st_ino)
    if can_descend and ctx.follow != "P" and key in ancestors:
        fail(f"File system loop detected; {q(path)} is part of the same file system loop as "
             f"{q(ancestors[key])}.")
        return

    if not ctx.depth_first and depth >= ctx.mindepth:
        expr(e)
    if can_descend and not e.pruned:
        try:
            with os.scandir(path) as it:
                names = [d.name for d in it]
        except OSError as exc:
            fail(f"{q(path)}: {exc.strerror}")
            names = []
        inner = dict(ancestors)
        inner[key] = path
        for name in names:
            child = path + name if path.endswith(b"/") else path + b"/" + name
            visit(expr, child, start, depth + 1, inner)
    if ctx.depth_first and depth >= ctx.mindepth:
        expr(e)


def main(argv):
    i = 0
    while i < len(argv) and argv[i] in ("-P", "-L", "-H"):
        Ctx.follow = argv[i][1]
        i += 1
    starts = []
    while i < len(argv) and not (argv[i].startswith("-") and len(argv[i]) > 1) and argv[i] not in ("(", "!", ")", ","):
        starts.append(argv[i])
        i += 1
    parser = Parser(argv[i:], Ctx)
    expr = parser.parse()
    if not parser.has_action:
        inner = expr
        expr = lambda e: inner(e) and do_print(e)  # noqa: E731
    try:
        for s in starts or ["."]:
            visit(expr, os.fsencode(s), os.fsencode(s), 0, {})
    except Quit:
        pass
    flush_batches()
    OUT.flush()
    return STATUS[0]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
PYEOF

chmod +x /app/myfind.py
echo "Wrote /app/myfind.py"
