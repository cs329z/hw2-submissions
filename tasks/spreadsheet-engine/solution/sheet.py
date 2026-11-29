"""Reference spreadsheet engine (oracle) for the spreadsheet-engine task.

Usage: python sheet.py input.json output.json

Implements the spec in instruction.md. Structure:
  1. tokenize + parse every formula into a small tree (parse errors -> #PARSE!)
  2. find circular references structurally (Tarjan's strongly connected components)
  3. evaluate the remaining cells in dependency order
"""

import json
import math
import re
import sys
from decimal import ROUND_HALF_UP, Context, Decimal

sys.setrecursionlimit(20000)

NUMBER_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")
REF_RE = re.compile(r"^\$?([A-Za-z]+)\$?(\d+)$")
MAX_COL, MAX_ROW = 26, 99


# ------------------------------------------------------------------ values
class Error:
    def __init__(self, code):
        self.code = code

    def __eq__(self, other):
        return isinstance(other, Error) and other.code == self.code

    def __repr__(self):
        return self.code


class Empty:
    """The value of a referenced cell that is not in the input."""


EMPTY = Empty()
DIV0, VALUE, REF, NAME, NUM, PARSE, CYCLE, NA = (Error(c) for c in
                                                 ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#PARSE!",
                                                  "#CYCLE!", "#N/A"))


def cell_name(col, row):
    return f"{chr(ord('A') + col - 1)}{row}"


def split_ref(text):
    """'B12' -> (2, 12); None if outside A1-Z99."""
    m = REF_RE.match(text)
    letters, row = m.group(1).upper(), int(m.group(2))
    if len(letters) != 1 or not 1 <= row <= MAX_ROW:
        return None
    return ord(letters) - ord("A") + 1, row


def parse_number(text):
    text = text.strip()
    return float(text) if NUMBER_RE.match(text) else None


def literal(raw):
    """Value of a non-formula cell (section 3)."""
    if raw.startswith("'"):
        return raw[1:]
    number = parse_number(raw)
    if number is not None:
        return NUM if math.isinf(number) else number
    if raw.strip().upper() in ("TRUE", "FALSE"):
        return raw.strip().upper() == "TRUE"
    return raw


# ------------------------------------------------------------------ tokenizer and parser
TOKEN_RE = re.compile(r"""
    (?P<space>\s+)
  | (?P<number>(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?)
  | (?P<string>"([^"]|"")*")
  | (?P<word>\$?[A-Za-z]+\$?\d+(?![A-Za-z0-9(])|[A-Za-z][A-Za-z0-9]*)
  | (?P<op><>|<=|>=|[-+*/^&=<>(),:])
""", re.VERBOSE)


class ParseError(Exception):
    pass


def tokenize(text):
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m:
            raise ParseError(text[pos:])
        pos = m.end()
        kind = m.lastgroup
        if kind == "space":
            continue
        value = m.group(kind)
        if kind == "string":
            value = value[1:-1].replace('""', '"')
        tokens.append((kind, value))
    tokens.append(("end", None))
    return tokens


class Parser:
    """Precedence (low to high): comparison, &, + -, * /, ^, unary - +. All binary operators are left-associative."""

    LEVELS = [("=", "<>", "<", "<=", ">", ">="), ("&",), ("+", "-"), ("*", "/"), ("^",)]

    def __init__(self, text):
        self.tokens = tokenize(text)
        self.i = 0

    def peek(self):
        return self.tokens[self.i]

    def take(self):
        token = self.tokens[self.i]
        self.i += 1
        return token

    def expect(self, value):
        if self.peek() != ("op", value):
            raise ParseError(value)
        self.take()

    def parse(self):
        node = self.binary(0)
        if self.peek()[0] != "end":
            raise ParseError("trailing tokens")
        return node

    def binary(self, level):
        if level == len(self.LEVELS):
            return self.unary()
        node = self.binary(level + 1)
        while self.peek()[0] == "op" and self.peek()[1] in self.LEVELS[level]:
            op = self.take()[1]
            node = ("op", op, node, self.binary(level + 1))
        return node

    def unary(self):
        if self.peek() in (("op", "-"), ("op", "+")):
            op = self.take()[1]
            return ("neg", self.unary()) if op == "-" else ("pos", self.unary())
        return self.primary()

    def primary(self):
        kind, value = self.take()
        if kind == "number":
            return ("num", float(value))
        if kind == "string":
            return ("str", value)
        if kind == "op" and value == "(":
            node = self.binary(0)
            self.expect(")")
            return node
        if kind == "word":
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.binary(0))
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.binary(0))
                self.expect(")")
                return ("call", value.upper(), args)
            if REF_RE.match(value):
                if self.peek() == ("op", ":"):
                    self.take()
                    kind2, value2 = self.take()
                    if kind2 != "word" or not REF_RE.match(value2):
                        raise ParseError("bad range")
                    return ("range", value, value2)
                return ("ref", value)
            if value.upper() in ("TRUE", "FALSE"):
                return ("bool", value.upper() == "TRUE")
            return ("name", value)
        raise ParseError(f"unexpected {value}")


