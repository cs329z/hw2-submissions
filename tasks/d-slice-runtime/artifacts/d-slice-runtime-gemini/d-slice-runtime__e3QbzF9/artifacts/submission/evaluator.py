class ArrayRefBox(list):
    def __init__(self, arr, idx):
        self.arr = arr
        self.idx = idx
        super().__init__([arr.get(idx)])

    def __getitem__(self, item):
        return self.arr.get(self.idx)

    def __setitem__(self, item, value):
        self.arr.set(self.idx, value)


from d_ast import *

class DRuntimeError(Exception):
    pass

class ReturnException(Exception):
    def __init__(self, value):
        self.value = value

class BreakException(Exception):
    pass

class ContinueException(Exception):
    pass

class DArray:
    def __init__(self, buffer, offset, length, is_char=False, is_immutable=False):
        self.buffer = buffer # list of ints or bytearray
        self.offset = offset
        self.length = length
        self.is_char = is_char
        self.is_immutable = is_immutable

    def get(self, idx):
        if idx < 0 or idx >= self.length:
            raise DRuntimeError(f"Array index out of bounds: index {idx}, length {self.length}")
        return self.buffer[self.offset + idx]

    def set(self, idx, val):
        if self.is_immutable:
            raise DRuntimeError("Cannot modify immutable string or array")
        if idx < 0 or idx >= self.length:
            raise DRuntimeError(f"Array index out of bounds: index {idx}, length {self.length}")
        if self.is_char:
            val = val & 0xFF
        self.buffer[self.offset + idx] = val

    def slice(self, low, high):
        if low is None:
            low = 0
        if high is None:
            high = self.length
        if low < 0 or high < low or high > self.length:
            raise DRuntimeError(f"Invalid slice bounds [{low} .. {high}] on array of length {self.length}")
        return DArray(self.buffer, self.offset + low, high - low, self.is_char, self.is_immutable)

    def set_length(self, new_len):
        if self.is_immutable:
            raise DRuntimeError("Cannot change length of immutable array")
        if new_len < 0:
            raise DRuntimeError(f"Negative array length: {new_len}")
        if new_len <= self.length:
            self.length = new_len
        else:
            # Need to grow
            needed = self.offset + new_len
            if needed > len(self.buffer):
                growth = needed - len(self.buffer)
                default_elem = 0
                if self.is_char:
                    self.buffer.extend(b'\x00' * growth)
                else:
                    self.buffer.extend([default_elem] * growth)
            else:
                for k in range(self.offset + self.length, self.offset + new_len):
                    self.buffer[k] = 0
            self.length = new_len

    def append(self, elem_or_arr):
        if self.is_immutable:
            raise DRuntimeError("Cannot append to immutable array")
        if isinstance(elem_or_arr, DArray):
            if elem_or_arr.is_char != self.is_char:
                raise DRuntimeError("Mismatched element types in append")
            to_add = [elem_or_arr.get(k) for k in range(elem_or_arr.length)]
        elif isinstance(elem_or_arr, (bytes, bytearray)):
            to_add = list(elem_or_arr)
        else:
            to_add = [elem_or_arr & 0xFF if self.is_char else elem_or_arr]

        # Allocate new buffer to preserve independent growth / slice semantics
        curr_elems = [self.get(k) for k in range(self.length)]
        new_elems = curr_elems + to_add
        if self.is_char:
            self.buffer = bytearray(new_elems)
        else:
            self.buffer = list(new_elems)
        self.offset = 0
        self.length = len(new_elems)

    def dup(self):
        # Creates a mutable copy
        copied = [self.get(k) for k in range(self.length)]
        buf = bytearray(copied) if self.is_char else list(copied)
        return DArray(buf, 0, len(buf), self.is_char, is_immutable=False)

    def idup(self):
        # Creates an immutable copy
        copied = [self.get(k) for k in range(self.length)]
        buf = bytearray(copied) if self.is_char else list(copied)
        return DArray(buf, 0, len(buf), self.is_char, is_immutable=True)

    def to_bytes(self):
        if self.is_char:
            return bytes([self.get(k) for k in range(self.length)])
        raise DRuntimeError("Cannot convert non-char array to bytes")

    def __eq__(self, other):
        if not isinstance(other, DArray):
            return False
        if self.length != other.length:
            return False
        for k in range(self.length):
            if self.get(k) != other.get(k):
                return False
        return True

    def __repr__(self):
        if self.is_char:
            return f"DArray(char, {self.to_bytes()!r})"
        elems = [self.get(k) for k in range(self.length)]
        return f"DArray(int, {elems!r})"

