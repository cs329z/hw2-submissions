# AST nodes definition

class ASTNode:
    pass

# Types:
# PrimitiveType(name) where name in ('int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto')
# DynamicArrayType(elem_type)
# StaticArrayType(elem_type, size_int)
# DelegateType(ret_type, param_types)
class TypeNode(ASTNode):
    pass

class PrimitiveType(TypeNode):
    def __init__(self, name):
        self.name = name
    def __repr__(self):
        return f"PrimitiveType({self.name})"

class DynamicArrayType(TypeNode):
    def __init__(self, elem_type):
        self.elem_type = elem_type
    def __repr__(self):
        return f"DynamicArrayType({self.elem_type})"

class StaticArrayType(TypeNode):
    def __init__(self, elem_type, size):
        self.elem_type = elem_type
        self.size = size
    def __repr__(self):
        return f"StaticArrayType({self.elem_type}, {self.size})"

class DelegateType(TypeNode):
    def __init__(self, ret_type, param_types):
        self.ret_type = ret_type
        self.param_types = param_types
    def __repr__(self):
        return f"DelegateType({self.ret_type}, {self.param_types})"

# Parameter: name, type, is_ref
class Parameter:
    def __init__(self, name, type_node, is_ref=False):
        self.name = name
        self.type_node = type_node
        self.is_ref = is_ref
    def __repr__(self):
        return f"Parameter({self.name}, {self.type_node}, ref={self.is_ref})"

# Declarations / Statements
class ModuleDecl(ASTNode):
    def __init__(self, name):
        self.name = name

class VarDecl(ASTNode):
    def __init__(self, var_type, name, init_expr=None):
        self.var_type = var_type
        self.name = name
        self.init_expr = init_expr
    def __repr__(self):
        return f"VarDecl({self.var_type}, {self.name}, {self.init_expr})"

class VarDeclList(ASTNode):
    def __init__(self, decls):
        self.decls = decls  # list of VarDecl
    def __repr__(self):
        return f"VarDeclList({self.decls})"

class FuncDecl(ASTNode):
    def __init__(self, ret_type, name, params, body):
        self.ret_type = ret_type
        self.name = name
        self.params = params
        self.body = body
    def __repr__(self):
        return f"FuncDecl({self.ret_type}, {self.name}, {self.params}, {self.body})"

class BlockStmt(ASTNode):
    def __init__(self, stmts):
        self.stmts = stmts
    def __repr__(self):
        return f"BlockStmt({self.stmts})"

class ExprStmt(ASTNode):
    def __init__(self, expr):
        self.expr = expr
    def __repr__(self):
        return f"ExprStmt({self.expr})"

class EmptyStmt(ASTNode):
    def __repr__(self):
        return "EmptyStmt()"

class IfStmt(ASTNode):
    def __init__(self, cond, then_stmt, else_stmt=None):
        self.cond = cond
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt
    def __repr__(self):
        return f"IfStmt({self.cond}, {self.then_stmt}, {self.else_stmt})"

class WhileStmt(ASTNode):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body
    def __repr__(self):
        return f"WhileStmt({self.cond}, {self.body})"

class DoWhileStmt(ASTNode):
    def __init__(self, body, cond):
        self.body = body
        self.cond = cond
    def __repr__(self):
        return f"DoWhileStmt({self.body}, {self.cond})"

class ForStmt(ASTNode):
    def __init__(self, init_stmt, cond, inc_expr, body):
        self.init_stmt = init_stmt
        self.cond = cond
        self.inc_expr = inc_expr
        self.body = body
    def __repr__(self):
        return f"ForStmt({self.init_stmt}, {self.cond}, {self.inc_expr}, {self.body})"

class ForeachStmt(ASTNode):
    # is_reverse: bool
    # vars: list of (var_type_or_None, var_name, is_ref)
    # aggregate: expr
    # body: stmt
    def __init__(self, is_reverse, vars, aggregate, body):
        self.is_reverse = is_reverse
        self.vars = vars
        self.aggregate = aggregate
        self.body = body
    def __repr__(self):
        return f"ForeachStmt(rev={self.is_reverse}, vars={self.vars}, agg={self.aggregate}, body={self.body})"

class ForeachRangeStmt(ASTNode):
    # is_reverse: bool
    # var: (var_type_or_None, var_name, is_ref)
    # lwr: expr
    # upr: expr
    # body: stmt
    def __init__(self, is_reverse, var, lwr, upr, body):
        self.is_reverse = is_reverse
        self.var = var
        self.lwr = lwr
        self.upr = upr
        self.body = body
    def __repr__(self):
        return f"ForeachRangeStmt(rev={self.is_reverse}, var={self.var}, {self.lwr}..{self.upr}, body={self.body})"

