from lexer import Token
import ast_nodes as ast
import d_types as types

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def match(self, *expected_types):
        tok = self.peek()
        if tok.type in expected_types:
            self.pos += 1
            return tok
        return None

    def expect(self, expected_type):
        tok = self.peek()
        if tok.type == expected_type:
            self.pos += 1
            return tok
        raise SyntaxError(f"Expected {expected_type}, got {tok.type} ({repr(tok.value)}) at pos {tok.pos}")

    def parse_program(self):
        # Optional module declaration: module ident;
        if self.match('MODULE'):
            # identifier or identifier.identifier...
            self.expect('IDENT')
            while self.match('.'):
                self.expect('IDENT')
            self.expect(';')

        declarations = []
        while self.peek().type != 'EOF':
            decl = self.parse_top_level_decl()
            if isinstance(decl, list):
                declarations.extend(decl)
            elif decl is not None:
                declarations.append(decl)
        return ast.Program(declarations)

    def parse_type(self):
        # basic type or auto
        tok = self.peek()
        if tok.type in ('INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'):
            self.pos += 1
            base = types.BasicType(tok.value)
        elif tok.type == 'IDENT':
            # Could be user type or alias, or size_t if not keyword
            self.pos += 1
            base = types.BasicType(tok.value)
        else:
            return None

        # Check for delegate: e.g. int delegate(int)
        if self.match('DELEGATE'):
            self.expect('(')
            param_types = []
            if not self.match(')'):
                while True:
                    # check for ref parameter in delegate
                    is_ref = bool(self.match('REF'))
                    ptype = self.parse_type()
                    if ptype is None:
                        raise SyntaxError(f"Expected parameter type in delegate at {self.peek().pos}")
                    # optional parameter name
                    if self.peek().type == 'IDENT':
                        self.pos += 1
                    param_types.append((ptype, is_ref))
                    if self.match(','):
                        continue
                    self.expect(')')
                    break
            base = types.DelegateType(base, param_types)

        # Check for array suffixes: [], [N]
        while self.peek().type == '[':
            # Check if this is array type or something else.
            # In a type context, [ ] is dynamic array, [ INT ] is static array.
            # But wait: if next token after '[' is ']', it's dynamic array.
            # If next is integer literal and then ']', it's static array.
            if self.peek(1).type == ']':
                self.pos += 2
                base = types.DynamicArrayType(base)
            elif self.peek(1).type == 'INT_LITERAL' and self.peek(2).type == ']':
                size = self.peek(1).value
                self.pos += 3
                base = types.StaticArrayType(base, size)
            else:
                break
        return base

    def parse_top_level_decl(self):
        # A function or global variable
        # Lookahead to see if it's a function or variable.
        start_pos = self.pos
        t = self.parse_type()
        if t is None:
            raise SyntaxError(f"Unexpected token in top level declaration: {self.peek()}")

        name_tok = self.expect('IDENT')
        name = name_tok.value

        if self.peek().type == '(':
            # Function declaration!
            self.expect('(')
            params = []
            if not self.match(')'):
                while True:
                    is_ref = bool(self.match('REF'))
                    ptype = self.parse_type()
                    pname = self.expect('IDENT').value
                    params.append(ast.Param(ptype, pname, is_ref))
                    if self.match(','):
                        continue
                    self.expect(')')
                    break
            body = self.parse_block()
            return ast.FuncDecl(t, name, params, body)
        else:
            # Variable declaration (can have multiple: int a = 1, b = 2;)
            decls = []
            init_expr = None
            if self.match('='):
                init_expr = self.parse_expression()
            decls.append(ast.VarDecl(t, name, init_expr))
            while self.match(','):
                next_name = self.expect('IDENT').value
                next_init = None
                if self.match('='):
                    next_init = self.parse_expression()
                decls.append(ast.VarDecl(t, next_name, next_init))
            self.expect(';')
            return decls

    def parse_statement(self):
        tok = self.peek()

        if tok.type == '{':
            return self.parse_block()

        if tok.type == 'IF':
            self.pos += 1
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            then_branch = self.parse_statement()
            else_branch = None
            if self.match('ELSE'):
                else_branch = self.parse_statement()
            return ast.IfStmt(cond, then_branch, else_branch)

        if tok.type == 'WHILE':
            self.pos += 1
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            body = self.parse_statement()
            return ast.WhileStmt(cond, body)

        if tok.type == 'DO':
            self.pos += 1
            body = self.parse_statement()
            self.expect('WHILE')
            self.expect('(')
            cond = self.parse_expression()
            self.expect(')')
            self.expect(';')
            return ast.DoWhileStmt(body, cond)

        if tok.type == 'FOR':
            self.pos += 1
            self.expect('(')
            # init: can be empty, var decl, or expr
            init = None
            if not self.match(';'):
                # Check if it's a var decl
                saved = self.pos
                t = self.parse_type()
                if t is not None and self.peek().type == 'IDENT':
                    name = self.expect('IDENT').value
                    init_expr = None
                    if self.match('='):
                        init_expr = self.parse_expression()
                    # could be comma separated
                    decls = [ast.VarDecl(t, name, init_expr)]
                    while self.match(','):
                        n = self.expect('IDENT').value
                        ie = None
                        if self.match('='):
                            ie = self.parse_expression()
                        decls.append(ast.VarDecl(t, n, ie))
                    self.expect(';')
                    init = decls
                else:
                    self.pos = saved
                    init = self.parse_expression()
                    self.expect(';')
            cond = None
            if not self.match(';'):
                cond = self.parse_expression()
                self.expect(';')
            post = None
            if not self.match(')'):
                post = self.parse_expression()
                self.expect(')')
            body = self.parse_statement()
            return ast.ForStmt(init, cond, post, body)

        if tok.type in ('FOREACH', 'FOREACH_REVERSE'):
            is_reverse = (tok.type == 'FOREACH_REVERSE')
            self.pos += 1
            self.expect('(')
            # foreach ( [ref] [type] var [, [ref] [type] var] ; aggregate_or_range )
            vars_list = []
            while True:
                is_ref = bool(self.match('REF'))
                saved = self.pos
                t = self.parse_type()
                if t is not None and self.peek().type == 'IDENT':
                    vname = self.expect('IDENT').value
                elif t is not None and self.peek().type in (';', ','):
                    # In D: `foreach (i; ...)` - here `i` was parsed as BasicType('i')!
                    # If it was an identifier parsed as type, treat it as inferred type with name = t.name
                    if isinstance(t, types.BasicType) and t.name not in ('int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto'):
                        vname = t.name
                        t = types.BasicType('auto')
                    else:
                        raise SyntaxError(f"Unexpected token in foreach variable: {self.peek()}")
                else:
                    self.pos = saved
                    vname = self.expect('IDENT').value
                    t = types.BasicType('auto')
                vars_list.append((t, vname, is_ref))
                if self.match(','):
                    continue
                self.expect(';')
                break

            # Now aggregate or range: expr .. expr OR expr
            first_expr = self.parse_expression()
            if self.match('..'):
                second_expr = self.parse_expression()
                self.expect(')')
                body = self.parse_statement()
                if len(vars_list) != 1:
                    raise SyntaxError("Foreach range only supports 1 variable")
                return ast.ForeachRangeStmt(is_reverse, vars_list[0], first_expr, second_expr, body)
            else:
                self.expect(')')
                body = self.parse_statement()
                return ast.ForeachStmt(is_reverse, vars_list, first_expr, body)

        if tok.type == 'BREAK':
            self.pos += 1
            self.expect(';')
            return ast.BreakStmt()

        if tok.type == 'CONTINUE':
            self.pos += 1
            self.expect(';')
            return ast.ContinueStmt()

        if tok.type == 'RETURN':
            self.pos += 1
            expr = None
            if not self.match(';'):
                expr = self.parse_expression()
                self.expect(';')
            return ast.ReturnStmt(expr)

        if tok.type == 'SCOPE':
            self.pos += 1
            self.expect('(')
            self.expect('EXIT') # We only handle scope(exit) per instruction
            self.expect(')')
            stmt = self.parse_statement()
            return ast.ScopeExitStmt(stmt)

        if tok.type == 'ASSERT':
            self.pos += 1
            self.expect('(')
            expr = self.parse_expression()
            if self.match(','): # optional assert message
                self.parse_expression()
            self.expect(')')
            self.expect(';')
            return ast.AssertStmt(expr)

        if self.match(';'):
            return ast.BlockStmt([]) # Empty statement

        # Could be local variable declaration, nested function declaration, or expression statement
        # Check if it starts with a type
        saved = self.pos
        t = self.parse_type()
        if t is not None and self.peek().type == 'IDENT':
            # Check if it's a nested function or variable decl
            name = self.expect('IDENT').value
            if self.peek().type == '(':
                # Nested function!
                self.expect('(')
                params = []
                if not self.match(')'):
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = self.parse_type()
                        pname = self.expect('IDENT').value
                        params.append(ast.Param(ptype, pname, is_ref))
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                body = self.parse_block()
                return ast.FuncDecl(t, name, params, body)
            else:
                # Local variable declaration
                decls = []
                init_expr = None
                if self.match('='):
                    init_expr = self.parse_expression()
                decls.append(ast.VarDecl(t, name, init_expr))
                while self.match(','):
                    n = self.expect('IDENT').value
                    ie = None
                    if self.match('='):
                        ie = self.parse_expression()
                    decls.append(ast.VarDecl(t, n, ie))
                self.expect(';')
                if len(decls) == 1:
                    return decls[0]
                return ast.BlockStmt(decls)

        # Otherwise it's an expression statement
        self.pos = saved
        expr = self.parse_expression()
        self.expect(';')
        return ast.ExprStmt(expr)

    def parse_block(self):
        self.expect('{')
        stmts = []
        while self.peek().type != '}' and self.peek().type != 'EOF':
            s = self.parse_statement()
            stmts.append(s)
        self.expect('}')
        return ast.BlockStmt(stmts)

    # Expression parsing with Pratt or precedence climbing
    def parse_expression(self):
        return self.parse_assignment()

    def parse_assignment(self):
        left = self.parse_ternary()
        tok = self.peek()
        if tok.type in ('=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>='):
            op = tok.type
            self.pos += 1
            right = self.parse_assignment()
            return ast.AssignExpr(op, left, right)
        return left

    def parse_ternary(self):
        cond = self.parse_logical_or()
        if self.match('?'):
            then_expr = self.parse_expression()
            self.expect(':')
            else_expr = self.parse_ternary()
            return ast.TernaryExpr(cond, then_expr, else_expr)
        return cond

    def parse_logical_or(self):
        expr = self.parse_logical_and()
        while self.match('||'):
            right = self.parse_logical_and()
            expr = ast.BinaryExpr('||', expr, right)
        return expr

    def parse_logical_and(self):
        expr = self.parse_bitwise_or()
        while self.match('&&'):
            right = self.parse_bitwise_or()
            expr = ast.BinaryExpr('&&', expr, right)
        return expr

    def parse_bitwise_or(self):
        expr = self.parse_bitwise_xor()
        while self.match('|'):
            right = self.parse_bitwise_xor()
            expr = ast.BinaryExpr('|', expr, right)
        return expr

    def parse_bitwise_xor(self):
        expr = self.parse_bitwise_and()
        while self.match('^'):
            right = self.parse_bitwise_and()
            expr = ast.BinaryExpr('^', expr, right)
        return expr

    def parse_bitwise_and(self):
        expr = self.parse_equality()
        while self.match('&'):
            right = self.parse_equality()
            expr = ast.BinaryExpr('&', expr, right)
        return expr

    def parse_equality(self):
        expr = self.parse_relational()
        while True:
            tok = self.peek()
            if tok.type in ('==', '!='):
                self.pos += 1
                right = self.parse_relational()
                expr = ast.BinaryExpr(tok.type, expr, right)
            else:
                break
        return expr

    def parse_relational(self):
        expr = self.parse_shift()
        while True:
            tok = self.peek()
            if tok.type in ('<', '<=', '>', '>='):
                self.pos += 1
                right = self.parse_shift()
                expr = ast.BinaryExpr(tok.type, expr, right)
            else:
                break
        return expr

    def parse_shift(self):
        expr = self.parse_additive()
        while True:
            tok = self.peek()
            if tok.type in ('<<', '>>', '>>>'):
                self.pos += 1
                right = self.parse_additive()
                expr = ast.BinaryExpr(tok.type, expr, right)
            else:
                break
        return expr

    def parse_additive(self):
        expr = self.parse_multiplicative()
        while True:
            tok = self.peek()
            if tok.type in ('+', '-', '~'):
                self.pos += 1
                right = self.parse_multiplicative()
                expr = ast.BinaryExpr(tok.type, expr, right)
            else:
                break
        return expr

    def parse_multiplicative(self):
        expr = self.parse_unary()
        while True:
            tok = self.peek()
            if tok.type in ('*', '/', '%'):
                self.pos += 1
                right = self.parse_unary()
                expr = ast.BinaryExpr(tok.type, expr, right)
            else:
                break
        return expr

    def parse_unary(self):
        tok = self.peek()
        if tok.type in ('+', '-', '!', '~'):
            self.pos += 1
            operand = self.parse_unary()
            return ast.UnaryExpr(tok.type, operand)
        if tok.type in ('++', '--'):
            self.pos += 1
            operand = self.parse_unary()
            return ast.PrefixUpdateExpr(tok.type, operand)
        if tok.type == 'CAST':
            self.pos += 1
            self.expect('(')
            target_type = self.parse_type()
            self.expect(')')
            operand = self.parse_unary()
            return ast.CastExpr(target_type, operand)
        return self.parse_postfix()

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            tok = self.peek()
            if tok.type == '(':
                # Function call
                self.pos += 1
                args = []
                if not self.match(')'):
                    while True:
                        args.append(self.parse_expression())
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                expr = ast.CallExpr(expr, args)
            elif tok.type == '[':
                self.pos += 1
                if self.match(']'):
                    # a[]
                    expr = ast.SliceExpr(expr, None, None)
                else:
                    first = self.parse_expression()
                    if self.match('..'):
                        second = self.parse_expression()
                        self.expect(']')
                        expr = ast.SliceExpr(expr, first, second)
                    else:
                        self.expect(']')
                        expr = ast.IndexExpr(expr, first)
            elif tok.type == '.':
                self.pos += 1
                member = self.expect('IDENT').value
                expr = ast.MemberExpr(expr, member)
            elif tok.type in ('++', '--'):
                self.pos += 1
                expr = ast.PostfixUpdateExpr(tok.type, expr)
            else:
                break
        return expr

    def parse_primary(self):
        tok = self.peek()

        if tok.type == 'INT_LITERAL':
            self.pos += 1
            return ast.IntLiteral(tok.value)
        if tok.type == 'STRING_LITERAL':
            self.pos += 1
            return ast.StringLiteral(tok.value)
        if tok.type == 'CHAR_LITERAL':
            self.pos += 1
            return ast.CharLiteral(tok.value)
        if tok.type == 'TRUE':
            self.pos += 1
            return ast.BoolLiteral(True)
        if tok.type == 'FALSE':
            self.pos += 1
            return ast.BoolLiteral(False)
        if tok.type == 'NULL':
            self.pos += 1
            return ast.NullLiteral()
        if tok.type == '$':
            self.pos += 1
            return ast.DollarExpr()
        if tok.type == 'IDENT':
            self.pos += 1
            return ast.VarExpr(tok.value)

        # Array literal: [ ... ]
        if tok.type == '[':
            self.pos += 1
            elements = []
            if not self.match(']'):
                while True:
                    elements.append(self.parse_expression())
                    if self.match(','):
                        # trailing comma allowed in D
                        if self.match(']'):
                            break
                        continue
                    self.expect(']')
                    break
            return ast.ArrayLiteral(elements)

        # Block delegate: delegate [type] ( params ) { ... } or delegate { ... }
        if tok.type == 'DELEGATE':
            self.pos += 1
            ret_type = self.parse_type() # optional
            params = []
            if self.match('('):
                if not self.match(')'):
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = self.parse_type()
                        pname = self.expect('IDENT').value
                        params.append(ast.Param(ptype, pname, is_ref))
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
            body = self.parse_block()
            return ast.LambdaExpr(params, body, ret_type)

        # Lambda with block: { ... } - in D, { statements } can be a delegate literal!
        # E.g.: dg = { return x + 1; };
        if tok.type == '{':
            # Delegate literal with no arguments: () { ... }
            body = self.parse_block()
            return ast.LambdaExpr([], body, None)

        # Parentheses: ( expr ) or lambda ( params ) => expr
        if tok.type == '(':
            # Check if this is a lambda like (int x) => ... or (int x, int y) => ...
            saved = self.pos
            try:
                self.pos += 1
                params = []
                if not self.match(')'):
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = self.parse_type()
                        pname = self.expect('IDENT').value
                        params.append(ast.Param(ptype, pname, is_ref))
                        if self.match(','):
                            continue
                        self.expect(')')
                        break
                if self.peek().type == '=>':
                    self.expect('=>')
                    body = self.parse_expression()
                    return ast.LambdaExpr(params, body)
            except Exception:
                pass
            # If not lambda, rewind and parse parenthesized expr
            self.pos = saved
            self.expect('(')
            expr = self.parse_expression()
            self.expect(')')
            return expr

        raise SyntaxError(f"Unexpected token in primary expression: {tok}")
