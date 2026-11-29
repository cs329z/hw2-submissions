class ASTNode:
    pass

# Types
class TypeNode(ASTNode):
    pass

class BasicType(TypeNode):
    def __init__(self, name):
        self.name = name # 'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto'
    def __repr__(self):
        return f"BasicType({self.name})"

class ArrayType(TypeNode):
    def __init__(self, elem_type, size_expr=None):
        self.elem_type = elem_type
        self.size_expr = size_expr # None for dynamic array T[], ASTNode for static array T[N]
    def __repr__(self):
        return f"ArrayType({self.elem_type}, {self.size_expr})"

class DelegateType(TypeNode):
    def __init__(self, ret_type, param_types):
        self.ret_type = ret_type
        self.param_types = param_types
    def __repr__(self):
        return f"DelegateType({self.ret_type}, {self.param_types})"

# Declarations & Statements
class VarDecl(ASTNode):
    def __init__(self, type_node, name, init_expr=None):
        self.type_node = type_node
        self.name = name
        self.init_expr = init_expr
    def __repr__(self):
        return f"VarDecl({self.type_node}, {self.name}, {self.init_expr})"

class VarDeclList(ASTNode):
    def __init__(self, decls):
        self.decls = decls
    def __repr__(self):
        return f"VarDeclList({self.decls})"

class Param(ASTNode):
    def __init__(self, type_node, name, is_ref=False):
        self.type_node = type_node
        self.name = name
        self.is_ref = is_ref
    def __repr__(self):
        return f"Param({self.type_node}, {self.name}, ref={self.is_ref})"

class FuncDecl(ASTNode):
    def __init__(self, ret_type, name, params, body):
        self.ret_type = ret_type
        self.name = name
        self.params = params
        self.body = body # BlockStmt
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

class IfStmt(ASTNode):
    def __init__(self, cond, then_branch, else_branch=None):
        self.cond = cond
        self.then_branch = then_branch
        self.else_branch = else_branch
    def __repr__(self):
        return f"IfStmt({self.cond}, {self.then_branch}, {self.else_branch})"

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
    def __init__(self, init, cond, inc, body):
        self.init = init
        self.cond = cond
        self.inc = inc
        self.body = body
    def __repr__(self):
        return f"ForStmt({self.init}, {self.cond}, {self.inc}, {self.body})"

class ForeachStmt(ASTNode):
    def __init__(self, is_reverse, loop_vars, aggregate, body):
        self.is_reverse = is_reverse
        self.loop_vars = loop_vars # list of (type_node_or_None, name, is_ref)
        self.aggregate = aggregate # expr or (low_expr, high_expr)
        self.body = body
    def __repr__(self):
        return f"ForeachStmt(rev={self.is_reverse}, {self.loop_vars}, {self.aggregate}, {self.body})"

class ScopeExitStmt(ASTNode):
    def __init__(self, stmt):
        self.stmt = stmt
    def __repr__(self):
        return f"ScopeExitStmt({self.stmt})"

class ReturnStmt(ASTNode):
    def __init__(self, expr=None):
        self.expr = expr
    def __repr__(self):
        return f"ReturnStmt({self.expr})"

class BreakStmt(ASTNode):
    def __repr__(self):
        return "BreakStmt()"

class ContinueStmt(ASTNode):
    def __repr__(self):
        return "ContinueStmt()"

# Expressions
class LiteralExpr(ASTNode):
    def __init__(self, val_type, value):
        self.val_type = val_type # 'int', 'char', 'string', 'bool', 'null'
        self.value = value
    def __repr__(self):
        return f"LiteralExpr({self.val_type}, {self.value!r})"

class VarExpr(ASTNode):
    def __init__(self, name):
        self.name = name
    def __repr__(self):
        return f"VarExpr({self.name})"

class DollarExpr(ASTNode):
    def __repr__(self):
        return "DollarExpr()"

class BinaryExpr(ASTNode):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right
    def __repr__(self):
        return f"BinaryExpr({self.op!r}, {self.left}, {self.right})"

class UnaryExpr(ASTNode):
    def __init__(self, op, expr, is_postfix=False):
        self.op = op
        self.expr = expr
        self.is_postfix = is_postfix
    def __repr__(self):
        return f"UnaryExpr({self.op!r}, {self.expr}, postfix={self.is_postfix})"

class CastExpr(ASTNode):
    def __init__(self, target_type, expr):
        self.target_type = target_type
        self.expr = expr
    def __repr__(self):
        return f"CastExpr({self.target_type}, {self.expr})"

class TernaryExpr(ASTNode):
    def __init__(self, cond, true_expr, false_expr):
        self.cond = cond
        self.true_expr = true_expr
        self.false_expr = false_expr
    def __repr__(self):
        return f"TernaryExpr({self.cond}, {self.true_expr}, {self.false_expr})"

class CallExpr(ASTNode):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args
    def __repr__(self):
        return f"CallExpr({self.callee}, {self.args})"

class IndexExpr(ASTNode):
    def __init__(self, obj, index):
        self.obj = obj
        self.index = index
    def __repr__(self):
        return f"IndexExpr({self.obj}, {self.index})"

class SliceExpr(ASTNode):
    def __init__(self, obj, low=None, high=None):
        self.obj = obj
        self.low = low
        self.high = high
    def __repr__(self):
        return f"SliceExpr({self.obj}, {self.low}, {self.high})"

class MemberExpr(ASTNode):
    def __init__(self, obj, member):
        self.obj = obj
        self.member = member # 'length', 'dup', 'idup'
    def __repr__(self):
        return f"MemberExpr({self.obj}, {self.member})"

class ArrayLiteralExpr(ASTNode):
    def __init__(self, elements):
        self.elements = elements
    def __repr__(self):
        return f"ArrayLiteralExpr({self.elements})"

class LambdaExpr(ASTNode):
    def __init__(self, params, body, ret_type=None):
        self.params = params # list of Param
        self.body = body # Expr or BlockStmt
        self.ret_type = ret_type
    def __repr__(self):
        return f"LambdaExpr({self.params}, {self.body})"

class AssertExpr(ASTNode):
    def __init__(self, cond, msg=None):
        self.cond = cond
        self.msg = msg
    def __repr__(self):
        return f"AssertExpr({self.cond}, {self.msg})"
