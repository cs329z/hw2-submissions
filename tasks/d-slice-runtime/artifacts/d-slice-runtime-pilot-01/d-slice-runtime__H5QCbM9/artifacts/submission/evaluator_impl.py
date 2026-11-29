from ast_nodes import *
from evaluator import (
    ReturnSignal, BreakSignal, ContinueSignal,
    DynamicArray, StaticArray, DString, Box, Scope, Delegate, FunctionCallable
)

def default_value_for_type(t):
    if t in ('int', 'long', 'size_t', 'char'):
        return 0
    if t == 'bool':
        return False
    if t == 'string':
        return DString(b"")
    if t == 'void':
        return None
    if isinstance(t, tuple):
        if t[0] == 'dynamic_array':
            is_char = (t[1] == 'char')
            return DynamicArray([], is_char=is_char)
        if t[0] == 'static_array':
            is_char = (t[1] == 'char')
            size = t[2]
            elem_default = 0
            return StaticArray([elem_default] * size, is_char=is_char)
        if t[0] == 'delegate':
            return None
    return 0

def cast_value(target_type, val):
    if target_type == 'int':
        v = int(val)
        # 32-bit signed
        v = v & 0xFFFFFFFF
        if v >= 0x80000000:
            v -= 0x100000000
        return v
    if target_type in ('long', 'size_t'):
        v = int(val)
        v = v & 0xFFFFFFFFFFFFFFFF
        if v >= 0x8000000000000000:
            v -= 0x10000000000000000
        return v
    if target_type == 'bool':
        return bool(val)
    if target_type == 'char':
        return int(val) & 0xFF
    if target_type == 'string':
        if isinstance(val, DString):
            return val
        if isinstance(val, (DynamicArray, StaticArray)):
            return DString(bytes(list(val)))
        if isinstance(val, (bytes, bytearray)):
            return DString(val)
    if isinstance(target_type, tuple) and target_type[0] == 'dynamic_array':
        if isinstance(val, DynamicArray):
            return val
        if isinstance(val, StaticArray):
            return DynamicArray(val.elements, 0, val.length, is_char=(target_type[1] == 'char'))
        if isinstance(val, DString):
            return DynamicArray(list(val.data), 0, len(val.data), is_char=True)
    return val

class LValue:
    def get(self, interp):
        raise NotImplementedError()
    def set(self, interp, val):
        raise NotImplementedError()
    def get_box(self, interp):
        raise NotImplementedError()

class VarLValue(LValue):
    def __init__(self, name, scope):
        self.name = name
        self.scope = scope
    def get(self, interp):
        return self.scope.get(self.name)
    def set(self, interp, val):
        self.scope.set(self.name, val)
    def get_box(self, interp):
        return self.scope.lookup_box(self.name)

class IndexLValue(LValue):
    def __init__(self, obj, index):
        self.obj = obj
        self.index = index
    def get(self, interp):
        return self.obj[self.index]
    def set(self, interp, val):
        if self.obj.is_char:
            val = int(val) & 0xFF
        self.obj[self.index] = val
    def get_box(self, interp):
        raise TypeError("Cannot take box of array index")

class MemberLValue(LValue):
    def __init__(self, obj, member):
        self.obj = obj
        self.member = member
    def get(self, interp):
        if self.member == 'length':
            if self.obj is None:
                return 0
            return len(self.obj)
        raise AttributeError(f"No member {self.member}")
    def set(self, interp, val):
        if self.member == 'length':
            if isinstance(self.obj, DynamicArray):
                self.obj.set_length(val)
                return
            else:
                raise TypeError("Cannot set length of non-dynamic array")
        raise AttributeError(f"Cannot set member {self.member}")
    def get_box(self, interp):
        raise TypeError("Cannot take box of member")

class SliceLValue(LValue):
    def __init__(self, obj, lo, hi):
        self.obj = obj
        self.lo = lo
        self.hi = hi
    def get(self, interp):
        return self.obj.slice(self.lo, self.hi)
    def set(self, interp, val):
        target_slice = self.obj.slice(self.lo, self.hi)
        if isinstance(val, (DynamicArray, StaticArray, DString)):
            source_elems = list(val)
            if len(target_slice) != len(source_elems):
                raise ValueError(f"Slice copy length mismatch: target {len(target_slice)}, source {len(source_elems)}")
            for i in range(len(target_slice)):
                target_slice[i] = source_elems[i]
        else:
            # Scalar slice fill
            for i in range(len(target_slice)):
                target_slice[i] = val
    def get_box(self, interp):
        raise TypeError("Cannot take box of slice")