def references(node):
    """All cell names a formula refers to (structurally, including untaken IF branches)."""
    kind = node[0]
    if kind == "ref":
        r = split_ref(node[1])
        return {cell_name(*r)} if r else set()
    if kind == "range":
        a, b = split_ref(node[1]), split_ref(node[2])
        if not a or not b:
            return set()
        return {cell_name(c, r) for c in range(min(a[0], b[0]), max(a[0], b[0]) + 1)
                for r in range(min(a[1], b[1]), max(a[1], b[1]) + 1)}
    if kind == "op":
        return references(node[2]) | references(node[3])
    if kind in ("neg", "pos"):
        return references(node[1])
    if kind == "call":
        return set().union(*(references(a) for a in node[2])) if node[2] else set()
    return set()


# ------------------------------------------------------------------ conversions
def is_number(v):
    return isinstance(v, float) and not isinstance(v, bool)


def to_number(v):
    """Number, or VALUE. (Errors are handled by the caller before converting.)"""
    if v is EMPTY:
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if is_number(v):
        return v
    if isinstance(v, str):
        n = parse_number(v)
        if n is None:
            return VALUE
        return NUM if math.isinf(n) else n
    return VALUE


def number_text(x):
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return repr(x)


def to_text(v):
    if v is EMPTY:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if is_number(v):
        return number_text(v)
    return v


def to_bool(v):
    if v is EMPTY:
        return False
    if isinstance(v, bool):
        return v
    if is_number(v):
        return v != 0
    return VALUE


def compare(a, b):
    """-1, 0 or 1 using: empty adapts to the other side; numbers < text < booleans; text case-insensitive."""
    if a is EMPTY and b is EMPTY:
        return 0
    if a is EMPTY:
        a = "" if isinstance(b, str) else (False if isinstance(b, bool) else 0.0)
    if b is EMPTY:
        b = "" if isinstance(a, str) else (False if isinstance(a, bool) else 0.0)
    rank = lambda v: 2 if isinstance(v, bool) else (1 if isinstance(v, str) else 0)
    if rank(a) != rank(b):
        return -1 if rank(a) < rank(b) else 1
    if isinstance(a, str):
        a, b = a.lower(), b.lower()
    return (a > b) - (a < b)


# ------------------------------------------------------------------ conditions (COUNTIF, SUMIF, AVERAGEIF)
def wildcard_regex(pattern):
    """'*' = any text, '?' = one character, '~' makes the next character literal."""
    out, i = [], 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "~" and i + 1 < len(pattern):
            out.append(re.escape(pattern[i + 1]))
            i += 2
            continue
        out.append(".*" if ch == "*" else "." if ch == "?" else re.escape(ch))
        i += 1
    return re.compile("^" + "".join(out) + "$", re.IGNORECASE | re.DOTALL)


