import math
import re

UNINIT = 0
NUM = 1
STR = 2
NUMSTR = 3  # Both NUM and STR

_NUM_RE = re.compile(r'^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*$')
_STRTOD_RE = re.compile(r'^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)')

def is_numeric_str(s):
    s_strip = s.strip()
    if s_strip.lower() in ("+inf", "-inf", "+nan", "-nan"):
        return True
    return bool(_NUM_RE.match(s))

def parse_strtod(s):
    s_clean = s.strip()
    if s_clean.lower() in ("+inf", "-inf", "+nan", "-nan"):
        return float(s_clean)
    m = _STRTOD_RE.match(s)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return 0.0
    return 0.0

def fmt_num(n, fmt="%.6g"):
    if math.isnan(n):
        return "-nan" if math.copysign(1.0, n) < 0 else "+nan"
    if math.isinf(n):
        return "-inf" if n < 0 else "+inf"
    try:
        if abs(n) < 1e25 and float(n).is_integer():
            return str(int(n))
        return fmt % n
    except Exception:
        return str(n)

class AwkVal:
    __slots__ = ('_flags', '_num', '_str', '_is_array', '_arr')

    def __init__(self, flags=UNINIT, num=0.0, s="", is_array=False, arr=None):
        self._flags = flags
        self._num = num
        self._str = s
        self._is_array = is_array
        self._arr = arr if arr is not None else ({} if is_array else None)

    @classmethod
    def from_num(cls, n):
        f = float(n) if not isinstance(n, float) else n
        return cls(NUM, f, "")

    @classmethod
    def from_str(cls, s):
        return cls(STR, 0.0, str(s))

    @classmethod
    def from_input(cls, s):
        s = str(s)
        if is_numeric_str(s):
            n = parse_strtod(s)
            return cls(NUMSTR, n, s)
        return cls(STR, 0.0, s)

    @classmethod
    def uninit(cls):
        return cls(UNINIT, 0.0, "")

    @classmethod
    def new_array(cls):
        return cls(UNINIT, 0.0, "", is_array=True, arr={})

    @property
    def is_array(self):
        return self._is_array

    @property
    def is_uninit(self):
        return self._flags == UNINIT and not self._is_array

    @property
    def has_num(self):
        return bool(self._flags & NUM)

    @property
    def has_str(self):
        return bool(self._flags & STR)

    @property
    def is_pure_str(self):
        return self._flags == STR

    def array_dict(self):
        if not self._is_array:
            self._is_array = True
            self._arr = {}
            self._flags = UNINIT
        return self._arr

    def to_num(self):
        if self._flags == UNINIT:
            return 0.0
        if self._flags & NUM:
            return self._num
        # Pure STR
        return parse_strtod(self._str)

    def to_str(self, convfmt="%.6g"):
        if self._flags == UNINIT:
            return ""
        if self._flags & STR:
            return self._str
        # Pure NUM
        return fmt_num(self._num, convfmt)

    def to_print_str(self, ofmt="%.6g"):
        if self._flags == UNINIT:
            return ""
        if self._flags & STR:
            return self._str
        return fmt_num(self._num, ofmt)

    def is_true(self):
        if self._flags == UNINIT:
            return False
        if self._flags & NUM:
            return self._num != 0.0
        return len(self._str) > 0

    def copy(self):
        if self._is_array:
            # Array copying is by reference in assignment or error
            return self
        return AwkVal(self._flags, self._num, self._str)

    def __repr__(self):
        if self._is_array:
            return f"AwkArray({self._arr})"
        if self.is_uninit:
            return "AwkVal(UNINIT)"
        if self._flags == NUMSTR:
            return f"AwkVal(NUMSTR, {self._num}, {self._str!r})"
        if self._flags == NUM:
            return f"AwkVal(NUM, {self._num})"
        return f"AwkVal(STR, {self._str!r})"

def compare_awk_vals(a: AwkVal, b: AwkVal):
    """
    Returns <0 if a < b, 0 if a == b, >0 if a > b.
    Returns None if comparison is NaN.
    """
    # If both are uninit:
    if a.is_uninit and b.is_uninit:
        return 0

    # If one is uninit and the other has NUM:
    if a.is_uninit and b.has_num:
        na = 0.0
        nb = b.to_num()
        if math.isnan(nb): return None
        return -1 if na < nb else (1 if na > nb else 0)
    if b.is_uninit and a.has_num:
        na = a.to_num()
        nb = 0.0
        if math.isnan(na): return None
        return -1 if na < nb else (1 if na > nb else 0)

    # If one is uninit and the other is pure string:
    if a.is_uninit and b.is_pure_str:
        sa = ""
        sb = b.to_str()
        return -1 if sa < sb else (1 if sa > sb else 0)
    if b.is_uninit and a.is_pure_str:
        sa = a.to_str()
        sb = ""
        return -1 if sa < sb else (1 if sa > sb else 0)

    # Both have NUM? (Both are NUM or NUMSTR)
    if a.has_num and b.has_num:
        na = a.to_num()
        nb = b.to_num()
        if math.isnan(na) or math.isnan(nb):
            return None
        return -1 if na < nb else (1 if na > nb else 0)

    # Otherwise string comparison
    sa = a.to_str()
    sb = b.to_str()
    return -1 if sa < sb else (1 if sa > sb else 0)
