"""D subset AST node definitions."""

from typing import Any


class ASTNode:
    pass


# Types
class TypeNode(ASTNode):
    pass


class BasicTypeNode(TypeNode):
    def __init__(self, name: str):
        self.name = name  # 'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto'

    def __repr__(self):
        return f"BasicType({self.name})"


class ArrayTypeNode(TypeNode):
    def __init__(self, elem_type: TypeNode, size: int | None = None):
        self.elem_type = elem_type
        self.size = size  # None for dynamic, int for static

    def __repr__(self):
        return f"ArrayType({self.elem_type}, size={self.size})"


class DelegateTypeNode(TypeNode):
    def __init__(self, return_type: TypeNode, param_types: list[TypeNode]):
        self.return_type = return_type
        self.param_types = param_types

    def __repr__(self):
        return f"DelegateType({self.return_type}, params={self.param_types})"


# Declarations & Program
class ProgramNode(ASTNode):
    def __init__(self, module_name: str | None, declarations: list):
        self.module_name = module_name
        self.declarations = declarations


class ParamNode(ASTNode):
    def __init__(self, type_node: TypeNode, name: str, is_ref: bool = False):
        self.type_node = type_node
        self.name = name
        self.is_ref = is_ref

    def __repr__(self):
        return f"Param({self.type_node}, {self.name}, ref={self.is_ref})"


class FunctionDeclNode(ASTNode):
    def __init__(self, return_type: TypeNode, name: str, params: list[ParamNode], body: Any):
        self.return_type = return_type
        self.name = name
        self.params = params
        self.body = body  # BlockNode


class VarDeclNode(ASTNode):
    def __init__(self, type_node: TypeNode, name: str, init_expr: Any = None):
        self.type_node = type_node
        self.name = name
        self.init_expr = init_expr


class MultiVarDeclNode(ASTNode):
    def __init__(self, type_node: TypeNode, declarators: list[tuple[str, Any]]):
        self.type_node = type_node
        self.declarators = declarators  # [(name, init_expr), ...]


# Statements
class StatementNode(ASTNode):
    pass


class BlockNode(StatementNode):
    def __init__(self, statements: list[StatementNode]):
        self.statements = statements


class ExprStmtNode(StatementNode):
    def __init__(self, expr: Any):
        self.expr = expr


class IfStmtNode(StatementNode):
    def __init__(self, cond: Any, then_stmt: StatementNode, else_stmt: StatementNode | None = None):
        self.cond = cond
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt


class WhileStmtNode(StatementNode):
    def __init__(self, cond: Any, body: StatementNode):
        self.cond = cond
        self.body = body


class DoWhileStmtNode(StatementNode):
    def __init__(self, body: StatementNode, cond: Any):
        self.body = body
        self.cond = cond


class ForStmtNode(StatementNode):
    def __init__(self, init: Any, cond: Any, step: Any, body: StatementNode):
        self.init = init
        self.cond = cond
        self.step = step
        self.body = body


class ForeachVarNode(ASTNode):
    def __init__(self, type_node: TypeNode, name: str, is_ref: bool = False):
        self.type_node = type_node
        self.name = name
        self.is_ref = is_ref


class RangeNode(ASTNode):
    def __init__(self, lo: Any, hi: Any):
        self.lo = lo
        self.hi = hi


class ForeachStmtNode(StatementNode):
    def __init__(self, vars: list[ForeachVarNode], iterable: Any, body: StatementNode, is_reverse: bool = False):
        self.vars = vars
        self.iterable = iterable  # RangeNode or ExprNode
        self.body = body
        self.is_reverse = is_reverse


class ScopeExitNode(StatementNode):
    def __init__(self, stmt: StatementNode):
        self.stmt = stmt


class ReturnNode(StatementNode):
    def __init__(self, expr: Any = None):
        self.expr = expr


class BreakNode(StatementNode):
    pass


class ContinueNode(StatementNode):
    pass


class AssertNode(StatementNode):
    def __init__(self, cond: Any, msg: Any = None):
        self.cond = cond
        self.msg = msg


class EmptyStmtNode(StatementNode):
    pass


# Expressions
class ExprNode(ASTNode):
    pass


class IntLitNode(ExprNode):
    def __init__(self, value: int):
        self.value = value


class CharLitNode(ExprNode):
    def __init__(self, value: int):
        self.value = value


class StringLitNode(ExprNode):
    def __init__(self, value: bytearray):
        self.value = value


class BoolLitNode(ExprNode):
    def __init__(self, value: bool):
        self.value = value


class NullLitNode(ExprNode):
    pass


class DollarNode(ExprNode):
    pass


class IdentNode(ExprNode):
    def __init__(self, name: str):
        self.name = name


class ArrayLitNode(ExprNode):
    def __init__(self, elements: list[ExprNode]):
        self.elements = elements


class LambdaNode(ExprNode):
    def __init__(self, params: list[ParamNode], body: Any, return_type: TypeNode | None = None):
        self.params = params
        self.body = body  # ExprNode or BlockNode
        self.return_type = return_type


class BinaryOpNode(ExprNode):
    def __init__(self, op: str, left: ExprNode, right: ExprNode):
        self.op = op
        self.left = left
        self.right = right


class UnaryOpNode(ExprNode):
    def __init__(self, op: str, expr: ExprNode):
        self.op = op
        self.expr = expr


class TernaryNode(ExprNode):
    def __init__(self, cond: ExprNode, then_expr: ExprNode, else_expr: ExprNode):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr


class AssignNode(ExprNode):
    def __init__(self, op: str, target: ExprNode, value: ExprNode):
        self.op = op
        self.target = target
        self.value = value


class PrefixIncDecNode(ExprNode):
    def __init__(self, op: str, target: ExprNode):
        self.op = op
        self.target = target


class PostfixIncDecNode(ExprNode):
    def __init__(self, op: str, target: ExprNode):
        self.op = op
        self.target = target


class CallNode(ExprNode):
    def __init__(self, callee: ExprNode, args: list[ExprNode]):
        self.callee = callee
        self.args = args


class IndexNode(ExprNode):
    def __init__(self, target: ExprNode, index: ExprNode):
        self.target = target
        self.index = index


class SliceNode(ExprNode):
    def __init__(self, target: ExprNode, lo: ExprNode | None, hi: ExprNode | None):
        self.target = target
        self.lo = lo  # None if a[]
        self.hi = hi  # None if a[]


class MemberAccessNode(ExprNode):
    def __init__(self, target: ExprNode, member: str):
        self.target = target
        self.member = member


class CastNode(ExprNode):
    def __init__(self, target_type: TypeNode, expr: ExprNode):
        self.target_type = target_type
        self.expr = expr
