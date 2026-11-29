class Storage:
    def __init__(self, elements=None, is_byte=False):
        self.is_byte = is_byte
        if elements is None:
            self.elements = bytearray() if is_byte else []
        else:
            self.elements = bytearray(elements) if is_byte else list(elements)

    def clone(self):
        return Storage(self.elements, self.is_byte)


class Slice:
    def __init__(self, storage, start, length, is_immutable=False):
        self.storage = storage
        self.start = start
        self.length = length
        self.is_immutable = is_immutable

    @property
    def is_byte(self):
        return self.storage.is_byte

    def __bool__(self):
        return self.length > 0

    def get_element(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index out of bounds: {idx} with length {self.length}")
        return self.storage.elements[self.start + idx]

    def set_element(self, idx, val):
        if self.is_immutable:
            raise TypeError("Cannot modify immutable string/slice")
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index out of bounds: {idx} with length {self.length}")
        if self.storage.is_byte:
            val = val & 0xFF
        self.storage.elements[self.start + idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < 0 or lo > hi or hi > self.length:
            raise IndexError(f"Invalid slice endpoints [{lo} .. {hi}] for length {self.length}")
        return Slice(self.storage, self.start + lo, hi - lo, self.is_immutable)

    def set_length(self, new_len):
        if self.is_immutable:
            raise TypeError("Cannot change length of immutable string")
        if new_len < 0:
            raise IndexError(f"Negative length {new_len}")
        if new_len == self.length:
            return
        if new_len > self.length:
            diff = new_len - self.length
            if self.start + self.length == len(self.storage.elements):
                if self.storage.is_byte:
                    self.storage.elements.extend(b'\x00' * diff)
                else:
                    self.storage.elements.extend([0] * diff)
                self.length = new_len
            else:
                curr_elems = [self.storage.elements[self.start + i] for i in range(self.length)]
                if self.storage.is_byte:
                    curr_elems = bytearray(curr_elems) + (b'\x00' * diff)
                else:
                    curr_elems = list(curr_elems) + ([0] * diff)
                self.storage = Storage(curr_elems, self.storage.is_byte)
                self.start = 0
                self.length = new_len
        else:
            self.length = new_len

    def dup(self):
        elems = [self.storage.elements[self.start + i] for i in range(self.length)]
        return Slice(Storage(elems, self.storage.is_byte), 0, self.length, False)

    def idup(self):
        elems = [self.storage.elements[self.start + i] for i in range(self.length)]
        return Slice(Storage(elems, self.storage.is_byte), 0, self.length, True)

    def __repr__(self):
        if self.is_byte:
            raw = bytes(self.storage.elements[self.start : self.start + self.length])
            return f"Slice(bytes={raw!r}, imm={self.is_immutable})"
        elems = [self.storage.elements[self.start + i] for i in range(self.length)]
        return f"Slice({elems!r}, imm={self.is_immutable})"


class StaticArray:
    def __init__(self, storage, length):
        self.storage = storage
        self.length = length

    @property
    def is_byte(self):
        return self.storage.is_byte

    def __bool__(self):
        return self.length > 0

    def get_element(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index out of bounds: {idx} for length {self.length}")
        return self.storage.elements[idx]

    def set_element(self, idx, val):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index out of bounds: {idx} for length {self.length}")
        if self.storage.is_byte:
            val = val & 0xFF
        self.storage.elements[idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < 0 or lo > hi or hi > self.length:
            raise IndexError(f"Invalid slice endpoints [{lo} .. {hi}] for length {self.length}")
        return Slice(self.storage, lo, hi - lo, False)

    def to_slice(self):
        return Slice(self.storage, 0, self.length, False)

    def copy_from(self, other):
        if other.length != self.length:
            raise ValueError(f"Lengths do not match in static array assignment: {self.length} vs {other.length}")
        for i in range(self.length):
            self.set_element(i, other.get_element(i))

    def dup(self):
        elems = [self.get_element(i) for i in range(self.length)]
        return Slice(Storage(elems, self.storage.is_byte), 0, self.length, False)

    def idup(self):
        elems = [self.get_element(i) for i in range(self.length)]
        return Slice(Storage(elems, self.storage.is_byte), 0, self.length, True)

    def clone_static(self):
        return StaticArray(self.storage.clone(), self.length)

    def __repr__(self):
        elems = [self.get_element(i) for i in range(self.length)]
        return f"StaticArray({elems!r})"


def d_equals(a, b):
    if isinstance(a, (Slice, StaticArray)) and isinstance(b, (Slice, StaticArray)):
        if a.length != b.length:
            return False
        for i in range(a.length):
            if a.get_element(i) != b.get_element(i):
                return False
        return True
    return a == b


def d_concat(a, b):
    if isinstance(a, (Slice, StaticArray)) and isinstance(b, (Slice, StaticArray)):
        is_byte = a.is_byte or b.is_byte
        elems = [a.get_element(i) for i in range(a.length)] + [b.get_element(i) for i in range(b.length)]
        is_immutable = getattr(a, 'is_immutable', False) and getattr(b, 'is_immutable', False)
        return Slice(Storage(elems, is_byte), 0, len(elems), is_immutable)
    elif isinstance(a, (Slice, StaticArray)):
        is_byte = a.is_byte
        val = b & 0xFF if is_byte else b
        elems = [a.get_element(i) for i in range(a.length)] + [val]
        is_immutable = getattr(a, 'is_immutable', False)
        return Slice(Storage(elems, is_byte), 0, len(elems), is_immutable)
    elif isinstance(b, (Slice, StaticArray)):
        is_byte = b.is_byte
        val = a & 0xFF if is_byte else a
        elems = [val] + [b.get_element(i) for i in range(b.length)]
        is_immutable = getattr(b, 'is_immutable', False)
        return Slice(Storage(elems, is_byte), 0, len(elems), is_immutable)
    else:
        raise TypeError(f"Cannot concatenate {type(a)} and {type(b)}")


class Box:
    __slots__ = ('value',)
    def __init__(self, value=None):
        self.value = value


class LValue:
    def get(self):
        raise NotImplementedError
    def set(self, val):
        raise NotImplementedError


class VarLValue(LValue):
    def __init__(self, box):
        self.box = box

    def get(self):
        return self.box.value

    def set(self, val):
        if isinstance(self.box.value, StaticArray):
            self.box.value.copy_from(val)
        else:
            self.box.value = val


class IndexLValue(LValue):
    def __init__(self, array_or_slice, index):
        self.array_or_slice = array_or_slice
        self.index = index

    def get(self):
        return self.array_or_slice.get_element(self.index)

    def set(self, val):
        self.array_or_slice.set_element(self.index, val)


class SliceLValue(LValue):
    def __init__(self, array_or_slice, lo, hi):
        self.array_or_slice = array_or_slice
        self.lo = lo
        self.hi = hi

    def get(self):
        return self.array_or_slice.slice(self.lo, self.hi)

    def set(self, val):
        slice_len = self.hi - self.lo
        if isinstance(val, (Slice, StaticArray)):
            if val.length != slice_len:
                raise ValueError(f"Lengths do not match for slice copy: {slice_len} vs {val.length}")
            rhs_elems = [val.get_element(i) for i in range(val.length)]
            for i in range(slice_len):
                self.array_or_slice.set_element(self.lo + i, rhs_elems[i])
        else:
            for i in range(self.lo, self.hi):
                self.array_or_slice.set_element(i, val)


class MemberLengthLValue(LValue):
    def __init__(self, slice_obj):
        self.slice_obj = slice_obj

    def get(self):
        return self.slice_obj.length

    def set(self, val):
        self.slice_obj.set_length(val)


class LValueBox:
    __slots__ = ('lvalue',)
    def __init__(self, lvalue):
        self.lvalue = lvalue

    @property
    def value(self):
        return self.lvalue.get()

    @value.setter
    def value(self, val):
        self.lvalue.set(val)


class Env:
    def __init__(self, parent=None):
        self.bindings = {}
        self.parent = parent

    def define(self, name, box):
        self.bindings[name] = box

    def lookup_box(self, name):
        if name in self.bindings:
            return self.bindings[name]
        if self.parent:
            return self.parent.lookup_box(name)
        return None

    def get(self, name):
        box = self.lookup_box(name)
        if box is None:
            raise NameError(f"Undefined variable: {name!r}")
        return box.value

    def set(self, name, val):
        box = self.lookup_box(name)
        if box is None:
            raise NameError(f"Undefined variable: {name!r}")
        box.value = val


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Function:
    def __init__(self, name, params, body, captured_env):
        self.name = name
        self.params = params
        self.body = body
        self.captured_env = captured_env


def default_value_for_type(t):
    if t is None or t.name == 'auto':
        return 0
    if t.is_array:
        if t.array_len is not None:
            is_byte = (t.name == 'char')
            elems = bytearray(t.array_len) if is_byte else [0] * t.array_len
            return StaticArray(Storage(elems, is_byte), t.array_len)
        else:
            is_byte = (t.name == 'char')
            return Slice(Storage([], is_byte), 0, 0, False)
    if t.name == 'string':
        return Slice(Storage(b"", is_byte=True), 0, 0, True)
    if t.name == 'bool':
        return False
    if t.name == 'char':
        return 0
    if t.name in ('int', 'long', 'size_t'):
        return 0
    return None


def apply_cast(target_type, val):
    tname = target_type.name
    if tname == 'int':
        val = int(val) & 0xFFFFFFFF
        if val >= 0x80000000:
            val -= 0x100000000
        return val
    elif tname == 'long':
        val = int(val) & 0xFFFFFFFFFFFFFFFF
        if val >= 0x8000000000000000:
            val -= 0x10000000000000000
        return val
    elif tname == 'char':
        return int(val) & 0xFF
    elif tname == 'bool':
        return bool(val)
    elif tname == 'size_t':
        return int(val) & 0xFFFFFFFFFFFFFFFF
    return val


def d_div(a, b):
    if b == 0:
        raise ZeroDivisionError("Division by zero")
    res = abs(a) // abs(b)
    if (a < 0) ^ (b < 0):
        res = -res
    return res


def d_mod(a, b):
    if b == 0:
        raise ZeroDivisionError("Modulo by zero")
    q = d_div(a, b)
    return a - q * b