class DStaticArray:
    def __init__(self, size, is_char=False):
        self.size = size
        self.is_char = is_char
        self.buffer = bytearray(size) if is_char else [0] * size

    def get(self, idx):
        if idx < 0 or idx >= self.size:
            raise DRuntimeError(f"Static array index out of bounds: {idx} not in 0..{self.size}")
        return self.buffer[idx]

    def set(self, idx, val):
        if idx < 0 or idx >= self.size:
            raise DRuntimeError(f"Static array index out of bounds: {idx} not in 0..{self.size}")
        if self.is_char:
            val = val & 0xFF
        self.buffer[idx] = val

    def as_slice(self):
        return DArray(self.buffer, 0, self.size, self.is_char, is_immutable=False)

    def copy_from(self, src):
        if isinstance(src, DStaticArray):
            if src.size != self.size:
                raise DRuntimeError(f"Length mismatch in static array assignment: {self.size} != {src.size}")
            for k in range(self.size):
                self.buffer[k] = src.buffer[k]
        elif isinstance(src, DArray):
            if src.length != self.size:
                raise DRuntimeError(f"Length mismatch in static array assignment: {self.size} != {src.length}")
            for k in range(self.size):
                self.buffer[k] = src.get(k)
        elif isinstance(src, list):
            if len(src) != self.size:
                raise DRuntimeError(f"Length mismatch in static array assignment: {self.size} != {len(src)}")
            for k in range(self.size):
                self.buffer[k] = src[k]
        else:
            raise DRuntimeError("Invalid static array assignment source")

class DFunction:
    def __init__(self, func_decl, closure_env, evaluator):
        self.func_decl = func_decl
        self.closure_env = closure_env
        self.evaluator = evaluator

    def __call__(self, *args):
        return self.evaluator.call_function(self, args)

class DDelegate:
    def __init__(self, lambda_expr, closure_env, evaluator):
        self.lambda_expr = lambda_expr
        self.closure_env = closure_env
        self.evaluator = evaluator

    def __call__(self, *args):
        return self.evaluator.call_delegate(self, args)

class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.bindings = {} # name -> [value] (mutable box)

    def declare(self, name, value):
        box = [value]
        self.bindings[name] = box
        return box

    def declare_ref(self, name, box):
        self.bindings[name] = box
        return box

    def lookup_box(self, name):
        if name in self.bindings:
            return self.bindings[name]
        if self.parent:
            return self.parent.lookup_box(name)
        raise DRuntimeError(f"Undefined identifier: {name}")

    def get(self, name):
        return self.lookup_box(name)[0]

    def set(self, name, value):
        self.lookup_box(name)[0] = value

