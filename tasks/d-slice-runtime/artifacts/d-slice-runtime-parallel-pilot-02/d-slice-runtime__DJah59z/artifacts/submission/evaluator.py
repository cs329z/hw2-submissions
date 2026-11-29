import sys
try:
    from . import ast_nodes as ast
except ImportError:
    import ast_nodes as ast

class DRuntimeError(Exception):
    pass

def to_int32(x):
    x = x & 0xFFFFFFFF
    if x >= 0x80000000:
        x -= 0x100000000
    return x

def to_int64(x):
    x = x & 0xFFFFFFFFFFFFFFFF
    if x >= 0x8000000000000000:
        x -= 0x10000000000000000
    return x

def to_uint32(x):
    return x & 0xFFFFFFFF

def to_uint64(x):
    return x & 0xFFFFFFFFFFFFFFFF

def d_idiv(a, b):
    if b == 0:
        raise DRuntimeError("Division by zero")
    # Truncate toward zero:
    res = int(a / b)
    return res

def d_imod(a, b):
    if b == 0:
        raise DRuntimeError("Modulo by zero")
    # Remainder follows division truncating toward zero: a - (int(a/b) * b)
    res = a - int(a / b) * b
    return res

class RefCell:
    def __init__(self, value=None):
        self.value = value

    def __repr__(self):
        return f"RefCell({repr(self.value)})"

