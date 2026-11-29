from lexer import Token, tokenize, LexerError
from d_ast import *

class ParseError(Exception):
    pass

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def match(self, *types):
        if self.peek().type in types:
            tok = self.peek()
            self.pos += 1
            return tok
        return None

    def expect(self, *types):
        tok = self.match(*types)
        if not tok:
            curr = self.peek()
            expected_str = ", ".join(types)
            raise ParseError(f"Expected {expected_str} at line {curr.line}:{curr.col}, got {curr.type} ({curr.value!r})")
        return tok

    def parse_program(self):
        if self.match('MODULE'):
            self.expect('ID')
            self.expect(';')

        decls = []
        while self.peek().type != 'EOF':
            decls.append(self.parse_top_level())
        return decls

    # Type parsing
    def is_type_start(self, offset=0):
        t = self.peek(offset).type
        if t in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            return True
        return False

    def parse_type(self):
        # Could be delegate type: int delegate(int, long)
        base = self.parse_basic_or_array_type()
        if self.match('DELEGATE'):
            self.expect('(')
            param_types = []
            if self.peek().type != ')':
                while True:
                    # Parameter in delegate type can have 'ref' or type
                    is_ref = bool(self.match('REF'))
                    p_type = self.parse_type()
                    # Optional parameter name: int delegate(int x)
                    if self.peek().type == 'ID':
                        self.match('ID')
                    param_types.append((p_type, is_ref))
                    if not self.match(','):
                        break
            self.expect(')')
            return DelegateType(base, param_types)
        return base

    def parse_basic_or_array_type(self):
        tok = self.match('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO')
        if not tok:
            curr = self.peek()
            raise ParseError(f"Expected type at line {curr.line}:{curr.col}, got {curr.type}")
        t = BasicType(tok.value)
        while self.match('['):
            if self.match(']'):
                t = ArrayType(t, None)
            else:
                size_expr = self.parse_assign_expr()
                self.expect(']')
                t = ArrayType(t, size_expr)
        return t

    def parse_top_level(self):
        # Could be function declaration or variable declaration
        # Check if function: Type ID (
        saved = self.pos
        t = self.parse_type()
        if self.peek().type == 'ID' and self.peek(1).type == '(':
            name = self.expect('ID').value
            return self.parse_func_decl(t, name)
        else:
            # Var declaration
            self.pos = saved
            return self.parse_var_decl_stmt()

    def parse_func_decl(self, ret_type, name):
        self.expect('(')
        params = []
        if self.peek().type != ')':
            while True:
                is_ref = bool(self.match('REF'))
                ptype = self.parse_type()
                pname = self.expect('ID').value
                params.append(Param(ptype, pname, is_ref))
                if not self.match(','):
                    break
        self.expect(')')
        body = self.parse_block_stmt()
        return FuncDecl(ret_type, name, params, body)

    def parse_block_stmt(self):
        self.expect('{')
        stmts = []
        while self.peek().type != '}' and self.peek().type != 'EOF':
            stmts.append(self.parse_stmt())
        self.expect('}')
        return BlockStmt(stmts)

    def parse_stmt(self):
        t = self.peek().type
        if t == '{':
            return self.parse_block_stmt()
        if t == 'IF':
            return self.parse_if_stmt()
        if t == 'WHILE':
            return self.parse_while_stmt()
        if t == 'DO':
            return self.parse_do_while_stmt()
        if t == 'FOR':
            return self.parse_for_stmt()
        if t in ('FOREACH', 'FOREACH_REVERSE'):
            return self.parse_foreach_stmt()
        if t == 'SCOPE':
            return self.parse_scope_stmt()
        if t == 'RETURN':
            self.pos += 1
            expr = None
            if self.peek().type != ';':
                expr = self.parse_expr()
            self.expect(';')
            return ReturnStmt(expr)
        if t == 'BREAK':
            self.pos += 1
            self.expect(';')
            return BreakStmt()
        if t == 'CONTINUE':
            self.pos += 1
            self.expect(';')
            return ContinueStmt()
        
        # Check if local function or variable declaration
        # Local function: Type ID (
        if self.is_type_start():
            saved = self.pos
            try:
                tt = self.parse_type()
                if self.peek().type == 'ID' and self.peek(1).type == '(':
                    name = self.expect('ID').value
                    return self.parse_func_decl(tt, name)
            except Exception:
                pass
            self.pos = saved
            return self.parse_var_decl_stmt()

        # Otherwise expression statement
        expr = self.parse_expr()
        self.expect(';')
        return ExprStmt(expr)

    def parse_var_decl_stmt(self):
        var_type = self.parse_type()
        decls = []
        while True:
            name = self.expect('ID').value
            init_expr = None
            if self.match('='):
                init_expr = self.parse_assign_expr()
            decls.append(VarDecl(var_type, name, init_expr))
            if not self.match(','):
                break
        self.expect(';')
        if len(decls) == 1:
            return decls[0]
        return VarDeclList(decls)

    def parse_if_stmt(self):
        self.expect('IF')
        self.expect('(')
        cond = self.parse_expr()
        self.expect(')')
        then_branch = self.parse_stmt()
        else_branch = None
        if self.match('ELSE'):
            else_branch = self.parse_stmt()
        return IfStmt(cond, then_branch, else_branch)

    def parse_while_stmt(self):
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_expr()
        self.expect(')')
        body = self.parse_stmt()
        return WhileStmt(cond, body)

    def parse_do_while_stmt(self):
        self.expect('DO')
        body = self.parse_stmt()
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_expr()
        self.expect(')')
        self.expect(';')
        return DoWhileStmt(body, cond)

    def parse_for_stmt(self):
        self.expect('FOR')
        self.expect('(')
        # init can be var decl, expr, or empty
        init = None
        if self.peek().type == ';':
            self.pos += 1
        elif self.is_type_start():
            init = self.parse_var_decl_stmt() # consumes ';'
        else:
            init = ExprStmt(self.parse_expr())
            self.expect(';')

        cond = None
        if self.peek().type != ';':
            cond = self.parse_expr()
        self.expect(';')

        inc = None
        if self.peek().type != ')':
            inc = self.parse_expr()
        self.expect(')')

        body = self.parse_stmt()
        return ForStmt(init, cond, inc, body)

    def parse_foreach_stmt(self):
        tok = self.expect('FOREACH', 'FOREACH_REVERSE')
        is_reverse = (tok.type == 'FOREACH_REVERSE')
        self.expect('(')
        
        loop_vars = []
        while True:
            is_ref = bool(self.match('REF'))
            var_type = None
            if self.is_type_start():
                var_type = self.parse_type()
            var_name = self.expect('ID').value
            loop_vars.append((var_type, var_name, is_ref))
            if not self.match(','):
                break
        self.expect(';')
        
        # Aggregate or range: lo .. hi
        first_expr = self.parse_assign_expr()
        if self.match('..'):
            second_expr = self.parse_assign_expr()
            aggregate = (first_expr, second_expr)
        else:
            aggregate = first_expr
        self.expect(')')

        body = self.parse_stmt()
        return ForeachStmt(is_reverse, loop_vars, aggregate, body)

    def parse_scope_stmt(self):
        self.expect('SCOPE')
        self.expect('(')
        self.expect('EXIT')
        self.expect(')')
        stmt = self.parse_stmt()
        return ScopeExitStmt(stmt)

    # Expression parsing with Pratt or precedence climbing
    def parse_expr(self):
        return self.parse_assign_expr()

    def parse_assign_expr(self):
        left = self.parse_ternary_expr()
        assign_ops = ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>=')
        if self.peek().type in assign_ops:
            op = self.expect(*assign_ops).type
            right = self.parse_assign_expr() # right-associative
            return BinaryExpr(op, left, right)
        return left

    def parse_ternary_expr(self):
        cond = self.parse_or_expr()
        if self.match('?'):
            true_expr = self.parse_expr()
            self.expect(':')
            false_expr = self.parse_ternary_expr()
            return TernaryExpr(cond, true_expr, false_expr)
        return cond

    def parse_or_expr(self):
        left = self.parse_and_expr()
        while self.match('||'):
            right = self.parse_and_expr()
            left = BinaryExpr('||', left, right)
        return left

    def parse_and_expr(self):
        left = self.parse_bitor_expr()
        while self.match('&&'):
            right = self.parse_bitor_expr()
            left = BinaryExpr('&&', left, right)
        return left

    def parse_bitor_expr(self):
        left = self.parse_bitxor_expr()
        while self.match('|'):
            right = self.parse_bitxor_expr()
            left = BinaryExpr('|', left, right)
        return left

    def parse_bitxor_expr(self):
        left = self.parse_bitand_expr()
        while self.match('^'):
            right = self.parse_bitand_expr()
            left = BinaryExpr('^', left, right)
        return left

    def parse_bitand_expr(self):
        left = self.parse_equality_expr()
        while self.match('&'):
            right = self.parse_equality_expr()
            left = BinaryExpr('&', left, right)
        return left

    def parse_equality_expr(self):
        left = self.parse_relational_expr()
        while self.peek().type in ('==', '!='):
            op = self.pos_advance().type
            right = self.parse_relational_expr()
            left = BinaryExpr(op, left, right)
        return left

    def pos_advance(self):
        tok = self.peek()
        self.pos += 1
        return tok

    def parse_relational_expr(self):
        left = self.parse_shift_expr()
        while self.peek().type in ('<', '<=', '>', '>='):
            op = self.pos_advance().type
            right = self.parse_shift_expr()
            left = BinaryExpr(op, left, right)
        return left

    def parse_shift_expr(self):
        left = self.parse_add_expr()
        while self.peek().type in ('<<', '>>'):
            op = self.pos_advance().type
            right = self.parse_add_expr()
            left = BinaryExpr(op, left, right)
        return left

    def parse_add_expr(self):
        left = self.parse_mul_expr()
        while self.peek().type in ('+', '-', '~'):
            op = self.pos_advance().type
            right = self.parse_mul_expr()
            left = BinaryExpr(op, left, right)
        return left

    def parse_mul_expr(self):
        left = self.parse_unary_expr()
        while self.peek().type in ('*', '/', '%'):
            op = self.pos_advance().type
            right = self.parse_unary_expr()
            left = BinaryExpr(op, left, right)
        return left

    def parse_unary_expr(self):
        t = self.peek().type
        if t in ('+', '-', '!', '~', '++', '--'):
            op = self.pos_advance().type
            expr = self.parse_unary_expr()
            return UnaryExpr(op, expr, is_postfix=False)
        if t == 'CAST':
            return self.parse_cast_expr()
        return self.parse_postfix_expr()

    def parse_cast_expr(self):
        self.expect('CAST')
        self.expect('(')
        target_type = self.parse_type()
        self.expect(')')
        expr = self.parse_unary_expr()
        return CastExpr(target_type, expr)

    def parse_postfix_expr(self):
        expr = self.parse_primary_expr()
        while True:
            t = self.peek().type
            if t in ('++', '--'):
                op = self.pos_advance().type
                expr = UnaryExpr(op, expr, is_postfix=True)
            elif t == '(':
                # Function call
                self.pos += 1
                args = []
                if self.peek().type != ')':
                    while True:
                        args.append(self.parse_assign_expr())
                        if not self.match(','):
                            break
                self.expect(')')
                expr = CallExpr(expr, args)
            elif t == '[':
                # Index or slice
                self.pos += 1
                if self.match(']'):
                    # a[] is a full slice
                    expr = SliceExpr(expr, None, None)
                else:
                    first = self.parse_assign_expr()
                    if self.match('..'):
                        second = self.parse_assign_expr()
                        self.expect(']')
                        expr = SliceExpr(expr, first, second)
                    else:
                        self.expect(']')
                        expr = IndexExpr(expr, first)
            elif t == '.':
                self.pos += 1
                member = self.expect('ID').value
                expr = MemberExpr(expr, member)
            else:
                break
        return expr

    def parse_primary_expr(self):
        t = self.peek().type
        if t == 'INT':
            tok = self.pos_advance()
            return LiteralExpr('int', tok.value)
        if t == 'CHAR':
            tok = self.pos_advance()
            return LiteralExpr('char', tok.value)
        if t == 'STRING':
            tok = self.pos_advance()
            return LiteralExpr('string', tok.value)
        if t == 'TRUE':
            self.pos += 1
            return LiteralExpr('bool', True)
        if t == 'FALSE':
            self.pos += 1
            return LiteralExpr('bool', False)
        if t == 'NULL':
            self.pos += 1
            return LiteralExpr('null', None)
        if t == '$':
            self.pos += 1
            return DollarExpr()
        if t == 'ASSERT':
            return self.parse_assert_expr()
        if t == 'DELEGATE' or t == 'FUNCTION':
            return self.parse_delegate_literal()
        if t == '(':
            # Could be:
            # 1. Lambda: (int x) => x + bias  or (int x, int y) { ... }
            # 2. Parenthesized expr: (x + 3)
            # Lookahead to see if it's lambda parameters
            if self.is_lambda_ahead():
                return self.parse_lambda_expr()
            self.pos += 1
            expr = self.parse_expr()
            self.expect(')')
            return expr
        if t == '[':
            # Array literal [1, 2, 3] or []
            self.pos += 1
            elements = []
            if self.peek().type != ']':
                while True:
                    elements.append(self.parse_assign_expr())
                    if not self.match(','):
                        break
            self.expect(']')
            return ArrayLiteralExpr(elements)
        if t == 'ID':
            name = self.pos_advance().value
            # Check if identifier => expr
            if self.match('=>'):
                body = self.parse_assign_expr()
                return LambdaExpr([Param(None, name, False)], body)
            return VarExpr(name)

        curr = self.peek()
        raise ParseError(f"Unexpected token {curr.type} ({curr.value!r}) at line {curr.line}:{curr.col}")

    def is_lambda_ahead(self):
        # Look ahead inside ( ... ) to see if followed by => or {
        # e.g. (int x) => ...
        # e.g. (int x) { ... }
        saved = self.pos
        try:
            self.pos += 1 # skip '('
            depth = 1
            while self.pos < len(self.tokens) and depth > 0:
                tt = self.peek().type
                if tt == '(': depth += 1
                elif tt == ')': depth -= 1
                self.pos += 1
            if depth == 0:
                next_t = self.peek().type
                if next_t in ('=>', '{'):
                    return True
        except Exception:
            pass
        finally:
            self.pos = saved
        return False

    def parse_lambda_expr(self):
        self.expect('(')
        params = []
        if self.peek().type != ')':
            while True:
                is_ref = bool(self.match('REF'))
                ptype = None
                if self.is_type_start():
                    ptype = self.parse_type()
                pname = self.expect('ID').value
                params.append(Param(ptype, pname, is_ref))
                if not self.match(','):
                    break
        self.expect(')')
        if self.match('=>'):
            body = self.parse_assign_expr()
        else:
            body = self.parse_block_stmt()
        return LambdaExpr(params, body)

    def parse_delegate_literal(self):
        # delegate (params) { ... } or delegate (params) => ...
        self.expect('DELEGATE', 'FUNCTION')
        ret_type = None
        if self.is_type_start():
            ret_type = self.parse_type()
        params = []
        if self.match('('):
            if self.peek().type != ')':
                while True:
                    is_ref = bool(self.match('REF'))
                    ptype = None
                    if self.is_type_start():
                        ptype = self.parse_type()
                    pname = self.expect('ID').value
                    params.append(Param(ptype, pname, is_ref))
                    if not self.match(','):
                        break
            self.expect(')')
        if self.match('=>'):
            body = self.parse_assign_expr()
        else:
            body = self.parse_block_stmt()
        return LambdaExpr(params, body, ret_type)

    def parse_assert_expr(self):
        self.expect('ASSERT')
        self.expect('(')
        cond = self.parse_assign_expr()
        msg = None
        if self.match(','):
            msg = self.parse_assign_expr()
        self.expect(')')
        return AssertExpr(cond, msg)