def d_div(a, b):
    if b == 0:
        raise DRuntimeError("Division by zero")
    sign = -1 if (a < 0) ^ (b < 0) else 1
    return sign * (abs(a) // abs(b))

def d_mod(a, b):
    if b == 0:
        raise DRuntimeError("Modulo by zero")
    sign = -1 if a < 0 else 1
    return sign * (abs(a) % abs(b))

def cast_value(target_type, val):
    tname = target_type.name if isinstance(target_type, BasicType) else None
    if tname in ('int', 'size_t'):
        # 32-bit signed int
        v = int(val) & 0xFFFFFFFF
        if v >= 0x80000000:
            v -= 0x100000000
        return v
    elif tname == 'long':
        # 64-bit signed int
        v = int(val) & 0xFFFFFFFFFFFFFFFF
        if v >= 0x8000000000000000:
            v -= 0x10000000000000000
        return v
    elif tname == 'bool':
        return bool(val)
    elif tname == 'char':
        return int(val) & 0xFF
    elif tname == 'void':
        return None
    elif isinstance(target_type, ArrayType):
        # Cast array or string
        if isinstance(val, DArray):
            return val
        elif isinstance(val, DStaticArray):
            return val.as_slice()
    return val

def default_value_for_type(type_node, evaluator=None, env=None):
    if isinstance(type_node, BasicType):
        if type_node.name in ('int', 'long', 'size_t'):
            return 0
        elif type_node.name == 'bool':
            return False
        elif type_node.name == 'char':
            return 0xFF # In D, char.init is 0xFF, but 0 or 0xFF
        elif type_node.name == 'string':
            return DArray(bytearray(), 0, 0, is_char=True, is_immutable=True)
        elif type_node.name == 'void':
            return None
    elif isinstance(type_node, ArrayType):
        if type_node.size_expr is not None:
            # Static array
            size = evaluator.eval_expr(type_node.size_expr, env)
            is_char = (isinstance(type_node.elem_type, BasicType) and type_node.elem_type.name == 'char')
            return DStaticArray(size, is_char)
        else:
            # Dynamic array
            is_char = (isinstance(type_node.elem_type, BasicType) and type_node.elem_type.name == 'char')
            return DArray(bytearray() if is_char else [], 0, 0, is_char=is_char, is_immutable=False)
    elif isinstance(type_node, DelegateType):
        return None
    return 0

class Evaluator:
    def __init__(self):
        self.global_env = Environment()
        self.scope_guards_stack = [] # stack of lists of (guard_fn, env)

    def execute_program(self, decls, entry_arg):
        # First pass: register all functions and global variables
        for decl in decls:
            if isinstance(decl, FuncDecl):
                # Bind function in global env
                dfunc = DFunction(decl, self.global_env, self)
                self.global_env.declare(decl.name, dfunc)
            elif isinstance(decl, VarDecl):
                val = default_value_for_type(decl.type_node, self, self.global_env)
                if decl.init_expr:
                    init_val = self.eval_expr(decl.init_expr, self.global_env)
                    if isinstance(val, DStaticArray):
                        val.copy_from(init_val)
                    else:
                        if isinstance(init_val, DStaticArray):
                            val = DStaticArray(init_val.size, init_val.is_char)
                            val.copy_from(init_val)
                        else:
                            val = init_val
                self.global_env.declare(decl.name, val)
            elif isinstance(decl, VarDeclList):
                for vd in decl.decls:
                    val = default_value_for_type(vd.type_node, self, self.global_env)
                    if vd.init_expr:
                        init_val = self.eval_expr(vd.init_expr, self.global_env)
                        if isinstance(val, DStaticArray):
                            val.copy_from(init_val)
                        else:
                            if isinstance(init_val, DStaticArray):
                                val = DStaticArray(init_val.size, init_val.is_char)
                                val.copy_from(init_val)
                            else:
                                val = init_val
                    self.global_env.declare(vd.name, val)

        # Call entry(entry_arg)
        entry_func = self.global_env.get('entry')
        return entry_func(entry_arg)

    def call_function(self, dfunc, args):
        decl = dfunc.func_decl
        if len(args) != len(decl.params):
            raise DRuntimeError(f"Function {decl.name} expected {len(decl.params)} args, got {len(args)}")

        call_env = Environment(dfunc.closure_env)
        for param, arg in zip(decl.params, args):
            if param.is_ref:
                # arg must be a box or we box it if not
                if isinstance(arg, list) and len(arg) == 1:
                    call_env.declare_ref(param.name, arg)
                else:
                    call_env.declare(param.name, arg)
            else:
                # By-value pass
                val = arg[0] if (isinstance(arg, list) and len(arg) == 1) else arg
                # If static array, pass by value means copy elements!
                if isinstance(val, DStaticArray):
                    copied = DStaticArray(val.size, val.is_char)
                    copied.copy_from(val)
                    val = copied
                elif isinstance(val, DArray):
                    # Copy descriptor
                    val = DArray(val.buffer, val.offset, val.length, val.is_char, val.is_immutable)
                call_env.declare(param.name, val)

        start_depth = len(self.scope_guards_stack)
        try:
            self.eval_block(decl.body, call_env)
        except ReturnException as ret:
            self.unwind_scopes_until(start_depth)
            return ret.value
        return 0

    def call_delegate(self, ddel, args):
        lexpr = ddel.lambda_expr
        if len(args) != len(lexpr.params):
            raise DRuntimeError(f"Delegate expected {len(lexpr.params)} args, got {len(args)}")

        call_env = Environment(ddel.closure_env)
        for param, arg in zip(lexpr.params, args):
            if param.is_ref:
                if isinstance(arg, list) and len(arg) == 1:
                    call_env.declare_ref(param.name, arg)
                else:
                    call_env.declare(param.name, arg)
            else:
                val = arg[0] if (isinstance(arg, list) and len(arg) == 1) else arg
                if isinstance(val, DStaticArray):
                    copied = DStaticArray(val.size, val.is_char)
                    copied.copy_from(val)
                    val = copied
                elif isinstance(val, DArray):
                    val = DArray(val.buffer, val.offset, val.length, val.is_char, val.is_immutable)
                call_env.declare(param.name, val)

        if isinstance(lexpr.body, BlockStmt):
            start_depth = len(self.scope_guards_stack)
            try:
                self.eval_block(lexpr.body, call_env)
            except ReturnException as ret:
                self.unwind_scopes_until(start_depth)
                return ret.value
            return 0
        else:
            return self.eval_expr(lexpr.body, call_env)

    def eval_block(self, block_stmt, env):
        self.scope_guards_stack.append([])
        start_depth = len(self.scope_guards_stack)
        try:
            for stmt in block_stmt.stmts:
                self.eval_stmt(stmt, env)
            self.unwind_scopes_until(start_depth - 1)
        except (BreakException, ContinueException):
            self.unwind_scopes_until(start_depth - 1)
            raise

    def eval_stmt(self, stmt, env):
        if isinstance(stmt, BlockStmt):
            block_env = Environment(env)
            self.eval_block(stmt, block_env)
        elif isinstance(stmt, VarDecl):
            val = default_value_for_type(stmt.type_node, self, env)
            if stmt.init_expr:
                init_val = self.eval_expr(stmt.init_expr, env)
                if isinstance(val, DStaticArray):
                    val.copy_from(init_val)
                else:
                    if isinstance(init_val, DStaticArray):
                        val = DStaticArray(init_val.size, init_val.is_char)
                        val.copy_from(init_val)
                    else:
                        val = init_val
            env.declare(stmt.name, val)
        elif isinstance(stmt, VarDeclList):
            for vd in stmt.decls:
                val = default_value_for_type(vd.type_node, self, env)
                if vd.init_expr:
                    init_val = self.eval_expr(vd.init_expr, env)
                    if isinstance(val, DStaticArray):
                        val.copy_from(init_val)
                    else:
                        if isinstance(init_val, DStaticArray):
                            val = DStaticArray(init_val.size, init_val.is_char)
                            val.copy_from(init_val)
                        else:
                            val = init_val
                env.declare(vd.name, val)
        elif isinstance(stmt, FuncDecl):
            # Nested function
            dfunc = DFunction(stmt, env, self)
            env.declare(stmt.name, dfunc)
        elif isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr, env)
        elif isinstance(stmt, IfStmt):
            cond = self.eval_expr(stmt.cond, env)
            if cond:
                self.eval_stmt(stmt.then_branch, env)
            elif stmt.else_branch:
                self.eval_stmt(stmt.else_branch, env)
        elif isinstance(stmt, WhileStmt):
            while True:
                cond = self.eval_expr(stmt.cond, env)
                if not cond:
                    break
                try:
                    self.eval_stmt(stmt.body, env)
                except BreakException:
                    break
                except ContinueException:
                    continue
        elif isinstance(stmt, DoWhileStmt):
            while True:
                try:
                    self.eval_stmt(stmt.body, env)
                except BreakException:
                    break
                except ContinueException:
                    pass
                cond = self.eval_expr(stmt.cond, env)
                if not cond:
                    break
        elif isinstance(stmt, ForStmt):
            for_env = Environment(env)
            if stmt.init:
                self.eval_stmt(stmt.init, for_env)
            while True:
                if stmt.cond:
                    cond = self.eval_expr(stmt.cond, for_env)
                    if not cond:
                        break
                try:
                    self.eval_stmt(stmt.body, for_env)
                except BreakException:
                    break
                except ContinueException:
                    pass
                if stmt.inc:
                    self.eval_expr(stmt.inc, for_env)
        elif isinstance(stmt, ForeachStmt):
            self.eval_foreach(stmt, env)
        elif isinstance(stmt, ScopeExitStmt):
            if not self.scope_guards_stack:
                raise DRuntimeError("scope(exit) outside of active scope")
            self.scope_guards_stack[-1].append((stmt.stmt, env))
        elif isinstance(stmt, ReturnStmt):
            val = None
            if stmt.expr:
                val = self.eval_expr(stmt.expr, env)
            raise ReturnException(val)
        elif isinstance(stmt, BreakStmt):
            raise BreakException()
        elif isinstance(stmt, ContinueStmt):
            raise ContinueException()
        else:
            raise DRuntimeError(f"Unknown statement type: {type(stmt)}")

    def unwind_one_scope(self):
        if self.scope_guards_stack:
            guards = self.scope_guards_stack.pop()
            for guard_stmt, guard_env in reversed(guards):
                self.eval_stmt(guard_stmt, guard_env)

    def unwind_scopes_until(self, target_depth):
        while len(self.scope_guards_stack) > target_depth:
            self.unwind_one_scope()

    def eval_foreach(self, stmt, env):
        # Range or aggregate
        if isinstance(stmt.aggregate, tuple):
            # lo .. hi
            lo = self.eval_expr(stmt.aggregate[0], env)
            hi = self.eval_expr(stmt.aggregate[1], env)
            if not isinstance(lo, int) or not isinstance(hi, int):
                raise DRuntimeError("Foreach range bounds must be integers")
            var_info = stmt.loop_vars[0] # (type, name, is_ref)
            var_name = var_info[1]
            
            rng = range(lo, hi) if not stmt.is_reverse else range(hi - 1, lo - 1, -1)
            for val in rng:
                iter_env = Environment(env)
                iter_env.declare(var_name, val)
                try:
                    self.eval_stmt(stmt.body, iter_env)
                except BreakException:
                    break
                except ContinueException:
                    continue
        else:
            # Aggregate: array or string
            agg = self.eval_expr(stmt.aggregate, env)
            if isinstance(agg, DStaticArray):
                agg = agg.as_slice()
            if not isinstance(agg, DArray):
                raise DRuntimeError("Foreach aggregate must be an array or string")

            indices = range(agg.length) if not stmt.is_reverse else range(agg.length - 1, -1, -1)
            for idx in indices:
                iter_env = Environment(env)
                if len(stmt.loop_vars) == 1:
                    var_type, var_name, is_ref = stmt.loop_vars[0]
                    if is_ref:
                        # Ref iteration into array element
                        # Create box that reflects element read/write or handle directly
                        # But wait: if it's ref, writes to it should update agg[idx]!
                        # We can use a property or box-like object, or custom set on iter_env
                        # Let's create an RefBox!
                        ref_box = ArrayRefBox(agg, idx)
                        iter_env.declare_ref(var_name, ref_box)
                    else:
                        iter_env.declare(var_name, agg.get(idx))
                elif len(stmt.loop_vars) == 2:
                    idx_var = stmt.loop_vars[0]
                    val_var = stmt.loop_vars[1]
                    iter_env.declare(idx_var[1], idx)
                    if val_var[2]: # is_ref
                        ref_box = ArrayRefBox(agg, idx)
                        iter_env.declare_ref(val_var[1], ref_box)
                    else:
                        iter_env.declare(val_var[1], agg.get(idx))
                else:
                    raise DRuntimeError("Too many variables in foreach")

                try:
                    self.eval_stmt(stmt.body, iter_env)
                except BreakException:
                    break
                except ContinueException:
                    continue


    def eval_expr(self, expr, env, dollar_val=None):
        if isinstance(expr, LiteralExpr):
            if expr.val_type == 'int':
                return expr.value
            elif expr.val_type == 'char':
                return expr.value
            elif expr.val_type == 'string':
                # Return immutable DArray
                buf = bytearray(expr.value)
                return DArray(buf, 0, len(buf), is_char=True, is_immutable=True)
            elif expr.val_type == 'bool':
                return expr.value
            elif expr.val_type == 'null':
                return DArray([], 0, 0, is_char=False, is_immutable=False)
        elif isinstance(expr, VarExpr):
            return env.get(expr.name)
        elif isinstance(expr, DollarExpr):
            if dollar_val is None:
                raise DRuntimeError("$ used outside of indexing or slicing")
            return dollar_val
        elif isinstance(expr, LambdaExpr):
            return DDelegate(expr, env, self)
        elif isinstance(expr, ArrayLiteralExpr):
            elems = [self.eval_expr(el, env, dollar_val) for el in expr.elements]
            return DArray(elems, 0, len(elems), is_char=False, is_immutable=False)
        elif isinstance(expr, CastExpr):
            val = self.eval_expr(expr.expr, env, dollar_val)
            return cast_value(expr.target_type, val)
        elif isinstance(expr, AssertExpr):
            cond = self.eval_expr(expr.cond, env, dollar_val)
            if not cond:
                msg = ""
                if expr.msg:
                    msg_val = self.eval_expr(expr.msg, env, dollar_val)
                    if isinstance(msg_val, DArray) and msg_val.is_char:
                        msg = msg_val.to_bytes().decode('utf-8', errors='replace')
                    else:
                        msg = str(msg_val)
                raise DRuntimeError(f"Assertion failure: {msg}")
            return None
        elif isinstance(expr, TernaryExpr):
            cond = self.eval_expr(expr.cond, env, dollar_val)
            if cond:
                return self.eval_expr(expr.true_expr, env, dollar_val)
            else:
                return self.eval_expr(expr.false_expr, env, dollar_val)
        elif isinstance(expr, UnaryExpr):
            return self.eval_unary_expr(expr, env, dollar_val)
        elif isinstance(expr, BinaryExpr):
            return self.eval_binary_expr(expr, env, dollar_val)
        elif isinstance(expr, CallExpr):
            callee = self.eval_expr(expr.callee, env, dollar_val)
            # Evaluate arguments. Note: if parameter is ref, pass box!
            # But callee can be DFunction or DDelegate
            params = []
            if isinstance(callee, DFunction):
                params = callee.func_decl.params
            elif isinstance(callee, DDelegate):
                params = callee.lambda_expr.params

            evaluated_args = []
            for i, arg_expr in enumerate(expr.args):
                is_ref = (i < len(params) and params[i].is_ref)
                if is_ref:
                    # Pass the box if it's an lvalue
                    if isinstance(arg_expr, VarExpr):
                        evaluated_args.append(env.lookup_box(arg_expr.name))
                    elif isinstance(arg_expr, IndexExpr):
                        obj = self.eval_expr(arg_expr.obj, env, dollar_val)
                        d_val = obj.length if isinstance(obj, DArray) else (obj.size if isinstance(obj, DStaticArray) else None)
                        idx = self.eval_expr(arg_expr.index, env, d_val)
                        evaluated_args.append(ArrayRefBox(obj, idx))
                    else:
                        raise DRuntimeError("Cannot pass non-lvalue by ref")
                else:
                    evaluated_args.append(self.eval_expr(arg_expr, env, dollar_val))
            return callee(*evaluated_args)
        elif isinstance(expr, IndexExpr):
            obj = self.eval_expr(expr.obj, env, dollar_val)
            d_val = obj.length if isinstance(obj, DArray) else (obj.size if isinstance(obj, DStaticArray) else None)
            idx = self.eval_expr(expr.index, env, d_val)
            if isinstance(obj, (DArray, DStaticArray)):
                return obj.get(idx)
            raise DRuntimeError(f"Cannot index object of type {type(obj)}")
        elif isinstance(expr, SliceExpr):
            obj = self.eval_expr(expr.obj, env, dollar_val)
            d_val = obj.length if isinstance(obj, DArray) else (obj.size if isinstance(obj, DStaticArray) else None)
            low = self.eval_expr(expr.low, env, d_val) if expr.low is not None else 0
            high = self.eval_expr(expr.high, env, d_val) if expr.high is not None else d_val
            if isinstance(obj, DStaticArray):
                obj = obj.as_slice()
            if isinstance(obj, DArray):
                return obj.slice(low, high)
            raise DRuntimeError(f"Cannot slice object of type {type(obj)}")
        elif isinstance(expr, MemberExpr):
            obj = self.eval_expr(expr.obj, env, dollar_val)
            if expr.member == 'length':
                if isinstance(obj, DArray):
                    return obj.length
                if isinstance(obj, DStaticArray):
                    return obj.size
                raise DRuntimeError(f"Object has no .length: {type(obj)}")
            elif expr.member == 'dup':
                if isinstance(obj, DArray):
                    return obj.dup()
                if isinstance(obj, DStaticArray):
                    return obj.as_slice().dup()
                raise DRuntimeError(f"Object has no .dup: {type(obj)}")
            elif expr.member == 'idup':
                if isinstance(obj, DArray):
                    return obj.idup()
                if isinstance(obj, DStaticArray):
                    return obj.as_slice().idup()
                raise DRuntimeError(f"Object has no .idup: {type(obj)}")
            raise DRuntimeError(f"Unknown member: .{expr.member}")
        else:
            raise DRuntimeError(f"Unknown expression type: {type(expr)}")

    def eval_unary_expr(self, expr, env, dollar_val):
        op = expr.op
        if expr.is_postfix:
            if op in ('++', '--'):
                # Must be lvalue
                box, getter, setter = self.get_lvalue(expr.expr, env, dollar_val)
                old_val = getter()
                new_val = (old_val + 1) if op == '++' else (old_val - 1)
                setter(new_val)
                return old_val
        else:
            if op in ('++', '--'):
                box, getter, setter = self.get_lvalue(expr.expr, env, dollar_val)
                old_val = getter()
                new_val = (old_val + 1) if op == '++' else (old_val - 1)
                setter(new_val)
                return new_val
            elif op == '+':
                return +self.eval_expr(expr.expr, env, dollar_val)
            elif op == '-':
                return -self.eval_expr(expr.expr, env, dollar_val)
            elif op == '!':
                return not self.eval_expr(expr.expr, env, dollar_val)
            elif op == '~':
                return ~self.eval_expr(expr.expr, env, dollar_val)
        raise DRuntimeError(f"Unknown unary operator: {op}")

    def eval_binary_expr(self, expr, env, dollar_val):
        op = expr.op

        # Short-circuit logical operators
        if op == '&&':
            left = self.eval_expr(expr.left, env, dollar_val)
            if not left:
                return False
            return bool(self.eval_expr(expr.right, env, dollar_val))
        elif op == '||':
            left = self.eval_expr(expr.left, env, dollar_val)
            if left:
                return True
            return bool(self.eval_expr(expr.right, env, dollar_val))

        # Assignment operators
        if op in ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>='):
            return self.eval_assignment(op, expr.left, expr.right, env, dollar_val)

        left = self.eval_expr(expr.left, env, dollar_val)
        right = self.eval_expr(expr.right, env, dollar_val)

        if op == '+': return left + right
        elif op == '-': return left - right
        elif op == '*': return left * right
        elif op == '/': return d_div(left, right)
        elif op == '%': return d_mod(left, right)
        elif op == '&': return left & right
        elif op == '|': return left | right
        elif op == '^': return left ^ right
        elif op == '<<': return left << right
        elif op == '>>': return left >> right
        elif op == '<': return left < right
        elif op == '<=': return left <= right
        elif op == '>': return left > right
        elif op == '>=': return left >= right
        elif op == '==':
            if isinstance(left, DStaticArray): left = left.as_slice()
            if isinstance(right, DStaticArray): right = right.as_slice()
            return left == right
        elif op == '!=':
            if isinstance(left, DStaticArray): left = left.as_slice()
            if isinstance(right, DStaticArray): right = right.as_slice()
            return left != right
        elif op == '~':
            # Concatenation
            return self.concat_arrays(left, right)

        raise DRuntimeError(f"Unknown binary operator: {op}")

    def concat_arrays(self, left, right):
        if isinstance(left, DStaticArray): left = left.as_slice()
        if isinstance(right, DStaticArray): right = right.as_slice()

        if isinstance(left, DArray) and isinstance(right, DArray):
            if left.is_char != right.is_char:
                raise DRuntimeError("Mismatched array types in concatenation")
            elems = [left.get(k) for k in range(left.length)] + [right.get(k) for k in range(right.length)]
            is_char = left.is_char
            buf = bytearray(elems) if is_char else list(elems)
            return DArray(buf, 0, len(buf), is_char=is_char, is_immutable=(left.is_immutable and right.is_immutable))
        elif isinstance(left, DArray):
            is_char = left.is_char
            elem = right & 0xFF if is_char else right
            elems = [left.get(k) for k in range(left.length)] + [elem]
            buf = bytearray(elems) if is_char else list(elems)
            return DArray(buf, 0, len(buf), is_char=is_char, is_immutable=False)
        elif isinstance(right, DArray):
            is_char = right.is_char
            elem = left & 0xFF if is_char else left
            elems = [elem] + [right.get(k) for k in range(right.length)]
            buf = bytearray(elems) if is_char else list(elems)
            return DArray(buf, 0, len(buf), is_char=is_char, is_immutable=False)
        else:
            raise DRuntimeError("At least one operand of ~ must be an array")

    def eval_assignment(self, op, left_expr, right_expr, env, dollar_val):
        # Handle special left_expr:
        # 1. MemberExpr for .length (e.g. a.length = 7)
        if isinstance(left_expr, MemberExpr) and left_expr.member == 'length':
            obj = self.eval_expr(left_expr.obj, env, dollar_val)
            right_val = self.eval_expr(right_expr, env, dollar_val)
            if op == '=':
                obj.set_length(right_val)
                return right_val
            elif op == '+=':
                obj.set_length(obj.length + right_val)
                return obj.length
            elif op == '-=':
                obj.set_length(obj.length - right_val)
                return obj.length
            else:
                raise DRuntimeError("Unsupported operator for .length")

        # 2. SliceExpr as LHS (Array copying or filling)
        if isinstance(left_expr, SliceExpr):
            obj = self.eval_expr(left_expr.obj, env, dollar_val)
            d_val = obj.length if isinstance(obj, DArray) else (obj.size if isinstance(obj, DStaticArray) else None)
            low = self.eval_expr(left_expr.low, env, d_val) if left_expr.low is not None else 0
            high = self.eval_expr(left_expr.high, env, d_val) if left_expr.high is not None else d_val
            if isinstance(obj, DStaticArray):
                target_slice = obj.as_slice().slice(low, high)
            else:
                target_slice = obj.slice(low, high)

            right_val = self.eval_expr(right_expr, env, dollar_val)
            if isinstance(right_val, DStaticArray):
                right_val = right_val.as_slice()

            if isinstance(right_val, DArray):
                # Array copying: lengths must match!
                if target_slice.length != right_val.length:
                    raise DRuntimeError(f"Slice copy length mismatch: {target_slice.length} != {right_val.length}")
                # Copy without aliasing
                copied = [right_val.get(k) for k in range(right_val.length)]
                for k in range(target_slice.length):
                    target_slice.set(k, copied[k])
                return target_slice
            else:
                # Array filling with scalar
                for k in range(target_slice.length):
                    target_slice.set(k, right_val)
                return target_slice

        # 3. Standard lvalue: VarExpr or IndexExpr
        box, getter, setter = self.get_lvalue(left_expr, env, dollar_val)
        right_val = self.eval_expr(right_expr, env, dollar_val)

        if op == '=':
            # Special case: static array assignment copies elements
            curr_val = getter()
            if isinstance(curr_val, DStaticArray):
                curr_val.copy_from(right_val)
                return curr_val
            setter(right_val)
            return right_val

        if op == '~=':
            curr_val = getter()
            if isinstance(curr_val, DArray):
                curr_val.append(right_val)
                setter(curr_val)
                return curr_val
            raise DRuntimeError("Cannot ~= on non-array")

        curr_val = getter()
        calc_val = None
        if op == '+=': calc_val = curr_val + right_val
        elif op == '-=': calc_val = curr_val - right_val
        elif op == '*=': calc_val = curr_val * right_val
        elif op == '/=': calc_val = d_div(curr_val, right_val)
        elif op == '%=': calc_val = d_mod(curr_val, right_val)
        elif op == '&=': calc_val = curr_val & right_val
        elif op == '|=': calc_val = curr_val | right_val
        elif op == '^=': calc_val = curr_val ^ right_val
        elif op == '<<=': calc_val = curr_val << right_val
        elif op == '>>=': calc_val = curr_val >> right_val
        else:
            raise DRuntimeError(f"Unsupported assignment op: {op}")

        setter(calc_val)
        return calc_val

    def get_lvalue(self, expr, env, dollar_val):
        if isinstance(expr, VarExpr):
            box = env.lookup_box(expr.name)
            return (box, lambda: box[0], lambda val: box.__setitem__(0, val))
        elif isinstance(expr, IndexExpr):
            obj = self.eval_expr(expr.obj, env, dollar_val)
            d_val = obj.length if isinstance(obj, DArray) else (obj.size if isinstance(obj, DStaticArray) else None)
            idx = self.eval_expr(expr.index, env, d_val)
            return (None, lambda: obj.get(idx), lambda val: obj.set(idx, val))
        raise DRuntimeError(f"Invalid lvalue: {type(expr)}")
