# AST node definitions

class ASTNode:
    pass

class Program(ASTNode):
    def __init__(self, declarations):
        self.declarations = declarations

class VarDecl(ASTNode):
    def __init__(self, type_node, name, init_expr):
        self.type_node = type_node
        self.name = name
        self.init_expr = init_expr

class Param(ASTNode):
    def __init__(self, type_node, name, is_ref=False):
        self.type_node = type_node
        self.name = name
        self.is_ref = is_ref

class FuncDecl(ASTNode):
    def __init__(self, return_type, name, params, body):
        self.return_type = return_type
        self.name = name
        self.params = params
        self.body = body

class BlockStmt(ASTNode):
    def __init__(self, statements):
        self.statements = statements

class ExprStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class IfStmt(ASTNode):
    def __init__(self, cond, then_branch, else_branch=None):
        self.cond = cond
        self.then_branch = then_branch
        self.else_branch = else_branch

class WhileStmt(ASTNode):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body

class DoWhileStmt(ASTNode):
    def __init__(self, body, cond):
        self.body = body
        self.cond = cond

class ForStmt(ASTNode):
    def __init__(self, init, cond, post, body):
        self.init = init # can be VarDecl or ExprStmt or None
        self.cond = cond
        self.post = post
        self.body = body

class ForeachStmt(ASTNode):
    def __init__(self, is_reverse, vars, aggregate, body):
        self.is_reverse = is_reverse
        # vars is list of (type_node, name, is_ref)
        self.vars = vars
        self.aggregate = aggregate
        self.body = body

class ForeachRangeStmt(ASTNode):
    def __init__(self, is_reverse, var, low, high, body):
        self.is_reverse = is_reverse
        self.var = var # (type_node, name)
        self.low = low
        self.high = high
        self.body = body

class BreakStmt(ASTNode):
    pass

class ContinueStmt(ASTNode):
    pass

class ReturnStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

class ScopeExitStmt(ASTNode):
    def __init__(self, stmt):
        self.stmt = stmt

class AssertStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr

# Expressions
class IntLiteral(ASTNode):
    def __init__(self, value):
        self.value = value

class BoolLiteral(ASTNode):
    def __init__(self, value):
        self.value = value

class CharLiteral(ASTNode):
    def __init__(self, value):
        self.value = value

class StringLiteral(ASTNode):
    def __init__(self, value):
        self.value = value

class NullLiteral(ASTNode):
    pass

class DollarExpr(ASTNode):
    pass

class VarExpr(ASTNode):
    def __init__(self, name):
        self.name = name

class ArrayLiteral(ASTNode):
    def __init__(self, elements):
        self.elements = elements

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

class AssignExpr(ASTNode):
    def __init__(self, op, target, value):
        self.op = op # '=', '+=', etc.
        self.target = target
        self.value = value

class TernaryExpr(ASTNode):
    def __init__(self, cond, then_expr, else_expr):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr

class CastExpr(ASTNode):
    def __init__(self, target_type, expr):
        self.target_type = target_type
        self.expr = expr

class CallExpr(ASTNode):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args

class IndexExpr(ASTNode):
    def __init__(self, target, index):
        self.target = target
        self.index = index

class SliceExpr(ASTNode):
    def __init__(self, target, low, high):
        self.target = target
        self.low = low   # None if a[]
        self.high = high # None if a[]

class MemberExpr(ASTNode):
    def __init__(self, target, member):
        self.target = target
        self.member = member # 'length', 'dup', 'idup'

class LambdaExpr(ASTNode):
    def __init__(self, params, body, return_type=None):
        self.params = params # list of Param
        self.body = body # Expr or BlockStmt
        self.return_type = return_type
