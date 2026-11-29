# Runtime values, environments, and evaluator for D subset

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

class BreakSignal(Exception):
    pass

class ContinueSignal(Exception):
    pass

# Storage for dynamic arrays: shared mutable list
class DynamicArray:
    __slots__ = ('storage', 'offset', 'length', 'is_char')
    def __init__(self, storage, offset=0, length=None, is_char=False):
        self.storage = storage # list of ints (or char codes if is_char)
        self.offset = offset
        self.length = len(storage) - offset if length is None else length
        self.is_char = is_char

    def __getitem__(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index {idx} out of bounds (length {self.length})")
        return self.storage[self.offset + idx]

    def __setitem__(self, idx, val):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index {idx} out of bounds (length {self.length})")
        self.storage[self.offset + idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.length:
            raise IndexError(f"Slice range [{lo}..{hi}] out of bounds for length {self.length}")
        return DynamicArray(self.storage, self.offset + lo, hi - lo, is_char=self.is_char)

    def set_length(self, new_len):
        if new_len < 0:
            raise ValueError(f"Array length cannot be negative: {new_len}")
        if new_len == self.length:
            return
        default_val = 0
        if self.offset + self.length == len(self.storage):
            if new_len < self.length:
                self.length = new_len
            else:
                self.storage.extend([default_val] * (new_len - self.length))
                self.length = new_len
        else:
            # Sliced view: reallocate
            current = [self.storage[self.offset + i] for i in range(min(self.length, new_len))]
            if new_len > len(current):
                current.extend([default_val] * (new_len - len(current)))
            self.storage = current
            self.offset = 0
            self.length = new_len

    def append(self, val):
        if isinstance(val, (DynamicArray, StaticArray, DString)):
            elems = list(val)
        elif isinstance(val, list):
            elems = list(val)
        else:
            elems = [val]

        if self.offset + self.length == len(self.storage):
            self.storage.extend(elems)
            self.length += len(elems)
        else:
            current = [self.storage[self.offset + i] for i in range(self.length)]
            current.extend(elems)
            self.storage = current
            self.offset = 0
            self.length = len(current)

    def dup(self):
        elems = [self.storage[self.offset + i] for i in range(self.length)]
        return DynamicArray(elems, 0, len(elems), is_char=self.is_char)

    def idup(self):
        elems = [self.storage[self.offset + i] for i in range(self.length)]
        if self.is_char:
            return DString(bytes(elems))
        else:
            # If int array idup? (usually string.dup / idup)
            return DynamicArray(elems, 0, len(elems), is_char=self.is_char)

    def __len__(self):
        return self.length

    def __iter__(self):
        for i in range(self.length):
            yield self.storage[self.offset + i]

    def __eq__(self, other):
        if isinstance(other, (DynamicArray, StaticArray, DString, list)):
            if len(self) != len(other):
                return False
            return list(self) == list(other)
        return False

    def __repr__(self):
        return f"DynamicArray({list(self)})"

class StaticArray:
    __slots__ = ('elements', 'length', 'is_char')
    def __init__(self, elements, is_char=False):
        self.elements = list(elements)
        self.length = len(elements)
        self.is_char = is_char

    def __getitem__(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index {idx} out of bounds (length {self.length})")
        return self.elements[idx]

    def __setitem__(self, idx, val):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index {idx} out of bounds (length {self.length})")
        self.elements[idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.length:
            raise IndexError(f"Slice range [{lo}..{hi}] out of bounds for static array length {self.length}")
        # slicing a static array produces a shared view (DynamicArray)
        return DynamicArray(self.elements, lo, hi - lo, is_char=self.is_char)

    def dup(self):
        return DynamicArray(list(self.elements), 0, len(self.elements), is_char=self.is_char)

    def idup(self):
        if self.is_char:
            return DString(bytes(self.elements))
        return DynamicArray(list(self.elements), 0, len(self.elements), is_char=self.is_char)

    def __len__(self):
        return self.length

    def __iter__(self):
        return iter(self.elements)

    def __eq__(self, other):
        if isinstance(other, (DynamicArray, StaticArray, DString, list)):
            if len(self) != len(other):
                return False
            return list(self) == list(other)
        return False

    def copy(self):
        return StaticArray(list(self.elements), is_char=self.is_char)

    def __repr__(self):
        return f"StaticArray({self.elements})"

class DString:
    __slots__ = ('data',)
    def __init__(self, data: bytes):
        if isinstance(data, (bytes, bytearray)):
            self.data = bytes(data)
        elif isinstance(data, list):
            self.data = bytes(data)
        elif isinstance(data, DString):
            self.data = data.data
        else:
            raise TypeError(f"Cannot initialize DString with {type(data)}")

    def __getitem__(self, idx):
        if idx < 0 or idx >= len(self.data):
            raise IndexError(f"String index {idx} out of bounds (length {len(self.data)})")
        return self.data[idx]

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > len(self.data):
            raise IndexError(f"String slice range [{lo}..{hi}] out of bounds for length {len(self.data)}")
        return DString(self.data[lo:hi])

    @property
    def length(self):
        return len(self.data)

    def dup(self):
        # creates mutable char[]
        return DynamicArray(list(self.data), 0, len(self.data), is_char=True)

    def idup(self):
        return DString(self.data)

    def __len__(self):
        return len(self.data)

    def __iter__(self):
        return iter(self.data)

    def __eq__(self, other):
        if isinstance(other, (DynamicArray, StaticArray, DString, list)):
            if len(self) != len(other):
                return False
            return list(self) == list(other)
        return False

    def __repr__(self):
        return f"DString({self.data!r})"

class Box:
    __slots__ = ('val',)
    def __init__(self, val):
        self.val = val

class Scope:
    __slots__ = ('parent', 'bindings', 'exit_guards')
    def __init__(self, parent=None):
        self.parent = parent
        self.bindings = {} # name -> Box
        self.exit_guards = [] # list of statements/blocks

    def define(self, name, val):
        b = Box(val)
        self.bindings[name] = b
        return b

    def define_box(self, name, box):
        self.bindings[name] = box
        return box

    def lookup_box(self, name):
        curr = self
        while curr is not None:
            if name in curr.bindings:
                return curr.bindings[name]
            curr = curr.parent
        raise NameError(f"Undefined variable {name!r}")

    def get(self, name):
        return self.lookup_box(name).val

    def set(self, name, val):
        self.lookup_box(name).val = val

    def run_exit_guards(self, interp):
        # Run in reverse order of registration
        for stmt in reversed(self.exit_guards):
            interp.exec_statement(stmt, self)

class Delegate:
    def __init__(self, params, return_type, body_expr, body_block, env):
        self.params = params
        self.return_type = return_type
        self.body_expr = body_expr
        self.body_block = body_block
        self.env = env # Scope closure

class FunctionCallable:
    def __init__(self, func_decl, env):
        self.func_decl = func_decl
        self.env = env
