class ASTNode:
    pass

class Type(ASTNode):
    def __init__(self, name, is_array=False, array_len=None, is_delegate=False, return_type=None, param_types=None):
        self.name = name
        self.is_array = is_array
        self.array_len = array_len
        self.is_delegate = is_delegate
        self.return_type = return_type
        self.param_types = param_types or []

    def __repr__(self):
        if self.is_delegate:
            params_str = ", ".join(repr(p) for p in self.param_types)
            return f"{self.return_type} delegate({params_str})"
        if self.is_array:
            return f"{self.name}[{self.array_len if self.array_len is not None else ''}]"
        return self.name

# Literals and Primaries
class IntLit(ASTNode):
    def __init__(self, val):
        self.val = val

class CharLit(ASTNode):
    def __init__(self, val):
        self.val = val

class StringLit(ASTNode):
    def __init__(self, val):
        self.val = val # bytes

class BoolLit(ASTNode):
    def __init__(self, val):
        self.val = val

class NullLit(ASTNode):
    pass

class DollarExpr(ASTNode):
    pass

class VarExpr(ASTNode):
    def __init__(self, name):
        self.name = name

class ArrayLit(ASTNode):
    def __init__(self, elements):
        self.elements = elements

class LambdaExpr(ASTNode):
    def __init__(self, params, body):
        self.params = params # list of (type_or_none, name, is_ref)
        self.body = body     # expr or BlockStmt

class DelegateExpr(ASTNode):
    def __init__(self, ret_type, params, body):
        self.ret_type = ret_type
        self.params = params
        self.body = body

# Operations
class IndexExpr(ASTNode):
    def __init__(self, target, index):
        self.target = target
        self.index = index

class SliceExpr(ASTNode):
    def __init__(self, target, lo=None, hi=None):
        self.target = target
        self.lo = lo
        self.hi = hi

class MemberExpr(ASTNode):
    def __init__(self, target, member):
        self.target = target
        self.member = member

class CallExpr(ASTNode):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args

class UnaryExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr

class PrefixUpdateExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr

class PostfixUpdateExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr

class BinaryExpr(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class TernaryExpr(ASTNode):
    def __init__(self, cond, then_expr, else_expr):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr

class AssignExpr(ASTNode):
    def __init__(self, op, target, val):
        self.op = op
        self.target = target
        self.val = val

class CastExpr(ASTNode):
    def __init__(self, target_type, expr):
        self.target_type = target_type
        self.expr = expr

class AssertExpr(ASTNode):
    def __init__(self, cond, msg=None):
        self.cond = cond
        self.msg = msg

# Statements
class BlockStmt(ASTNode):
    def __init__(self, stmts):
        self.stmts = stmts

class VarDeclStmt(ASTNode):
    def __init__(self, decls):
        # decls is list of (type, name, init_expr)
        self.decls = decls

class FuncDeclStmt(ASTNode):
    def __init__(self, name, ret_type, params, body):
        self.name = name
        self.ret_type = ret_type
        self.params = params # list of (type, name, is_ref)
        self.body = body     # BlockStmt

class ExprStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class IfStmt(ASTNode):
    def __init__(self, cond, then_stmt, else_stmt=None):
        self.cond = cond
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt

class WhileStmt(ASTNode):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

class DoWhileStmt(ASTNode):
    def __init__(self, body, cond):
        self.body = body
        self.cond = cond

class ForStmt(ASTNode):
    def __init__(self, init, cond, step, body):
        self.init = init
        self.cond = cond
        self.step = step
        self.body = body

class ForeachStmt(ASTNode):
    def __init__(self, is_reverse, loop_vars, aggregate, is_range, body):
        self.is_reverse = is_reverse
        self.loop_vars = loop_vars # list of (type_or_none, name, is_ref)
        self.aggregate = aggregate # (lwr, upr) if is_range else expr
        self.is_range = is_range
        self.body = body

class ReturnStmt(ASTNode):
    def __init__(self, expr=None):
        self.expr = expr

class BreakStmt(ASTNode):
    pass

class ContinueStmt(ASTNode):
    pass

class ScopeExitStmt(ASTNode):
    def __init__(self, stmt):
        self.stmt = stmt

class AssertStmt(ASTNode):
    def __init__(self, cond, msg=None):
        self.cond = cond
        self.msg = msg

class EmptyStmt(ASTNode):
    pass

class Program(ASTNode):
    def __init__(self, module_name, declarations):
        self.module_name = module_name
        self.declarations = declarations
