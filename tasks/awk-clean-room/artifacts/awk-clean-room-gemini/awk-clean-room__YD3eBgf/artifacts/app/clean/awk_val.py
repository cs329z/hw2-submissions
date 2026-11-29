import math
import re

FLOAT_RE = re.compile(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?')

def parse_num(s):
    s = s.strip()
    if not s:
        return 0.0
    s_lower = s.lower()
    if s_lower.startswith(('0x', '+0x', '-0x')):
        return 0.0
    if s_lower == '+nan':
        return float('nan')
    if s_lower == '-nan':
        return float('-nan')
    if s_lower == '+inf':
        return float('inf')
    if s_lower == '-inf':
        return float('-inf')
    if s_lower.startswith(('nan', 'inf')):
        return 0.0
    m = FLOAT_RE.match(s)
    if m:
        try:
            return float(m.group(0))
        except ValueError:
            return 0.0
    return 0.0

def is_numeric_string(s):
    s_str = s.strip()
    if not s_str:
        return False
    s_lower = s_str.lower()
    if s_lower.startswith(('0x', '+0x', '-0x')):
        return False
    if s_lower in ('+nan', '-nan', '+inf', '-inf'):
        return True
    if s_lower.startswith(('nan', 'inf')):
        return False
    m = FLOAT_RE.match(s_str)
    if m and m.end() == len(s_str):
        return True
    return False

def format_number(n, fmt="%.6g"):
    if math.isnan(n):
        return "-nan" if math.copysign(1.0, n) < 0 else "+nan"
    if math.isinf(n):
        return "-inf" if n < 0 else "+inf"
    if n == 0.0:
        return "0"
    if math.fmod(n, 1.0) == 0.0 and abs(n) < 1e15:
        return str(int(n))
    try:
        return fmt % n
    except Exception:
        return "%.6g" % n

class Val:
    __slots__ = ('_num', '_str', 'has_num', 'has_str', 'is_num_str')

    def __init__(self, num=0.0, s=None, has_num=False, has_str=False, is_num_str=False):
        self._num = float(num) if has_num else 0.0
        self._str = s
        self.has_num = has_num
        self.has_str = has_str
        self.is_num_str = is_num_str

    @classmethod
    def from_num(cls, n):
        return cls(num=n, has_num=True, has_str=False, is_num_str=False)

    @classmethod
    def from_str(cls, s):
        return cls(num=0.0, s=s, has_num=False, has_str=True, is_num_str=False)

    @classmethod
    def from_field(cls, s):
        if is_numeric_string(s):
            n = parse_num(s)
            return cls(num=n, s=s, has_num=True, has_str=True, is_num_str=True)
        else:
            return cls(num=0.0, s=s, has_num=False, has_str=True, is_num_str=False)

    @classmethod
    def uninit(cls):
        return cls(num=0.0, s="", has_num=False, has_str=False, is_num_str=False)

    def is_uninit(self):
        return not self.has_num and not self.has_str

    def to_num(self):
        if self.has_num:
            return self._num
        if self.has_str and self._str:
            return parse_num(self._str)
        return 0.0

    def to_str(self, convfmt="%.6g"):
        if self.has_str and self._str is not None:
            return self._str
        if self.has_num:
            return format_number(self._num, convfmt)
        return ""

    def to_print_str(self, ofmt="%.6g"):
        # print uses OFMT for pure numbers or unconverted numbers
        if self.has_str and not self.is_num_str:
            return self._str
        if self.has_num:
            return format_number(self._num, ofmt)
        if self.has_str:
            return self._str
        return ""

    def is_true(self):
        if self.is_uninit():
            return False
        if self.is_num_str or (self.has_num and not self.has_str):
            return self.to_num() != 0.0
        if self.has_str:
            return self._str != ""
        return self.to_num() != 0.0

    def copy(self):
        return Val(num=self._num, s=self._str, has_num=self.has_num, has_str=self.has_str, is_num_str=self.is_num_str)

def compare_vals(v1, v2, convfmt="%.6g"):
    # If one is uninit:
    if v1.is_uninit() and v2.is_uninit():
        return 0
    if v1.is_uninit():
        if v2.has_num and not v2.has_str:
            n2 = v2.to_num()
            return 0 if n2 == 0.0 else (-1 if 0.0 < n2 else 1)
        else:
            s2 = v2.to_str(convfmt)
            return 0 if s2 == "" else (-1 if "" < s2 else 1)
    if v2.is_uninit():
        if v1.has_num and not v1.has_str:
            n1 = v1.to_num()
            return 0 if n1 == 0.0 else (-1 if n1 < 0.0 else 1)
        else:
            s1 = v1.to_str(convfmt)
            return 0 if s1 == "" else (-1 if s1 < "" else 1)

    is_num1 = (v1.has_num and not v1.has_str) or v1.is_num_str
    is_num2 = (v2.has_num and not v2.has_str) or v2.is_num_str

    if is_num1 and is_num2:
        n1 = v1.to_num()
        n2 = v2.to_num()
        if n1 < n2:
            return -1
        elif n1 > n2:
            return 1
        return 0
    else:
        s1 = v1.to_str(convfmt)
        s2 = v2.to_str(convfmt)
        if s1 < s2:
            return -1
        elif s1 > s2:
            return 1
        return 0
