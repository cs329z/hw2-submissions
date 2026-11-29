import sys
from awk_lexer import (
    Lexer, Token,
    T_EOF, T_NEWLINE, T_SEMI, T_COMMA, T_LBRACE, T_RBRACE, T_LPAREN, T_RPAREN,
    T_LBRACKET, T_RBRACKET, T_BEGIN, T_END, T_IF, T_ELSE, T_WHILE, T_FOR,
    T_DO, T_BREAK, T_CONTINUE, T_NEXT, T_NEXTFILE, T_EXIT, T_RETURN,
    T_DELETE, T_PRINT, T_PRINTF, T_FUNCTION, T_IN, T_GETLINE,
    T_BUILTIN, T_NAME, T_NUMBER, T_STRING, T_REGEX,
    T_ASSIGN, T_ADD_ASSIGN, T_SUB_ASSIGN, T_MUL_ASSIGN, T_DIV_ASSIGN,
    T_MOD_ASSIGN, T_POW_ASSIGN, T_COND, T_COLON, T_OR, T_AND,
    T_MATCH, T_NOMATCH, T_EQ, T_NE, T_LE, T_GE, T_LT, T_GT,
    T_APPEND, T_PIPE, T_ADD, T_SUB, T_MUL, T_DIV, T_MOD, T_POW,
    T_NOT, T_INC, T_DEC, T_FIELD
)

# AST Nodes
class Node:
    pass

class ProgramNode(Node):
    def __init__(self, begins, ends, rules, functions):
        self.begins = begins
        self.ends = ends
        self.rules = rules
        self.functions = functions

class FunctionDefNode(Node):
    def __init__(self, name, params, body, line=1):
        self.name = name
        self.params = params
        self.body = body
        self.line = line

class RuleNode(Node):
    def __init__(self, pattern, action, line=1):
        self.pattern = pattern  # None, ExprNode, or RangePatternNode
        self.action = action    # BlockNode or Statement
        self.line = line

class RangePatternNode(Node):
    def __init__(self, pat1, pat2, line=1):
        self.pat1 = pat1
        self.pat2 = pat2
        self.line = line
        self.state = False

class BlockNode(Node):
    def __init__(self, stmts, line=1):
        self.stmts = stmts
        self.line = line

class ExprStmtNode(Node):
    def __init__(self, expr, line=1):
        self.expr = expr
        self.line = line

class IfNode(Node):
    def __init__(self, cond, then_stmt, else_stmt=None, line=1):
        self.cond = cond
        self.then_stmt = then_stmt
        self.else_stmt = else_stmt
        self.line = line

class WhileNode(Node):
    def __init__(self, cond, body, line=1):
        self.cond = cond
        self.body = body
        self.line = line

class DoWhileNode(Node):
    def __init__(self, body, cond, line=1):
        self.body = body
        self.cond = cond
        self.line = line

class ForNode(Node):
    def __init__(self, init, cond, step, body, line=1):
        self.init = init
        self.cond = cond
        self.step = step
        self.body = body
        self.line = line

class ForInNode(Node):
    def __init__(self, var_name, array_name, body, line=1):
        self.var_name = var_name
        self.array_name = array_name
        self.body = body
        self.line = line

class BreakNode(Node):
    def __init__(self, line=1):
        self.line = line

class ContinueNode(Node):
    def __init__(self, line=1):
        self.line = line

class NextNode(Node):
    def __init__(self, line=1):
        self.line = line

class NextfileNode(Node):
    def __init__(self, line=1):
        self.line = line

class ExitNode(Node):
    def __init__(self, expr=None, line=1):
        self.expr = expr
        self.line = line

class ReturnNode(Node):
    def __init__(self, expr=None, line=1):
        self.expr = expr
        self.line = line

class DeleteNode(Node):
    def __init__(self, array_name, subscripts=None, line=1):
        self.array_name = array_name
        self.subscripts = subscripts  # list of ExprNode or None
        self.line = line

class PrintNode(Node):
    def __init__(self, args, redirect_type=None, redirect_dest=None, line=1):
        self.args = args  # list of ExprNode
        self.redirect_type = redirect_type  # None, ">", ">>", "|"
        self.redirect_dest = redirect_dest
        self.line = line