class DSlice:
    def __init__(self, buffer, start=0, length=None, is_string=False, elem_type='int'):
        self.buffer = buffer # list of elements
        self.start = start
        self.length = length if length is not None else (len(buffer) - start)
        self.is_string = is_string
        self.elem_type = elem_type # 'int', 'char', etc.

    def __len__(self):
        return self.length

    def get(self, idx):
        if idx < 0 or idx >= self.length:
            raise DRuntimeError(f"Index out of bounds: index {idx}, length {self.length}")
        return self.buffer[self.start + idx]

    def set(self, idx, val):
        if idx < 0 or idx >= self.length:
            raise DRuntimeError(f"Index out of bounds: index {idx}, length {self.length}")
        if self.is_string:
            raise DRuntimeError("Cannot mutate immutable string")
        if self.elem_type == 'char':
            val = val & 0xFF
        elif self.elem_type == 'int':
            val = to_int32(val)
        elif self.elem_type == 'long':
            val = to_int64(val)
        self.buffer[self.start + idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.length:
            raise DRuntimeError(f"Invalid slice bounds: [{lo}..{hi}] for length {self.length}")
        return DSlice(self.buffer, self.start + lo, hi - lo, self.is_string, self.elem_type)

    def dup(self):
        # creates a mutable DSlice with a copy of elements
        copied = self.buffer[self.start : self.start + self.length]
        return DSlice(copied, 0, len(copied), is_string=False, elem_type=self.elem_type)

    def idup(self):
        # creates an immutable DSlice (string)
        copied = self.buffer[self.start : self.start + self.length]
        return DSlice(copied, 0, len(copied), is_string=True, elem_type='char')

    def set_length(self, new_len):
        if self.is_string:
            raise DRuntimeError("Cannot modify length of string")
        if new_len < 0:
            raise DRuntimeError("Negative array length")
        if self.start == 0 and len(self.buffer) == self.length:
            # Can resize in place
            if new_len > self.length:
                default_val = 0
                self.buffer.extend([default_val] * (new_len - self.length))
            else:
                del self.buffer[new_len:]
            self.length = new_len
        else:
            # Reallocate
            new_buf = self.buffer[self.start : self.start + self.length]
            if new_len > self.length:
                new_buf.extend([0] * (new_len - self.length))
            else:
                del new_buf[new_len:]
            self.buffer = new_buf
            self.start = 0
            self.length = new_len

    def append(self, item):
        if self.is_string:
            raise DRuntimeError("Cannot append to string directly without rebinding")
        # In D, appending creates/modifies
        # Always safe to copy current view and append
        new_buf = self.buffer[self.start : self.start + self.length]
        if self.elem_type == 'char':
            item = item & 0xFF
        new_buf.append(item)
        self.buffer = new_buf
        self.start = 0
        self.length = len(new_buf)

    def append_slice(self, other):
        if self.is_string:
            raise DRuntimeError("Cannot append to string directly without rebinding")
        new_buf = self.buffer[self.start : self.start + self.length]
        for i in range(len(other)):
            new_buf.append(other.get(i))
        self.buffer = new_buf
        self.start = 0
        self.length = len(new_buf)

    def copy_from(self, src):
        if self.is_string:
            raise DRuntimeError("Cannot mutate immutable string")
        if len(self) != len(src):
            raise DRuntimeError(f"Slice copy length mismatch: target {len(self)}, src {len(src)}")
        # Check overlapping: if self.buffer is src.buffer
        if self.buffer is src.buffer:
            # check overlap
            s1, e1 = self.start, self.start + self.length
            s2, e2 = src.start, src.start + src.length
            if max(s1, s2) < min(e1, e2) and s1 != s2:
                raise DRuntimeError("Overlapping slice copy is not allowed")
        # Non-overlapping copy:
        vals = [src.get(i) for i in range(len(src))]
        for i, v in enumerate(vals):
            self.set(i, v)

    def fill(self, val):
        if self.is_string:
            raise DRuntimeError("Cannot mutate immutable string")
        for i in range(self.length):
            self.set(i, val)

    def to_bytes(self):
        return bytes(self.buffer[self.start : self.start + self.length])

    def __eq__(self, other):
        if not isinstance(other, DSlice):
            return False
        if len(self) != len(other):
            return False
        for i in range(len(self)):
            if self.get(i) != other.get(i):
                return False
        return True

    def __repr__(self):
        elems = [self.get(i) for i in range(self.length)]
        return f"DSlice({elems}, str={self.is_string})"

class DStaticArray:
    def __init__(self, size, elem_type='int', initial=None):
        self.size = size
        self.elem_type = elem_type
        if initial is not None:
            self.buffer = list(initial)
        else:
            self.buffer = [0] * size

    def __len__(self):
        return self.size

    def get(self, idx):
        if idx < 0 or idx >= self.size:
            raise DRuntimeError(f"Index out of bounds: index {idx}, size {self.size}")
        return self.buffer[idx]

    def set(self, idx, val):
        if idx < 0 or idx >= self.size:
            raise DRuntimeError(f"Index out of bounds: index {idx}, size {self.size}")
        if self.elem_type == 'char':
            val = val & 0xFF
        elif self.elem_type == 'int':
            val = to_int32(val)
        elif self.elem_type == 'long':
            val = to_int64(val)
        self.buffer[idx] = val

    def slice(self, lo, hi):
        if lo < 0 or hi < lo or hi > self.size:
            raise DRuntimeError(f"Invalid slice bounds: [{lo}..{hi}] for size {self.size}")
        return DSlice(self.buffer, lo, hi - lo, is_string=False, elem_type=self.elem_type)

    def copy(self):
        # Static array copy copies elements
        return DStaticArray(self.size, self.elem_type, list(self.buffer))

    def dup(self):
        # .dup on static array returns dynamic array (DSlice)
        return DSlice(list(self.buffer), 0, self.size, is_string=False, elem_type=self.elem_type)

    def __eq__(self, other):
        if len(self) != len(other):
            return False
        for i in range(self.size):
            if self.get(i) != other.get(i):
                return False
        return True

    def __repr__(self):
        return f"DStaticArray({self.buffer})"

def make_string_slice(s_bytes):
    if isinstance(s_bytes, str):
        s_bytes = s_bytes.encode('utf-8')
    return DSlice(list(s_bytes), 0, len(s_bytes), is_string=True, elem_type='char')

class ReturnSignal(Exception):
    def __init__(self, val):
        self.val = val

class BreakSignal(Exception):
    pass

class ContinueSignal(Exception):
    pass

class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.bindings = {} # name -> RefCell
        self.scope_guards = [] # list of stmt to execute on exiting this scope

    def declare(self, name, cell):
        self.bindings[name] = cell

    def lookup_cell(self, name):
        if name in self.bindings:
            return self.bindings[name]
        if self.parent:
            return self.parent.lookup_cell(name)
        raise DRuntimeError(f"Undefined identifier: {name}")

    def run_guards(self, evaluator):
        # Run scope(exit) guards in reverse order
        guards = list(self.scope_guards)
        # Clear so they don't run twice
        self.scope_guards = []
        for stmt in reversed(guards):
            evaluator.exec_stmt(stmt, self)

class DFunction:
    def __init__(self, name, params, body, env, ret_type=None):
        self.name = name
        self.params = params
        self.body = body
        self.env = env # Lexical enclosing environment
        self.ret_type = ret_type

    def call(self, evaluator, arg_cells_or_vals):
        # Setup call environment
        call_env = Environment(self.env)
        if len(arg_cells_or_vals) != len(self.params):
            raise DRuntimeError(f"Function {self.name} expects {len(self.params)} args, got {len(arg_cells_or_vals)}")

        for param, arg in zip(self.params, arg_cells_or_vals):
            if param.is_ref:
                # arg must be a RefCell
                if not isinstance(arg, RefCell):
                    raise DRuntimeError(f"Ref parameter {param.name} requires an lvalue")
                call_env.declare(param.name, arg)
            else:
                # pass by value:
                # If arg is RefCell, get value
                val = arg.value if isinstance(arg, RefCell) else arg
                # If val is a static array, copying static array copies elements!
                if isinstance(val, DStaticArray):
                    val = val.copy()
                elif isinstance(val, DSlice):
                    # Copy descriptor: new DSlice pointing to same buffer
                    val = DSlice(val.buffer, val.start, val.length, val.is_string, val.elem_type)
                call_env.declare(param.name, RefCell(val))

        try:
            evaluator.exec_stmt(self.body, call_env)
        except ReturnSignal as ret:
            # Guard execution happens during unwinding in exec_stmt / block
            return ret.val
        return 0 # default void/return

def get_default_value(type_node):
    if isinstance(type_node, ast.PrimitiveType):
        if type_node.name in ('int', 'long', 'size_t', 'char'):
            return 0
        elif type_node.name == 'bool':
            return False
        elif type_node.name == 'string':
            return make_string_slice(b"")
        elif type_node.name == 'void':
            return None
        elif type_node.name == 'auto':
            return 0
    elif isinstance(type_node, ast.DynamicArrayType):
        elem_t = 'char' if getattr(type_node.elem_type, 'name', '') == 'char' else 'int'
        return DSlice([], 0, 0, is_string=False, elem_type=elem_t)
    elif isinstance(type_node, ast.StaticArrayType):
        elem_t = 'char' if getattr(type_node.elem_type, 'name', '') == 'char' else 'int'
        return DStaticArray(type_node.size, elem_type=elem_t)
    elif isinstance(type_node, ast.DelegateType):
        return None
    return 0

class Evaluator:
    def __init__(self, ast_program):
        self.program = ast_program
        self.global_env = Environment()
        self.dollar_stack = [] # stack of current array length for $

    def run(self, n):
        # 1. Register all top-level functions and globals
        # First pass: register functions (forward declarations support)
        for decl in self.program:
            if isinstance(decl, ast.FuncDecl):
                fn = DFunction(decl.name, decl.params, decl.body, self.global_env, decl.ret_type)
                self.global_env.declare(decl.name, RefCell(fn))

        # Second pass: initialize global variables
        for decl in self.program:
            if isinstance(decl, ast.VarDeclList):
                for var in decl.decls:
                    if var.init_expr is not None:
                        val = self.eval_expr(var.init_expr, self.global_env)
                    else:
                        val = get_default_value(var.var_type)
                    self.global_env.declare(var.name, RefCell(val))

        # Look up 'entry' function
        entry_cell = self.global_env.lookup_cell("entry")
        entry_fn = entry_cell.value
        if not isinstance(entry_fn, DFunction):
            raise DRuntimeError("entry is not a function")

        result = entry_fn.call(self, [n])
        return result

    def exec_stmt(self, stmt, env):
        if isinstance(stmt, ast.EmptyStmt):
            return
        elif isinstance(stmt, ast.ExprStmt):
            self.eval_expr(stmt.expr, env)
        elif isinstance(stmt, ast.VarDeclList):
            for var in stmt.decls:
                if var.init_expr is not None:
                    val = self.eval_expr(var.init_expr, env)
                else:
                    val = get_default_value(var.var_type)
                env.declare(var.name, RefCell(val))
        elif isinstance(stmt, ast.FuncDecl):
            # Nested function
            fn = DFunction(stmt.name, stmt.params, stmt.body, env, stmt.ret_type)
            env.declare(stmt.name, RefCell(fn))
        elif isinstance(stmt, ast.ScopeExitStmt):
            # Register scope guard in current block environment
            env.scope_guards.append(stmt.stmt)
        elif isinstance(stmt, ast.BlockStmt):
            block_env = Environment(env)
            try:
                for s in stmt.stmts:
                    self.exec_stmt(s, block_env)
            finally:
                block_env.run_guards(self)
        elif isinstance(stmt, ast.IfStmt):
            cond_val = self.eval_expr(stmt.cond, env)
            if bool(cond_val):
                self.exec_stmt(stmt.then_stmt, env)
            elif stmt.else_stmt:
                self.exec_stmt(stmt.else_stmt, env)
        elif isinstance(stmt, ast.WhileStmt):
            while True:
                cond_val = self.eval_expr(stmt.cond, env)
                if not bool(cond_val):
                    break
                # Loop body has its own scope per iteration
                iter_env = Environment(env)
                try:
                    self.exec_stmt(stmt.body, iter_env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                finally:
                    iter_env.run_guards(self)
        elif isinstance(stmt, ast.DoWhileStmt):
            while True:
                iter_env = Environment(env)
                try:
                    self.exec_stmt(stmt.body, iter_env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                finally:
                    iter_env.run_guards(self)
                cond_val = self.eval_expr(stmt.cond, env)
                if not bool(cond_val):
                    break
        elif isinstance(stmt, ast.ForStmt):
            for_env = Environment(env)
            try:
                if stmt.init_stmt:
                    self.exec_stmt(stmt.init_stmt, for_env)
                while True:
                    if stmt.cond:
                        cond_val = self.eval_expr(stmt.cond, for_env)
                        if not bool(cond_val):
                            break
                    iter_env = Environment(for_env)
                    try:
                        self.exec_stmt(stmt.body, iter_env)
                    except ContinueSignal:
                        pass
                    except BreakSignal:
                        break
                    finally:
                        iter_env.run_guards(self)

                    if stmt.inc_expr:
                        self.eval_expr(stmt.inc_expr, for_env)
            finally:
                for_env.run_guards(self)
        elif isinstance(stmt, ast.ForeachRangeStmt):
            # lwr and upr evaluated once
            lwr = self.eval_expr(stmt.lwr, env)
            upr = self.eval_expr(stmt.upr, env)
            var_type, var_name, is_ref = stmt.var
            indices = list(range(lwr, upr)) if not stmt.is_reverse else list(range(upr - 1, lwr - 1, -1))
            for idx in indices:
                iter_env = Environment(env)
                iter_env.declare(var_name, RefCell(idx))
                try:
                    self.exec_stmt(stmt.body, iter_env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                finally:
                    iter_env.run_guards(self)
        elif isinstance(stmt, ast.ForeachStmt):
            agg = self.eval_expr(stmt.aggregate, env)
            # agg is DSlice or DStaticArray
            if not isinstance(agg, (DSlice, DStaticArray)):
                raise DRuntimeError("Foreach aggregate must be an array or string")
            length = len(agg)
            indices = list(range(length)) if not stmt.is_reverse else list(range(length - 1, -1, -1))
            
            # Check vars: 1 var (value) or 2 vars (index, value)
            if len(stmt.vars) == 1:
                vtype, vname, is_ref = stmt.vars[0]
                for idx in indices:
                    iter_env = Environment(env)
                    if is_ref:
                        # Ref variable modifying array element!
                        # We create a RefCell whose get/set delegates to agg[idx]
                        # Or a custom RefCell
                        class ElemRefCell(RefCell):
                            def __init__(self, array, i):
                                self.array = array
                                self.i = i
                            @property
                            def value(self):
                                return self.array.get(self.i)
                            @value.setter
                            def value(self, val):
                                self.array.set(self.i, val)
                        iter_env.declare(vname, ElemRefCell(agg, idx))
                    else:
                        iter_env.declare(vname, RefCell(agg.get(idx)))
                    try:
                        self.exec_stmt(stmt.body, iter_env)
                    except ContinueSignal:
                        pass
                    except BreakSignal:
                        break
                    finally:
                        iter_env.run_guards(self)
            elif len(stmt.vars) == 2:
                itype, iname, iref = stmt.vars[0]
                vtype, vname, vref = stmt.vars[1]
                for idx in indices:
                    iter_env = Environment(env)
                    iter_env.declare(iname, RefCell(idx))
                    if vref:
                        class ElemRefCell(RefCell):
                            def __init__(self, array, i):
                                self.array = array
                                self.i = i
                            @property
                            def value(self):
                                return self.array.get(self.i)
                            @value.setter
                            def value(self, val):
                                self.array.set(self.i, val)
                        iter_env.declare(vname, ElemRefCell(agg, idx))
                    else:
                        iter_env.declare(vname, RefCell(agg.get(idx)))
                    try:
                        self.exec_stmt(stmt.body, iter_env)
                    except ContinueSignal:
                        pass
                    except BreakSignal:
                        break
                    finally:
                        iter_env.run_guards(self)
            else:
                raise DRuntimeError("Invalid foreach variable count")
        elif isinstance(stmt, ast.BreakStmt):
            raise BreakSignal()
        elif isinstance(stmt, ast.ContinueStmt):
            raise ContinueSignal()
        elif isinstance(stmt, ast.ReturnStmt):
            val = 0
            if stmt.expr:
                val = self.eval_expr(stmt.expr, env)
            raise ReturnSignal(val)

    # Expression Evaluation
    def eval_expr(self, expr, env):
        if isinstance(expr, ast.IntLiteral):
            return expr.val
        elif isinstance(expr, ast.BoolLiteral):
            return expr.val
        elif isinstance(expr, ast.CharLiteral):
            return ord(expr.val)
        elif isinstance(expr, ast.StringLiteral):
            return make_string_slice(expr.val)
        elif isinstance(expr, ast.NullLiteral):
            return DSlice([], 0, 0, is_string=False, elem_type='int')
        elif isinstance(expr, ast.DollarExpr):
            if not self.dollar_stack:
                raise DRuntimeError("$ used outside of indexing/slicing")
            return self.dollar_stack[-1]
        elif isinstance(expr, ast.IdentExpr):
            cell = env.lookup_cell(expr.name)
            return cell.value
        elif isinstance(expr, ast.ArrayLiteralExpr):
            elems = [self.eval_expr(e, env) for e in expr.elements]
            return DSlice(elems, 0, len(elems), is_string=False, elem_type='int')
        elif isinstance(expr, ast.LambdaExpr):
            # Create delegate closure
            fn = DFunction("<lambda>", expr.params, expr.body, env, expr.ret_type)
            return fn
        elif isinstance(expr, ast.AssertExpr):
            cond_val = self.eval_expr(expr.cond, env)
            if not bool(cond_val):
                raise DRuntimeError("Assertion failure")
            return 0
        elif isinstance(expr, ast.CastExpr):
            val = self.eval_expr(expr.expr, env)
            target = expr.target_type
            if isinstance(target, ast.PrimitiveType):
                if target.name == 'int':
                    return to_int32(int(val))
                elif target.name in ('long', 'size_t'):
                    return to_int64(int(val))
                elif target.name == 'char':
                    return int(val) & 0xFF
                elif target.name == 'bool':
                    return bool(val)
            return val
        elif isinstance(expr, ast.IndexExpr):
            target = self.eval_expr(expr.target, env)
            self.dollar_stack.append(len(target))
            try:
                idx = self.eval_expr(expr.index, env)
            finally:
                self.dollar_stack.pop()
            return target.get(idx)
        elif isinstance(expr, ast.SliceExpr):
            target = self.eval_expr(expr.target, env)
            self.dollar_stack.append(len(target))
            try:
                lo = self.eval_expr(expr.lwr, env) if expr.lwr else 0
                hi = self.eval_expr(expr.upr, env) if expr.upr else len(target)
            finally:
                self.dollar_stack.pop()
            return target.slice(lo, hi)
        elif isinstance(expr, ast.MemberExpr):
            target = self.eval_expr(expr.target, env)
            if expr.member == 'length':
                return len(target)
            elif expr.member == 'dup':
                return target.dup()
            elif expr.member == 'idup':
                return target.idup()
            raise DRuntimeError(f"Unknown property: .{expr.member}")
        elif isinstance(expr, ast.CallExpr):
            callee = self.eval_expr(expr.callee, env)
            if not isinstance(callee, DFunction):
                raise DRuntimeError(f"Calling non-callable object {callee}")
            # Evaluate arguments. Note: if param is ref, we need the RefCell or an lvalue!
            arg_vals = []
            for param, arg_ast in zip(callee.params, expr.args):
                if param.is_ref:
                    # Must evaluate as lvalue
                    lval_ref = self.eval_lvalue(arg_ast, env)
                    arg_vals.append(lval_ref)
                else:
                    arg_vals.append(self.eval_expr(arg_ast, env))
            # If function body is an expression (e.g. arrow lambda), evaluate it directly!
            if isinstance(callee.body, ast.ASTNode) and not isinstance(callee.body, ast.BlockStmt):
                # Arrow lambda body is expr
                call_env = Environment(callee.env)
                for p, a in zip(callee.params, arg_vals):
                    v = a.value if isinstance(a, RefCell) else a
                    call_env.declare(p.name, RefCell(v))
                return self.eval_expr(callee.body, call_env)
            return callee.call(self, arg_vals)
        elif isinstance(expr, ast.TernaryExpr):
            cond = self.eval_expr(expr.cond, env)
            if bool(cond):
                return self.eval_expr(expr.then_expr, env)
            else:
                return self.eval_expr(expr.else_expr, env)
        elif isinstance(expr, ast.BinaryExpr):
            op = expr.op
            if op == '&&':
                l = self.eval_expr(expr.left, env)
                if not bool(l):
                    return False
                r = self.eval_expr(expr.right, env)
                return bool(r)
            elif op == '||':
                l = self.eval_expr(expr.left, env)
                if bool(l):
                    return True
                r = self.eval_expr(expr.right, env)
                return bool(r)
            
            left = self.eval_expr(expr.left, env)
            right = self.eval_expr(expr.right, env)

            if op == '+':
                return to_int64(left + right)
            elif op == '-':
                return to_int64(left - right)
            elif op == '*':
                return to_int64(left * right)
            elif op == '/':
                return to_int64(d_idiv(left, right))
            elif op == '%':
                return to_int64(d_imod(left, right))
            elif op == '&':
                return to_int64(left & right)
            elif op == '|':
                return to_int64(left | right)
            elif op == '^':
                return to_int64(left ^ right)
            elif op == '<<':
                return to_int64(left << (right & 63))
            elif op == '>>':
                return to_int64(left >> (right & 63))
            elif op == '>>>':
                return to_int64(to_uint64(left) >> (right & 63))
            elif op == '==':
                return left == right
            elif op == '!=':
                return left != right
            elif op == '<':
                return left < right
            elif op == '<=':
                return left <= right
            elif op == '>':
                return left > right
            elif op == '>=':
                return left >= right
            elif op == '~':
                # Concatenation of slices/strings/elements
                # Can be slice ~ slice, slice ~ elem, elem ~ slice
                if isinstance(left, DSlice) and isinstance(right, DSlice):
                    # Combine buffers
                    new_buf = [left.get(i) for i in range(len(left))] + [right.get(i) for i in range(len(right))]
                    is_str = left.is_string and right.is_string
                    elem_t = 'char' if (left.elem_type == 'char' or right.elem_type == 'char') else 'int'
                    return DSlice(new_buf, 0, len(new_buf), is_string=is_str, elem_type=elem_t)
                elif isinstance(left, DSlice):
                    new_buf = [left.get(i) for i in range(len(left))] + [right]
                    return DSlice(new_buf, 0, len(new_buf), is_string=left.is_string, elem_type=left.elem_type)
                elif isinstance(right, DSlice):
                    new_buf = [left] + [right.get(i) for i in range(len(right))]
                    return DSlice(new_buf, 0, len(new_buf), is_string=right.is_string, elem_type=right.elem_type)
                raise DRuntimeError("Invalid operands for ~")
            raise DRuntimeError(f"Unsupported binary operator: {op}")
        elif isinstance(expr, ast.UnaryExpr):
            op = expr.op
            if op == '+':
                return self.eval_expr(expr.expr, env)
            elif op == '-':
                val = self.eval_expr(expr.expr, env)
                return to_int64(-val)
            elif op == '~':
                val = self.eval_expr(expr.expr, env)
                return to_int64(~val)
            elif op == '!':
                val = self.eval_expr(expr.expr, env)
                return not bool(val)
            elif op in ('++', '--'):
                # Prefix increment/decrement: target must be lvalue
                lval = self.eval_lvalue(expr.expr, env)
                old = lval.value
                delta = 1 if op == '++' else -1
                new_val = to_int64(old + delta)
                lval.value = new_val
                return new_val
        elif isinstance(expr, ast.PostfixExpr):
            op = expr.op
            if op in ('++', '--'):
                lval = self.eval_lvalue(expr.expr, env)
                old = lval.value
                delta = 1 if op == '++' else -1
                lval.value = to_int64(old + delta)
                return old
        elif isinstance(expr, ast.AssignExpr):
            return self.eval_assign(expr, env)

        raise DRuntimeError(f"Cannot evaluate expression: {expr}")

    def eval_lvalue(self, expr, env):
        # Returns a RefCell-like object with .value getter and setter
        if isinstance(expr, ast.IdentExpr):
            return env.lookup_cell(expr.name)
        elif isinstance(expr, ast.IndexExpr):
            target = self.eval_expr(expr.target, env)
            self.dollar_stack.append(len(target))
            try:
                idx = self.eval_expr(expr.index, env)
            finally:
                self.dollar_stack.pop()
            class IndexLValue(RefCell):
                def __init__(self, arr, i):
                    self.arr = arr
                    self.i = i
                @property
                def value(self):
                    return self.arr.get(self.i)
                @value.setter
                def value(self, v):
                    self.arr.set(self.i, v)
            return IndexLValue(target, idx)
        elif isinstance(expr, ast.MemberExpr):
            if expr.member == 'length':
                target = self.eval_expr(expr.target, env)
                class LengthLValue(RefCell):
                    def __init__(self, arr):
                        self.arr = arr
                    @property
                    def value(self):
                        return len(self.arr)
                    @value.setter
                    def value(self, v):
                        self.arr.set_length(v)
                return LengthLValue(target)
        raise DRuntimeError(f"Expression {expr} is not an lvalue")

    def eval_assign(self, expr, env):
        op = expr.op
        target_ast = expr.target

        # Check special cases for slice assignment:
        # a[1..3] = n (slice fill)
        # a[1..3] = b[] (slice copy)
        # s = t (static array assignment: copies elements)
        if isinstance(target_ast, ast.SliceExpr) and op == '=':
            target_slice = self.eval_expr(target_ast, env)
            val = self.eval_expr(expr.val, env)
            if isinstance(val, (DSlice, DStaticArray)):
                # Slice copy
                target_slice.copy_from(val)
            else:
                # Slice fill
                target_slice.fill(val)
            return target_slice

        # Compound assignment ~= (append or append_slice)
        if op == '~=':
            lval = self.eval_lvalue(target_ast, env)
            arr = lval.value
            val = self.eval_expr(expr.val, env)
            if isinstance(arr, DSlice):
                if arr.is_string:
                    # In D: string a = "x"; a ~= "y"; rebinds `a`
                    # If val is DSlice (string) or int (char)
                    if isinstance(val, DSlice):
                        new_buf = [arr.get(i) for i in range(len(arr))] + [val.get(i) for i in range(len(val))]
                        new_slice = DSlice(new_buf, 0, len(new_buf), is_string=True, elem_type='char')
                        lval.value = new_slice
                        return new_slice
                    else:
                        new_buf = [arr.get(i) for i in range(len(arr))] + [val & 0xFF]
                        new_slice = DSlice(new_buf, 0, len(new_buf), is_string=True, elem_type='char')
                        lval.value = new_slice
                        return new_slice
                else:
                    if isinstance(val, (DSlice, DStaticArray)):
                        arr.append_slice(val)
                    else:
                        arr.append(val)
                    return arr

        lval = self.eval_lvalue(target_ast, env)
        rhs = self.eval_expr(expr.val, env)

        if op == '=':
            # If target is static array, assignment from dynamic or static array copies elements
            if isinstance(lval.value, DStaticArray):
                if not isinstance(rhs, (DSlice, DStaticArray)):
                    raise DRuntimeError("Cannot assign scalar to static array")
                if len(lval.value) != len(rhs):
                    raise DRuntimeError(f"Static array assignment length mismatch: {len(lval.value)} vs {len(rhs)}")
                for i in range(len(rhs)):
                    lval.value.set(i, rhs.get(i))
                return lval.value
            lval.value = rhs
            return rhs

        # Compound assignments: +=, -=, *=, /=, %=, &=, |=, ^=, <<=, >>=, >>>=
        cur = lval.value
        if op == '+=':
            res = to_int64(cur + rhs)
        elif op == '-=':
            res = to_int64(cur - rhs)
        elif op == '*=':
            res = to_int64(cur * rhs)
        elif op == '/=':
            res = to_int64(d_idiv(cur, rhs))
        elif op == '%=':
            res = to_int64(d_imod(cur, rhs))
        elif op == '&=':
            res = to_int64(cur & rhs)
        elif op == '|=':
            res = to_int64(cur | rhs)
        elif op == '^=':
            res = to_int64(cur ^ rhs)
        elif op == '<<=':
            res = to_int64(cur << (rhs & 63))
        elif op == '>>=':
            res = to_int64(cur >> (rhs & 63))
        elif op == '>>>=':
            res = to_int64(to_uint64(cur) >> (rhs & 63))
        else:
            raise DRuntimeError(f"Unsupported assignment op: {op}")

        lval.value = res
        return res