def make_condition(criterion):
    """Return a function value -> bool implementing the criterion rules of the spec."""
    if is_number(criterion):
        return make_condition("=" + number_text(criterion))
    if isinstance(criterion, bool):
        return make_condition("=" + ("TRUE" if criterion else "FALSE"))
    if criterion is EMPTY:
        criterion = ""
    op = "="
    for candidate in ("<=", ">=", "<>", "<", ">", "="):
        if criterion.startswith(candidate):
            op, criterion = candidate, criterion[len(candidate):]
            break
    operand = criterion

    def numeric(v):
        if is_number(v):
            return v
        if isinstance(v, str):
            return parse_number(v)
        return None

    if operand == "":
        match_eq = lambda v: v is EMPTY or v == ""
    elif parse_number(operand) is not None:
        target = parse_number(operand)
        if op in ("=", "<>"):
            match_eq = lambda v: numeric(v) is not None and numeric(v) == target
        else:
            cmp = {"<": lambda a: a < target, "<=": lambda a: a <= target,
                   ">": lambda a: a > target, ">=": lambda a: a >= target}[op]
            return lambda v: numeric(v) is not None and not isinstance(v, bool) and cmp(numeric(v))
    elif operand.strip().upper() in ("TRUE", "FALSE"):
        target = operand.strip().upper() == "TRUE"
        if op in ("=", "<>"):
            match_eq = lambda v: isinstance(v, bool) and v == target
        else:
            return lambda v: False
    else:
        if op in ("=", "<>"):
            rx = wildcard_regex(operand)
            match_eq = lambda v: isinstance(v, str) and rx.match(v) is not None
        else:
            low = operand.lower()
            cmp = {"<": lambda a: a < low, "<=": lambda a: a <= low,
                   ">": lambda a: a > low, ">=": lambda a: a >= low}[op]
            return lambda v: isinstance(v, str) and cmp(v.lower())
    if op == "=":
        return lambda v: not isinstance(v, Error) and match_eq(v)
    return lambda v: not isinstance(v, Error) and not match_eq(v)     # "<>": everything else, incl. empty


