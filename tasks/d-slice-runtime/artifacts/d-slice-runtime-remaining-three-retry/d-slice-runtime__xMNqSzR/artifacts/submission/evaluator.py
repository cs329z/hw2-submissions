import d_types as types
# Runtime values and evaluation engine

class DSlice:
    def __init__(self, buffer, start, length, is_char=False, is_const=False):
        # buffer is a list
        self.buffer = buffer
        self.start = start
        self.length = length
        self.is_char = is_char
        self.is_const = is_const

    def get_element(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index {idx} out of bounds for length {self.length}")
        return self.buffer[self.start + idx]

    def set_element(self, idx, val):
        if self.is_const:
            raise RuntimeError("Cannot modify immutable string")
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Array index {idx} out of bounds for length {self.length}")
        self.buffer[self.start + idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.length:
            raise IndexError(f"Invalid slice indices [{lo} .. {hi}] for length {self.length}")
        return DSlice(self.buffer, self.start + lo, hi - lo, self.is_char, self.is_const)

    def dup(self):
        # returns mutable DSlice
        new_buf = list(self.buffer[self.start : self.start + self.length])
        return DSlice(new_buf, 0, len(new_buf), self.is_char, False)

    def idup(self):
        # returns immutable DSlice
        new_buf = list(self.buffer[self.start : self.start + self.length])
        return DSlice(new_buf, 0, len(new_buf), self.is_char, True)

    def resize(self, new_len):
        if self.is_const:
            raise RuntimeError("Cannot resize immutable string")
        if new_len < 0:
            raise IndexError("Length cannot be negative")
        if new_len == self.length:
            return
        if new_len < self.length:
            self.length = new_len
        else:
            # Grow
            # In D, if resizing dynamic array, it grows with default values.
            # If buffer has space right after start + length? To be safe and adhere to D:
            # We copy to a new buffer or extend if possible
            default_val = 0 if not self.is_char else 0
            cur_elements = self.buffer[self.start : self.start + self.length]
            extra = [default_val] * (new_len - self.length)
            self.buffer = cur_elements + extra
            self.start = 0
            self.length = new_len

    def append(self, elem_or_slice):
        if self.is_const:
            raise RuntimeError("Cannot append to immutable string")
        cur_elements = self.buffer[self.start : self.start + self.length]
        if isinstance(elem_or_slice, DSlice):
            other_elements = elem_or_slice.buffer[elem_or_slice.start : elem_or_slice.start + elem_or_slice.length]
            self.buffer = cur_elements + other_elements
            self.start = 0
            self.length = len(self.buffer)
        else:
            self.buffer = cur_elements + [elem_or_slice]
            self.start = 0
            self.length = len(self.buffer)

    def equals(self, other):
        if not isinstance(other, DSlice):
            return False
        if self.length != other.length:
            return False
        # Compare elements
        for i in range(self.length):
            if self.buffer[self.start + i] != other.buffer[other.start + i]:
                return False
        return True

    def __repr__(self):
        elems = self.buffer[self.start : self.start + self.length]
        return f"DSlice({elems}, char={self.is_char}, const={self.is_const})"

def make_string_slice(s: str):
    # Convert Python UTF-8 string to bytes, then list of byte ints
    b = list(s.encode('utf-8'))
    return DSlice(b, 0, len(b), is_char=True, is_const=True)

class DStaticArray:
    def __init__(self, buffer, is_char=False):
        self.buffer = buffer # fixed length list
        self.length = len(buffer)
        self.is_char = is_char

    def get_element(self, idx):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index {idx} out of bounds for length {self.length}")
        return self.buffer[idx]

    def set_element(self, idx, val):
        if idx < 0 or idx >= self.length:
            raise IndexError(f"Static array index {idx} out of bounds for length {self.length}")
        self.buffer[idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.length:
            raise IndexError(f"Invalid slice indices [{lo} .. {hi}] for length {self.length}")
        return DSlice(self.buffer, lo, hi - lo, self.is_char, False)

    def dup(self):
        return DSlice(list(self.buffer), 0, self.length, self.is_char, False)

    def idup(self):
        return DSlice(list(self.buffer), 0, self.length, self.is_char, True)

    def copy(self):
        return DStaticArray(list(self.buffer), self.is_char)

    def equals(self, other):
        if isinstance(other, (DSlice, DStaticArray)):
            if self.length != other.length:
                return False
            for i in range(self.length):
                v1 = self.buffer[i]
                v2 = other.get_element(i)
                if v1 != v2:
                    return False
            return True
        return False

class Box:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"Box({self.value})"

# Signal exceptions for control flow
class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value

class BreakSignal(Exception):
    pass

class ContinueSignal(Exception):
    pass

def d_div(a, b):
    if b == 0:
        raise ZeroDivisionError("Integer division by zero")
    # Integer division truncating toward zero
    res = int(a / b)
    return to_int_or_long(res, 64)

def d_mod(a, b):
    if b == 0:
        raise ZeroDivisionError("Integer modulo by zero")
    # Remainder follows truncating division: a - (a / b) * b
    q = int(a / b)
    return a - q * b

def to_int_or_long(val, bits=32, signed=True):
    if bits == 32:
        val = val & 0xFFFFFFFF
        if signed and (val & 0x80000000):
            val -= 0x100000000
    elif bits == 64:
        val = val & 0xFFFFFFFFFFFFFFFF
        if signed and (val & 0x8000000000000000):
            val -= 0x10000000000000000
    return val

def cast_value(target_type, val):
    tname = None
    if hasattr(target_type, 'name'):
        tname = target_type.name

    if tname == 'int':
        if isinstance(val, (int, bool)):
            return to_int_or_long(int(val), 32, True)
        if isinstance(val, DSlice) and val.is_char and val.length == 1:
            return to_int_or_long(val.get_element(0), 32, True)
        return to_int_or_long(int(val), 32, True)
    elif tname == 'long':
        return to_int_or_long(int(val), 64, True)
    elif tname == 'size_t':
        # size_t is unsigned 64-bit or 32-bit (64-bit on 64-bit arch)
        return to_int_or_long(int(val), 64, False)
    elif tname == 'bool':
        if isinstance(val, DSlice):
            return val.length > 0 or val.buffer is not None
        return bool(val)
    elif tname == 'char':
        return to_int_or_long(int(val), 8, False)
    elif tname == 'void':
        return None
    elif hasattr(target_type, 'elem_type'):
        # Array cast, e.g. cast(char[]) or cast(int[])
        # In our subset, array literal casting or slice casting
        return val
    return val

class Scope:
    def __init__(self, parent=None, is_function_scope=False):
        self.parent = parent
        self.is_function_scope = is_function_scope
        self.vars = {} # name -> Box
        self.guards = [] # list of statements (ScopeExitStmt)

    def define(self, name, val):
        box = Box(val)
        self.vars[name] = box
        return box

    def define_ref(self, name, box):
        self.vars[name] = box

    def lookup(self, name):
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.lookup(name)
        return None

    def add_guard(self, stmt):
        self.guards.append(stmt)

    def run_guards(self, interp):
        # Run guards in reverse order
        for stmt in reversed(self.guards):
            interp.exec_statement(stmt, self)

class DFunction:
    def __init__(self, func_decl, parent_scope):
        self.decl = func_decl
        self.parent_scope = parent_scope

    def call(self, interp, args, arg_boxes=None):
        # Create function scope
        fn_scope = Scope(self.parent_scope, is_function_scope=True)
        # Bind parameters
        for i, param in enumerate(self.decl.params):
            if param.is_ref:
                if arg_boxes and arg_boxes[i] is not None:
                    fn_scope.define_ref(param.name, arg_boxes[i])
                else:
                    raise RuntimeError(f"Expected lvalue for ref parameter {param.name}")
            else:
                val = args[i]
                # If val is DStaticArray, pass by value = copy!
                if isinstance(val, DStaticArray):
                    val = val.copy()
                # If val is DSlice, pass by value = copy slice descriptor (shares buffer)
                elif isinstance(val, DSlice):
                    val = DSlice(val.buffer, val.start, val.length, val.is_char, val.is_const)
                fn_scope.define(param.name, val)

        try:
            interp.exec_statement(self.decl.body, fn_scope)
            return None
        except ReturnSignal as ret:
            return ret.value
        finally:
            # Function scope cleanup
            fn_scope.run_guards(interp)

class DDelegate:
    def __init__(self, params, body, parent_scope):
        self.params = params
        self.body = body
        self.parent_scope = parent_scope

    def call(self, interp, args, arg_boxes=None):
        fn_scope = Scope(self.parent_scope, is_function_scope=True)
        for i, param in enumerate(self.params):
            if param.is_ref:
                if arg_boxes and arg_boxes[i] is not None:
                    fn_scope.define_ref(param.name, arg_boxes[i])
                else:
                    raise RuntimeError(f"Expected lvalue for ref parameter {param.name}")
            else:
                val = args[i]
                if isinstance(val, DStaticArray):
                    val = val.copy()
                elif isinstance(val, DSlice):
                    val = DSlice(val.buffer, val.start, val.length, val.is_char, val.is_const)
                fn_scope.define(param.name, val)

        try:
            if hasattr(self.body, 'statements'): # BlockStmt
                interp.exec_statement(self.body, fn_scope)
                return None
            else: # Expression
                return interp.eval_expression(self.body, fn_scope)
        except ReturnSignal as ret:
            return ret.value
        finally:
            fn_scope.run_guards(interp)

def default_value_for_type(t):
    import d_types as types
    if t is None:
        return 0
    if isinstance(t, types.BasicType):
        if t.name in ('int', 'long', 'size_t'):
            return 0
        elif t.name == 'bool':
            return False
        elif t.name == 'char':
            return 0 # or '\0'
        elif t.name == 'string':
            return DSlice([], 0, 0, is_char=True, is_const=True)
        elif t.name == 'void':
            return None
        elif t.name == 'auto':
            return 0
    elif isinstance(t, types.DynamicArrayType):
        is_char = isinstance(t.elem_type, types.BasicType) and t.elem_type.name == 'char'
        return DSlice([], 0, 0, is_char=is_char, is_const=False)
    elif isinstance(t, types.StaticArrayType):
        is_char = isinstance(t.elem_type, types.BasicType) and t.elem_type.name == 'char'
        default_elem = 0
        buf = [default_elem] * t.size
        return DStaticArray(buf, is_char=is_char)
    elif isinstance(t, types.DelegateType):
        return None
    return 0

class ElementRefBox:
    def __init__(self, container, index):
        self.container = container
        self.index = index

    @property
    def value(self):
        return self.container.get_element(self.index)

    @value.setter
    def value(self, val):
        self.container.set_element(self.index, val)


class Interpreter:
    def __init__(self, program):
        self.program = program
        self.global_scope = Scope()

    def run(self, entry_arg):
        # Pass 1: Declare all global functions and variables
        import ast_nodes as ast
        for decl in self.program.declarations:
            if isinstance(decl, ast.FuncDecl):
                fn = DFunction(decl, self.global_scope)
                self.global_scope.define(decl.name, fn)
            elif isinstance(decl, ast.VarDecl):
                init_val = default_value_for_type(decl.type_node)
                self.global_scope.define(decl.name, init_val)

        # Pass 2: Initialize global variables if they have initializers
        for decl in self.program.declarations:
            if isinstance(decl, ast.VarDecl) and decl.init_expr is not None:
                val = self.eval_expression(decl.init_expr, self.global_scope)
                box = self.global_scope.lookup(decl.name)
                box.value = val

        # Lookup entry function
        entry_box = self.global_scope.lookup('entry')
        if not entry_box or not isinstance(entry_box.value, DFunction):
            raise RuntimeError("No function 'long entry(int n)' found")

        res = entry_box.value.call(self, [entry_arg])
        if res is None:
            return 0
        return int(res)

    def exec_statement(self, stmt, scope):
        import ast_nodes as ast

        if isinstance(stmt, ast.BlockStmt):
            block_scope = Scope(scope)
            try:
                for s in stmt.statements:
                    self.exec_statement(s, block_scope)
            finally:
                block_scope.run_guards(self)
            return

        if isinstance(stmt, ast.VarDecl):
            val = default_value_for_type(stmt.type_node)
            if stmt.init_expr is not None:
                val = self.eval_expression(stmt.init_expr, scope)
            # If static array initialized with array literal or another static array
            if isinstance(stmt.type_node, types.StaticArrayType):
                if isinstance(val, (DSlice, DStaticArray)):
                    # copy elements into static array
                    if val.length != stmt.type_node.size:
                        raise ValueError("Static array size mismatch")
                    buf = [val.get_element(i) for i in range(val.length)]
                    val = DStaticArray(buf, is_char=val.is_char)
            scope.define(stmt.name, val)
            return

        if isinstance(stmt, ast.FuncDecl):
            # Nested function
            fn = DFunction(stmt, scope)
            scope.define(stmt.name, fn)
            return

        if isinstance(stmt, ast.ExprStmt):
            self.eval_expression(stmt.expr, scope)
            return

        if isinstance(stmt, ast.IfStmt):
            cond = self.eval_expression(stmt.cond, scope)
            if bool(cond):
                self.exec_statement(stmt.then_branch, scope)
            elif stmt.else_branch is not None:
                self.exec_statement(stmt.else_branch, scope)
            return

        if isinstance(stmt, ast.WhileStmt):
            while True:
                cond = self.eval_expression(stmt.cond, scope)
                if not bool(cond):
                    break
                try:
                    self.exec_statement(stmt.body, scope)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        if isinstance(stmt, ast.DoWhileStmt):
            while True:
                try:
                    self.exec_statement(stmt.body, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                cond = self.eval_expression(stmt.cond, scope)
                if not bool(cond):
                    break
            return

        if isinstance(stmt, ast.ForStmt):
            for_scope = Scope(scope)
            try:
                if stmt.init is not None:
                    if isinstance(stmt.init, list):
                        for decl in stmt.init:
                            self.exec_statement(decl, for_scope)
                    elif isinstance(stmt.init, ast.ASTNode):
                        if isinstance(stmt.init, ast.VarDecl):
                            self.exec_statement(stmt.init, for_scope)
                        else:
                            self.eval_expression(stmt.init, for_scope)

                while True:
                    if stmt.cond is not None:
                        cond = self.eval_expression(stmt.cond, for_scope)
                        if not bool(cond):
                            break
                    try:
                        self.exec_statement(stmt.body, for_scope)
                    except ContinueSignal:
                        pass
                    except BreakSignal:
                        break
                    if stmt.post is not None:
                        self.eval_expression(stmt.post, for_scope)
            finally:
                for_scope.run_guards(self)
            return

        if isinstance(stmt, ast.ForeachRangeStmt):
            lo = self.eval_expression(stmt.low, scope)
            hi = self.eval_expression(stmt.high, scope)
            # In D, range is lo .. hi
            # if is_reverse: hi-1 down to lo
            # else: lo up to hi-1
            step = -1 if stmt.is_reverse else 1
            rng = range(hi - 1, lo - 1, -1) if stmt.is_reverse else range(lo, hi)

            var_type, var_name, is_ref = stmt.var
            for val in rng:
                iter_scope = Scope(scope)
                iter_scope.define(var_name, val)
                try:
                    self.exec_statement(stmt.body, iter_scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    iter_scope.run_guards(self)
                    break
                finally:
                    iter_scope.run_guards(self)
            return

        if isinstance(stmt, ast.ForeachStmt):
            agg = self.eval_expression(stmt.aggregate, scope)
            if not isinstance(agg, (DSlice, DStaticArray)):
                raise TypeError(f"Cannot foreach over {type(agg)}")

            indices = range(agg.length - 1, -1, -1) if stmt.is_reverse else range(agg.length)

            # vars can be 1 or 2 vars
            # If 1 var: element
            # If 2 vars: index, element
            has_idx = (len(stmt.vars) == 2)
            if has_idx:
                idx_info, elem_info = stmt.vars
            else:
                elem_info = stmt.vars[0]

            elem_type, elem_name, is_ref = elem_info

            for i in indices:
                iter_scope = Scope(scope)
                if has_idx:
                    idx_type, idx_name, idx_ref = idx_info
                    iter_scope.define(idx_name, i)

                if is_ref:
                    # Create a ref box that modifies the array element
                    # But wait: Box is an object with .value. If modified, how does it update array?
                    # Let's create an ElementRefBox!
                    box = ElementRefBox(agg, i)
                    iter_scope.define_ref(elem_name, box)
                else:
                    iter_scope.define(elem_name, agg.get_element(i))

                try:
                    self.exec_statement(stmt.body, iter_scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    iter_scope.run_guards(self)
                    break
                finally:
                    iter_scope.run_guards(self)
            return

        if isinstance(stmt, ast.BreakStmt):
            raise BreakSignal()

        if isinstance(stmt, ast.ContinueStmt):
            raise ContinueSignal()

        if isinstance(stmt, ast.ReturnStmt):
            val = None
            if stmt.expr is not None:
                val = self.eval_expression(stmt.expr, scope)
            raise ReturnSignal(val)

        if isinstance(stmt, ast.ScopeExitStmt):
            scope.add_guard(stmt.stmt)
            return

        if isinstance(stmt, ast.AssertStmt):
            cond = self.eval_expression(stmt.expr, scope)
            if not bool(cond):
                raise AssertionError("Assertion failed")
            return

        raise RuntimeError(f"Unknown statement: {stmt}")

    def eval_expression(self, expr, scope, dollar_val=None):
        import ast_nodes as ast

        if isinstance(expr, ast.IntLiteral):
            return expr.value

        if isinstance(expr, ast.BoolLiteral):
            return expr.value

        if isinstance(expr, ast.CharLiteral):
            return ord(expr.value)

        if isinstance(expr, ast.StringLiteral):
            return make_string_slice(expr.value)

        if isinstance(expr, ast.NullLiteral):
            return DSlice([], 0, 0, is_char=False, is_const=False)

        if isinstance(expr, ast.DollarExpr):
            if dollar_val is None:
                raise RuntimeError("$ used outside of indexing or slicing")
            return dollar_val

        if isinstance(expr, ast.VarExpr):
            box = scope.lookup(expr.name)
            if box is None:
                raise NameError(f"Undefined variable {expr.name}")
            return box.value

        if isinstance(expr, ast.ArrayLiteral):
            vals = [self.eval_expression(e, scope) for e in expr.elements]
            is_char = all(isinstance(v, int) and 0 <= v <= 255 for v in vals) if False else False
            return DSlice(vals, 0, len(vals), is_char=is_char, is_const=False)

        if isinstance(expr, ast.UnaryExpr):
            val = self.eval_expression(expr.expr, scope, dollar_val)
            if expr.op == '+':
                return +val
            elif expr.op == '-':
                return -val
            elif expr.op == '!':
                return not bool(val)
            elif expr.op == '~':
                return ~val
            raise RuntimeError(f"Unknown unary op {expr.op}")

        if isinstance(expr, ast.PrefixUpdateExpr):
            # ++x or --x: evaluate lvalue, modify, return new value
            lval = self.eval_lvalue(expr.expr, scope, dollar_val)
            old = lval.value
            new_val = (old + 1) if expr.op == '++' else (old - 1)
            lval.value = new_val
            return new_val

        if isinstance(expr, ast.PostfixUpdateExpr):
            # x++ or x--: evaluate lvalue, modify, return old value
            lval = self.eval_lvalue(expr.expr, scope, dollar_val)
            old = lval.value
            new_val = (old + 1) if expr.op == '++' else (old - 1)
            lval.value = new_val
            return old

        if isinstance(expr, ast.BinaryExpr):
            # Short-circuit logical operators
            if expr.op == '&&':
                left = self.eval_expression(expr.left, scope, dollar_val)
                if not bool(left):
                    return False
                return bool(self.eval_expression(expr.right, scope, dollar_val))
            if expr.op == '||':
                left = self.eval_expression(expr.left, scope, dollar_val)
                if bool(left):
                    return True
                return bool(self.eval_expression(expr.right, scope, dollar_val))

            left = self.eval_expression(expr.left, scope, dollar_val)
            right = self.eval_expression(expr.right, scope, dollar_val)

            # String/array concatenation with ~
            if expr.op == '~':
                # Can concatenate slice with slice, slice with element, element with slice
                if isinstance(left, DSlice) and isinstance(right, DSlice):
                    is_char = left.is_char or right.is_char
                    b1 = left.buffer[left.start : left.start + left.length]
                    b2 = right.buffer[right.start : right.start + right.length]
                    return DSlice(b1 + b2, 0, len(b1) + len(b2), is_char=is_char, is_const=False)
                elif isinstance(left, DSlice):
                    b1 = left.buffer[left.start : left.start + left.length]
                    return DSlice(b1 + [right], 0, len(b1) + 1, is_char=left.is_char, is_const=False)
                elif isinstance(right, DSlice):
                    b2 = right.buffer[right.start : right.start + right.length]
                    return DSlice([left] + b2, 0, len(b2) + 1, is_char=right.is_char, is_const=False)

            if expr.op == '==':
                if isinstance(left, (DSlice, DStaticArray)):
                    return left.equals(right)
                if isinstance(right, (DSlice, DStaticArray)):
                    return right.equals(left)
                return left == right

            if expr.op == '!=':
                if isinstance(left, (DSlice, DStaticArray)):
                    return not left.equals(right)
                if isinstance(right, (DSlice, DStaticArray)):
                    return not right.equals(left)
                return left != right

            if expr.op == '+':
                return left + right
            elif expr.op == '-':
                return left - right
            elif expr.op == '*':
                return left * right
            elif expr.op == '/':
                return d_div(left, right)
            elif expr.op == '%':
                return d_mod(left, right)
            elif expr.op == '&':
                return left & right
            elif expr.op == '|':
                return left | right
            elif expr.op == '^':
                return left ^ right
            elif expr.op == '<<':
                return left << right
            elif expr.op == '>>':
                return left >> right
            elif expr.op == '>>>':
                return (left & 0xFFFFFFFFFFFFFFFF) >> right
            elif expr.op == '<':
                return left < right
            elif expr.op == '<=':
                return left <= right
            elif expr.op == '>':
                return left > right
            elif expr.op == '>=':
                return left >= right

            raise RuntimeError(f"Unknown binary operator {expr.op}")

        if isinstance(expr, ast.AssignExpr):
            # Target can be VarExpr, IndexExpr, MemberExpr (.length), or SliceExpr (slice fill or slice copy)
            if isinstance(expr.target, ast.SliceExpr):
                # Slice assignment: a[lo..hi] = val (scalar fill) or a[lo..hi] = b[] (slice copy)
                target_slice = self.eval_expression(expr.target, scope, dollar_val)
                val = self.eval_expression(expr.value, scope, dollar_val)
                if isinstance(val, (DSlice, DStaticArray)):
                    # Slice copy!
                    if target_slice.length != val.length:
                        raise ValueError(f"Slice copy length mismatch: {target_slice.length} vs {val.length}")
                    # Copy non-overlapping
                    copied_vals = [val.get_element(i) for i in range(val.length)]
                    for i, cv in enumerate(copied_vals):
                        target_slice.set_element(i, cv)
                else:
                    # Scalar fill!
                    for i in range(target_slice.length):
                        target_slice.set_element(i, val)
                return val

            lval = self.eval_lvalue(expr.target, scope, dollar_val)
            rhs = self.eval_expression(expr.value, scope, dollar_val)

            if expr.op == '=':
                # If target is static array, copy elements!
                if isinstance(lval.value, DStaticArray):
                    if not isinstance(rhs, (DSlice, DStaticArray)) or lval.value.length != rhs.length:
                        raise ValueError("Static array assignment length mismatch")
                    for i in range(lval.value.length):
                        lval.value.set_element(i, rhs.get_element(i))
                elif isinstance(lval, LengthLValue):
                    # Setting .length on dynamic array
                    lval.value = rhs
                else:
                    lval.value = rhs
                return lval.value
            elif expr.op == '~=':
                # Append to dynamic array
                # lval.value must be DSlice
                if not isinstance(lval.value, DSlice):
                    raise TypeError("~= target must be a slice")
                lval.value.append(rhs)
                return lval.value
            else:
                # Compound assignment: +=, -=, etc.
                bin_op = expr.op[:-1]
                cur = lval.value
                if bin_op == '+': new_val = cur + rhs
                elif bin_op == '-': new_val = cur - rhs
                elif bin_op == '*': new_val = cur * rhs
                elif bin_op == '/': new_val = d_div(cur, rhs)
                elif bin_op == '%': new_val = d_mod(cur, rhs)
                elif bin_op == '&': new_val = cur & rhs
                elif bin_op == '|': new_val = cur | rhs
                elif bin_op == '^': new_val = cur ^ rhs
                elif bin_op == '<<': new_val = cur << rhs
                elif bin_op == '>>': new_val = cur >> rhs
                else: raise RuntimeError(f"Unknown assign op {expr.op}")
                lval.value = new_val
                return new_val

        if isinstance(expr, ast.TernaryExpr):
            cond = self.eval_expression(expr.cond, scope, dollar_val)
            if bool(cond):
                return self.eval_expression(expr.then_expr, scope, dollar_val)
            else:
                return self.eval_expression(expr.else_expr, scope, dollar_val)

        if isinstance(expr, ast.CastExpr):
            val = self.eval_expression(expr.expr, scope, dollar_val)
            return cast_value(expr.target_type, val)

        if isinstance(expr, ast.CallExpr):
            callee = self.eval_expression(expr.callee, scope, dollar_val)
            # Evaluate arguments and check if any are lvalues for ref parameters
            # Let's inspect callee's params if available
            params = []
            if isinstance(callee, DFunction):
                params = callee.decl.params
            elif isinstance(callee, DDelegate):
                params = callee.params

            args = []
            arg_boxes = []
            for i, arg_expr in enumerate(expr.args):
                is_ref = (i < len(params) and params[i].is_ref)
                if is_ref:
                    box = self.eval_lvalue(arg_expr, scope, dollar_val)
                    arg_boxes.append(box)
                    args.append(box.value)
                else:
                    arg_boxes.append(None)
                    args.append(self.eval_expression(arg_expr, scope, dollar_val))

            if isinstance(callee, (DFunction, DDelegate)):
                return callee.call(self, args, arg_boxes)
            raise TypeError(f"Cannot call non-callable object {callee}")

        if isinstance(expr, ast.IndexExpr):
            target = self.eval_expression(expr.target, scope, dollar_val)
            if not isinstance(target, (DSlice, DStaticArray)):
                raise TypeError(f"Cannot index object of type {type(target)}")
            idx = self.eval_expression(expr.index, scope, dollar_val=target.length)
            return target.get_element(idx)

        if isinstance(expr, ast.SliceExpr):
            target = self.eval_expression(expr.target, scope, dollar_val)
            if not isinstance(target, (DSlice, DStaticArray)):
                raise TypeError(f"Cannot slice object of type {type(target)}")
            if expr.low is None and expr.high is None:
                # a[]
                return target.slice(0, target.length)
            lo = self.eval_expression(expr.low, scope, dollar_val=target.length)
            hi = self.eval_expression(expr.high, scope, dollar_val=target.length)
            return target.slice(lo, hi)

        if isinstance(expr, ast.MemberExpr):
            target = self.eval_expression(expr.target, scope, dollar_val)
            if expr.member == 'length':
                if isinstance(target, (DSlice, DStaticArray)):
                    return target.length
                raise TypeError("Object has no .length")
            elif expr.member == 'dup':
                if isinstance(target, (DSlice, DStaticArray)):
                    return target.dup()
                raise TypeError("Object has no .dup")
            elif expr.member == 'idup':
                if isinstance(target, (DSlice, DStaticArray)):
                    return target.idup()
                raise TypeError("Object has no .idup")
            raise AttributeError(f"Unknown member {expr.member}")

        if isinstance(expr, ast.LambdaExpr):
            return DDelegate(expr.params, expr.body, scope)

        raise RuntimeError(f"Unknown expression: {expr}")

    def eval_lvalue(self, expr, scope, dollar_val=None):
        import ast_nodes as ast

        if isinstance(expr, ast.VarExpr):
            box = scope.lookup(expr.name)
            if box is None:
                raise NameError(f"Undefined variable {expr.name}")
            return box

        if isinstance(expr, ast.IndexExpr):
            target = self.eval_expression(expr.target, scope, dollar_val)
            if not isinstance(target, (DSlice, DStaticArray)):
                raise TypeError(f"Cannot index object of type {type(target)}")
            idx = self.eval_expression(expr.index, scope, dollar_val=target.length)
            return ElementRefBox(target, idx)

        if isinstance(expr, ast.MemberExpr):
            if expr.member == 'length':
                target = self.eval_expression(expr.target, scope, dollar_val)
                if isinstance(target, DSlice):
                    return LengthLValue(target)
                raise TypeError("Cannot assign length to this object")

        raise RuntimeError(f"Expression is not an lvalue: {expr}")

class LengthLValue:
    def __init__(self, slice_obj):
        self.slice_obj = slice_obj

    @property
    def value(self):
        return self.slice_obj.length

    @value.setter
    def value(self, new_len):
        self.slice_obj.resize(new_len)
