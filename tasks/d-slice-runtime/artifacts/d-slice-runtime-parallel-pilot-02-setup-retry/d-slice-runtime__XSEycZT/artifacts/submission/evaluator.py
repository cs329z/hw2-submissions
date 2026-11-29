"""D subset interpreter / evaluator."""

from d_types import (
    Storage, Slice, Cell, RefCell, Delegate,
    ReturnSignal, BreakSignal, ContinueSignal,
    to_int32, to_int64, int_div, int_mod, copy_descriptor,
)
from ast_nodes import (
    BasicTypeNode, ArrayTypeNode, DelegateTypeNode,
    ProgramNode, FunctionDeclNode, VarDeclNode, MultiVarDeclNode,
    BlockNode, ExprStmtNode, IfStmtNode, WhileStmtNode, DoWhileStmtNode, ForStmtNode,
    ForeachStmtNode, RangeNode, ScopeExitNode, ReturnNode, BreakNode, ContinueNode,
    AssertNode, EmptyStmtNode,
    IntLitNode, CharLitNode, StringLitNode, BoolLitNode, NullLitNode, DollarNode, IdentNode,
    ArrayLitNode, LambdaNode, BinaryOpNode, UnaryOpNode, TernaryNode, AssignNode,
    PrefixIncDecNode, PostfixIncDecNode, CallNode, IndexNode, SliceNode, MemberAccessNode, CastNode,
)


class Environment:
    def __init__(self, parent=None, is_function_boundary: bool = False):
        self.parent = parent
        self.bindings: dict[str, Cell | RefCell] = {}
        self.is_function_boundary = is_function_boundary
        self.guards = []

    def declare(self, name: str, value):
        cell = Cell(value)
        self.bindings[name] = cell
        return cell

    def bind_cell(self, name: str, cell: Cell | RefCell):
        self.bindings[name] = cell

    def lookup_cell(self, name: str) -> Cell | RefCell:
        if name in self.bindings:
            return self.bindings[name]
        if self.parent:
            return self.parent.lookup_cell(name)
        raise NameError(f"Undefined identifier: {name}")

    def get(self, name: str):
        return self.lookup_cell(name).value

    def set(self, name: str, value):
        cell = self.lookup_cell(name)
        target = cell.value
        if isinstance(target, Slice) and target.is_static:
            # Static array assignment copies elements
            if not isinstance(value, Slice) or value.length != target.length:
                raise IndexError(f"Cannot assign array of length {getattr(value, 'length', None)} to static array of length {target.length}")
            elems = value.to_list()
            for i in range(target.length):
                target.set_element(i, elems[i])
        else:
            new_val = copy_descriptor(value)
            if isinstance(new_val, Slice) and new_val.is_static:
                new_val.is_static = False
            cell.value = new_val


def default_value_for_type(type_node):
    if isinstance(type_node, BasicTypeNode):
        if type_node.name in ('int', 'long', 'size_t', 'char'):
            return 0
        elif type_node.name == 'bool':
            return False
        elif type_node.name == 'string':
            return Slice(Storage(bytearray(), is_immutable=True), 0, 0, is_static=False)
        elif type_node.name == 'void':
            return None
        elif type_node.name == 'auto':
            return 0
    elif isinstance(type_node, ArrayTypeNode):
        if type_node.size is not None:
            # Static array
            return Slice(Storage([0] * type_node.size), 0, type_node.size, is_static=True)
        else:
            # Dynamic array
            return Slice(None, 0, 0, is_static=False)
    elif isinstance(type_node, DelegateTypeNode):
        return None
    return 0