class PrintfNode(Node):
    def __init__(self, args, redirect_type=None, redirect_dest=None, line=1):
        self.args = args  # format is args[0]
        self.redirect_type = redirect_type
        self.redirect_dest = redirect_dest
        self.line = line

# Expressions
class NumLitNode(Node):
    def __init__(self, val, line=1):
        self.val = val
        self.line = line

class StrLitNode(Node):
    def __init__(self, val, line=1):
        self.val = val
        self.line = line

class RegexLitNode(Node):
    def __init__(self, pattern, line=1):
        self.pattern = pattern
        self.line = line

class VarNode(Node):
    def __init__(self, name, line=1):
        self.name = name
        self.line = line

class ArrayRefNode(Node):
    def __init__(self, name, subscripts, line=1):
        self.name = name
        self.subscripts = subscripts  # list of ExprNode
        self.line = line

class FieldNode(Node):
    def __init__(self, expr, line=1):
        self.expr = expr
        self.line = line

class AssignNode(Node):
    def __init__(self, target, op, expr, line=1):
        self.target = target
        self.op = op
        self.expr = expr
        self.line = line

class UnaryOpNode(Node):
    def __init__(self, op, expr, is_postfix=False, line=1):
        self.op = op
        self.expr = expr
        self.is_postfix = is_postfix
        self.line = line

class BinaryOpNode(Node):
    def __init__(self, op, left, right, line=1):
        self.op = op
        self.left = left
        self.right = right
        self.line = line

class CondExprNode(Node):
    def __init__(self, cond, then_expr, else_expr, line=1):
        self.cond = cond
        self.then_expr = then_expr
        self.else_expr = else_expr
        self.line = line

class InNode(Node):
    def __init__(self, subscripts, array_name, line=1):
        self.subscripts = subscripts  # list of ExprNode
        self.array_name = array_name
        self.line = line

class CallNode(Node):
    def __init__(self, func_name, args, line=1):
        self.func_name = func_name
        self.args = args
        self.line = line

class GetlineNode(Node):
    def __init__(self, var=None, stream=None, stream_type=None, line=1):
        self.var = var
        self.stream = stream
        self.stream_type = stream_type  # None, "<", "|"
        self.line = line


# Precedence levels
PREC_LOWEST = 0
PREC_ASSIGN = 10
PREC_COND = 20
PREC_OR = 30
PREC_AND = 40
PREC_IN = 50
PREC_MATCH = 60
PREC_REL = 70
PREC_CONCAT = 80
PREC_ADD = 90
PREC_MUL = 100
PREC_UNARY = 110
PREC_POW = 120
PREC_FIELD = 130
PREC_POSTFIX = 140

INFIX_PRECEDENCE = {
    T_OR: PREC_OR,
    T_AND: PREC_AND,
    T_IN: PREC_IN,
    T_MATCH: PREC_MATCH,
    T_NOMATCH: PREC_MATCH,
    T_EQ: PREC_REL,
    T_NE: PREC_REL,
    T_LT: PREC_REL,
    T_LE: PREC_REL,
    T_GT: PREC_REL,
    T_GE: PREC_REL,
    T_ADD: PREC_ADD,
    T_SUB: PREC_ADD,
    T_MUL: PREC_MUL,
    T_DIV: PREC_MUL,
    T_MOD: PREC_MUL,
    T_POW: PREC_POW,
    T_COND: PREC_COND,
    T_ASSIGN: PREC_ASSIGN,
    T_ADD_ASSIGN: PREC_ASSIGN,
    T_SUB_ASSIGN: PREC_ASSIGN,
    T_MUL_ASSIGN: PREC_ASSIGN,
    T_DIV_ASSIGN: PREC_ASSIGN,
    T_MOD_ASSIGN: PREC_ASSIGN,
    T_POW_ASSIGN: PREC_ASSIGN,
}

ASSIGN_OPS = {
    T_ASSIGN, T_ADD_ASSIGN, T_SUB_ASSIGN, T_MUL_ASSIGN, T_DIV_ASSIGN,
    T_MOD_ASSIGN, T_POW_ASSIGN
}

