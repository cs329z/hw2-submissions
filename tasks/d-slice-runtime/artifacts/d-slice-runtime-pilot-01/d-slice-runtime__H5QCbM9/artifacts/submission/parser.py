from lexer import tokenize, Token
from ast_nodes import *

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
        tok = self.peek()
        if tok.type in types:
            self.pos += 1
            return tok
        return None

    def expect(self, tok_type):
        tok = self.peek()
        if tok.type != tok_type:
            raise SyntaxError(f"Expected {tok_type}, got {tok.type} ({tok.value!r}) at pos {tok.pos}")
        self.pos += 1
        return tok

    def parse_program(self):
        module_name = None
        if self.match('MODULE'):
            module_name = self.expect('IDENT').value
            while self.match('.'):
                module_name += '.' + self.expect('IDENT').value
            self.expect(';')

        decls = []
        while self.peek().type != 'EOF':
            decls.append(self.parse_top_declaration())
        return Program(module_name, decls)

    def is_type_start(self, tok):
        if tok.type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            return True
        return False

    def parse_type(self):
        tok = self.peek()
        if tok.type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            self.pos += 1
            base_type = tok.value
        else:
            raise SyntaxError(f"Expected type, got {tok.type} at pos {tok.pos}")

        # Check suffixes: delegate / function / [] / [N]
        while True:
            if self.match('DELEGATE') or self.match('FUNCTION'):
                self.expect('(')
                param_types = []
                if not self.match(')'):
                    while True:
                        param_types.append(self.parse_type())
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                base_type = ('delegate', base_type, param_types)
            elif self.match('['):
                if self.match(']'):
                    base_type = ('dynamic_array', base_type)
                else:
                    size_tok = self.expect('INT_LIT')
                    self.expect(']')
                    base_type = ('static_array', base_type, size_tok.value)
            else:
                break
        return base_type

    def parse_top_declaration(self):
        # Could be function or variable declaration
        # Lookahead to see if it's a function or variable
        # Note: function declaration has: Type Name ( ... ) { ... }
        # Or void helper(...) { ... }
        saved_pos = self.pos
        typ = self.parse_type()
        name = self.expect('IDENT').value
        if self.peek().type == '(':
            # Function declaration!
            self.pos = saved_pos
            return self.parse_func_decl()
        else:
            # Variable declaration!
            self.pos = saved_pos
            return self.parse_var_decl()

    def parse_func_decl(self):
        ret_type = self.parse_type()
        name = self.expect('IDENT').value
        self.expect('(')
        params = []
        if not self.match(')'):
            while True:
                is_ref = bool(self.match('REF'))
                ptype = self.parse_type()
                pname = self.expect('IDENT').value
                params.append(Param(is_ref, ptype, pname))
                if self.match(','):
                    continue
                self.expect(')')
                break
        if self.match(';'):
            body = None
        else:
            body = self.parse_block()
        return FuncDecl(ret_type, name, params, body)

    def parse_var_decl(self):
        var_type = self.parse_type()
        names_inits = []
        while True:
            name = self.expect('IDENT').value
            init_expr = None
            if self.match('='):
                init_expr = self.parse_assign_expr()
            names_inits.append((name, init_expr))
            if self.match(','):
                continue
            self.expect(';')
            break
        return VarDecl(var_type, names_inits)

    def parse_block(self):
        self.expect('{')
        stmts = []
        while self.peek().type != '}' and self.peek().type != 'EOF':
            stmts.append(self.parse_statement())
        self.expect('}')
        return BlockStmt(stmts)

    def is_local_var_decl(self):
        # Lookahead: is current position a VarDecl?
        # A type followed by IDENT and then '=' or ',' or ';'
        if not self.is_type_start(self.peek()):
            return False
        # Try speculative parsing of type + ident
        saved = self.pos
        try:
            self.parse_type()
            if self.peek().type == 'IDENT':
                nxt = self.peek(1).type
                if nxt in ('=', ';', ',', '['):
                    # Could be variable or array suffix on ident? No, suffix is on type in D
                    return True
                if nxt == '(':
                    # Nested function!
                    return False
        except Exception:
            pass
        finally:
            self.pos = saved
        return False

    def is_nested_func_decl(self):
        if not self.is_type_start(self.peek()):
            return False
        saved = self.pos
        try:
            self.parse_type()
            if self.peek().type == 'IDENT' and self.peek(1).type == '(':
                return True
        except Exception:
            pass
        finally:
            self.pos = saved
        return False

    def parse_statement(self):
        tok = self.peek()
        if tok.type == ';':
            self.pos += 1
            return EmptyStmt()
        if tok.type == '{':
            return self.parse_block()
        if tok.type == 'IF':
            self.pos += 1
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            then_b = self.parse_statement()
            else_b = None
            if self.match('ELSE'):
                else_b = self.parse_statement()
            return IfStmt(cond, then_b, else_b)
        if tok.type == 'WHILE':
            self.pos += 1
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            body = self.parse_statement()
            return WhileStmt(cond, body)
        if tok.type == 'DO':
            self.pos += 1
            body = self.parse_statement()
            self.expect('WHILE')
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            self.expect(';')
            return DoWhileStmt(body, cond)
        if tok.type == 'FOR':
            self.pos += 1
            self.expect('(')
            init = None
            if self.peek().type != ';':
                if self.is_local_var_decl():
                    init = VarDeclStmt(self.parse_var_decl())
                else:
                    init = ExprStmt(self.parse_expression())
                    self.expect(';')
            else:
                self.expect(';')
            cond = None
            if self.peek().type != ';':
                cond = self.parse_expression()
            self.expect(';')
            inc = None
            if self.peek().type != ')':
                inc = self.parse_expression()
            self.expect(')')
            body = self.parse_statement()
            return ForStmt(init, cond, inc, body)
        if tok.type in ('FOREACH', 'FOREACH_REVERSE'):
            is_rev = (tok.type == 'FOREACH_REVERSE')
            self.pos += 1
            self.expect('(')
            # Parse loop variables
            vars_list = []
            while True:
                is_ref = bool(self.match('REF'))
                vtype = None
                vname = None
                # Could be: `int n`, `auto n`, `n`
                if self.peek().type == 'IDENT' and self.peek(1).type in (',', ';'):
                    vname = self.expect('IDENT').value
                else:
                    vtype = self.parse_type()
                    vname = self.expect('IDENT').value
                vars_list.append((is_ref, vtype, vname))
                if self.match(','):
                    continue
                break
            self.expect(';')
            # Check if range or aggregate: range has `expr .. expr`
            first_expr = self.parse_assign_expr()
            if self.match('..'):
                second_expr = self.parse_assign_expr()
                self.expect(')')
                body = self.parse_statement()
                return ForeachStmt(is_rev, True, vars_list, first_expr, second_expr, body)
            else:
                self.expect(')')
                body = self.parse_statement()
                return ForeachStmt(is_rev, False, vars_list, first_expr, None, body)
        if tok.type == 'BREAK':
            self.pos += 1
            self.expect(';')
            return BreakStmt()
        if tok.type == 'CONTINUE':
            self.pos += 1
            self.expect(';')
            return ContinueStmt()
        if tok.type == 'RETURN':
            self.pos += 1
            expr = None
            if self.peek().type != ';':
                expr = self.parse_expression()
            self.expect(';')
            return ReturnStmt(expr)
        if tok.type == 'SCOPE':
            self.pos += 1
            self.expect('(')
            kind_tok = self.expect('IDENT')
            if kind_tok.value != 'exit':
                raise SyntaxError(f"Unsupported scope guard {kind_tok.value}")
            self.expect(')')
            stmt = self.parse_statement()
            return ScopeGuardStmt('exit', stmt)

        # Local variable declaration or nested function
        if self.is_nested_func_decl():
            return self.parse_func_decl()
        if self.is_local_var_decl():
            return VarDeclStmt(self.parse_var_decl())

        # Otherwise expression statement
        expr = self.parse_expression()
        self.expect(';')
        return ExprStmt(expr)

    # Expressions
    def parse_expression(self):
        expr = self.parse_assign_expr()
        if self.peek().type == ',':
            exprs = [expr]
            while self.match(','):
                exprs.append(self.parse_assign_expr())
            return CommaExpr(exprs)
        return expr

    def parse_assign_expr(self):
        cond = self.parse_ternary_expr()
        assign_ops = ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>=')
        if self.peek().type in assign_ops:
            op = self.peek().type
            self.pos += 1
            rhs = self.parse_assign_expr()
            return BinaryExpr(op, cond, rhs)
        return cond

    def parse_ternary_expr(self):
        cond = self.parse_logical_or()
        if self.match('?'):
            then_expr = self.parse_expression()
            self.expect(':')
            else_expr = self.parse_ternary_expr()
            return TernaryExpr(cond, then_expr, else_expr)
        return cond

    def parse_logical_or(self):
        left = self.parse_logical_and()
        while self.match('||'):
            right = self.parse_logical_and()
            left = BinaryExpr('||', left, right)
        return left

    def parse_logical_and(self):
        left = self.parse_bitwise_or()
        while self.match('&&'):
            right = self.parse_bitwise_or()
            left = BinaryExpr('&&', left, right)
        return left

    def parse_bitwise_or(self):
        left = self.parse_bitwise_xor()
        while self.match('|'):
            right = self.parse_bitwise_xor()
            left = BinaryExpr('|', left, right)
        return left

    def parse_bitwise_xor(self):
        left = self.parse_bitwise_and()
        while self.match('^'):
            right = self.parse_bitwise_and()
            left = BinaryExpr('^', left, right)
        return left

    def parse_bitwise_and(self):
        left = self.parse_equality()
        while self.match('&'):
            right = self.parse_equality()
            left = BinaryExpr('&', left, right)
        return left

    def parse_equality(self):
        left = self.parse_relational()
        while self.peek().type in ('==', '!='):
            op = self.peek().type
            self.pos += 1
            right = self.parse_relational()
            left = BinaryExpr(op, left, right)
        return left

    def parse_relational(self):
        left = self.parse_shift()
        while self.peek().type in ('<', '<=', '>', '>='):
            op = self.peek().type
            self.pos += 1
            right = self.parse_shift()
            left = BinaryExpr(op, left, right)
        return left

    def parse_shift(self):
        left = self.parse_additive()
        while self.peek().type in ('<<', '>>'):
            op = self.peek().type
            self.pos += 1
            right = self.parse_additive()
            left = BinaryExpr(op, left, right)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.peek().type in ('+', '-', '~'):
            op = self.peek().type
            self.pos += 1
            right = self.parse_multiplicative()
            left = BinaryExpr(op, left, right)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.peek().type in ('*', '/', '%'):
            op = self.peek().type
            self.pos += 1
            right = self.parse_unary()
            left = BinaryExpr(op, left, right)
        return left

    def parse_unary(self):
        tok = self.peek()
        if tok.type in ('++', '--'):
            self.pos += 1
            expr = self.parse_unary()
            return UnaryExpr(tok.type, expr, is_prefix=True)
        if tok.type in ('+', '-', '!', '~', '&'):
            self.pos += 1
            expr = self.parse_unary()
            return UnaryExpr(tok.type, expr, is_prefix=True)
        if tok.type == 'CAST':
            self.pos += 1
            self.expect('(')
            target_type = self.parse_type()
            self.expect(')')
            expr = self.parse_unary()
            return CastExpr(target_type, expr)
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            tok = self.peek()
            if tok.type in ('++', '--'):
                self.pos += 1
                expr = UnaryExpr(tok.type, expr, is_prefix=False)
            elif tok.type == '(':
                # Function call
                self.pos += 1
                args = []
                if not self.match(')'):
                    while True:
                        args.append(self.parse_assign_expr())
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                expr = CallExpr(expr, args)
            elif tok.type == '.':
                self.pos += 1
                member = self.expect('IDENT').value
                expr = MemberExpr(expr, member)
            elif tok.type == '[':
                self.pos += 1
                if self.match(']'):
                    # Full slice: a[]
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
            else:
                break
        return expr

    def parse_primary(self):
        tok = self.peek()
        if tok.type == 'INT_LIT':
            self.pos += 1
            return LiteralExpr('int', tok.value)
        if tok.type == 'CHAR_LIT':
            self.pos += 1
            return LiteralExpr('char', tok.value)
        if tok.type == 'STRING_LIT':
            self.pos += 1
            return LiteralExpr('string', tok.value)
        if tok.type == 'TRUE':
            self.pos += 1
            return LiteralExpr('bool', True)
        if tok.type == 'FALSE':
            self.pos += 1
            return LiteralExpr('bool', False)
        if tok.type == 'NULL':
            self.pos += 1
            return LiteralExpr('null', None)
        if tok.type == '$':
            self.pos += 1
            return DollarExpr()
        if tok.type == 'IDENT':
            self.pos += 1
            # Could be arrow lambda: ident => expr ?
            # In our grammar, arrow lambda with typed params is `(int x) => x + bias`.
            # If plain `x => expr`:
            if self.peek().type == '=>':
                self.expect('=>')
                body = self.parse_assign_expr()
                return LambdaExpr([Param(False, None, tok.value)], None, body, None)
            return VarExpr(tok.value)
        if tok.type == 'ASSERT':
            self.pos += 1
            self.expect('(')
            cond = self.parse_assign_expr()
            msg = None
            if self.match(','):
                msg = self.parse_assign_expr()
            self.expect(')')
            return AssertExpr(cond, msg)
        if tok.type == '[':
            # Array literal
            self.pos += 1
            elems = []
            if not self.match(']'):
                while True:
                    elems.append(self.parse_assign_expr())
                    if self.match(','):
                        continue
                    self.expect(']')
                    break
            return ArrayLiteralExpr(elems)
        if tok.type == 'DELEGATE':
            # delegate(...) { ... } or delegate(...) => expr
            self.pos += 1
            params = []
            if self.match('('):
                if not self.match(')'):
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = self.parse_type()
                        pname = self.expect('IDENT').value
                        params.append(Param(is_ref, ptype, pname))
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
            if self.match('=>'):
                body_expr = self.parse_assign_expr()
                return LambdaExpr(params, None, body_expr, None)
            else:
                body_block = self.parse_block()
                return LambdaExpr(params, None, None, body_block)
        if tok.type == '(':
            # Could be:
            # 1. Lambda: (int x) => expr or (x) => expr or () => expr
            # 2. Parenthesized expression: (expr)
            # Let's inspect ahead
            is_lambda = False
            saved = self.pos
            try:
                self.pos += 1 # skip '('
                # try to parse params until ')'
                if not self.match(')'):
                    while True:
                        self.match('REF')
                        if self.is_type_start(self.peek()):
                            self.parse_type()
                        self.expect('IDENT')
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                if self.peek().type in ('=>', '{'):
                    is_lambda = True
            except Exception:
                pass
            finally:
                self.pos = saved

            if is_lambda:
                self.expect('(')
                params = []
                if not self.match(')'):
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = None
                        if self.is_type_start(self.peek()):
                            ptype = self.parse_type()
                        pname = self.expect('IDENT').value
                        params.append(Param(is_ref, ptype, pname))
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                if self.match('=>'):
                    body_expr = self.parse_assign_expr()
                    return LambdaExpr(params, None, body_expr, None)
                else:
                    body_block = self.parse_block()
                    return LambdaExpr(params, None, None, body_block)
            else:
                self.expect('(')
                expr = self.parse_expression()
                self.expect(')')
                return expr

        raise SyntaxError(f"Unexpected token {tok.type} ({tok.value!r}) at pos {tok.pos}")