class BreakStmt(ASTNode):
    def __repr__(self):
        return "BreakStmt()"

class ContinueStmt(ASTNode):
    def __repr__(self):
        return "ContinueStmt()"

class ReturnStmt(ASTNode):
    def __init__(self, expr=None):
        self.expr = expr
    def __repr__(self):
        return f"ReturnStmt({self.expr})"

class ScopeExitStmt(ASTNode):
    def __init__(self, stmt):
        self.stmt = stmt
    def __repr__(self):
        return f"ScopeExitStmt({self.stmt})"

# Expressions
class IntLiteral(ASTNode):
    def __init__(self, val, is_long=False):
        self.val = val
        self.is_long = is_long
    def __repr__(self):
        return f"IntLiteral({self.val}, {self.is_long})"

class BoolLiteral(ASTNode):
    def __init__(self, val):
        self.val = val
    def __repr__(self):
        return f"BoolLiteral({self.val})"

class CharLiteral(ASTNode):
    def __init__(self, val):
        self.val = val
    def __repr__(self):
        return f"CharLiteral({repr(self.val)})"

class StringLiteral(ASTNode):
    def __init__(self, val):
        self.val = val
    def __repr__(self):
        return f"StringLiteral({repr(self.val)})"

class NullLiteral(ASTNode):
    def __repr__(self):
        return "NullLiteral()"

class DollarExpr(ASTNode):
    def __repr__(self):
        return "DollarExpr()"

class IdentExpr(ASTNode):
    def __init__(self, name):
        self.name = name
    def __repr__(self):
        return f"IdentExpr({self.name})"

class ArrayLiteralExpr(ASTNode):
    def __init__(self, elements):
        self.elements = elements
    def __repr__(self):
        return f"ArrayLiteralExpr({self.elements})"

class IndexExpr(ASTNode):
    def __init__(self, target, index):
        self.target = target
        self.index = index
    def __repr__(self):
        return f"IndexExpr({self.target}, {self.index})"

class SliceExpr(ASTNode):
    def __init__(self, target, lwr=None, upr=None):
        self.target = target
        self.lwr = lwr
        self.upr = upr
    def __repr__(self):
        return f"SliceExpr({self.target}, {self.lwr}, {self.upr})"

class MemberExpr(ASTNode):
    def __init__(self, target, member):
        self.target = target
        self.member = member
    def __repr__(self):
        return f"MemberExpr({self.target}, {self.member})"

class CallExpr(ASTNode):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args
    def __repr__(self):
        return f"CallExpr({self.callee}, {self.args})"

class CastExpr(ASTNode):
    def __init__(self, target_type, expr):
        self.target_type = target_type
        self.expr = expr
    def __repr__(self):
        return f"CastExpr({self.target_type}, {self.expr})"

class AssertExpr(ASTNode):
    def __init__(self, cond, msg=None):
        self.cond = cond
        self.msg = msg
    def __repr__(self):
        return f"AssertExpr({self.cond})"

class UnaryExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr
    def __repr__(self):
        return f"UnaryExpr({self.op}, {self.expr})"

class PostfixExpr(ASTNode):
    def __init__(self, op, expr):
        self.op = op
        self.expr = expr
    def __repr__(self):
        return f"PostfixExpr({self.op}, {self.expr})"

class BinaryExpr(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right
    def __repr__(self):
        return f"BinaryExpr({self.op}, {self.left}, {self.right})"

class TernaryExpr(ASTNode):
    def __init__(self, cond, then_expr, else_expr):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr
    def __repr__(self):
        return f"TernaryExpr({self.cond}, {self.then_expr}, {self.else_expr})"

class AssignExpr(ASTNode):
    def __init__(self, op, target, val):
        self.op = op
        self.target = target
        self.val = val
    def __repr__(self):
        return f"AssignExpr({self.op}, {self.target}, {self.val})"

class LambdaExpr(ASTNode):
    # params: list of Parameter
    # body: Expr (for => expr) or BlockStmt (for { ... })
    # ret_type: optional TypeNode
    def __init__(self, params, body, ret_type=None):
        self.params = params
        self.body = body
        self.ret_type = ret_type
    def __repr__(self):
        return f"LambdaExpr({self.params}, {self.body}, ret={self.ret_type})"