class Parser:
    def __init__(self, lexer):
        self.lexer = lexer
        self.cur_token = None
        self.peek_token = None
        self.advance()
        self.advance()

    def advance(self):
        self.cur_token = self.peek_token
        self.peek_token = self.lexer.next_token()

    def cur_is(self, type_):
        return self.cur_token.type == type_

    def peek_is(self, type_):
        return self.peek_token.type == type_

    def expect(self, type_):
        if self.cur_is(type_):
            tok = self.cur_token
            self.advance()
            return tok
        self.syntax_error(f"expected {type_}")

    def syntax_error(self, msg="syntax error"):
        tok = self.cur_token
        src = self.lexer.src
        p = tok.start_pos if tok else len(src)
        line = tok.line if tok else self.lexer.line
        # Extract context
        start_ctx = max(0, p - 30)
        end_ctx = min(len(src), p + 30)
        prefix = src[start_ctx:p].replace('\n', ' ')
        tok_val = str(tok.val) if tok and tok.val else ""
        if not tok_val and tok: tok_val = tok.type
        suffix = src[tok.end_pos:end_ctx].replace('\n', ' ') if tok else ""
        sys.stderr.write(f"awk: syntax error at source line {line}\n")
        sys.stderr.write(f" context is\n\t{prefix} >>>  {tok_val} <<< {suffix}\n")
        sys.stderr.write(f"awk: bailing out at source line {line}\n")
        sys.exit(2)

    def skip_newlines_and_semis(self):
        while self.cur_is(T_NEWLINE) or self.cur_is(T_SEMI):
            self.advance()

    def parse_program(self):
        begins = []
        ends = []
        rules = []
        functions = {}

        self.skip_newlines_and_semis()
        while not self.cur_is(T_EOF):
            if self.cur_is(T_BEGIN):
                self.advance()
                self.skip_newlines_and_semis()
                body = self.parse_action_block()
                begins.append(body)
            elif self.cur_is(T_END):
                self.advance()
                self.skip_newlines_and_semis()
                body = self.parse_action_block()
                ends.append(body)
            elif self.cur_is(T_FUNCTION):
                fn = self.parse_function_def()
                if fn.name in functions:
                    sys.stderr.write(f"awk: you can't define function {fn.name} more than once at source line {fn.line}\n")
                    self.syntax_error()
                functions[fn.name] = fn
            else:
                rule = self.parse_rule()
                if rule:
                    rules.append(rule)
            self.skip_newlines_and_semis()

        return ProgramNode(begins, ends, rules, functions)

    def parse_function_def(self):
        tok = self.expect(T_FUNCTION)
        line = tok.line
        if not self.cur_is(T_NAME):
            self.syntax_error("expected function name")
        name = self.cur_token.val
        self.advance()
        self.expect(T_LPAREN)
        params = []
        while not self.cur_is(T_RPAREN) and not self.cur_is(T_EOF):
            if self.cur_is(T_NAME):
                params.append(self.cur_token.val)
                self.advance()
                if self.cur_is(T_COMMA):
                    self.advance()
                elif not self.cur_is(T_RPAREN):
                    self.syntax_error("expected comma or ) in parameter list")
            else:
                self.syntax_error("expected parameter name")
        self.expect(T_RPAREN)
        self.skip_newlines_and_semis()
        body = self.parse_action_block()
        return FunctionDefNode(name, params, body, line)

    def parse_rule(self):
        line = self.cur_token.line
        # Check if rule is action-only: { ... }
        if self.cur_is(T_LBRACE):
            action = self.parse_action_block()
            return RuleNode(None, action, line)

        # Parse pattern
        pat1 = self.parse_expression(PREC_LOWEST)
        pattern = pat1
        if self.cur_is(T_COMMA):
            self.advance()
            pat2 = self.parse_expression(PREC_LOWEST)
            pattern = RangePatternNode(pat1, pat2, line)

        # Check for action on the SAME line (or immediately following)
        if self.cur_is(T_LBRACE):
            action = self.parse_action_block()
        else:
            # Default action: print $0
            action = PrintNode([], line=line)
            if self.cur_is(T_NEWLINE) or self.cur_is(T_SEMI):
                self.advance()

        return RuleNode(pattern, action, line)

    def parse_action_block(self):
        tok = self.expect(T_LBRACE)
        line = tok.line
        stmts = []
        self.skip_newlines_and_semis()
        while not self.cur_is(T_RBRACE) and not self.cur_is(T_EOF):
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
            self.skip_newlines_and_semis()
        self.expect(T_RBRACE)
        return BlockNode(stmts, line)

    def parse_statement(self):
        self.skip_newlines_and_semis()
        if self.cur_is(T_RBRACE) or self.cur_is(T_EOF):
            return None

        line = self.cur_token.line

        if self.cur_is(T_LBRACE):
            return self.parse_action_block()

        if self.cur_is(T_IF):
            self.advance()
            self.expect(T_LPAREN)
            cond = self.parse_expression(PREC_LOWEST)
            self.expect(T_RPAREN)
            self.skip_newlines_and_semis()
            then_stmt = self.parse_statement()
            else_stmt = None
            # Check for else
            if self.cur_is(T_ELSE):
                self.advance()
                self.skip_newlines_and_semis()
                else_stmt = self.parse_statement()
            return IfNode(cond, then_stmt, else_stmt, line)

        if self.cur_is(T_WHILE):
            self.advance()
            self.expect(T_LPAREN)
            cond = self.parse_expression(PREC_LOWEST)
            self.expect(T_RPAREN)
            self.skip_newlines_and_semis()
            body = self.parse_statement()
            return WhileNode(cond, body, line)

        if self.cur_is(T_DO):
            self.advance()
            self.skip_newlines_and_semis()
            body = self.parse_statement()
            self.skip_newlines_and_semis()
            self.expect(T_WHILE)
            self.expect(T_LPAREN)
            cond = self.parse_expression(PREC_LOWEST)
            self.expect(T_RPAREN)
            if self.cur_is(T_SEMI) or self.cur_is(T_NEWLINE):
                self.advance()
            return DoWhileNode(body, cond, line)

        if self.cur_is(T_FOR):
            self.advance()
            self.expect(T_LPAREN)
            # Check if for (var in array)
            if self.cur_is(T_NAME) and self.peek_is(T_IN):
                var_name = self.cur_token.val
                self.advance() # name
                self.advance() # in
                if not self.cur_is(T_NAME):
                    self.syntax_error("expected array name in for (var in array)")
                array_name = self.cur_token.val
                self.advance()
                self.expect(T_RPAREN)
                self.skip_newlines_and_semis()
                body = self.parse_statement()
                return ForInNode(var_name, array_name, body, line)

            # for (init; cond; step)
            init = None
            if not self.cur_is(T_SEMI):
                init = self.parse_expression(PREC_LOWEST)
            self.expect(T_SEMI)
            cond = None
            if not self.cur_is(T_SEMI):
                cond = self.parse_expression(PREC_LOWEST)
            self.expect(T_SEMI)
            step = None
            if not self.cur_is(T_RPAREN):
                step = self.parse_expression(PREC_LOWEST)
            self.expect(T_RPAREN)
            self.skip_newlines_and_semis()
            body = self.parse_statement()
            return ForNode(init, cond, step, body, line)

        if self.cur_is(T_BREAK):
            self.advance()
            self.parse_stmt_terminator()
            return BreakNode(line)

        if self.cur_is(T_CONTINUE):
            self.advance()
            self.parse_stmt_terminator()
            return ContinueNode(line)

        if self.cur_is(T_NEXT):
            self.advance()
            self.parse_stmt_terminator()
            return NextNode(line)

        if self.cur_is(T_NEXTFILE):
            self.advance()
            self.parse_stmt_terminator()
            return NextfileNode(line)

        if self.cur_is(T_EXIT):
            self.advance()
            expr = None
            if not self.cur_is(T_SEMI) and not self.cur_is(T_NEWLINE) and not self.cur_is(T_RBRACE) and not self.cur_is(T_EOF):
                expr = self.parse_expression(PREC_LOWEST)
            self.parse_stmt_terminator()
            return ExitNode(expr, line)

        if self.cur_is(T_RETURN):
            self.advance()
            expr = None
            if not self.cur_is(T_SEMI) and not self.cur_is(T_NEWLINE) and not self.cur_is(T_RBRACE) and not self.cur_is(T_EOF):
                expr = self.parse_expression(PREC_LOWEST)
            self.parse_stmt_terminator()
            return ReturnNode(expr, line)

        if self.cur_is(T_DELETE):
            self.advance()
            if not self.cur_is(T_NAME):
                self.syntax_error("expected array name in delete")
            arr_name = self.cur_token.val
            self.advance()
            subs = None
            if self.cur_is(T_LBRACKET):
                self.advance()
                subs = self.parse_expr_list(T_RBRACKET)
                self.expect(T_RBRACKET)
            self.parse_stmt_terminator()
            return DeleteNode(arr_name, subs, line)

        if self.cur_is(T_PRINT) or self.cur_is(T_PRINTF):
            is_printf = self.cur_is(T_PRINTF)
            self.advance()
            args = []
            redir_type = None
            redir_dest = None

            # Check if arguments present
            if not (self.cur_is(T_SEMI) or self.cur_is(T_NEWLINE) or self.cur_is(T_RBRACE) or
                    self.cur_is(T_GT) or self.cur_is(T_APPEND) or self.cur_is(T_PIPE) or self.cur_is(T_EOF)):
                # Parse expression list
                while True:
                    arg = self.parse_expression(PREC_REL)
                    args.append(arg)
                    if self.cur_is(T_COMMA):
                        self.advance()
                    else:
                        break

            # Check for redirection
            if self.cur_is(T_GT) or self.cur_is(T_APPEND) or self.cur_is(T_PIPE):
                redir_type = self.cur_token.type
                self.advance()
                redir_dest = self.parse_expression(PREC_LOWEST)

            self.parse_stmt_terminator()
            if is_printf:
                return PrintfNode(args, redir_type, redir_dest, line)
            return PrintNode(args, redir_type, redir_dest, line)

        # Expression statement
        expr = self.parse_expression(PREC_LOWEST)
        self.parse_stmt_terminator()
        return ExprStmtNode(expr, line)

    def parse_stmt_terminator(self):
        if self.cur_is(T_SEMI) or self.cur_is(T_NEWLINE):
            self.advance()
        elif self.cur_is(T_RBRACE) or self.cur_is(T_EOF):
            pass
        else:
            self.syntax_error("expected statement separator")

    def parse_expr_list(self, end_tok_type):
        exprs = []
        if self.cur_is(end_tok_type):
            return exprs
        exprs.append(self.parse_expression(PREC_LOWEST))
        while self.cur_is(T_COMMA):
            self.advance()
            exprs.append(self.parse_expression(PREC_LOWEST))
        return exprs

    def parse_expression(self, precedence):
        tok = self.cur_token
        line = tok.line

        # Prefix parsing
        left = None

        if self.cur_is(T_NUMBER):
            val = tok.val
            self.advance()
            left = NumLitNode(val, line)
        elif self.cur_is(T_STRING):
            val = tok.val
            self.advance()
            left = StrLitNode(val, line)
        elif self.cur_is(T_REGEX):
            pattern = tok.val
            self.advance()
            left = RegexLitNode(pattern, line)
        elif self.cur_is(T_NAME):
            name = tok.val
            self.advance()
            if self.cur_is(T_LPAREN):
                # Function call
                self.advance()
                args = self.parse_expr_list(T_RPAREN)
                self.expect(T_RPAREN)
                left = CallNode(name, args, line)
            elif self.cur_is(T_LBRACKET):
                # Array ref
                self.advance()
                subs = self.parse_expr_list(T_RBRACKET)
                self.expect(T_RBRACKET)
                left = ArrayRefNode(name, subs, line)
            else:
                left = VarNode(name, line)
        elif self.cur_is(T_BUILTIN):
            name = tok.val
            self.advance()
            # In awk, builtins like length or rand can be called with or without parens
            args = []
            if self.cur_is(T_LPAREN):
                self.advance()
                args = self.parse_expr_list(T_RPAREN)
                self.expect(T_RPAREN)
            elif name == "length":
                # length without parens defaults to length($0)
                args = []
            left = CallNode(name, args, line)
        elif self.cur_is(T_FIELD):
            self.advance()
            expr = self.parse_expression(PREC_FIELD)
            left = FieldNode(expr, line)
        elif self.cur_is(T_ADD) or self.cur_is(T_SUB) or self.cur_is(T_NOT):
            op = tok.type
            self.advance()
            expr = self.parse_expression(PREC_UNARY)
            left = UnaryOpNode(op, expr, is_postfix=False, line=line)
        elif self.cur_is(T_INC) or self.cur_is(T_DEC):
            op = tok.type
            self.advance()
            expr = self.parse_expression(PREC_UNARY)
            left = UnaryOpNode(op, expr, is_postfix=False, line=line)
        elif self.cur_is(T_LPAREN):
            self.advance()
            expr_list = self.parse_expr_list(T_RPAREN)
            self.expect(T_RPAREN)
            if self.cur_is(T_IN):
                self.advance()
                if not self.cur_is(T_NAME):
                    self.syntax_error("expected array name after in")
                arr_name = self.cur_token.val
                self.advance()
                left = InNode(expr_list, arr_name, line)
            elif len(expr_list) == 1:
                left = expr_list[0]
            else:
                self.syntax_error("unexpected comma-separated expression in parentheses")
        elif self.cur_is(T_GETLINE):
            self.advance()
            var = None
            if self.cur_is(T_NAME) or self.cur_is(T_FIELD):
                var = self.parse_expression(PREC_UNARY)
            stream = None
            stream_type = None
            if self.cur_is(T_LT):
                stream_type = "<"
                self.advance()
                stream = self.parse_expression(PREC_UNARY)
            left = GetlineNode(var, stream, stream_type, line)
        else:
            self.syntax_error("unexpected token in expression")

        # Infix / Postfix parsing loop
        while True:
            # Check postfix ++ / --
            if self.cur_is(T_INC) or self.cur_is(T_DEC):
                if precedence >= PREC_POSTFIX:
                    break
                op = self.cur_token.type
                self.advance()
                left = UnaryOpNode(op, left, is_postfix=True, line=line)
                continue

            # Check if next token is cmd | getline
            if self.cur_is(T_PIPE) and self.peek_is(T_GETLINE):
                if precedence >= PREC_CONCAT:
                    break
                self.advance() # consume |
                self.advance() # consume getline
                var = None
                if self.can_start_expr(self.cur_token):
                    var = self.parse_expression(PREC_UNARY)
                left = GetlineNode(var, left, "|", line)
                continue

            # Check ternary ?:
            if self.cur_is(T_COND):
                if precedence >= PREC_COND:
                    break
                self.advance()
                then_expr = self.parse_expression(PREC_LOWEST)
                self.expect(T_COLON)
                else_expr = self.parse_expression(PREC_COND - 1)
                left = CondExprNode(left, then_expr, else_expr, line)
                continue

            # Check in operator: expr in array
            if self.cur_is(T_IN):
                if precedence >= PREC_IN:
                    break
                self.advance()
                if not self.cur_is(T_NAME):
                    self.syntax_error("expected array name after in")
                arr_name = self.cur_token.val
                self.advance()
                left = InNode([left], arr_name, line)
                continue

            # Standard binary operators
            cur_type = self.cur_token.type
            if cur_type in INFIX_PRECEDENCE:
                op_prec = INFIX_PRECEDENCE[cur_type]
                if precedence >= op_prec:
                    break
                op = cur_type
                self.advance()
                # Right associative for assignment and exponentiation
                if op in ASSIGN_OPS or op == T_POW:
                    right = self.parse_expression(op_prec - 1)
                else:
                    right = self.parse_expression(op_prec)

                if op in ASSIGN_OPS:
                    left = AssignNode(left, op, right, line)
                else:
                    left = BinaryOpNode(op, left, right, line)
                continue

            # String concatenation (juxtaposition)
            # If next token can start an expression on the same line
            if self.can_start_expr(self.cur_token):
                if precedence >= PREC_CONCAT:
                    break
                right = self.parse_expression(PREC_CONCAT)
                left = BinaryOpNode("CONCAT", left, right, line)
                continue

            break

        return left

    def can_start_expr(self, tok):
        if tok is None: return False
        return tok.type in (
            T_NUMBER, T_STRING, T_REGEX, T_NAME, T_BUILTIN,
            T_FIELD, T_LPAREN, T_INC, T_DEC, T_NOT, T_ADD, T_SUB,
            T_GETLINE
        )
