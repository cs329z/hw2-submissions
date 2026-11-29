try:
    from .lexer import Token, LexerError
    from . import ast_nodes as ast
except ImportError:
    from lexer import Token, LexerError
    import ast_nodes as ast

class ParseError(Exception):
    pass

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def cur(self):
        return self.tokens[self.pos]

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def match(self, *types):
        if self.cur().type in types:
            t = self.cur()
            self.pos += 1
            return t
        return None

    def expect(self, type_):
        t = self.match(type_)
        if not t:
            cur = self.cur()
            raise ParseError(f"Expected {type_} but got {cur.type} ('{cur.value}') at pos {cur.pos}")
        return t

    def parse_program(self):
        # Optional module declaration: module name;
        if self.cur().type == 'MODULE':
            self.pos += 1
            mod_name = self.expect('IDENT').value
            while self.match('.'):
                mod_name += '.' + self.expect('IDENT').value
            self.expect(';')

        decls = []
        while self.cur().type != 'EOF':
            decls.append(self.parse_top_level())
        return decls

    def parse_top_level(self):
        # Could be function or variable declaration
        # Let's see if it's a function or variable.
        # Both start with a type!
        saved_pos = self.pos
        try:
            return self.parse_func_decl()
        except ParseError:
            self.pos = saved_pos
            return self.parse_var_decl_statement()

    def parse_type(self):
        # Types:
        # Primitive: int, long, bool, char, string, void, size_t, auto
        # Delegate: Type 'delegate' '(' ParameterTypes ')'
        # Modifiers: type[] or type[N]
        cur = self.cur()
        base_type = None
        if cur.type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            self.pos += 1
            base_type = ast.PrimitiveType(cur.value)
        else:
            raise ParseError(f"Expected type at {cur.pos}, got {cur.type}")

        # Check for delegate or array suffixes
        # Wait, in D: `int delegate(int)` or `int[]` or `int[4]`
        # Or even `int delegate(int)[]` though not needed here.
        while True:
            if self.match('DELEGATE') or self.match('FUNCTION'):
                # delegate/function type
                self.expect('(')
                param_types = []
                while self.cur().type != ')':
                    # parameter type might have 'ref'
                    is_ref = bool(self.match('REF'))
                    p_type = self.parse_type()
                    # optional param name in delegate type: int delegate(int x)
                    if self.cur().type == 'IDENT':
                        self.pos += 1
                    param_types.append((p_type, is_ref))
                    if not self.match(','):
                        break
                self.expect(')')
                base_type = ast.DelegateType(base_type, param_types)
            elif self.match('['):
                if self.match(']'):
                    base_type = ast.DynamicArrayType(base_type)
                else:
                    # Static array size
                    sz_tok = self.cur()
                    if sz_tok.type == 'INT':
                        self.pos += 1
                        size = sz_tok.value[0]
                    else:
                        raise ParseError(f"Expected integer constant for static array size at {sz_tok.pos}")
                    self.expect(']')
                    base_type = ast.StaticArrayType(base_type, size)
            else:
                break
        return base_type

    def parse_func_decl(self):
        # type IDENT ( params ) { ... }
        ret_type = self.parse_type()
        name_tok = self.expect('IDENT')
        self.expect('(')
        params = []
        while self.cur().type != ')':
            is_ref = bool(self.match('REF'))
            p_type = self.parse_type()
            p_name = self.expect('IDENT').value
            params.append(ast.Parameter(p_name, p_type, is_ref))
            if not self.match(','):
                break
        self.expect(')')
        # Function body: { ... }
        body = self.parse_block()
        return ast.FuncDecl(ret_type, name_tok.value, params, body)

    def parse_var_decl_statement(self):
        # Type var1 [= expr], var2 [= expr];
        var_type = self.parse_type()
        decls = []
        while True:
            name = self.expect('IDENT').value
            init_expr = None
            if self.match('='):
                init_expr = self.parse_assign_expr()
            decls.append(ast.VarDecl(var_type, name, init_expr))
            if not self.match(','):
                break
        self.expect(';')
        return ast.VarDeclList(decls)

    def parse_block(self):
        self.expect('{')
        stmts = []
        while self.cur().type != '}':
            stmts.append(self.parse_statement())
        self.expect('}')
        return ast.BlockStmt(stmts)

    def parse_statement(self):
        cur = self.cur()
        if cur.type == ';':
            self.pos += 1
            return ast.EmptyStmt()
        if cur.type == '{':
            return self.parse_block()
        if cur.type == 'IF':
            return self.parse_if()
        if cur.type == 'WHILE':
            return self.parse_while()
        if cur.type == 'DO':
            return self.parse_do_while()
        if cur.type == 'FOR':
            return self.parse_for()
        if cur.type in ('FOREACH', 'FOREACH_REVERSE'):
            return self.parse_foreach()
        if cur.type == 'BREAK':
            self.pos += 1
            self.expect(';')
            return ast.BreakStmt()
        if cur.type == 'CONTINUE':
            self.pos += 1
            self.expect(';')
            return ast.ContinueStmt()
        if cur.type == 'RETURN':
            self.pos += 1
            expr = None
            if self.cur().type != ';':
                expr = self.parse_assign_expr()
            self.expect(';')
            return ast.ReturnStmt(expr)
        if cur.type == 'SCOPE':
            return self.parse_scope()

        # Check if it's a nested function or variable declaration
        # Types start with keywords: int, long, bool, char, string, void, size_t, auto
        if cur.type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            # Could be nested func or var decl
            # Let's try nested func first
            saved_pos = self.pos
            try:
                # check if there's an IDENT followed by '('
                # But careful: parse_type might consume int delegate(...)
                t = self.parse_type()
                if self.cur().type == 'IDENT' and self.peek().type == '(':
                    name = self.cur().value
                    self.pos += 1
                    self.expect('(')
                    params = []
                    while self.cur().type != ')':
                        is_ref = bool(self.match('REF'))
                        p_type = self.parse_type()
                        p_name = self.expect('IDENT').value
                        params.append(ast.Parameter(p_name, p_type, is_ref))
                        if not self.match(','):
                            break
                    self.expect(')')
                    body = self.parse_block()
                    return ast.FuncDecl(t, name, params, body)
            except ParseError:
                pass
            self.pos = saved_pos
            return self.parse_var_decl_statement()

        # Otherwise expression statement
        expr = self.parse_assign_expr()
        self.expect(';')
        return ast.ExprStmt(expr)

    def parse_if(self):
        self.expect('IF')
        self.expect('(')
        cond = self.parse_assign_expr()
        self.expect(')')
        then_stmt = self.parse_statement()
        else_stmt = None
        if self.match('ELSE'):
            else_stmt = self.parse_statement()
        return ast.IfStmt(cond, then_stmt, else_stmt)

    def parse_while(self):
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_assign_expr()
        self.expect(')')
        body = self.parse_statement()
        return ast.WhileStmt(cond, body)

    def parse_do_while(self):
        self.expect('DO')
        body = self.parse_statement()
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_assign_expr()
        self.expect(')')
        self.expect(';')
        return ast.DoWhileStmt(body, cond)

    def parse_for(self):
        self.expect('FOR')
        self.expect('(')
        # init can be empty (';'), var decl statement, or expression statement
        if self.match(';'):
            init_stmt = ast.EmptyStmt()
        elif self.cur().type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            init_stmt = self.parse_var_decl_statement()
        else:
            expr = self.parse_assign_expr()
            self.expect(';')
            init_stmt = ast.ExprStmt(expr)

        # cond
        cond = None
        if self.cur().type != ';':
            cond = self.parse_assign_expr()
        self.expect(';')

        # inc
        inc = None
        if self.cur().type != ')':
            inc = self.parse_assign_expr()
        self.expect(')')

        body = self.parse_statement()
        return ast.ForStmt(init_stmt, cond, inc, body)

    def parse_foreach(self):
        tok = self.cur()
        is_reverse = (tok.type == 'FOREACH_REVERSE')
        self.pos += 1
        self.expect('(')

        # Parse loop variables:
        # e.g., (int x; arr) or (ref int x; arr) or (x; arr) or (i, x; arr) or (i, ref x; arr)
        # Or range: (i; 0 .. 10)
        vars = []
        while True:
            is_ref = bool(self.match('REF'))
            # Could be a type then name, or just name
            # If current token is a type keyword, definitely type
            var_type = None
            if self.cur().type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T'):
                var_type = self.parse_type()
                var_name = self.expect('IDENT').value
            elif self.cur().type == 'IDENT':
                # Peek next token. If next token is IDENT, then current was a type name or something,
                # but in our subset types are keywords.
                # So current is var_name!
                var_name = self.expect('IDENT').value
            else:
                raise ParseError(f"Unexpected token in foreach variable list: {self.cur()}")
            vars.append((var_type, var_name, is_ref))
            if not self.match(','):
                break

        self.expect(';')

        # Now: could be Range `Lwr .. Upr` or Aggregate `expr`
        # Let's parse an expression
        first_expr = self.parse_assign_expr()
        if self.match('..'):
            # Range foreach! Only 1 var allowed
            upr_expr = self.parse_assign_expr()
            self.expect(')')
            body = self.parse_statement()
            if len(vars) != 1:
                raise ParseError("Foreach range statement requires exactly one loop variable")
            return ast.ForeachRangeStmt(is_reverse, vars[0], first_expr, upr_expr, body)
        else:
            self.expect(')')
            body = self.parse_statement()
            return ast.ForeachStmt(is_reverse, vars, first_expr, body)

    def parse_scope(self):
        self.expect('SCOPE')
        self.expect('(')
        kind = self.expect('EXIT')
        self.expect(')')
        stmt = self.parse_statement()
        return ast.ScopeExitStmt(stmt)

    # Expression parsing (precedence hierarchy)
    def parse_assign_expr(self):
        # We need to handle lambda with =>:
        # e.g. (int x) => x + bias
        # or x => x + bias
        # Or delegate(int x) { ... } / (int x) { ... }
        if self.cur().type == 'DELEGATE' or (self.cur().type == '(' and self.peek_is_lambda()):
            return self.parse_lambda()

        expr = self.parse_ternary_expr()
        ASSIGN_OPS = ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>=', '>>>=')
        if self.cur().type in ASSIGN_OPS:
            op = self.cur().type
            self.pos += 1
            val = self.parse_assign_expr()
            return ast.AssignExpr(op, expr, val)
        return expr

    def peek_is_lambda(self):
        # Look ahead from current '(' to see if it's a lambda: (...) => ... or (...) { ... }
        saved = self.pos
        if self.cur().type != '(':
            return False
        depth = 0
        i = self.pos
        while i < len(self.tokens):
            if self.tokens[i].type == '(':
                depth += 1
            elif self.tokens[i].type == ')':
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
        if i < len(self.tokens):
            if self.tokens[i].type in ('=>', '{'):
                return True
        return False

    def parse_lambda(self):
        # Could start with 'delegate' or '('
        ret_type = None
        if self.match('DELEGATE'):
            # optional return type? In D: delegate int(int x) { ... } or delegate(int x) { ... }
            if self.cur().type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T'):
                ret_type = self.parse_type()
        
        self.expect('(')
        params = []
        while self.cur().type != ')':
            is_ref = bool(self.match('REF'))
            # Could be typed or untyped
            if self.cur().type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T'):
                p_type = self.parse_type()
                p_name = self.expect('IDENT').value
            else:
                p_type = None
                p_name = self.expect('IDENT').value
            params.append(ast.Parameter(p_name, p_type, is_ref))
            if not self.match(','):
                break
        self.expect(')')

        if self.match('=>'):
            body = self.parse_assign_expr()
            return ast.LambdaExpr(params, body, ret_type)
        elif self.cur().type == '{':
            body = self.parse_block()
            return ast.LambdaExpr(params, body, ret_type)
        else:
            raise ParseError(f"Expected '=>' or '{{' after lambda parameters at {self.cur().pos}")

    def parse_ternary_expr(self):
        cond = self.parse_logical_or_expr()
        if self.match('?'):
            then_expr = self.parse_assign_expr()
            self.expect(':')
            else_expr = self.parse_ternary_expr()
            return ast.TernaryExpr(cond, then_expr, else_expr)
        return cond

    def parse_logical_or_expr(self):
        expr = self.parse_logical_and_expr()
        while self.cur().type == '||':
            op = self.cur().type
            self.pos += 1
            right = self.parse_logical_and_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_logical_and_expr(self):
        expr = self.parse_bitwise_or_expr()
        while self.cur().type == '&&':
            op = self.cur().type
            self.pos += 1
            right = self.parse_bitwise_or_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_bitwise_or_expr(self):
        expr = self.parse_bitwise_xor_expr()
        while self.cur().type == '|':
            op = self.cur().type
            self.pos += 1
            right = self.parse_bitwise_xor_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_bitwise_xor_expr(self):
        expr = self.parse_bitwise_and_expr()
        while self.cur().type == '^':
            op = self.cur().type
            self.pos += 1
            right = self.parse_bitwise_and_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_bitwise_and_expr(self):
        expr = self.parse_equality_expr()
        while self.cur().type == '&':
            op = self.cur().type
            self.pos += 1
            right = self.parse_equality_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_equality_expr(self):
        expr = self.parse_relational_expr()
        while self.cur().type in ('==', '!='):
            op = self.cur().type
            self.pos += 1
            right = self.parse_relational_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_relational_expr(self):
        expr = self.parse_shift_expr()
        while self.cur().type in ('<', '<=', '>', '>='):
            op = self.cur().type
            self.pos += 1
            right = self.parse_shift_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_shift_expr(self):
        expr = self.parse_add_concat_expr()
        while self.cur().type in ('<<', '>>', '>>>'):
            op = self.cur().type
            self.pos += 1
            right = self.parse_add_concat_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_add_concat_expr(self):
        expr = self.parse_mul_expr()
        while self.cur().type in ('+', '-', '~'):
            op = self.cur().type
            self.pos += 1
            right = self.parse_mul_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_mul_expr(self):
        expr = self.parse_unary_expr()
        while self.cur().type in ('*', '/', '%'):
            op = self.cur().type
            self.pos += 1
            right = self.parse_unary_expr()
            expr = ast.BinaryExpr(op, expr, right)
        return expr

    def parse_unary_expr(self):
        # ++, --, +, -, ~, !, cast(type)
        cur = self.cur()
        if cur.type in ('++', '--', '+', '-', '~', '!'):
            op = cur.type
            self.pos += 1
            sub = self.parse_unary_expr()
            return ast.UnaryExpr(op, sub)
        if cur.type == 'CAST':
            self.pos += 1
            self.expect('(')
            target_type = self.parse_type()
            self.expect(')')
            sub = self.parse_unary_expr()
            return ast.CastExpr(target_type, sub)
        return self.parse_postfix_expr()

    def parse_postfix_expr(self):
        expr = self.parse_primary_expr()
        while True:
            cur = self.cur()
            if cur.type in ('++', '--'):
                op = cur.type
                self.pos += 1
                expr = ast.PostfixExpr(op, expr)
            elif cur.type == '(':
                # Function call
                self.pos += 1
                args = []
                while self.cur().type != ')':
                    args.append(self.parse_assign_expr())
                    if not self.match(','):
                        break
                self.expect(')')
                expr = ast.CallExpr(expr, args)
            elif cur.type == '[':
                # Indexing or slicing: a[i], a[], a[lo..hi]
                self.pos += 1
                if self.match(']'):
                    # a[]: whole slice
                    expr = ast.SliceExpr(expr, None, None)
                else:
                    first = self.parse_assign_expr()
                    if self.match('..'):
                        upr = self.parse_assign_expr()
                        self.expect(']')
                        expr = ast.SliceExpr(expr, first, upr)
                    else:
                        self.expect(']')
                        expr = ast.IndexExpr(expr, first)
            elif cur.type == '.':
                self.pos += 1
                member = self.expect('IDENT').value
                expr = ast.MemberExpr(expr, member)
            else:
                break
        return expr

    def parse_primary_expr(self):
        cur = self.cur()
        if cur.type == 'INT':
            self.pos += 1
            return ast.IntLiteral(cur.value[0], cur.value[1])
        if cur.type == 'CHAR':
            self.pos += 1
            return ast.CharLiteral(cur.value)
        if cur.type == 'STRING':
            self.pos += 1
            return ast.StringLiteral(cur.value)
        if cur.type == 'TRUE':
            self.pos += 1
            return ast.BoolLiteral(True)
        if cur.type == 'FALSE':
            self.pos += 1
            return ast.BoolLiteral(False)
        if cur.type == 'NULL':
            self.pos += 1
            return ast.NullLiteral()
        if cur.type == '$':
            self.pos += 1
            return ast.DollarExpr()
        if cur.type == 'IDENT':
            self.pos += 1
            return ast.IdentExpr(cur.value)
        if cur.type == 'ASSERT':
            self.pos += 1
            self.expect('(')
            cond = self.parse_assign_expr()
            msg = None
            if self.match(','):
                msg = self.parse_assign_expr()
            self.expect(')')
            return ast.AssertExpr(cond, msg)
        if cur.type == '[':
            # Array literal: [e1, e2, ...] or []
            self.pos += 1
            elements = []
            while self.cur().type != ']':
                elements.append(self.parse_assign_expr())
                if not self.match(','):
                    break
            self.expect(']')
            return ast.ArrayLiteralExpr(elements)
        if cur.type == '(':
            self.pos += 1
            expr = self.parse_assign_expr()
            self.expect(')')
            return expr

        raise ParseError(f"Unexpected token in primary expression: {cur.type} ('{cur.value}') at pos {cur.pos}")