# ------------------------------------------------------------------ evaluation
class Sheet:
    def __init__(self, cells):
        self.raw = {k.upper(): v for k, v in cells.items()}
        self.trees = {}
        self.values = {}
        for name, raw in self.raw.items():
            if raw.startswith("="):
                try:
                    self.trees[name] = Parser(raw[1:]).parse()
                except ParseError:
                    self.values[name] = PARSE
            else:
                self.values[name] = literal(raw)
        for name in self.cycle_cells():
            self.values[name] = CYCLE

    def cycle_cells(self):
        """Cells on a cycle of references (Tarjan's algorithm, iterative)."""
        graph = {n: [m for m in references(t) if m in self.trees] for n, t in self.trees.items()}
        index, low, on_stack, stack, result, counter = {}, {}, set(), [], set(), [0]
        for root in graph:
            if root in index:
                continue
            work = [(root, iter(graph[root]))]
            index[root] = low[root] = counter[0]
            counter[0] += 1
            stack.append(root)
            on_stack.add(root)
            while work:
                node, children = work[-1]
                child = next(children, None)
                if child is not None:
                    if child not in index:
                        index[child] = low[child] = counter[0]
                        counter[0] += 1
                        stack.append(child)
                        on_stack.add(child)
                        work.append((child, iter(graph[child])))
                    elif child in on_stack:
                        low[node] = min(low[node], index[child])
                    continue
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == index[node]:
                    component = []
                    while True:
                        n = stack.pop()
                        on_stack.discard(n)
                        component.append(n)
                        if n == node:
                            break
                    if len(component) > 1 or node in graph[node]:
                        result.update(component)
        return result

    def cell(self, name):
        if name in self.values:
            return self.values[name]
        if name not in self.trees:
            return EMPTY
        value = self.eval(self.trees[name])
        if isinstance(value, list):
            value = VALUE              # a bare range is not a value
        if value is EMPTY:
            value = 0.0                # a formula that points at an empty cell shows 0
        self.values[name] = value
        return value

    def ref(self, text):
        r = split_ref(text)
        return REF if r is None else self.cell(cell_name(*r))

    def range_values(self, a, b):
        ra, rb = split_ref(a), split_ref(b)
        if ra is None or rb is None:
            return REF
        cols = range(min(ra[0], rb[0]), max(ra[0], rb[0]) + 1)
        rows = range(min(ra[1], rb[1]), max(ra[1], rb[1]) + 1)
        return [self.cell(cell_name(c, r)) for r in rows for c in cols]   # row by row

    def eval(self, node):
        """Value of an expression. A range evaluates to a Python list (only functions accept it)."""
        kind = node[0]
        if kind == "num":
            return NUM if math.isinf(node[1]) else node[1]
        if kind == "str":
            return node[1]
        if kind == "bool":
            return node[1]
        if kind == "name":
            return NAME
        if kind == "ref":
            return self.ref(node[1])
        if kind == "range":
            return self.range_values(node[1], node[2])
        if kind in ("neg", "pos"):
            v = self.scalar(self.eval(node[1]))
            if isinstance(v, Error):
                return v
            n = to_number(v)
            if isinstance(n, Error):
                return n
            return -n if kind == "neg" else n
        if kind == "op":
            return self.binary(node[1], node[2], node[3])
        if kind == "call":
            result = self.call(node[1], node[2])
            return NUM if is_number(result) and math.isinf(result) else result   # infinite -> #NUM!
        raise AssertionError(kind)

    def scalar(self, v):
        return VALUE if isinstance(v, list) else v

    def binary(self, op, left, right):
        a = self.scalar(self.eval(left))
        b = self.scalar(self.eval(right))
        if op in ("=", "<>", "<", "<=", ">", ">="):
            for v in (a, b):
                if isinstance(v, Error):
                    return v
            c = compare(a, b)
            return {"=": c == 0, "<>": c != 0, "<": c < 0, "<=": c <= 0, ">": c > 0, ">=": c >= 0}[op]
        if op == "&":
            for v in (a, b):
                if isinstance(v, Error):
                    return v
            return to_text(a) + to_text(b)
        nums = []
        for v in (a, b):                 # left to right: first error or failed conversion wins
            if isinstance(v, Error):
                return v
            n = to_number(v)
            if isinstance(n, Error):
                return n
            nums.append(n)
        x, y = nums
        if op == "/" and y == 0:
            return DIV0
        if op in ("+", "-", "*", "/"):
            result = {"+": x + y, "-": x - y, "*": x * y, "/": x / y if y else 0.0}[op]
            return NUM if math.isinf(result) else result       # too large to represent
        if op == "^":
            if x == 0 and y < 0:
                return NUM
            if x < 0 and y != int(y):
                return NUM
            try:
                return float(x ** y)
            except OverflowError:
                return NUM
        raise AssertionError(op)

    # ---- functions
    def block(self, node):
        """A reference argument as (values row by row, rows, cols); VALUE if not a reference, REF if outside."""
        if node[0] == "ref":
            r = split_ref(node[1])
            return REF if r is None else ([self.cell(cell_name(*r))], 1, 1)
        if node[0] == "range":
            ra, rb = split_ref(node[1]), split_ref(node[2])
            if ra is None or rb is None:
                return REF
            values = self.range_values(node[1], node[2])
            return values, abs(ra[1] - rb[1]) + 1, abs(ra[0] - rb[0]) + 1
        return VALUE

    def items(self, args):
        """Flatten arguments into (value, from_range) pairs, in order. A single-cell reference counts as a range."""
        out = []
        for a in args:
            if a[0] == "range":
                v = self.eval(a)
                if isinstance(v, Error):
                    out.append((v, False))
                else:
                    out += [(x, True) for x in v]
            elif a[0] == "ref":
                out.append((self.eval(a), True))
            else:
                out.append((self.scalar(self.eval(a)), False))
        return out

    def typed(self, args, kinds):
        """Evaluate and convert arguments left to right ('t' = text, 'n' = number).
        The first problem wins: an error value, or a failed conversion (#VALUE!)."""
        vals = []
        for a, kind in zip(args, kinds):
            v = self.scalar(self.eval(a))
            if isinstance(v, Error):
                return v
            v = to_text(v) if kind == "t" else to_number(v)
            if isinstance(v, Error):
                return v
            vals.append(v)
        return vals

    def numbers(self, args):
        """For SUM / AVERAGE / MIN / MAX: list of numbers, or the first error."""
        result = []
        for v, from_range in self.items(args):
            if isinstance(v, Error):
                return v
            if from_range:
                if is_number(v):
                    result.append(v)
            else:
                n = to_number(v)
                if isinstance(n, Error):
                    return n
                result.append(n)
        return result

    def call(self, name, args):
        n = len(args)
        if name in ("SUM", "AVERAGE", "MIN", "MAX"):
            if n == 0:
                return VALUE
            nums = self.numbers(args)
            if isinstance(nums, Error):
                return nums
            if name == "SUM":
                total = float(sum(nums))
                return NUM if math.isinf(total) else total
            if name == "AVERAGE":
                return DIV0 if not nums else sum(nums) / len(nums)
            if not nums:
                return 0.0
            return min(nums) if name == "MIN" else max(nums)
        if name == "COUNT":
            if n == 0:
                return VALUE
            return float(sum(1 for v, _ in self.items(args) if is_number(v)))
        if name == "COUNTA":
            if n == 0:
                return VALUE
            return float(sum(1 for v, _ in self.items(args) if v is not EMPTY))
        if name == "IF":
            if n not in (2, 3):
                return VALUE
            cond = self.scalar(self.eval(args[0]))
            if isinstance(cond, Error):
                return cond
            b = to_bool(cond)
            if isinstance(b, Error):
                return b
            if b:
                return self.scalar(self.eval(args[1]))
            return self.scalar(self.eval(args[2])) if n == 3 else False
        if name in ("AND", "OR"):
            if n == 0:
                return VALUE
            bools = []
            for v, from_range in self.items(args):
                if isinstance(v, Error):
                    return v
                if from_range:
                    if isinstance(v, bool):
                        bools.append(v)
                    elif is_number(v):
                        bools.append(v != 0)
                else:
                    b = to_bool(v)
                    if isinstance(b, Error):
                        return b
                    bools.append(b)
            if not bools:
                return VALUE
            return all(bools) if name == "AND" else any(bools)
        if name == "NOT":
            if n != 1:
                return VALUE
            v = self.scalar(self.eval(args[0]))
            if isinstance(v, Error):
                return v
            b = to_bool(v)
            return b if isinstance(b, Error) else (not b)
        if name == "ROUND":
            if n != 2:
                return VALUE
            vals = []
            for a in args:
                v = self.scalar(self.eval(a))
                if isinstance(v, Error):
                    return v
                x = to_number(v)
                if isinstance(x, Error):
                    return x
                vals.append(x)
            x, digits = vals[0], int(vals[1])        # digits truncated toward zero
            if digits > 400:
                return x                             # more digits than any number has: unchanged
            if digits < -400:
                return 0.0                           # every finite number rounds to 0
            q = Decimal(1).scaleb(-digits)
            exact = Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP, context=Context(prec=1000))
            result = float(exact)
            return NUM if math.isinf(result) else result
        if name == "ABS":
            if n != 1:
                return VALUE
            v = self.scalar(self.eval(args[0]))
            if isinstance(v, Error):
                return v
            x = to_number(v)
            return x if isinstance(x, Error) else abs(x)
        if name == "LEN":
            if n != 1:
                return VALUE
            v = self.scalar(self.eval(args[0]))
            return v if isinstance(v, Error) else float(len(to_text(v)))
        if name == "CONCAT":
            if n == 0:
                return VALUE
            parts = []
            for v, _ in self.items(args):
                if isinstance(v, Error):
                    return v
                parts.append(to_text(v))
            return "".join(parts)
        if name == "IFERROR":
            if n != 2:
                return VALUE
            v = self.scalar(self.eval(args[0]))
            return self.scalar(self.eval(args[1])) if isinstance(v, Error) else v
        if name in ("COUNTIF", "SUMIF", "AVERAGEIF"):
            if n not in ((2,) if name == "COUNTIF" else (2, 3)):
                return VALUE
            area = self.block(args[0])
            if isinstance(area, Error):
                return area
            criterion = self.scalar(self.eval(args[1]))
            if isinstance(criterion, Error):
                return criterion
            operand = criterion.lstrip("<>=") if isinstance(criterion, str) else ""
            if isinstance(criterion, str) and parse_number(operand) is not None and math.isinf(parse_number(operand)):
                return NUM                       # a criterion number too large for a float
            condition = make_condition(criterion)
            values, rows, cols = area
            if name == "COUNTIF":
                return float(sum(1 for v in values if condition(v)))
            targets = values
            if n == 3:
                other = self.block(args[2])
                if isinstance(other, Error):
                    return other
                if (other[1], other[2]) != (rows, cols):
                    return VALUE
                targets = other[0]
            picked = []
            for v, t in zip(values, targets):
                if condition(v):
                    if isinstance(t, Error):
                        return t
                    if is_number(t):
                        picked.append(t)
            if name == "SUMIF":
                return float(sum(picked))
            return DIV0 if not picked else sum(picked) / len(picked)
        if name == "VLOOKUP":
            if n not in (3, 4):
                return VALUE
            key = self.scalar(self.eval(args[0]))
            if isinstance(key, Error):
                return key
            if args[1][0] != "range":
                return VALUE
            area = self.block(args[1])
            if isinstance(area, Error):
                return area
            values, rows, cols = area
            col = self.scalar(self.eval(args[2]))
            if isinstance(col, Error):
                return col
            col = to_number(col)
            if isinstance(col, Error):
                return col
            col = int(col)
            approx = True
            if n == 4:
                a = self.scalar(self.eval(args[3]))
                if isinstance(a, Error):
                    return a
                approx = to_bool(a)
                if isinstance(approx, Error):
                    return approx
            if col < 1:
                return VALUE
            if col > cols:
                return REF
            if key is EMPTY:
                key = 0.0
            kind = lambda v: "bool" if isinstance(v, bool) else "text" if isinstance(v, str) else \
                "num" if is_number(v) else None
            best = None
            for r in range(rows):
                first = values[r * cols]
                if kind(first) != kind(key):
                    continue
                c = compare(first, key)
                if not approx and c == 0:
                    best = r
                    break
                if approx and c <= 0 and (best is None or compare(first, values[best * cols]) >= 0):
                    best = r
            if best is None:
                return NA
            result = values[best * cols + col - 1]
            return 0.0 if result is EMPTY else result
        if name in ("LEFT", "RIGHT"):
            if n not in (1, 2):
                return VALUE
            vals = self.typed(args, "tn")
            if isinstance(vals, Error):
                return vals
            text = vals[0]
            k = int(1.0 if n == 1 else vals[1])
            if k < 0:
                return VALUE
            return text[:k] if name == "LEFT" else (text[len(text) - k:] if k else "")
        if name == "MID":
            if n != 3:
                return VALUE
            vals = self.typed(args, "tnn")
            if isinstance(vals, Error):
                return vals
            text = vals[0]
            start, k = int(vals[1]), int(vals[2])
            if start < 1 or k < 0:
                return VALUE
            return text[start - 1:start - 1 + k]
        if name in ("UPPER", "LOWER", "TRIM"):
            if n != 1:
                return VALUE
            vals = self.typed(args, "t")
            if isinstance(vals, Error):
                return vals
            text = vals[0]
            if name == "UPPER":
                return text.upper()
            if name == "LOWER":
                return text.lower()
            return " ".join(part for part in text.split(" ") if part)
        if name == "SUBSTITUTE":
            if n not in (3, 4):
                return VALUE
            vals = self.typed(args, "tttn")
            if isinstance(vals, Error):
                return vals
            text, old, new = vals[:3]
            if n == 3:
                return text if old == "" else text.replace(old, new)
            which = int(vals[3])
            if which < 1:
                return VALUE
            if old == "":
                return text
            start = 0
            for _ in range(which):                   # non-overlapping occurrences, from the left
                pos = text.find(old, start)
                if pos < 0:
                    return text
                start = pos + len(old)
            return text[:pos] + new + text[pos + len(old):]
        return NAME


def to_json(v):
    if isinstance(v, Error):
        return {"error": v.code}
    if is_number(v):
        return int(v) if v == int(v) and abs(v) < 1e15 else v
    return v


def evaluate(cells):
    sheet = Sheet(cells)
    return {name: to_json(sheet.cell(name)) for name in sheet.raw}


def main():
    data = json.load(open(sys.argv[1]))
    json.dump(evaluate(data["cells"]), open(sys.argv[2], "w"), indent=2)


if __name__ == "__main__":
    main()