class Interpreter:
    def __init__(self):
        self.dollar_stack: list[int] = []

    def run(self, program: ProgramNode, n: int) -> int:
        global_env = Environment(is_function_boundary=True)

        # Hoist pass for global declarations
        for decl in program.declarations:
            if isinstance(decl, FunctionDeclNode):
                dg = Delegate(decl.params, decl.body, global_env, decl.return_type)
                global_env.declare(decl.name, dg)
            elif isinstance(decl, MultiVarDeclNode):
                for name, _ in decl.declarators:
                    global_env.declare(name, default_value_for_type(decl.type_node))

        # Initializer pass for global variables
        for decl in program.declarations:
            if isinstance(decl, MultiVarDeclNode):
                for name, init_expr in decl.declarators:
                    if init_expr is not None:
                        val = self.eval_expression(init_expr, global_env)
                        global_env.set(name, val)

        # Call entry(n)
        entry_func = global_env.get('entry')
        if not isinstance(entry_func, Delegate):
            raise RuntimeError("entry is not a function")

        result = self.call_delegate(entry_func, [IntLitNode(n)], global_env)
        return int(result)

    def run_guards(self, env: Environment):
        for stmt in reversed(env.guards):
            self.eval_statement(stmt, env)

    def eval_block(self, block: BlockNode, env: Environment):
        block_env = Environment(parent=env)
        # Hoist nested functions in this block
        for stmt in block.statements:
            if isinstance(stmt, FunctionDeclNode):
                dg = Delegate(stmt.params, stmt.body, block_env, stmt.return_type)
                block_env.declare(stmt.name, dg)

        try:
            for stmt in block.statements:
                self.eval_statement(stmt, block_env)
        except (ReturnSignal, BreakSignal, ContinueSignal):
            self.run_guards(block_env)
            raise
        else:
            self.run_guards(block_env)

    def eval_statement(self, stmt, env: Environment):
        if isinstance(stmt, BlockNode):
            self.eval_block(stmt, env)
        elif isinstance(stmt, EmptyStmtNode):
            pass
        elif isinstance(stmt, ExprStmtNode):
            self.eval_expression(stmt.expr, env)
        elif isinstance(stmt, ReturnNode):
            val = self.eval_expression(stmt.expr, env) if stmt.expr is not None else None
            raise ReturnSignal(val)
        elif isinstance(stmt, BreakNode):
            raise BreakSignal()
        elif isinstance(stmt, ContinueNode):
            raise ContinueSignal()
        elif isinstance(stmt, ScopeExitNode):
            env.guards.append(stmt.stmt)
        elif isinstance(stmt, AssertNode):
            cond_val = self.eval_expression(stmt.cond, env)
            if not cond_val:
                msg = ""
                if stmt.msg is not None:
                    msg = str(self.eval_expression(stmt.msg, env))
                raise AssertionError(f"Assertion failure {msg}".strip())
        elif isinstance(stmt, IfStmtNode):
            cond_val = self.eval_expression(stmt.cond, env)
            if cond_val:
                self.eval_scoped_statement(stmt.then_stmt, env)
            elif stmt.else_stmt is not None:
                self.eval_scoped_statement(stmt.else_stmt, env)
        elif isinstance(stmt, WhileStmtNode):
            while self.eval_expression(stmt.cond, env):
                try:
                    self.eval_scoped_statement(stmt.body, env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        elif isinstance(stmt, DoWhileStmtNode):
            while True:
                try:
                    self.eval_scoped_statement(stmt.body, env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if not self.eval_expression(stmt.cond, env):
                    break
        elif isinstance(stmt, ForStmtNode):
            loop_env = Environment(parent=env)
            if stmt.init is not None:
                if isinstance(stmt.init, MultiVarDeclNode):
                    self.eval_statement(stmt.init, loop_env)
                else:
                    self.eval_expression(stmt.init, loop_env)
            while True:
                if stmt.cond is not None:
                    if not self.eval_expression(stmt.cond, loop_env):
                        break
                try:
                    self.eval_scoped_statement(stmt.body, loop_env)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if stmt.step is not None:
                    self.eval_expression(stmt.step, loop_env)
        elif isinstance(stmt, ForeachStmtNode):
            self.eval_foreach(stmt, env)
        elif isinstance(stmt, MultiVarDeclNode):
            for name, init_expr in stmt.declarators:
                if init_expr is not None:
                    val = self.eval_expression(init_expr, env)
                    if isinstance(stmt.type_node, ArrayTypeNode) and stmt.type_node.size is not None:
                        # Static array
                        if not isinstance(val, Slice) or val.length != stmt.type_node.size:
                            raise IndexError("Static array initializer size mismatch")
                        st = Storage(list(val.to_list()))
                        val = Slice(st, 0, stmt.type_node.size, is_static=True)
                    else:
                        if isinstance(val, Slice) and val.is_static:
                            val = Slice(val.storage, val.offset, val.length, is_static=False)
                    env.declare(name, copy_descriptor(val))
                else:
                    env.declare(name, default_value_for_type(stmt.type_node))
        elif isinstance(stmt, FunctionDeclNode):
            # Nested function
            dg = Delegate(stmt.params, stmt.body, env, stmt.return_type)
            env.declare(stmt.name, dg)
        else:
            raise NotImplementedError(f"Unhandled statement: {type(stmt)}")

    def eval_scoped_statement(self, stmt, env: Environment):
        if isinstance(stmt, BlockNode):
            self.eval_block(stmt, env)
        else:
            sub_env = Environment(parent=env)
            try:
                self.eval_statement(stmt, sub_env)
            except (ReturnSignal, BreakSignal, ContinueSignal):
                self.run_guards(sub_env)
                raise
            else:
                self.run_guards(sub_env)

    def eval_foreach(self, stmt: ForeachStmtNode, env: Environment):
        if isinstance(stmt.iterable, RangeNode):
            lo = self.eval_expression(stmt.iterable.lo, env)
            hi = self.eval_expression(stmt.iterable.hi, env)
            var = stmt.vars[0]

            indices = range(hi - 1, lo - 1, -1) if stmt.is_reverse else range(lo, hi)
            for idx in indices:
                iter_env = Environment(parent=env)
                iter_env.declare(var.name, idx)
                try:
                    self.eval_scoped_statement(stmt.body, iter_env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
        else:
            arr_val = self.eval_expression(stmt.iterable, env)
            if not isinstance(arr_val, Slice):
                raise TypeError("Foreach aggregate must be an array or string")

            length = arr_val.length
            indices = range(length - 1, -1, -1) if stmt.is_reverse else range(length)

            for idx in indices:
                iter_env = Environment(parent=env)
                if len(stmt.vars) == 1:
                    v = stmt.vars[0]
                    if v.is_ref:
                        ref_cell = RefCell(
                            lambda i=idx: arr_val.get_element(i),
                            lambda val, i=idx: arr_val.set_element(i, val),
                        )
                        iter_env.bind_cell(v.name, ref_cell)
                    else:
                        iter_env.declare(v.name, copy_descriptor(arr_val.get_element(idx)))
                elif len(stmt.vars) == 2:
                    v_idx, v_val = stmt.vars[0], stmt.vars[1]
                    iter_env.declare(v_idx.name, idx)
                    if v_val.is_ref:
                        ref_cell = RefCell(
                            lambda i=idx: arr_val.get_element(i),
                            lambda val, i=idx: arr_val.set_element(i, val),
                        )
                        iter_env.bind_cell(v_val.name, ref_cell)
                    else:
                        iter_env.declare(v_val.name, copy_descriptor(arr_val.get_element(idx)))

                try:
                    self.eval_scoped_statement(stmt.body, iter_env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break

    def eval_expression(self, expr, env: Environment):
        if isinstance(expr, IntLitNode):
            return expr.value
        if isinstance(expr, CharLitNode):
            return expr.value
        if isinstance(expr, StringLitNode):
            st = Storage(bytearray(expr.value), is_immutable=True)
            return Slice(st, 0, len(expr.value), is_static=False)
        if isinstance(expr, BoolLitNode):
            return expr.value
        if isinstance(expr, NullLitNode):
            return Slice(None, 0, 0, is_static=False)
        if isinstance(expr, DollarNode):
            if not self.dollar_stack:
                raise RuntimeError("$ is not allowed outside indexing/slicing")
            return self.dollar_stack[-1]
        if isinstance(expr, IdentNode):
            return env.get(expr.name)
        if isinstance(expr, ArrayLitNode):
            elements = [self.eval_expression(e, env) for e in expr.elements]
            st = Storage(elements, is_immutable=False)
            return Slice(st, 0, len(elements), is_static=False)
        if isinstance(expr, LambdaNode):
            return Delegate(expr.params, expr.body, env, expr.return_type)

        if isinstance(expr, BinaryOpNode):
            return self.eval_binary_op(expr.op, expr.left, expr.right, env)

        if isinstance(expr, UnaryOpNode):
            if expr.op == '&':
                # Delegate or address-of
                if isinstance(expr.expr, IdentNode):
                    return env.get(expr.expr.name)
                raise TypeError("& operand must be identifier")
            val = self.eval_expression(expr.expr, env)
            if expr.op == '+':
                return +val
            elif expr.op == '-':
                return -val
            elif expr.op == '!':
                return not val
            elif expr.op == '~':
                return ~val
            raise NotImplementedError(f"Unary op {expr.op}")

        if isinstance(expr, PrefixIncDecNode):
            return self.eval_inc_dec(expr.op, expr.target, env, is_prefix=True)

        if isinstance(expr, PostfixIncDecNode):
            return self.eval_inc_dec(expr.op, expr.target, env, is_prefix=False)

        if isinstance(expr, TernaryNode):
            cond_val = self.eval_expression(expr.cond, env)
            if cond_val:
                return self.eval_expression(expr.then_expr, env)
            else:
                return self.eval_expression(expr.else_expr, env)

        if isinstance(expr, AssignNode):
            return self.eval_assignment_node(expr, env)

        if isinstance(expr, CallNode):
            callee = self.eval_expression(expr.callee, env)
            if isinstance(callee, Delegate):
                return self.call_delegate(callee, expr.args, env)
            raise TypeError(f"Cannot call non-delegate: {callee}")

        if isinstance(expr, IndexNode):
            target = self.eval_expression(expr.target, env)
            if not isinstance(target, Slice):
                raise TypeError(f"Cannot index non-array {type(target)}")
            self.dollar_stack.append(target.length)
            try:
                idx = self.eval_expression(expr.index, env)
            finally:
                self.dollar_stack.pop()
            return target.get_element(idx)

        if isinstance(expr, SliceNode):
            target = self.eval_expression(expr.target, env)
            if not isinstance(target, Slice):
                raise TypeError(f"Cannot slice non-array {type(target)}")
            self.dollar_stack.append(target.length)
            try:
                lo = self.eval_expression(expr.lo, env) if expr.lo is not None else 0
                hi = self.eval_expression(expr.hi, env) if expr.hi is not None else target.length
            finally:
                self.dollar_stack.pop()
            return target.slice(lo, hi)

        if isinstance(expr, MemberAccessNode):
            target = self.eval_expression(expr.target, env)
            if isinstance(target, Slice):
                if expr.member == 'length':
                    return target.length
                elif expr.member == 'dup':
                    return target.dup()
                elif expr.member == 'idup':
                    return target.idup()
            raise AttributeError(f"Slice has no member '{expr.member}'")

        if isinstance(expr, CastNode):
            val = self.eval_expression(expr.expr, env)
            return self.eval_cast(expr.target_type, val)

        raise NotImplementedError(f"Unhandled expression node: {type(expr)}")

    def eval_cast(self, target_type, val):
        if isinstance(target_type, BasicTypeNode):
            tname = target_type.name
            if tname == 'int':
                return to_int32(int(val))
            elif tname == 'long':
                return to_int64(int(val))
            elif tname == 'char':
                return int(val) & 0xFF
            elif tname == 'bool':
                return bool(val)
            elif tname == 'size_t':
                return int(val) & 0xFFFFFFFFFFFFFFFF
            elif tname == 'string':
                if isinstance(val, Slice):
                    return val.idup()
            elif tname == 'auto':
                return val
        elif isinstance(target_type, ArrayTypeNode):
            if isinstance(target_type.elem_type, BasicTypeNode) and target_type.elem_type.name == 'char':
                if isinstance(val, Slice):
                    return val.dup()
            return val
        elif isinstance(target_type, DelegateTypeNode):
            return val
        return val

    def eval_binary_op(self, op: str, left_node, right_node, env: Environment):
        # Short-circuit logical operators
        if op == '&&':
            lval = self.eval_expression(left_node, env)
            if not lval:
                return False
            return bool(self.eval_expression(right_node, env))
        if op == '||':
            lval = self.eval_expression(left_node, env)
            if lval:
                return True
            return bool(self.eval_expression(right_node, env))
        if op == ',':
            self.eval_expression(left_node, env)
            return self.eval_expression(right_node, env)

        left = self.eval_expression(left_node, env)
        right = self.eval_expression(right_node, env)

        if op == '+':
            return left + right
        elif op == '-':
            return left - right
        elif op == '*':
            return left * right
        elif op == '/':
            return int_div(left, right)
        elif op == '%':
            return int_mod(left, right)
        elif op == '&':
            return left & right
        elif op == '|':
            return left | right
        elif op == '^':
            return left ^ right
        elif op == '<<':
            return left << right
        elif op == '>>':
            return left >> right
        elif op == '<':
            return left < right
        elif op == '<=':
            return left <= right
        elif op == '>':
            return left > right
        elif op == '>=':
            return left >= right
        elif op == '==':
            if isinstance(left, Slice):
                return left == right
            if isinstance(right, Slice):
                return right == left
            return left == right
        elif op == '!=':
            if isinstance(left, Slice):
                return not (left == right)
            if isinstance(right, Slice):
                return not (right == left)
            return left != right
        elif op == '~':
            # Concatenation
            return self.concat(left, right)

        raise NotImplementedError(f"Binary operator {op}")

    def concat(self, a, b):
        if isinstance(a, Slice) and isinstance(b, Slice):
            is_bytes = (a.is_string or a.is_char_array or b.is_string or b.is_char_array)
            if is_bytes:
                data = bytearray(a.to_list() + b.to_list())
                is_imm = a.is_string and b.is_string
                return Slice(Storage(data, is_immutable=is_imm), 0, len(data), is_static=False)
            else:
                data = list(a.to_list() + b.to_list())
                return Slice(Storage(data, is_immutable=False), 0, len(data), is_static=False)
        elif isinstance(a, Slice):
            if a.is_string or a.is_char_array:
                data = bytearray(a.to_list() + [b & 0xFF])
                return Slice(Storage(data, is_immutable=a.is_string), 0, len(data), is_static=False)
            else:
                data = list(a.to_list() + [b])
                return Slice(Storage(data, is_immutable=False), 0, len(data), is_static=False)
        elif isinstance(b, Slice):
            if b.is_string or b.is_char_array:
                data = bytearray([a & 0xFF] + b.to_list())
                return Slice(Storage(data, is_immutable=b.is_string), 0, len(data), is_static=False)
            else:
                data = list([a] + b.to_list())
                return Slice(Storage(data, is_immutable=False), 0, len(data), is_static=False)
        raise TypeError(f"Cannot concatenate {type(a)} and {type(b)}")

    def eval_inc_dec(self, op: str, target_node, env: Environment, is_prefix: bool):
        diff = 1 if op == '++' else -1
        if isinstance(target_node, IdentNode):
            old = env.get(target_node.name)
            new = old + diff
            env.set(target_node.name, new)
            return new if is_prefix else old
        elif isinstance(target_node, IndexNode):
            arr = self.eval_expression(target_node.target, env)
            self.dollar_stack.append(arr.length)
            try:
                idx = self.eval_expression(target_node.index, env)
            finally:
                self.dollar_stack.pop()
            old = arr.get_element(idx)
            new = old + diff
            arr.set_element(idx, new)
            return new if is_prefix else old
        elif isinstance(target_node, MemberAccessNode) and target_node.member == 'length':
            arr = self.eval_expression(target_node.target, env)
            old = arr.length
            new = old + diff
            arr.set_length(new)
            return new if is_prefix else old
        raise TypeError(f"Cannot increment/decrement {type(target_node)}")

    def eval_assignment_node(self, expr: AssignNode, env: Environment):
        op = expr.op
        target = expr.target

        if op == '=':
            rhs = self.eval_expression(expr.value, env)
            if isinstance(target, IdentNode):
                env.set(target.name, rhs)
                return rhs
            elif isinstance(target, IndexNode):
                arr = self.eval_expression(target.target, env)
                self.dollar_stack.append(arr.length)
                try:
                    idx = self.eval_expression(target.index, env)
                finally:
                    self.dollar_stack.pop()
                arr.set_element(idx, rhs)
                return rhs
            elif isinstance(target, SliceNode):
                arr = self.eval_expression(target.target, env)
                self.dollar_stack.append(arr.length)
                try:
                    lo = self.eval_expression(target.lo, env) if target.lo is not None else 0
                    hi = self.eval_expression(target.hi, env) if target.hi is not None else arr.length
                finally:
                    self.dollar_stack.pop()
                sub_slice = arr.slice(lo, hi)
                if isinstance(rhs, Slice):
                    if rhs.length != sub_slice.length:
                        raise IndexError(f"Slice copy length mismatch: target has {sub_slice.length}, rhs has {rhs.length}")
                    src_elems = rhs.to_list()
                    for i in range(sub_slice.length):
                        sub_slice.set_element(i, src_elems[i])
                else:
                    # Scalar fill
                    for i in range(sub_slice.length):
                        sub_slice.set_element(i, rhs)
                return rhs
            elif isinstance(target, MemberAccessNode) and target.member == 'length':
                arr = self.eval_expression(target.target, env)
                arr.set_length(rhs)
                return rhs
            raise TypeError(f"Invalid assignment target {type(target)}")
        else:
            # Compound assignment
            bin_op = op[:-1]
            rhs = self.eval_expression(expr.value, env)
            if isinstance(target, IdentNode):
                old = env.get(target.name)
                new = self.eval_compound_op(bin_op, old, rhs)
                env.set(target.name, new)
                return new
            elif isinstance(target, IndexNode):
                arr = self.eval_expression(target.target, env)
                self.dollar_stack.append(arr.length)
                try:
                    idx = self.eval_expression(target.index, env)
                finally:
                    self.dollar_stack.pop()
                old = arr.get_element(idx)
                new = self.eval_compound_op(bin_op, old, rhs)
                arr.set_element(idx, new)
                return new
            elif isinstance(target, MemberAccessNode) and target.member == 'length':
                arr = self.eval_expression(target.target, env)
                old = arr.length
                new = self.eval_compound_op(bin_op, old, rhs)
                arr.set_length(new)
                return new
            raise TypeError(f"Invalid compound assignment target {type(target)}")

    def eval_compound_op(self, op: str, left, right):
        if op == '+':
            return left + right
        elif op == '-':
            return left - right
        elif op == '*':
            return left * right
        elif op == '/':
            return int_div(left, right)
        elif op == '%':
            return int_mod(left, right)
        elif op == '&':
            return left & right
        elif op == '|':
            return left | right
        elif op == '^':
            return left ^ right
        elif op == '<<':
            return left << right
        elif op == '>>':
            return left >> right
        elif op == '~':
            return self.concat(left, right)
        raise NotImplementedError(f"Compound op {op}")

    def call_delegate(self, dg: Delegate, arg_nodes: list, caller_env: Environment):
        callee_env = Environment(parent=dg.env, is_function_boundary=True)

        if len(arg_nodes) != len(dg.params):
            raise TypeError(f"Argument count mismatch: expected {len(dg.params)}, got {len(arg_nodes)}")

        for param, arg_expr in zip(dg.params, arg_nodes):
            if param.is_ref:
                if isinstance(arg_expr, IdentNode):
                    cell = caller_env.lookup_cell(arg_expr.name)
                    callee_env.bind_cell(param.name, cell)
                elif isinstance(arg_expr, IndexNode):
                    arr = self.eval_expression(arg_expr.target, caller_env)
                    self.dollar_stack.append(arr.length)
                    try:
                        idx = self.eval_expression(arg_expr.index, caller_env)
                    finally:
                        self.dollar_stack.pop()
                    ref_cell = RefCell(
                        lambda a=arr, i=idx: a.get_element(i),
                        lambda val, a=arr, i=idx: a.set_element(i, val),
                    )
                    callee_env.bind_cell(param.name, ref_cell)
                else:
                    raise TypeError("Ref argument must be an lvalue")
            else:
                val = self.eval_expression(arg_expr, caller_env)
                callee_env.declare(param.name, copy_descriptor(val))

        if isinstance(dg.body, BlockNode):
            try:
                self.eval_block(dg.body, callee_env)
                return 0
            except ReturnSignal as ret:
                return ret.value
        else:
            # Arrow lambda => expr
            return self.eval_expression(dg.body, callee_env)
