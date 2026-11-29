class Node:
    def __init__(self, lineno=1):
        self.lineno = lineno

class Program(Node):
    def __init__(self, functions, pattern_actions, lineno=1):
        super().__init__(lineno)
        self.functions = functions
        self.pattern_actions = pattern_actions

class FunctionDef(Node):
    def __init__(self, name, params, body, lineno=1):
        super().__init__(lineno)
        self.name = name
        self.params = params
        self.body = body

class PatternAction(Node):
    def __init__(self, pattern, action, lineno=1):
        super().__init__(lineno)
        self.pattern = pattern
        self.action = action

class PatternSingle(Node):
    def __init__(self, expr, lineno=1):
        super().__init__(lineno)
        self.expr = expr

class PatternRange(Node):
    def __init__(self, start, stop, lineno=1):
        super().__init__(lineno)
        self.start = start
        self.stop = stop
        self.active = False

# Statements
class Block(Node):
    def __init__(self, statements, lineno=1):
        super().__init__(lineno)
        self.statements = statements

class ExprStmt(Node):
    def __init__(self, expr, lineno=1):
        super().__init__(lineno)
        self.expr = expr

class If(Node):
    def __init__(self, cond, then_stmt, else_stmt=None, lineno=1):
        super().__init__(lineno)
        self.cond = cond
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt

class While(Node):
    def __init__(self, cond, body, lineno=1):
        super().__init__(lineno)
        self.cond = cond
        self.body = body

class DoWhile(Node):
    def __init__(self, body, cond, lineno=1):
        super().__init__(lineno)
        self.body = body
        self.cond = cond

class For(Node):
    def __init__(self, init, cond, post, body, lineno=1):
        super().__init__(lineno)
        self.init = init
        self.cond = cond
        self.post = post
        self.body = body

class ForIn(Node):
    def __init__(self, var, array, body, lineno=1):
        super().__init__(lineno)
        self.var = var
        self.array = array
        self.body = body

class Break(Node): pass
class Continue(Node): pass
class Next(Node): pass
class NextFile(Node): pass

class Exit(Node):
    def __init__(self, code_expr=None, lineno=1):
        super().__init__(lineno)
        self.code_expr = code_expr

class Return(Node):
    def __init__(self, expr=None, lineno=1):
        super().__init__(lineno)
        self.expr = expr

class Delete(Node):
    def __init__(self, array, index_exprs=None, lineno=1):
        super().__init__(lineno)
        self.array = array
        self.index_exprs = index_exprs

class Print(Node):
    def __init__(self, exprs, redirect_op=None, redirect_target=None, lineno=1):
        super().__init__(lineno)
        self.exprs = exprs
        self.redirect_op = redirect_op
        self.redirect_target = redirect_target

class Printf(Node):
    def __init__(self, format_expr, exprs, redirect_op=None, redirect_target=None, lineno=1):
        super().__init__(lineno)
        self.format_expr = format_expr
        self.exprs = exprs
        self.redirect_op = redirect_op
        self.redirect_target = redirect_target

class EmptyStmt(Node): pass

# Expressions
class Literal(Node):
    def __init__(self, value, lineno=1):
        super().__init__(lineno)
        self.value = value

class Var(Node):
    def __init__(self, name, lineno=1):
        super().__init__(lineno)
        self.name = name

class Field(Node):
    def __init__(self, expr, lineno=1):
        super().__init__(lineno)
        self.expr = expr

class ArrayRef(Node):
    def __init__(self, name, index_exprs, lineno=1):
        super().__init__(lineno)
        self.name = name
        self.index_exprs = index_exprs

class Assign(Node):
    def __init__(self, target, op, value, lineno=1):
        super().__init__(lineno)
        self.target = target
        self.op = op
        self.value = value

class Binary(Node):
    def __init__(self, op, left, right, lineno=1):
        super().__init__(lineno)
        self.op = op
        self.left = left
        self.right = right

class Unary(Node):
    def __init__(self, op, expr, lineno=1):
        super().__init__(lineno)
        self.op = op
        self.expr = expr

class IncDec(Node):
    def __init__(self, target, op, is_postfix, lineno=1):
        super().__init__(lineno)
        self.target = target
        self.op = op
        self.is_postfix = is_postfix

class Concat(Node):
    def __init__(self, exprs, lineno=1):
        super().__init__(lineno)
        self.exprs = exprs

class Compare(Node):
    def __init__(self, op, left, right, lineno=1):
        super().__init__(lineno)
        self.op = op
        self.left = left
        self.right = right

class Match(Node):
    def __init__(self, op, left, right, lineno=1):
        super().__init__(lineno)
        self.op = op
        self.left = left
        self.right = right

class LogicalAnd(Node):
    def __init__(self, left, right, lineno=1):
        super().__init__(lineno)
        self.left = left
        self.right = right

class LogicalOr(Node):
    def __init__(self, left, right, lineno=1):
        super().__init__(lineno)
        self.left = left
        self.right = right

class Ternary(Node):
    def __init__(self, cond, true_expr, false_expr, lineno=1):
        super().__init__(lineno)
        self.cond = cond
        self.true_expr = true_expr
        self.false_expr = false_expr

class In(Node):
    def __init__(self, index_exprs, array, lineno=1):
        super().__init__(lineno)
        self.index_exprs = index_exprs
        self.array = array

class Call(Node):
    def __init__(self, name, args, lineno=1):
        super().__init__(lineno)
        self.name = name
        self.args = args

class Getline(Node):
    def __init__(self, target_var=None, redirect_op=None, redirect_target=None, lineno=1):
        super().__init__(lineno)
        self.target_var = target_var
        self.redirect_op = redirect_op
        self.redirect_target = redirect_target

class RegexLit(Node):
    def __init__(self, pattern, lineno=1):
        super().__init__(lineno)
        self.pattern = pattern
