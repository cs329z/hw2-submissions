"""D scripting runtime data types and values."""


def to_int32(val: int) -> int:
    val = val % (1 << 32)
    if val >= (1 << 31):
        val -= (1 << 32)
    return val


def to_int64(val: int) -> int:
    val = val % (1 << 64)
    if val >= (1 << 63):
        val -= (1 << 64)
    return val


def int_div(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("Division by zero")
    sign = -1 if (a < 0) ^ (b < 0) else 1
    return sign * (abs(a) // abs(b))


def int_mod(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("Modulo by zero")
    q = int_div(a, b)
    return a - q * b


class Storage:
    def __init__(self, data, is_immutable: bool = False):
        # data is either list (for int/etc) or bytearray (for char/string)
        self.data = data
        self.is_immutable = is_immutable


class Slice:
    def __init__(self, storage: Storage | None, offset: int = 0, length: int | None = None, is_static: bool = False):
        self.storage = storage
        self.offset = offset
        if length is None:
            self.length = (len(storage.data) - offset) if storage else 0
        else:
            self.length = length
        self.is_static = is_static

    @property
    def is_string(self) -> bool:
        return self.storage is not None and isinstance(self.storage.data, bytearray) and self.storage.is_immutable

    @property
    def is_char_array(self) -> bool:
        return self.storage is not None and isinstance(self.storage.data, bytearray) and not self.storage.is_immutable

    def get_element(self, idx: int):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index out of bounds: index {idx}, length {self.length}")
        assert self.storage is not None
        return self.storage.data[self.offset + idx]

    def set_element(self, idx: int, val):
        if self.storage is not None and self.storage.is_immutable:
            raise RuntimeError("Cannot mutate immutable string")
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index out of bounds: index {idx}, length {self.length}")
        assert self.storage is not None
        if isinstance(self.storage.data, bytearray):
            self.storage.data[self.offset + idx] = val & 0xFF
        else:
            self.storage.data[self.offset + idx] = val

    def slice(self, lo: int, hi: int) -> "Slice":
        if lo < 0 or hi < lo or hi > self.length:
            raise IndexError(f"Invalid slice range [{lo}..{hi}] for length {self.length}")
        return Slice(self.storage, self.offset + lo, hi - lo, is_static=False)

    def to_list(self) -> list:
        if self.storage is None or self.length == 0:
            return []
        return [self.storage.data[self.offset + i] for i in range(self.length)]

    def set_length(self, new_len: int):
        if self.is_static:
            raise RuntimeError("Cannot change length of static array")
        if self.storage is not None and self.storage.is_immutable:
            raise RuntimeError("Cannot change length of immutable string")
        if new_len < 0:
            raise ValueError(f"Array length cannot be negative: {new_len}")
        if new_len <= self.length:
            self.length = new_len
        else:
            # Need to grow. Allocate new storage
            old_elems = self.to_list()
            is_bytes = self.storage is not None and isinstance(self.storage.data, bytearray)
            if is_bytes:
                new_data = bytearray(old_elems + [0] * (new_len - len(old_elems)))
            else:
                new_data = list(old_elems + [0] * (new_len - len(old_elems)))
            self.storage = Storage(new_data, is_immutable=False)
            self.offset = 0
            self.length = new_len

    def dup(self) -> "Slice":
        if self.storage is None:
            data = bytearray() if self.is_string or self.is_char_array else []
            return Slice(Storage(data, is_immutable=False), 0, 0, is_static=False)
        if isinstance(self.storage.data, bytearray):
            raw = bytearray(self.storage.data[self.offset : self.offset + self.length])
            return Slice(Storage(raw, is_immutable=False), 0, len(raw), is_static=False)
        else:
            raw = list(self.storage.data[self.offset : self.offset + self.length])
            return Slice(Storage(raw, is_immutable=False), 0, len(raw), is_static=False)

    def idup(self) -> "Slice":
        if self.storage is None:
            return Slice(Storage(bytearray(), is_immutable=True), 0, 0, is_static=False)
        raw = bytearray(self.storage.data[self.offset : self.offset + self.length])
        return Slice(Storage(raw, is_immutable=True), 0, len(raw), is_static=False)

    def __eq__(self, other) -> bool:
        if other is None:
            return self.length == 0
        if not isinstance(other, Slice):
            return False
        if self.length != other.length:
            return False
        for i in range(self.length):
            if self.get_element(i) != other.get_element(i):
                return False
        return True

    def __repr__(self) -> str:
        return f"Slice(len={self.length}, elems={self.to_list()})"


def copy_descriptor(val):
    if isinstance(val, Slice):
        return Slice(val.storage, val.offset, val.length, is_static=val.is_static)
    return val


class Cell:
    def __init__(self, value):
        self.value = value


class RefCell:
    def __init__(self, getter, setter):
        self._getter = getter
        self._setter = setter

    @property
    def value(self):
        return self._getter()

    @value.setter
    def value(self, v):
        self._setter(v)


class Delegate:
    def __init__(self, params, body, env, return_type=None):
        self.params = params
        self.body = body
        self.env = env
        self.return_type = return_type


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass
