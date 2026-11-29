import math
import re

_NUM_STR_RE = re.compile(r'^\s*[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\s*$')
_LEADING_NUM_RE = re.compile(r'^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')

class AwkFatalError(Exception):
    def __init__(self, msg, lineno=1):
        super().__init__(msg)
        self.msg = msg
        self.lineno = lineno

class AwkWarning(Exception):
    pass

def parse_awk_number(s: str) -> float:
    # AWK number parsing:
    # Strip leading whitespace
    stripped = s.lstrip(' \t\r\n\f\v')
    if not stripped:
        return 0.0
    low = stripped.lower()
    if low.startswith('+nan'):
        return float('nan')
    if low.startswith('-nan'):
        return float('-nan')
    if low.startswith('+inf'):
        return float('inf')
    if low.startswith('-inf'):
        return float('-inf')
    if low.startswith('nan') or low.startswith('inf'):
        return 0.0
    if low.startswith('0x') or low.startswith('+0x') or low.startswith('-0x'):
        return 0.0
    m = _LEADING_NUM_RE.match(stripped)
    if m:
        try:
            return float(m.group(0))
        except ValueError:
            return 0.0
    return 0.0

def format_awk_number(val: float, fmt: str = "%.6g") -> str:
    if math.isnan(val):
        # NaNs can have signs in awk
        if math.copysign(1.0, val) < 0:
            return "-nan"
        return "+nan"
    if math.isinf(val):
        if val < 0:
            return "-inf"
        return "+inf"
    if val == 0.0:
        return "0"
    if math.fmod(val, 1.0) == 0.0:
        # Formatted as integer
        return "%.0f" % val
    try:
        res = fmt % val
        return res
    except Exception:
        return "%.6g" % val

class AwkValue:
    __slots__ = ('_num', '_str', 'is_null', 'is_num', 'is_num_str')

    def __init__(self, num=None, s=None, is_null=False, is_num_str=False):
        self.is_null = is_null
        self._num = num
        self._str = s
        self.is_num = (num is not None)
        self.is_num_str = is_num_str

    @classmethod
    def null(cls):
        return cls(is_null=True)

    @classmethod
    def from_num(cls, n: float):
        return cls(num=float(n))

    @classmethod
    def from_str(cls, s: str):
        return cls(s=str(s))

    @classmethod
    def from_field(cls, s: str):
        # From input field: check if numeric string
        s_str = str(s)
        stripped = s_str.strip(' \t\r\n\f\v')
        low = stripped.lower()
        if low in ('+nan', '-nan', '+inf', '-inf'):
            n = parse_awk_number(stripped)
            return cls(num=n, s=s_str, is_num_str=True)
        if _NUM_STR_RE.match(s_str):
            n = parse_awk_number(s_str)
            return cls(num=n, s=s_str, is_num_str=True)
        return cls(s=s_str)

    def to_num(self) -> float:
        if self._num is not None:
            return self._num
        if self.is_null:
            return 0.0
        n = parse_awk_number(self._str)
        return n

    def to_str(self, fmt: str = "%.6g") -> str:
        if self._str is not None:
            return self._str
        if self.is_null:
            return ""
        if self._num is not None:
            return format_awk_number(self._num, fmt)
        return ""

    def is_truthy(self) -> bool:
        if self.is_num or self.is_num_str:
            return self.to_num() != 0.0
        if self.is_null:
            return False
        return len(self._str) > 0

    def copy(self):
        v = AwkValue(num=self._num, s=self._str, is_null=self.is_null, is_num_str=self.is_num_str)
        return v

    def __repr__(self):
        return f"AwkValue(num={self._num}, str={self._str!r}, null={self.is_null}, num_str={self.is_num_str})"

def awk_compare(a: AwkValue, b: AwkValue) -> int:
    a_is_num = (a.is_num or a.is_num_str)
    b_is_num = (b.is_num or b.is_num_str)

    if a_is_num and b_is_num:
        na = a.to_num()
        nb = b.to_num()
        if math.isnan(na) or math.isnan(nb):
            return 999  # Special value for NaN comparison
        if na < nb:
            return -1
        elif na > nb:
            return 1
        else:
            return 0
    elif a.is_null and b_is_num:
        na = 0.0
        nb = b.to_num()
        if math.isnan(nb): return 999
        return -1 if na < nb else (1 if na > nb else 0)
    elif b.is_null and a_is_num:
        na = a.to_num()
        nb = 0.0
        if math.isnan(na): return 999
        return -1 if na < nb else (1 if na > nb else 0)
    elif a.is_null and b.is_null:
        return 0
    else:
        sa = a.to_str()
        sb = b.to_str()
        if sa < sb:
            return -1
        elif sa > sb:
            return 1
        else:
            return 0

def awk_eq(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return False
    return cmp == 0

def awk_ne(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return True
    return cmp != 0

def awk_lt(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return False
    return cmp < 0

def awk_le(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return False
    return cmp <= 0

def awk_gt(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return False
    return cmp > 0

def awk_ge(a: AwkValue, b: AwkValue) -> bool:
    cmp = awk_compare(a, b)
    if cmp == 999: return False
    return cmp >= 0

def awk_add(a: AwkValue, b: AwkValue) -> AwkValue:
    return AwkValue.from_num(a.to_num() + b.to_num())

def awk_sub_op(a: AwkValue, b: AwkValue) -> AwkValue:
    return AwkValue.from_num(a.to_num() - b.to_num())

def awk_mul(a: AwkValue, b: AwkValue) -> AwkValue:
    return AwkValue.from_num(a.to_num() * b.to_num())

def awk_div(a: AwkValue, b: AwkValue, lineno: int = 1) -> AwkValue:
    div = b.to_num()
    if div == 0.0:
        raise AwkFatalError("division by zero", lineno)
    return AwkValue.from_num(a.to_num() / div)

def awk_mod(a: AwkValue, b: AwkValue, lineno: int = 1) -> AwkValue:
    div = b.to_num()
    if div == 0.0:
        raise AwkFatalError("division by zero in mod", lineno)
    return AwkValue.from_num(math.fmod(a.to_num(), div))

def awk_pow(a: AwkValue, b: AwkValue, lineno: int = 1, warn_cb = None) -> AwkValue:
    base = a.to_num()
    exp = b.to_num()
    if base < 0.0 and math.fmod(exp, 1.0) != 0.0:
        if warn_cb: warn_cb("pow argument out of domain", lineno)
        return AwkValue.from_num(1.0)
    if base == 0.0 and exp <= 0.0:
        if warn_cb: warn_cb("pow result out of range", lineno)
        return AwkValue.from_num(1.0)
    try:
        res = math.pow(base, exp)
        if math.isinf(res) or math.isnan(res):
            if warn_cb: warn_cb("pow result out of range", lineno)
            return AwkValue.from_num(1.0)
        return AwkValue.from_num(res)
    except OverflowError:
        if warn_cb: warn_cb("pow result out of range", lineno)
        return AwkValue.from_num(1.0)
    except ValueError:
        if warn_cb: warn_cb("pow argument out of domain", lineno)
        return AwkValue.from_num(1.0)
