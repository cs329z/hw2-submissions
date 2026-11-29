from awk_types import AwkFatalError, AwkValue
from awk_lexer import Token
import awk_ast as ast

PREC_ASSIGN = 10
PREC_TERNARY = 20
PREC_OR = 30
PREC_AND = 40
PREC_IN = 50
PREC_MATCH = 60
PREC_COMPARE = 70
PREC_CONCAT = 80
PREC_ADD = 90
PREC_MUL = 100
PREC_POWER = 120
PREC_UNARY = 130
PREC_POSTFIX = 140

class Parser:
    def __init__(self, tokens, source_text="", source_name=""):
        self.tokens = tokens
        self.source_text = source_text
        self.source_name = source_name
        self.pos = 0
        self.n = len(tokens)
        self.in_print = False

    def current(self) -> Token:
        if self.pos < self.n:
            return self.tokens[self.pos]
        return self.tokens[-1]

    def peek(self, offset=1) -> Token:
        idx = self.pos + offset
        if idx < self.n:
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self) -> Token:
        tok = self.current()
        if self.pos < self.n - 1:
            self.pos += 1
        return tok

    def match(self, *types) -> bool:
        if self.current().type in types:
            self.advance()
            return True
        return False

    def expect(self, type_: str, msg: str = "") -> Token:
        tok = self.current()
        if tok.type != type_:
            if not msg:
                msg = f"syntax error: expected {type_}, got {tok.type}"
            raise AwkFatalError(msg, tok.lineno)
        return self.advance()

    def skip_newlines_and_semis(self):
        while self.current().type in ('NL', 'SEMI'):
            self.advance()

    def parse_program(self) -> ast.Program:
        functions = []
        pattern_actions = []

        self.skip_newlines_and_semis()
        while self.current().type != 'EOF':
            tok = self.current()
            if tok.type == 'FUNCTION':
                fn = self.parse_function()
                functions.append(fn)
            else:
                pa = self.parse_pattern_action()
                if pa is not None:
                    pattern_actions.append(pa)
            self.skip_newlines_and_semis()

        return ast.Program(functions, pattern_actions)

    def parse_function(self) -> ast.FunctionDef:
        tok = self.expect('FUNCTION')
        lineno = tok.lineno
        name_tok = self.expect('IDENT', "syntax error: expected function name")
        name = name_tok.val
        self.expect('LPAREN')
        params = []
        if self.current().type != 'RPAREN':
            p_tok = self.expect('IDENT', "syntax error: expected parameter name")
            params.append(p_tok.val)
            while self.match('COMMA'):
                p_tok = self.expect('IDENT', "syntax error: expected parameter name")
                params.append(p_tok.val)
        self.expect('RPAREN')
        self.skip_newlines_and_semis()
        body = self.parse_block()
        return ast.FunctionDef(name, params, body, lineno)

    def parse_pattern_action(self) -> ast.PatternAction:
        tok = self.current()
        lineno = tok.lineno

        # BEGIN or END
        if tok.type == 'BEGIN':
            self.advance()
            self.skip_newlines_and_semis()
            action = self.parse_block()
            return ast.PatternAction(ast.Var("BEGIN", lineno), action, lineno)
        elif tok.type == 'END':
            self.advance()
            self.skip_newlines_and_semis()
            action = self.parse_block()
            return ast.PatternAction(ast.Var("END", lineno), action, lineno)

        # Action-only: { ... }
        if tok.type == 'LBRACE':
            action = self.parse_block()
            return ast.PatternAction(None, action, lineno)

        # Pattern with optional action
        pat1 = self.parse_expr()
        pat = ast.PatternSingle(pat1, lineno)

        # Range pattern: pat1, pat2
        if self.match('COMMA'):
            pat2 = self.parse_expr()
            pat = ast.PatternRange(pat1, pat2, lineno)

        # Check for action on same line
        if self.current().type == 'LBRACE':
            action = self.parse_block()
        else:
            # Default action: print $0
            action = ast.Block([ast.Print([ast.Field(ast.Literal(AwkValue.from_num(0), lineno), lineno)], None, None, lineno)], lineno)

        return ast.PatternAction(pat, action, lineno)

    def parse_block(self) -> ast.Block:
        tok = self.expect('LBRACE')
        lineno = tok.lineno
        statements = []

        self.skip_newlines_and_semis()
        while self.current().type not in ('RBRACE', 'EOF'):
            stmt = self.parse_statement()
            if stmt:
                statements.append(stmt)
            self.skip_newlines_and_semis()

        self.expect('RBRACE', "syntax error: missing }")
        return ast.Block(statements, lineno)

    def parse_statement(self) -> ast.Node:
        tok = self.current()
        lineno = tok.lineno

        if tok.type == 'SEMI':
            self.advance()
            return ast.EmptyStmt(lineno)
        if tok.type == 'LBRACE':
            return self.parse_block()
        if tok.type == 'IF':
            return self.parse_if()
        if tok.type == 'WHILE':
            return self.parse_while()
        if tok.type == 'DO':
            return self.parse_do_while()
        if tok.type == 'FOR':
            return self.parse_for()
        if tok.type == 'BREAK':
            self.advance()
            return ast.Break(lineno)
        if tok.type == 'CONTINUE':
            self.advance()
            return ast.Continue(lineno)
        if tok.type == 'NEXT':
            self.advance()
            return ast.Next(lineno)
        if tok.type == 'NEXTFILE':
            self.advance()
            return ast.NextFile(lineno)
        if tok.type == 'EXIT':
            self.advance()
            code_expr = None
            if self._can_start_expr():
                code_expr = self.parse_expr()
            return ast.Exit(code_expr, lineno)
        if tok.type == 'RETURN':
            self.advance()
            expr = None
            if self._can_start_expr():
                expr = self.parse_expr()
            return ast.Return(expr, lineno)
        if tok.type == 'DELETE':
            return self.parse_delete()
        if tok.type == 'PRINT':
            return self.parse_print()
        if tok.type == 'PRINTF':
            return self.parse_printf()

        # Expression statement
        expr = self.parse_expr()
        return ast.ExprStmt(expr, lineno)

    def parse_if(self) -> ast.If:
        tok = self.expect('IF')
        lineno = tok.lineno
        self.expect('LPAREN')
        cond = self.parse_expr()
        self.expect('RPAREN')
        self.skip_newlines_and_semis()
        then_stmt = self.parse_statement()
        else_stmt = None
        self.skip_newlines_and_semis()
        if self.match('ELSE'):
            self.skip_newlines_and_semis()
            else_stmt = self.parse_statement()
        return ast.If(cond, then_stmt, else_stmt, lineno)

    def parse_while(self) -> ast.While:
        tok = self.expect('WHILE')
        lineno = tok.lineno
        self.expect('LPAREN')
        cond = self.parse_expr()
        self.expect('RPAREN')
        self.skip_newlines_and_semis()
        body = self.parse_statement()
        return ast.While(cond, body, lineno)

    def parse_do_while(self) -> ast.DoWhile:
        tok = self.expect('DO')
        lineno = tok.lineno
        self.skip_newlines_and_semis()
        body = self.parse_statement()
        self.skip_newlines_and_semis()
        self.expect('WHILE')
        self.expect('LPAREN')
        cond = self.parse_expr()
        self.expect('RPAREN')
        return ast.DoWhile(body, cond, lineno)

    def parse_for(self) -> ast.Node:
        tok = self.expect('FOR')
        lineno = tok.lineno
        self.expect('LPAREN')

        # Check for `for (var in array)`
        if self.current().type == 'IDENT' and self.peek(1).type == 'IN':
            var_name = self.advance().val
            self.advance() # consume 'in'
            arr_name = self.expect('IDENT', "syntax error: expected array name in for-in").val
            self.expect('RPAREN')
            self.skip_newlines_and_semis()
            body = self.parse_statement()
            return ast.ForIn(var_name, arr_name, body, lineno)

        # Standard for (init; cond; post)
        init = None
        if self.current().type != 'SEMI':
            init = self.parse_expr()
        self.expect('SEMI')
        cond = None
        if self.current().type != 'SEMI':
            cond = self.parse_expr()
        self.expect('SEMI')
        post = None
        if self.current().type != 'RPAREN':
            post = self.parse_expr()
        self.expect('RPAREN')
        self.skip_newlines_and_semis()
        body = self.parse_statement()
        return ast.For(init, cond, post, body, lineno)

    def parse_delete(self) -> ast.Delete:
        tok = self.expect('DELETE')
        lineno = tok.lineno
        arr_name = self.expect('IDENT', "syntax error: expected array name").val
        index_exprs = None
        if self.match('LBRACKET'):
            index_exprs = [self.parse_expr()]
            while self.match('COMMA'):
                index_exprs.append(self.parse_expr())
            self.expect('RBRACKET')
        return ast.Delete(arr_name, index_exprs, lineno)

    def parse_print(self) -> ast.Print:
        tok = self.expect('PRINT')
        lineno = tok.lineno
        exprs = []

        old_ip = self.in_print
        self.in_print = True
        try:
            if self._can_start_expr() and self.current().type not in ('GT', 'APPEND', 'PIPE'):
                exprs.append(self.parse_expr())
                while self.match('COMMA'):
                    exprs.append(self.parse_expr())
        finally:
            self.in_print = old_ip

        # Check redirection: >, >>, |
        redirect_op = None
        redirect_target = None
        if self.current().type in ('GT', 'APPEND', 'PIPE'):
            redirect_op = self.advance().val
            redirect_target = self.parse_expr()

        return ast.Print(exprs, redirect_op, redirect_target, lineno)

    def parse_printf(self) -> ast.Printf:
        tok = self.expect('PRINTF')
        lineno = tok.lineno
        format_expr = None
        exprs = []

        old_ip = self.in_print
        self.in_print = True
        try:
            if self._can_start_expr() and self.current().type not in ('GT', 'APPEND', 'PIPE'):
                format_expr = self.parse_expr()
                while self.match('COMMA'):
                    exprs.append(self.parse_expr())
        finally:
            self.in_print = old_ip

        redirect_op = None
        redirect_target = None
        if self.current().type in ('GT', 'APPEND', 'PIPE'):
            redirect_op = self.advance().val
            redirect_target = self.parse_expr()

        return ast.Printf(format_expr, exprs, redirect_op, redirect_target, lineno)

    def _can_start_expr(self) -> bool:
        return self.current().type in (
            'NUMBER', 'STRING', 'REGEX', 'IDENT', 'BUILTIN',
            'DOLLAR', 'LPAREN', 'PLUS', 'MINUS', 'NOT',
            'INC', 'DEC', 'GETLINE'
        )

    # Pratt Expression Parser
    def parse_expr(self, min_prec: int = 0) -> ast.Node:
        tok = self.current()
        lineno = tok.lineno

        left = self._parse_prefix()

        while True:
            # Check for pipe to getline: `expr | getline [var]`
            if self.current().type == 'PIPE' and self.peek(1).type == 'GETLINE':
                self.advance() # consume |
                self.advance() # consume getline
                target_var = None
                if self.current().type == 'IDENT':
                    target_var = self.advance().val
                left = ast.Getline(target_var, '|', left, lineno)
                continue

            # Check if juxtaposition (concatenation) applies
            if self._can_concat():
                if min_prec < PREC_CONCAT:
                    right = self.parse_expr(PREC_CONCAT)
                    if isinstance(left, ast.Concat):
                        left.exprs.append(right)
                    else:
                        left = ast.Concat([left, right], lineno)
                    continue
                else:
                    break

            tok = self.current()
            prec = self._infix_prec(tok.type)
            if prec < min_prec:
                break

            op_type = tok.type
            self.advance()

            # Postfix ++ and --
            if op_type in ('INC', 'DEC'):
                left = ast.IncDec(left, op_type, is_postfix=True, lineno=lineno)
                continue

            # Ternary ? :
            if op_type == 'QUESTION':
                true_expr = self.parse_expr()
                self.expect('COLON')
                false_expr = self.parse_expr(PREC_TERNARY - 1)
                left = ast.Ternary(left, true_expr, false_expr, lineno)
                continue

            # Assignment operators
            if op_type in ('ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN', 'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN'):
                right = self.parse_expr(PREC_ASSIGN - 1) # right-associative
                left = ast.Assign(left, tok.val, right, lineno)
                continue

            # Exponentiation (right-associative)
            if op_type == 'POW':
                right = self.parse_expr(PREC_POWER - 1)
                left = ast.Binary('^', left, right, lineno)
                continue

            # In operator: expr in array
            if op_type == 'IN':
                arr_name = self.expect('IDENT', "syntax error: expected array name after in").val
                if isinstance(left, list):
                    left = ast.In(left, arr_name, lineno)
                else:
                    left = ast.In([left], arr_name, lineno)
                continue

            # Binary operators (left-associative)
            right = self.parse_expr(prec + 1)

            if op_type in ('PLUS', 'MINUS', 'MUL', 'DIV', 'MOD'):
                op_char = {'PLUS': '+', 'MINUS': '-', 'MUL': '*', 'DIV': '/', 'MOD': '%'}[op_type]
                left = ast.Binary(op_char, left, right, lineno)
            elif op_type in ('EQ', 'NE', 'LT', 'LE', 'GT', 'GE'):
                left = ast.Compare(tok.val, left, right, lineno)
            elif op_type in ('MATCH', 'NOMATCH'):
                left = ast.Match(tok.val, left, right, lineno)
            elif op_type == 'AND':
                left = ast.LogicalAnd(left, right, lineno)
            elif op_type == 'OR':
                left = ast.LogicalOr(left, right, lineno)
            else:
                raise AwkFatalError(f"unexpected operator {op_type}", lineno)

        return left

    def _can_concat(self) -> bool:
        tok = self.current()
        return tok.type in (
            'NUMBER', 'STRING', 'REGEX', 'IDENT', 'BUILTIN', 'DOLLAR', 'LPAREN'
        )

    def _infix_prec(self, type_: str) -> int:
        if self.in_print and type_ in ('GT', 'APPEND', 'PIPE'):
            return -1
        if type_ in ('ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN', 'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN'):
            return PREC_ASSIGN
        if type_ == 'QUESTION':
            return PREC_TERNARY
        if type_ == 'OR':
            return PREC_OR
        if type_ == 'AND':
            return PREC_AND
        if type_ == 'IN':
            return PREC_IN
        if type_ in ('MATCH', 'NOMATCH'):
            return PREC_MATCH
        if type_ in ('EQ', 'NE', 'LT', 'LE', 'GT', 'GE'):
            return PREC_COMPARE
        if type_ in ('PLUS', 'MINUS'):
            return PREC_ADD
        if type_ in ('MUL', 'DIV', 'MOD'):
            return PREC_MUL
        if type_ == 'POW':
            return PREC_POWER
        if type_ in ('INC', 'DEC'):
            return PREC_POSTFIX
        return -1

    def _parse_prefix(self) -> ast.Node:
        tok = self.current()
        lineno = tok.lineno

        if tok.type == 'NUMBER':
            self.advance()
            num_val, raw_s = tok.val
            return ast.Literal(AwkValue.from_num(num_val), lineno)

        if tok.type == 'STRING':
            self.advance()
            return ast.Literal(AwkValue.from_str(tok.val), lineno)

        if tok.type == 'REGEX':
            self.advance()
            return ast.RegexLit(tok.val, lineno)

        if tok.type == 'DOLLAR':
            self.advance()
            inner = self.parse_expr(PREC_UNARY)
            return ast.Field(inner, lineno)

        if tok.type == 'PLUS':
            self.advance()
            inner = self.parse_expr(PREC_UNARY)
            return ast.Unary('+', inner, lineno)

        if tok.type == 'MINUS':
            self.advance()
            inner = self.parse_expr(PREC_UNARY)
            return ast.Unary('-', inner, lineno)

        if tok.type == 'NOT':
            self.advance()
            inner = self.parse_expr(PREC_UNARY)
            return ast.Unary('!', inner, lineno)

        if tok.type in ('INC', 'DEC'):
            op = self.advance().type
            inner = self.parse_expr(PREC_UNARY)
            return ast.IncDec(inner, op, is_postfix=False, lineno=lineno)

        if tok.type == 'GETLINE':
            self.advance()
            target_var = None
            if self.current().type == 'IDENT':
                target_var = self.advance().val
            redirect_op = None
            redirect_target = None
            if self.match('LT'):
                redirect_op = '<'
                redirect_target = self.parse_expr(PREC_UNARY)
            return ast.Getline(target_var, redirect_op, redirect_target, lineno)

        if tok.type == 'LPAREN':
            self.advance()
            old_ip = self.in_print
            self.in_print = False
            try:
                expr = self.parse_expr()
                # Check for tuple `(e1, e2, ...)` for `(e1, e2) in arr`
                if self.current().type == 'COMMA':
                    exprs = [expr]
                    while self.match('COMMA'):
                        exprs.append(self.parse_expr())
                    self.expect('RPAREN')
                    if self.match('IN'):
                        arr_name = self.expect('IDENT', "syntax error: expected array name after in").val
                        return ast.In(exprs, arr_name, lineno)
                    else:
                        return ast.Concat(exprs, lineno)
                self.expect('RPAREN')
                return expr
            finally:
                self.in_print = old_ip

        if tok.type == 'BUILTIN':
            bname = self.advance().val
            args = []
            if self.match('LPAREN'):
                if self.current().type != 'RPAREN':
                    args.append(self.parse_expr())
                    while self.match('COMMA'):
                        args.append(self.parse_expr())
                self.expect('RPAREN')
            return ast.Call(bname, args, lineno)

        if tok.type == 'IDENT':
            name = self.advance().val
            if self.match('LPAREN'):
                args = []
                if self.current().type != 'RPAREN':
                    args.append(self.parse_expr())
                    while self.match('COMMA'):
                        args.append(self.parse_expr())
                self.expect('RPAREN')
                return ast.Call(name, args, lineno)
            elif self.match('LBRACKET'):
                indices = [self.parse_expr()]
                while self.match('COMMA'):
                    indices.append(self.parse_expr())
                self.expect('RBRACKET')
                return ast.ArrayRef(name, indices, lineno)
            else:
                return ast.Var(name, lineno)

        raise AwkFatalError(f"syntax error at or near {tok.type} {tok.val!r}", lineno)
