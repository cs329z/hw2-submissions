from ast_nodes import *
from runtime_types import *

class Evaluator:
    def __init__(self, program: Program):
        self.program = program
        self.global_env = Env()
        self.dollar_stack = []

    def run_entry(self, n: int) -> int:
        # Pass 1: Declare all global variables and functions
        # For functions: register in global_env
        for decl in self.program.declarations:
            if isinstance(decl, FuncDeclStmt):
                fn = Function(decl.name, decl.params, decl.body, self.global_env)
                self.global_env.define(decl.name, Box(fn))
            elif isinstance(decl, VarDeclStmt):
                for t, name, init_expr in decl.decls:
                    val = default_value_for_type(t)
                    self.global_env.define(name, Box(val))

        # Pass 2: Initialize global variables in declaration order
        for decl in self.program.declarations:
            if isinstance(decl, VarDeclStmt):
                for t, name, init_expr in decl.decls:
                    if init_expr is not None:
                        val = self.eval_expr(init_expr, self.global_env)
                        box = self.global_env.lookup_box(name)
                        if isinstance(box.value, StaticArray):
                            box.value.copy_from(val)
                        else:
                            box.value = val

        # Look up entry
        entry_box = self.global_env.lookup_box('entry')
        if entry_box is None or not isinstance(entry_box.value, Function):
            raise NameError("Function 'long entry(int n)' not found")

        entry_fn = entry_box.value
        # Call entry(n)
        res = self.call_function(entry_fn, [n], [None], self.global_env)
        return int(res)

    def eval_expr(self, node, env):
        if isinstance(node, IntLit):
            return node.val

        if isinstance(node, CharLit):
            return node.val

        if isinstance(node, StringLit):
            return Slice(Storage(node.val, is_byte=True), 0, len(node.val), is_immutable=True)

        if isinstance(node, BoolLit):
            return node.val

        if isinstance(node, NullLit):
            return Slice(Storage([], False), 0, 0, False)

        if isinstance(node, DollarExpr):
            if not self.dollar_stack:
                raise SyntaxError("'$' is not defined outside index/slice expression")
            return self.dollar_stack[-1]

        if isinstance(node, VarExpr):
            return env.get(node.name)

        if isinstance(node, ArrayLit):
            elems = [self.eval_expr(e, env) for e in node.elements]
            return Slice(Storage(elems, False), 0, len(elems), False)

        if isinstance(node, LambdaExpr):
            return Function("<lambda>", node.params, node.body, env)

        if isinstance(node, DelegateExpr):
            return Function("<delegate>", node.params, node.body, env)

        if isinstance(node, IndexExpr):
            target = self.eval_expr(node.target, env)
            self.dollar_stack.append(target.length)
            try:
                idx = self.eval_expr(node.index, env)
            finally:
                self.dollar_stack.pop()
            return target.get_element(idx)

        if isinstance(node, SliceExpr):
            target = self.eval_expr(node.target, env)
            self.dollar_stack.append(target.length)
            try:
                lo = 0 if node.lo is None else self.eval_expr(node.lo, env)
                hi = target.length if node.hi is None else self.eval_expr(node.hi, env)
            finally:
                self.dollar_stack.pop()
            return target.slice(lo, hi)

        if isinstance(node, MemberExpr):
            target = self.eval_expr(node.target, env)
            if node.member == 'length':
                return target.length
            elif node.member == 'dup':
                return target.dup()
            elif node.member == 'idup':
                return target.idup()
            else:
                raise AttributeError(f"Unknown property: .{node.member}")

        if isinstance(node, CallExpr):
            callee = self.eval_expr(node.callee, env)
            if not isinstance(callee, Function):
                raise TypeError(f"Attempted to call non-callable {type(callee)}")
            # Evaluate arguments
            # Note: if parameter is ref, we need the lvalue of argument
            arg_vals = []
            arg_lvalues = []
            for i, arg_expr in enumerate(node.args):
                is_ref = False
                if i < len(callee.params):
                    is_ref = callee.params[i][2] # is_ref
                if is_ref:
                    lval = self.eval_lvalue(arg_expr, env)
                    arg_vals.append(None)
                    arg_lvalues.append(lval)
                else:
                    val = self.eval_expr(arg_expr, env)
                    # If val is StaticArray, pass by value copies elements!
                    if isinstance(val, StaticArray):
                        val = val.clone_static()
                    elif isinstance(val, Slice):
                        # Dynamic array: copy descriptor
                        val = Slice(val.storage, val.start, val.length, val.is_immutable)
                    arg_vals.append(val)
                    arg_lvalues.append(None)
            return self.call_function(callee, arg_vals, arg_lvalues, env)

        if isinstance(node, UnaryExpr):
            val = self.eval_expr(node.expr, env)
            if node.op == '+':
                return +val
            elif node.op == '-':
                return -val
            elif node.op == '!':
                return not bool(val)
            elif node.op == '~':
                return ~val
            elif node.op == '&':
                return val
            else:
                raise NotImplementedError(f"Unary operator {node.op}")

        if isinstance(node, PrefixUpdateExpr):
            lval = self.eval_lvalue(node.expr, env)
            cur = lval.get()
            if node.op == '++':
                new_val = cur + 1
            else:
                new_val = cur - 1
            lval.set(new_val)
            return new_val

        if isinstance(node, PostfixUpdateExpr):
            lval = self.eval_lvalue(node.expr, env)
            cur = lval.get()
            if node.op == '++':
                new_val = cur + 1
            else:
                new_val = cur - 1
            lval.set(new_val)
            return cur

        if isinstance(node, CastExpr):
            val = self.eval_expr(node.expr, env)
            return apply_cast(node.target_type, val)

        if isinstance(node, AssertExpr):
            cond = self.eval_expr(node.cond, env)
            if not cond:
                msg = self.eval_expr(node.msg, env) if node.msg else "Assertion failed"
                raise AssertionError(msg)
            return cond

        if isinstance(node, BinaryExpr):
            # Short-circuit logical operators
            if node.op == '&&':
                left = self.eval_expr(node.left, env)
                if not left:
                    return False
                return bool(self.eval_expr(node.right, env))

            if node.op == '||':
                left = self.eval_expr(node.left, env)
                if left:
                    return True
                return bool(self.eval_expr(node.right, env))

            if node.op == ',':
                self.eval_expr(node.left, env)
                return self.eval_expr(node.right, env)

            left = self.eval_expr(node.left, env)
            right = self.eval_expr(node.right, env)

            if node.op == '+':
                return left + right
            elif node.op == '-':
                return left - right
            elif node.op == '*':
                return left * right
            elif node.op == '/':
                return d_div(left, right)
            elif node.op == '%':
                return d_mod(left, right)
            elif node.op == '~':
                return ~val
            elif node.op == '&':
                return d_concat(left, right)
            elif node.op == '<<':
                return left << right
            elif node.op == '>>':
                return left >> right
            elif node.op == '<':
                return left < right
            elif node.op == '<=':
                return left <= right
            elif node.op == '>':
                return left > right
            elif node.op == '>=':
                return left >= right
            elif node.op == '==':
                return d_equals(left, right)
            elif node.op == '!=':
                return not d_equals(left, right)
            elif node.op == 'is':
                return d_equals(left, right)
            elif node.op == '!is':
                return not d_equals(left, right)
            elif node.op == '&':
                return left & right
            elif node.op == '^':
                return left ^ right
            elif node.op == '|':
                return left | right
            else:
                raise NotImplementedError(f"Binary operator {node.op}")

        if isinstance(node, TernaryExpr):
            cond = self.eval_expr(node.cond, env)
            if cond:
                return self.eval_expr(node.then_expr, env)
            else:
                return self.eval_expr(node.else_expr, env)

        if isinstance(node, AssignExpr):
            lval = self.eval_lvalue(node.target, env)
            if node.op == '=':
                val = self.eval_expr(node.val, env)
                # If target is a Slice (and val is Slice), descriptor is copied
                if isinstance(lval, VarLValue) and isinstance(val, Slice):
                    val = Slice(val.storage, val.start, val.length, val.is_immutable)
                lval.set(val)
                return val
            elif node.op == '~=':
                cur = lval.get()
                rhs = self.eval_expr(node.val, env)
                res = d_concat(cur, rhs)
                lval.set(res)
                return res
            else:
                # Compound assignment: +=, -=, etc.
                cur = lval.get()
                rhs = self.eval_expr(node.val, env)
                op = node.op[:-1] # strip trailing '='
                if op == '+': res = cur + rhs
                elif op == '-': res = cur - rhs
                elif op == '*': res = cur * rhs
                elif op == '/': res = d_div(cur, rhs)
                elif op == '%': res = d_mod(cur, rhs)
                elif op == '&': res = cur & rhs
                elif op == '|': res = cur | rhs
                elif op == '^': res = cur ^ rhs
                elif op == '<<': res = cur << rhs
                elif op == '>>': res = cur >> rhs
                else: raise NotImplementedError(f"Compound assign {node.op}")
                lval.set(res)
                return res

        raise NotImplementedError(f"Cannot evaluate expression: {type(node)}")

    def eval_lvalue(self, node, env):
        if isinstance(node, VarExpr):
            box = env.lookup_box(node.name)
            if box is None:
                raise NameError(f"Undefined variable: {node.name!r}")
            return VarLValue(box)

        if isinstance(node, IndexExpr):
            target = self.eval_expr(node.target, env)
            self.dollar_stack.append(target.length)
            try:
                idx = self.eval_expr(node.index, env)
            finally:
                self.dollar_stack.pop()
            return IndexLValue(target, idx)

        if isinstance(node, SliceExpr):
            target = self.eval_expr(node.target, env)
            self.dollar_stack.append(target.length)
            try:
                lo = 0 if node.lo is None else self.eval_expr(node.lo, env)
                hi = target.length if node.hi is None else self.eval_expr(node.hi, env)
            finally:
                self.dollar_stack.pop()
            if lo < 0 or hi < 0 or lo > hi or hi > target.length:
                raise IndexError(f"Invalid slice bounds [{lo}..{hi}] for length {target.length}")
            return SliceLValue(target, lo, hi)

        if isinstance(node, MemberExpr):
            if node.member == 'length':
                target = self.eval_expr(node.target, env)
                if not isinstance(target, Slice):
                    raise TypeError("Cannot set .length of static array or non-slice")
                return MemberLengthLValue(target)

        raise SyntaxError(f"Invalid lvalue expression: {type(node)}")

    def call_function(self, fn: Function, arg_vals, arg_lvalues, caller_env):
        call_env = Env(parent=fn.captured_env)
        for i, (ptype, pname, is_ref) in enumerate(fn.params):
            if is_ref:
                lval = arg_lvalues[i]
                call_env.define(pname, LValueBox(lval))
            else:
                val = arg_vals[i]
                call_env.define(pname, Box(val))

        if isinstance(fn.body, BlockStmt):
            try:
                self.execute_block(fn.body, call_env)
            except ReturnSignal as sig:
                return sig.value
            return None
        else:
            # Lambda single expression body: => expr
            return self.eval_expr(fn.body, call_env)

    def execute_block(self, block: BlockStmt, env):
        block_env = Env(parent=env)
        scope_exits = []

        try:
            for stmt in block.stmts:
                if isinstance(stmt, ScopeExitStmt):
                    scope_exits.append(stmt.stmt)
                else:
                    self.execute_statement(stmt, block_env)
        finally:
            # Run scope(exit) guards in reverse order
            for guard_stmt in reversed(scope_exits):
                try:
                    self.execute_statement(guard_stmt, block_env)
                except (ReturnSignal, BreakSignal, ContinueSignal):
                    pass

    def execute_statement(self, stmt, env):
        if isinstance(stmt, EmptyStmt):
            return

        if isinstance(stmt, BlockStmt):
            self.execute_block(stmt, env)
            return

        if isinstance(stmt, ScopeExitStmt):
            raise SyntaxError("scope(exit) must be inside a block statement")

        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr, env)
            return

        if isinstance(stmt, VarDeclStmt):
            for t, name, init_expr in stmt.decls:
                if init_expr is not None:
                    val = self.eval_expr(init_expr, env)
                    if t.is_array and t.array_len is not None:
                        # Static array variable
                        sa = default_value_for_type(t)
                        sa.copy_from(val)
                        env.define(name, Box(sa))
                    elif isinstance(val, StaticArray):
                        env.define(name, Box(val.clone_static()))
                    elif isinstance(val, Slice):
                        env.define(name, Box(Slice(val.storage, val.start, val.length, val.is_immutable)))
                    else:
                        env.define(name, Box(val))
                else:
                    val = default_value_for_type(t)
                    env.define(name, Box(val))
            return

        if isinstance(stmt, FuncDeclStmt):
            # Nested function
            fn = Function(stmt.name, stmt.params, stmt.body, env)
            env.define(stmt.name, Box(fn))
            return

        if isinstance(stmt, IfStmt):
            cond = self.eval_expr(stmt.cond, env)
            if cond:
                self.execute_statement(stmt.then_stmt, env)
            elif stmt.else_stmt:
                self.execute_statement(stmt.else_stmt, env)
            return

        if isinstance(stmt, WhileStmt):
            while self.eval_expr(stmt.cond, env):
                try:
                    self.execute_statement(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        if isinstance(stmt, DoWhileStmt):
            while True:
                try:
                    self.execute_statement(stmt.body, env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if not self.eval_expr(stmt.cond, env):
                    break
            return

        if isinstance(stmt, ForStmt):
            for_env = Env(parent=env)
            if stmt.init:
                self.execute_statement(stmt.init, for_env)
            while True:
                if stmt.cond and not self.eval_expr(stmt.cond, for_env):
                    break
                try:
                    self.execute_statement(stmt.body, for_env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if stmt.step:
                    self.eval_expr(stmt.step, for_env)
            return

        if isinstance(stmt, ForeachStmt):
            if stmt.is_range:
                lwr = self.eval_expr(stmt.aggregate[0], env)
                upr = self.eval_expr(stmt.aggregate[1], env)
                indices = range(lwr, upr) if not stmt.is_reverse else range(upr - 1, lwr - 1, -1)
                for i in indices:
                    loop_env = Env(parent=env)
                    var_name = stmt.loop_vars[0][1]
                    loop_env.define(var_name, Box(i))
                    try:
                        self.execute_statement(stmt.body, loop_env)
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        break
            else:
                arr = self.eval_expr(stmt.aggregate, env)
                length = arr.length
                indices = range(length) if not stmt.is_reverse else range(length - 1, -1, -1)
                for idx in indices:
                    loop_env = Env(parent=env)
                    if len(stmt.loop_vars) == 1:
                        vtype, vname, is_ref = stmt.loop_vars[0]
                        if is_ref:
                            loop_env.define(vname, LValueBox(IndexLValue(arr, idx)))
                        else:
                            loop_env.define(vname, Box(arr.get_element(idx)))
                    else:
                        itype, iname, _ = stmt.loop_vars[0]
                        vtype, vname, is_ref = stmt.loop_vars[1]
                        loop_env.define(iname, Box(idx))
                        if is_ref:
                            loop_env.define(vname, LValueBox(IndexLValue(arr, idx)))
                        else:
                            loop_env.define(vname, Box(arr.get_element(idx)))
                    try:
                        self.execute_statement(stmt.body, loop_env)
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        break
            return

        if isinstance(stmt, ReturnStmt):
            val = None
            if stmt.expr:
                val = self.eval_expr(stmt.expr, env)
            raise ReturnSignal(val)

        if isinstance(stmt, BreakStmt):
            raise BreakSignal()

        if isinstance(stmt, ContinueStmt):
            raise ContinueSignal()

        if isinstance(stmt, AssertStmt):
            cond = self.eval_expr(stmt.cond, env)
            if not cond:
                msg = self.eval_expr(stmt.msg, env) if stmt.msg else "Assertion failed"
                raise AssertionError(msg)
            return

        raise NotImplementedError(f"Cannot execute statement: {type(stmt)}")
