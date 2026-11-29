# AST nodes for D subset

class Program:
    def __init__(self, module_name, declarations):
        self.module_name = module_name
        self.declarations = declarations

class VarDecl:
    def __init__(self, var_type, names_inits):
        # names_inits is list of (name, init_expr)
        self.var_type = var_type
        self.names_inits = names_inits

class FuncDecl:
    def __init__(self, return_type, name, params, body):
        self.return_type = return_type
        self.name = name
        self.params = params # list of Param
        self.body = body # BlockStmt

class Param:
    def __init__(self, is_ref, param_type, name):
        self.is_ref = is_ref
        self.param_type = param_type
        self.name = name

# Statements
class BlockStmt:
    def __init__(self, stmts):
        self.stmts = stmts

class ExprStmt:
    def __init__(self, expr):
        self.expr = expr

class VarDeclStmt:
    def __init__(self, var_decl):
        self.var_decl = var_decl

class IfStmt:
    def __init__(self, cond, then_branch, else_branch):
        self.cond = cond
        self.then_branch = then_branch
        self.else_branch = else_branch

class WhileStmt:
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

class DoWhileStmt:
    def __init__(self, body, cond):
        self.body = body
        self.cond = cond

class ForStmt:
    def __init__(self, init, cond, inc, body):
        self.init = init # Stmt or None
        self.cond = cond # Expr or None
        self.inc = inc   # Expr or None
        self.body = body

class ForeachStmt:
    def __init__(self, is_reverse, is_range, vars, agg_or_lo, hi, body):
        self.is_reverse = is_reverse
        self.is_range = is_range
        self.vars = vars # list of (is_ref, type, name)
        self.agg_or_lo = agg_or_lo
        self.hi = hi
        self.body = body

class BreakStmt:
    pass

class ContinueStmt:
    pass

class ReturnStmt:
    def __init__(self, expr):
        self.expr = expr

class ScopeGuardStmt:
    def __init__(self, kind, stmt):
        self.kind = kind # 'exit'
        self.stmt = stmt

class EmptyStmt:
    pass

# Expressions
class LiteralExpr:
    def __init__(self, val_type, value):
        self.val_type = val_type # 'int', 'char', 'string', 'bool', 'null'
        self.value = value

class VarExpr:
    def __init__(self, name):
        self.name = name

class DollarExpr:
    pass

class ArrayLiteralExpr:
    def __init__(self, elements):
        self.elements = elements

class LambdaExpr:
    def __init__(self, params, return_type, body_expr, body_block):
        self.params = params # list of Param
        self.return_type = return_type
        self.body_expr = body_expr
        self.body_block = body_block

class CastExpr:
    def __init__(self, target_type, expr):
        self.target_type = target_type
        self.expr = expr

class AssertExpr:
    def __init__(self, cond, message=None):
        self.cond = cond
        self.message = message

class UnaryExpr:
    def __init__(self, op, expr, is_prefix):
        self.op = op
        self.expr = expr
        self.is_prefix = is_prefix

class BinaryExpr:
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

class TernaryExpr:
    def __init__(self, cond, then_expr, else_expr):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr

class CallExpr:
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args

class MemberExpr:
    def __init__(self, obj, member):
        self.obj = obj
        self.member = member

class IndexExpr:
    def __init__(self, obj, index):
        self.obj = obj
        self.index = index

class SliceExpr:
    def __init__(self, obj, lo, hi):
        self.obj = obj
        self.lo = lo # Expr or None (if [])
        self.hi = hi # Expr or None

class CommaExpr:
    def __init__(self, exprs):
        self.exprs = exprs