class Interpreter:
    def __init__(self):
        self.global_scope = Scope()

    def eval_lvalue(self, expr, scope):
        if isinstance(expr, VarExpr):
            return VarLValue(expr.name, scope)
        if isinstance(expr, IndexExpr):
            obj = self.eval_expr(expr.obj, scope)
            idx = self.eval_expr(expr.index, scope, dollar_val=len(obj))
            return IndexLValue(obj, idx)
        if isinstance(expr, MemberExpr):
            obj = self.eval_expr(expr.obj, scope)
            return MemberLValue(obj, expr.member)
        if isinstance(expr, SliceExpr):
            obj = self.eval_expr(expr.obj, scope)
            lo = 0 if expr.lo is None else self.eval_expr(expr.lo, scope, dollar_val=len(obj))
            hi = len(obj) if expr.hi is None else self.eval_expr(expr.hi, scope, dollar_val=len(obj))
            return SliceLValue(obj, lo, hi)
        raise SyntaxError(f"Expression {type(expr).__name__} is not an lvalue")

    def eval_expr(self, expr, scope, dollar_val=None):
        if isinstance(expr, LiteralExpr):
            if expr.val_type == 'string':
                return DString(expr.value)
            if expr.val_type == 'null':
                return DynamicArray([], 0, 0)
            return expr.value

        if isinstance(expr, DollarExpr):
            if dollar_val is None:
                raise SyntaxError("'$' used outside indexing or slicing")
            return dollar_val

        if isinstance(expr, VarExpr):
            # Check variable
            box = scope.lookup_box(expr.name)
            return box.val

        if isinstance(expr, ArrayLiteralExpr):
            elems = [self.eval_expr(elem, scope) for elem in expr.elements]
            return DynamicArray(elems, 0, len(elems), is_char=False)

        if isinstance(expr, LambdaExpr):
            return Delegate(expr.params, expr.return_type, expr.body_expr, expr.body_block, scope)

        if isinstance(expr, CastExpr):
            val = self.eval_expr(expr.expr, scope, dollar_val)
            return cast_value(expr.target_type, val)

        if isinstance(expr, AssertExpr):
            cond = self.eval_expr(expr.cond, scope)
            if not cond:
                msg = ""
                if expr.message:
                    msg = str(self.eval_expr(expr.message, scope))
                raise AssertionError(f"Assertion failed: {msg}")
            return None

        if isinstance(expr, UnaryExpr):
            if expr.op == '++':
                lval = self.eval_lvalue(expr.expr, scope)
                old_val = lval.get(self)
                new_val = old_val + 1
                lval.set(self, new_val)
                return new_val if expr.is_prefix else old_val
            if expr.op == '--':
                lval = self.eval_lvalue(expr.expr, scope)
                old_val = lval.get(self)
                new_val = old_val - 1
                lval.set(self, new_val)
                return new_val if expr.is_prefix else old_val
            val = self.eval_expr(expr.expr, scope, dollar_val)
            if expr.op == '+':
                return +val
            if expr.op == '-':
                return -val
            if expr.op == '!':
                return not val
            if expr.op == '~':
                return ~val
            if expr.op == '&':
                return val
            raise SyntaxError(f"Unknown unary operator {expr.op}")

        if isinstance(expr, BinaryExpr):
            # Assignments
            assign_ops = {'=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>='}
            if expr.op in assign_ops:
                if expr.op == '=':
                    if isinstance(expr.left, SliceExpr):
                        obj = self.eval_expr(expr.left.obj, scope)
                        lo = 0 if expr.left.lo is None else self.eval_expr(expr.left.lo, scope, dollar_val=len(obj))
                        hi = len(obj) if expr.left.hi is None else self.eval_expr(expr.left.hi, scope, dollar_val=len(obj))
                        rhs = self.eval_expr(expr.right, scope)
                        target_slice = obj.slice(lo, hi)
                        if isinstance(rhs, (DynamicArray, StaticArray, DString)):
                            source_elems = list(rhs)
                            if len(target_slice) != len(source_elems):
                                raise ValueError(f"Slice copy length mismatch: target {len(target_slice)}, source {len(source_elems)}")
                            for i in range(len(target_slice)):
                                target_slice[i] = source_elems[i]
                        else:
                            for i in range(len(target_slice)):
                                target_slice[i] = rhs
                        return rhs

                    lval = self.eval_lvalue(expr.left, scope)
                    rhs = self.eval_expr(expr.right, scope)
                    # If target is StaticArray and rhs is StaticArray or array:
                    if isinstance(lval, VarLValue) and isinstance(lval.get(self), StaticArray):
                        cur_target = lval.get(self)
                        if isinstance(rhs, (DynamicArray, StaticArray, list)):
                            cur_target.elements = list(rhs)[:cur_target.length]
                        return cur_target
                    lval.set(self, rhs)
                    return rhs
                lval = self.eval_lvalue(expr.left, scope)
                rhs = self.eval_expr(expr.right, scope)
                # Compound assignment: evaluate lvalue once
                old_val = lval.get(self)
                if expr.op == '+=':
                    new_val = old_val + rhs
                elif expr.op == '-=':
                    new_val = old_val - rhs
                elif expr.op == '*=':
                    new_val = old_val * rhs
                elif expr.op == '/=':
                    new_val = int(old_val / rhs)
                elif expr.op == '%=':
                    new_val = old_val - int(old_val / rhs) * rhs
                elif expr.op == '&=':
                    new_val = old_val & rhs
                elif expr.op == '|=':
                    new_val = old_val | rhs
                elif expr.op == '^=':
                    new_val = old_val ^ rhs
                elif expr.op == '<<=':
                    new_val = old_val << rhs
                elif expr.op == '>>=':
                    new_val = old_val >> rhs
                elif expr.op == '~=':
                    if isinstance(old_val, DynamicArray):
                        old_val.append(rhs)
                        return old_val
                    elif isinstance(old_val, DString):
                        if isinstance(rhs, DString):
                            new_val = DString(old_val.data + rhs.data)
                        elif isinstance(rhs, int):
                            new_val = DString(old_val.data + bytes([rhs & 0xFF]))
                        elif isinstance(rhs, DynamicArray):
                            new_val = DString(old_val.data + bytes(list(rhs)))
                        else:
                            raise TypeError("Cannot append to string")
                    else:
                        raise TypeError(f"Operator ~= not supported on {type(old_val)}")
                lval.set(self, new_val)
                return new_val

            # Short-circuit logical ops
            if expr.op == '&&':
                left_val = self.eval_expr(expr.left, scope)
                if not left_val:
                    return False
                return bool(self.eval_expr(expr.right, scope))
            if expr.op == '||':
                left_val = self.eval_expr(expr.left, scope)
                if left_val:
                    return True
                return bool(self.eval_expr(expr.right, scope))

            left_val = self.eval_expr(expr.left, scope, dollar_val)
            right_val = self.eval_expr(expr.right, scope, dollar_val)

            if expr.op == '+':
                return left_val + right_val
            if expr.op == '-':
                return left_val - right_val
            if expr.op == '*':
                return left_val * right_val
            if expr.op == '/':
                # Truncate toward zero
                return int(left_val / right_val)
            if expr.op == '%':
                # Follows truncation toward zero
                return left_val - int(left_val / right_val) * right_val
            if expr.op == '&':
                return left_val & right_val
            if expr.op == '|':
                return left_val | right_val
            if expr.op == '^':
                return left_val ^ right_val
            if expr.op == '<<':
                return left_val << right_val
            if expr.op == '>>':
                return left_val >> right_val
            if expr.op == '==':
                return left_val == right_val
            if expr.op == '!=':
                return left_val != right_val
            if expr.op == '<':
                return left_val < right_val
            if expr.op == '<=':
                return left_val <= right_val
            if expr.op == '>':
                return left_val > right_val
            if expr.op == '>=':
                return left_val >= right_val
            if expr.op == '~':
                # Concatenation
                if isinstance(left_val, DString):
                    if isinstance(right_val, DString):
                        return DString(left_val.data + right_val.data)
                    elif isinstance(right_val, int):
                        return DString(left_val.data + bytes([right_val & 0xFF]))
                    elif isinstance(right_val, DynamicArray):
                        return DString(left_val.data + bytes(list(right_val)))
                elif isinstance(left_val, DynamicArray):
                    res = left_val.dup()
                    res.append(right_val)
                    return res
                elif isinstance(right_val, DynamicArray):
                    res = DynamicArray([left_val] + list(right_val), 0, 1 + len(right_val), is_char=right_val.is_char)
                    return res
                raise TypeError(f"Unsupported ~ operands: {type(left_val)} and {type(right_val)}")

            raise SyntaxError(f"Unknown binary operator {expr.op}")

        if isinstance(expr, TernaryExpr):
            cond = self.eval_expr(expr.cond, scope)
            if cond:
                return self.eval_expr(expr.then_expr, scope)
            else:
                return self.eval_expr(expr.else_expr, scope)

        if isinstance(expr, MemberExpr):
            obj = self.eval_expr(expr.obj, scope)
            if expr.member == 'length':
                if obj is None:
                    return 0
                return len(obj)
            if expr.member == 'dup':
                return obj.dup()
            if expr.member == 'idup':
                return obj.idup()
            raise AttributeError(f"Unknown property {expr.member}")

        if isinstance(expr, IndexExpr):
            obj = self.eval_expr(expr.obj, scope)
            idx = self.eval_expr(expr.index, scope, dollar_val=len(obj))
            return obj[idx]

        if isinstance(expr, SliceExpr):
            obj = self.eval_expr(expr.obj, scope)
            lo = 0 if expr.lo is None else self.eval_expr(expr.lo, scope, dollar_val=len(obj))
            hi = len(obj) if expr.hi is None else self.eval_expr(expr.hi, scope, dollar_val=len(obj))
            return obj.slice(lo, hi)

        if isinstance(expr, CallExpr):
            callee = self.eval_expr(expr.callee, scope)
            return self.call_function(callee, expr.args, scope)

        if isinstance(expr, CommaExpr):
            res = None
            for e in expr.exprs:
                res = self.eval_expr(e, scope)
            return res

        raise SyntaxError(f"Unknown expression type {type(expr).__name__}")

    def call_function(self, callee, arg_exprs, caller_scope):
        if isinstance(callee, FunctionCallable):
            func_decl = callee.func_decl
            lexical_env = callee.env
            call_scope = Scope(lexical_env)
            # Bind arguments
            for param, arg_expr in zip(func_decl.params, arg_exprs):
                if param.is_ref:
                    lval = self.eval_lvalue(arg_expr, caller_scope)
                    if isinstance(lval, VarLValue):
                        box = lval.get_box(self)
                        call_scope.define_box(param.name, box)
                    else:
                        raise TypeError("Ref argument must be a variable")
                else:
                    arg_val = self.eval_expr(arg_expr, caller_scope)
                    if isinstance(arg_val, StaticArray):
                        arg_val = arg_val.copy()
                    call_scope.define(param.name, arg_val)

            try:
                self.exec_block_as_function(func_decl.body, call_scope)
                return None
            except ReturnSignal as ret:
                return ret.value

        elif isinstance(callee, Delegate):
            call_scope = Scope(callee.env)
            for param, arg_expr in zip(callee.params, arg_exprs):
                if param.is_ref:
                    lval = self.eval_lvalue(arg_expr, caller_scope)
                    if isinstance(lval, VarLValue):
                        box = lval.get_box(self)
                        call_scope.define_box(param.name, box)
                    else:
                        raise TypeError("Ref argument must be a variable")
                else:
                    arg_val = self.eval_expr(arg_expr, caller_scope)
                    if isinstance(arg_val, StaticArray):
                        arg_val = arg_val.copy()
                    call_scope.define(param.name, arg_val)

            if callee.body_expr is not None:
                return self.eval_expr(callee.body_expr, call_scope)
            else:
                try:
                    self.exec_block_as_function(callee.body_block, call_scope)
                    return None
                except ReturnSignal as ret:
                    return ret.value
        else:
            raise TypeError(f"Object {callee} is not callable")

    def exec_block_as_function(self, block_stmt, scope):
        # Function body block executes in scope
        try:
            for stmt in block_stmt.stmts:
                self.exec_statement(stmt, scope)
        finally:
            scope.run_exit_guards(self)

    def exec_statement(self, stmt, scope):
        if isinstance(stmt, EmptyStmt):
            return

        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr, scope)
            return

        if isinstance(stmt, VarDeclStmt):
            self.exec_var_decl(stmt.var_decl, scope)
            return

        if isinstance(stmt, FuncDecl):
            # Nested function
            fn = FunctionCallable(stmt, scope)
            scope.define(stmt.name, fn)
            return

        if isinstance(stmt, BlockStmt):
            block_scope = Scope(scope)
            try:
                for s in stmt.stmts:
                    self.exec_statement(s, block_scope)
            finally:
                block_scope.run_exit_guards(self)
            return

        if isinstance(stmt, IfStmt):
            cond = self.eval_expr(stmt.cond, scope)
            if cond:
                self.exec_statement(stmt.then_branch, scope)
            elif stmt.else_branch:
                self.exec_statement(stmt.else_branch, scope)
            return

        if isinstance(stmt, WhileStmt):
            while True:
                cond = self.eval_expr(stmt.cond, scope)
                if not cond:
                    break
                try:
                    self.exec_statement(stmt.body, scope)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
            return

        if isinstance(stmt, DoWhileStmt):
            while True:
                try:
                    self.exec_statement(stmt.body, scope)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                cond = self.eval_expr(stmt.cond, scope)
                if not cond:
                    break
            return

        if isinstance(stmt, ForStmt):
            for_scope = Scope(scope)
            if stmt.init:
                self.exec_statement(stmt.init, for_scope)
            while True:
                if stmt.cond:
                    cond = self.eval_expr(stmt.cond, for_scope)
                    if not cond:
                        break
                try:
                    self.exec_statement(stmt.body, for_scope)
                except BreakSignal:
                    break
                except ContinueSignal:
                    pass
                if stmt.inc:
                    self.eval_expr(stmt.inc, for_scope)
            return

        if isinstance(stmt, ForeachStmt):
            if stmt.is_range:
                lo = self.eval_expr(stmt.agg_or_lo, scope)
                hi = self.eval_expr(stmt.hi, scope)
                # Range lo .. hi
                if stmt.is_reverse:
                    range_vals = range(hi - 1, lo - 1, -1)
                else:
                    range_vals = range(lo, hi)

                for val in range_vals:
                    iter_scope = Scope(scope)
                    is_ref, vtype, vname = stmt.vars[0]
                    iter_scope.define(vname, val)
                    try:
                        self.exec_statement(stmt.body, iter_scope)
                    except BreakSignal:
                        break
                    except ContinueSignal:
                        continue
            else:
                agg = self.eval_expr(stmt.agg_or_lo, scope)
                # Aggregate could be DynamicArray, StaticArray, or DString
                n_items = len(agg)
                indices = range(n_items - 1, -1, -1) if stmt.is_reverse else range(n_items)
                has_index_and_value = (len(stmt.vars) == 2)
                for idx in indices:
                    iter_scope = Scope(scope)
                    if has_index_and_value:
                        idx_var, val_var = stmt.vars
                        iter_scope.define(idx_var[2], idx)
                        is_ref, vtype, vname = val_var
                        if is_ref:
                            # Note: modifying ref value variable modifies agg[idx]
                            # To achieve this, we can wrap in a Box whose setter/getter writes to agg[idx]
                            # Or we can write back at the end of the iteration!
                            box = iter_scope.define(vname, agg[idx])
                        else:
                            iter_scope.define(vname, agg[idx])
                    else:
                        is_ref, vtype, vname = stmt.vars[0]
                        if is_ref:
                            box = iter_scope.define(vname, agg[idx])
                        else:
                            iter_scope.define(vname, agg[idx])

                    try:
                        self.exec_statement(stmt.body, iter_scope)
                    except BreakSignal:
                        if is_ref:
                            agg[idx] = box.val
                        break
                    except ContinueSignal:
                        if is_ref:
                            agg[idx] = box.val
                        continue
                    if is_ref:
                        agg[idx] = box.val
            return

        if isinstance(stmt, BreakStmt):
            raise BreakSignal()

        if isinstance(stmt, ContinueStmt):
            raise ContinueSignal()

        if isinstance(stmt, ReturnStmt):
            val = None
            if stmt.expr:
                val = self.eval_expr(stmt.expr, scope)
                # D semantics: "Save a return expression's value before running the guards;
                # a returned slice still shares its elements."
            raise ReturnSignal(val)

        if isinstance(stmt, ScopeGuardStmt):
            if stmt.kind == 'exit':
                scope.exit_guards.append(stmt.stmt)
            return

        raise SyntaxError(f"Unknown statement type {type(stmt).__name__}")

    def exec_var_decl(self, var_decl, scope):
        for name, init_expr in var_decl.names_inits:
            if init_expr is not None:
                val = self.eval_expr(init_expr, scope)
                # If target is static array, copy or initialize
                if isinstance(var_decl.var_type, tuple) and var_decl.var_type[0] == 'static_array':
                    if isinstance(val, (DynamicArray, StaticArray, list)):
                        val = StaticArray(list(val)[:var_decl.var_type[2]], is_char=(var_decl.var_type[1] == 'char'))
                scope.define(name, val)
            else:
                default_val = default_value_for_type(var_decl.var_type)
                scope.define(name, default_val)


