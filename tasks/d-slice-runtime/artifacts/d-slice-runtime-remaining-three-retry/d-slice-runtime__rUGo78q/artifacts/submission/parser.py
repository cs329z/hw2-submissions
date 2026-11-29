from lexer import lex, Token
from ast_nodes import *

TYPE_KEYWORDS = {'int', 'long', 'bool', 'char', 'string', 'void', 'size_t', 'auto'}

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self):
        tok = self.current()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def match(self, *types):
        if self.current().type in types:
            return self.advance()
        return None

    def consume(self, expected_type, msg=None):
        tok = self.current()
        if tok.type != expected_type:
            raise SyntaxError(msg or f"Expected {expected_type}, got {tok.type} at line {tok.line}")
        return self.advance()

    def parse_program(self):
        module_name = None
        if self.match('MODULE'):
            parts = [self.consume('IDENT').val]
            while self.match('.'):
                parts.append(self.consume('IDENT').val)
            self.consume(';')
            module_name = '.'.join(parts)

        declarations = []
        while self.current().type != 'EOF':
            decl = self.parse_top_level_decl()
            declarations.append(decl)
        return Program(module_name, declarations)

    def is_type_start(self, tok=None):
        if tok is None:
            tok = self.current()
        return tok.type in {
            'INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'
        }

    def parse_type(self):
        tok = self.current()
        if not self.is_type_start(tok):
            raise SyntaxError(f"Expected type, got {tok.type} at line {tok.line}")
        base_name = self.advance().val

        # Check delegate / function type: e.g. int delegate(int)
        if self.match('DELEGATE', 'FUNCTION'):
            self.consume('(')
            param_types = []
            if self.current().type != ')':
                while True:
                    if self.match('REF'):
                        pass
                    param_types.append(self.parse_type())
                    if not self.match(','):
                        break
            self.consume(')')
            return Type(base_name, is_delegate=True, return_type=Type(base_name), param_types=param_types)

        # Array suffixes: [] or [N]
        is_array = False
        array_len = None
        while self.match('['):
            is_array = True
            if self.match(']'):
                array_len = None
            else:
                array_len_tok = self.consume('INT_LIT')
                array_len = array_len_tok.val
                self.consume(']')
        return Type(base_name, is_array=is_array, array_len=array_len)

    def parse_top_level_decl(self):
        return self.parse_decl_or_func()

    def parse_decl_or_func(self):
        t = self.parse_type()
        name = self.consume('IDENT').val

        # C-style array syntax support: e.g. int a[3];
        if not t.is_array and self.match('['):
            if self.match(']'):
                t = Type(t.name, is_array=True, array_len=None)
            else:
                array_len_tok = self.consume('INT_LIT')
                self.consume(']')
                t = Type(t.name, is_array=True, array_len=array_len_tok.val)

        if self.match('('):
            # Function declaration
            params = self.parse_param_list()
            self.consume(')')
            body = self.parse_block_stmt()
            return FuncDeclStmt(name, t, params, body)
        else:
            # Variable declaration
            decls = []
            init_expr = None
            if self.match('='):
                init_expr = self.parse_assign_expr()
            decls.append((t, name, init_expr))

            while self.match(','):
                name2 = self.consume('IDENT').val
                init_expr2 = None
                if self.match('='):
                    init_expr2 = self.parse_assign_expr()
                decls.append((t, name2, init_expr2))
            self.consume(';')
            return VarDeclStmt(decls)

    def parse_param_list(self):
        params = []
        if self.current().type == ')':
            return params
        while True:
            is_ref = bool(self.match('REF'))
            ptype = self.parse_type()
            pname = self.consume('IDENT').val
            params.append((ptype, pname, is_ref))
            if not self.match(','):
                break
        return params

    def parse_statement(self):
        tok = self.current()

        if tok.type == ';':
            self.advance()
            return EmptyStmt()

        if tok.type == '{':
            return self.parse_block_stmt()

        if tok.type == 'SCOPE':
            self.advance()
            self.consume('(')
            self.consume('EXIT')
            self.consume(')')
            stmt = self.parse_statement()
            return ScopeExitStmt(stmt)

        if tok.type == 'IF':
            self.advance()
            self.consume('(')
            cond = self.parse_expression()
            self.consume(')')
            then_stmt = self.parse_statement()
            else_stmt = None
            if self.match('ELSE'):
                else_stmt = self.parse_statement()
            return IfStmt(cond, then_stmt, else_stmt)

        if tok.type == 'WHILE':
            self.advance()
            self.consume('(')
            cond = self.parse_expression()
            self.consume(')')
            body = self.parse_statement()
            return WhileStmt(cond, body)

        if tok.type == 'DO':
            self.advance()
            body = self.parse_statement()
            self.consume('WHILE')
            self.consume('(')
            cond = self.parse_expression()
            self.consume(')')
            self.consume(';')
            return DoWhileStmt(body, cond)

        if tok.type == 'FOR':
            self.advance()
            self.consume('(')
            # init
            if self.match(';'):
                init = None
            elif self.is_type_start():
                init = self.parse_decl_or_func()
            else:
                init_expr = self.parse_expression()
                self.consume(';')
                init = ExprStmt(init_expr)
            # cond
            if self.current().type == ';':
                cond = None
            else:
                cond = self.parse_expression()
            self.consume(';')
            # step
            if self.current().type == ')':
                step = None
            else:
                step = self.parse_expression()
            self.consume(')')
            body = self.parse_statement()
            return ForStmt(init, cond, step, body)

        if tok.type in ('FOREACH', 'FOREACH_REVERSE'):
            is_reverse = (tok.type == 'FOREACH_REVERSE')
            self.advance()
            self.consume('(')
            loop_vars = []
            # Parse first loop var
            is_ref1 = bool(self.match('REF'))
            type1 = self.parse_type() if self.is_type_start() else None
            if not is_ref1 and self.match('REF'):
                is_ref1 = True
            name1 = self.consume('IDENT').val
            loop_vars.append((type1, name1, is_ref1))

            if self.match(','):
                is_ref2 = bool(self.match('REF'))
                type2 = self.parse_type() if self.is_type_start() else None
                if not is_ref2 and self.match('REF'):
                    is_ref2 = True
                name2 = self.consume('IDENT').val
                loop_vars.append((type2, name2, is_ref2))

            self.consume(';')
            e1 = self.parse_assign_expr()
            if self.match('..'):
                e2 = self.parse_assign_expr()
                is_range = True
                aggregate = (e1, e2)
            else:
                is_range = False
                aggregate = e1
            self.consume(')')
            body = self.parse_statement()
            return ForeachStmt(is_reverse, loop_vars, aggregate, is_range, body)

        if tok.type == 'RETURN':
            self.advance()
            if self.current().type == ';':
                expr = None
            else:
                expr = self.parse_expression()
            self.consume(';')
            return ReturnStmt(expr)

        if tok.type == 'BREAK':
            self.advance()
            self.consume(';')
            return BreakStmt()

        if tok.type == 'CONTINUE':
            self.advance()
            self.consume(';')
            return ContinueStmt()

        if tok.type == 'ASSERT':
            self.advance()
            self.consume('(')
            cond = self.parse_assign_expr()
            msg = None
            if self.match(','):
                msg = self.parse_assign_expr()
            self.consume(')')
            self.consume(';')
            return AssertStmt(cond, msg)

        # Check if it's a declaration: starts with type keyword
        if self.is_type_start(tok):
            return self.parse_decl_or_func()

        # Expression statement
        expr = self.parse_expression()
        self.consume(';')
        return ExprStmt(expr)

    def parse_block_stmt(self):
        self.consume('{')
        stmts = []
        while self.current().type not in ('}', 'EOF'):
            stmts.append(self.parse_statement())
        self.consume('}')
        return BlockStmt(stmts)

    # Expression parsing with precedence climbing
    def parse_expression(self):
        expr = self.parse_assign_expr()
        if self.match(','):
            exprs = [expr]
            while True:
                exprs.append(self.parse_assign_expr())
                if not self.match(','):
                    break
            res = exprs[0]
            for next_expr in exprs[1:]:
                res = BinaryExpr(',', res, next_expr)
            return res
        return expr

    ASSIGN_OPS = {
        '=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>='
    }

    def parse_assign_expr(self):
        left = self.parse_ternary_expr()
        if self.current().type in self.ASSIGN_OPS:
            op = self.advance().type
            right = self.parse_assign_expr()
            return AssignExpr(op, left, right)
        return left

    def parse_ternary_expr(self):
        cond = self.parse_logical_or_expr()
        if self.match('?'):
            then_expr = self.parse_expression()
            self.consume(':')
            else_expr = self.parse_ternary_expr()
            return TernaryExpr(cond, then_expr, else_expr)
        return cond

    def parse_logical_or_expr(self):
        left = self.parse_logical_and_expr()
        while self.match('||'):
            right = self.parse_logical_and_expr()
            left = BinaryExpr('||', left, right)
        return left

    def parse_logical_and_expr(self):
        left = self.parse_bitwise_or_expr()
        while self.match('&&'):
            right = self.parse_bitwise_or_expr()
            left = BinaryExpr('&&', left, right)
        return left

    def parse_bitwise_or_expr(self):
        left = self.parse_bitwise_xor_expr()
        while self.match('|'):
            right = self.parse_bitwise_xor_expr()
            left = BinaryExpr('|', left, right)
        return left

    def parse_bitwise_xor_expr(self):
        left = self.parse_bitwise_and_expr()
        while self.match('^'):
            right = self.parse_bitwise_and_expr()
            left = BinaryExpr('^', left, right)
        return left

    def parse_bitwise_and_expr(self):
        left = self.parse_equality_expr()
        while self.match('&'):
            right = self.parse_equality_expr()
            left = BinaryExpr('&', left, right)
        return left

    def parse_equality_expr(self):
        left = self.parse_relational_expr()
        while True:
            if self.match('=='):
                right = self.parse_relational_expr()
                left = BinaryExpr('==', left, right)
            elif self.match('!='):
                right = self.parse_relational_expr()
                left = BinaryExpr('!=', left, right)
            elif self.match('IS'):
                right = self.parse_relational_expr()
                left = BinaryExpr('is', left, right)
            elif self.current().type == '!' and self.peek(1).type == 'IS':
                self.advance()
                self.advance()
                right = self.parse_relational_expr()
                left = BinaryExpr('!is', left, right)
            else:
                break
        return left

    def parse_relational_expr(self):
        left = self.parse_shift_expr()
        while True:
            if self.match('<='):
                right = self.parse_shift_expr()
                left = BinaryExpr('<=', left, right)
            elif self.match('>='):
                right = self.parse_shift_expr()
                left = BinaryExpr('>=', left, right)
            elif self.match('<'):
                right = self.parse_shift_expr()
                left = BinaryExpr('<', left, right)
            elif self.match('>'):
                right = self.parse_shift_expr()
                left = BinaryExpr('>', left, right)
            else:
                break
        return left

    def parse_shift_expr(self):
        left = self.parse_add_expr()
        while True:
            if self.match('<<'):
                right = self.parse_add_expr()
                left = BinaryExpr('<<', left, right)
            elif self.match('>>'):
                right = self.parse_add_expr()
                left = BinaryExpr('>>', left, right)
            else:
                break
        return left

    def parse_add_expr(self):
        left = self.parse_mul_expr()
        while True:
            if self.match('+'):
                right = self.parse_mul_expr()
                left = BinaryExpr('+', left, right)
            elif self.match('-'):
                right = self.parse_mul_expr()
                left = BinaryExpr('-', left, right)
            elif self.match('~'):
                right = self.parse_mul_expr()
                left = BinaryExpr('~', left, right)
            else:
                break
        return left

    def parse_mul_expr(self):
        left = self.parse_unary_expr()
        while True:
            if self.match('*'):
                right = self.parse_unary_expr()
                left = BinaryExpr('*', left, right)
            elif self.match('/'):
                right = self.parse_unary_expr()
                left = BinaryExpr('/', left, right)
            elif self.match('%'):
                right = self.parse_unary_expr()
                left = BinaryExpr('%', left, right)
            else:
                break
        return left

    def parse_unary_expr(self):
        tok = self.current()
        if tok.type == '++':
            self.advance()
            expr = self.parse_unary_expr()
            return PrefixUpdateExpr('++', expr)
        if tok.type == '--':
            self.advance()
            expr = self.parse_unary_expr()
            return PrefixUpdateExpr('--', expr)
        if tok.type in ('+', '-', '!', '~', '&'):
            op = self.advance().type
            expr = self.parse_unary_expr()
            return UnaryExpr(op, expr)
        if tok.type == 'CAST':
            self.advance()
            self.consume('(')
            target_type = self.parse_type()
            self.consume(')')
            expr = self.parse_unary_expr()
            return CastExpr(target_type, expr)
        return self.parse_postfix_expr()

    def parse_postfix_expr(self):
        expr = self.parse_primary_expr()
        while True:
            if self.match('++'):
                expr = PostfixUpdateExpr('++', expr)
            elif self.match('--'):
                expr = PostfixUpdateExpr('--', expr)
            elif self.match('.'):
                member = self.consume('IDENT').val
                expr = MemberExpr(expr, member)
            elif self.match('('):
                args = []
                if self.current().type != ')':
                    while True:
                        args.append(self.parse_assign_expr())
                        if not self.match(','):
                            break
                self.consume(')')
                expr = CallExpr(expr, args)
            elif self.match('['):
                if self.match(']'):
                    expr = SliceExpr(expr, lo=None, hi=None)
                else:
                    lo = self.parse_assign_expr()
                    if self.match('..'):
                        hi = self.parse_assign_expr()
                        self.consume(']')
                        expr = SliceExpr(expr, lo=lo, hi=hi)
                    else:
                        self.consume(']')
                        expr = IndexExpr(expr, index=lo)
            else:
                break
        return expr

    def parse_primary_expr(self):
        tok = self.current()

        if tok.type == 'INT_LIT':
            self.advance()
            return IntLit(tok.val)

        if tok.type == 'CHAR_LIT':
            self.advance()
            return CharLit(tok.val)

        if tok.type == 'STRING_LIT':
            self.advance()
            return StringLit(tok.val)

        if tok.type == 'TRUE':
            self.advance()
            return BoolLit(True)

        if tok.type == 'FALSE':
            self.advance()
            return BoolLit(False)

        if tok.type == 'NULL':
            self.advance()
            return NullLit()

        if tok.type == '$':
            self.advance()
            return DollarExpr()

        if tok.type == 'ASSERT':
            self.advance()
            self.consume('(')
            cond = self.parse_assign_expr()
            msg = None
            if self.match(','):
                msg = self.parse_assign_expr()
            self.consume(')')
            return AssertExpr(cond, msg)

        # Single untyped lambda: x => expr
        if tok.type == 'IDENT' and self.peek(1).type == '=>':
            name = self.advance().val
            self.consume('=>')
            body = self.parse_assign_expr()
            return LambdaExpr([(None, name, False)], body)

        if tok.type == 'IDENT':
            self.advance()
            return VarExpr(tok.val)

        if tok.type == '[':
            self.advance()
            elements = []
            if self.current().type != ']':
                while True:
                    elements.append(self.parse_assign_expr())
                    if not self.match(','):
                        break
            self.consume(']')
            return ArrayLit(elements)

        if tok.type in ('DELEGATE', 'FUNCTION'):
            self.advance()
            ret_type = None
            if self.is_type_start():
                ret_type = self.parse_type()
            params = []
            if self.match('('):
                if self.current().type != ')':
                    while True:
                        is_ref = bool(self.match('REF'))
                        ptype = self.parse_type() if self.is_type_start() else None
                        if not is_ref and self.match('REF'):
                            is_ref = True
                        pname = self.consume('IDENT').val
                        params.append((ptype, pname, is_ref))
                        if not self.match(','):
                            break
                self.consume(')')
            if self.match('=>'):
                body = self.parse_assign_expr()
            else:
                body = self.parse_block_stmt()
            return DelegateExpr(ret_type, params, body)

        if tok.type == '(':
            # Check if this parenthesized construct is a lambda: (params) => or (params) {
            matching_rparen = self.find_matching_paren(self.pos)
            if matching_rparen is not None and matching_rparen + 1 < len(self.tokens):
                after_tok = self.tokens[matching_rparen + 1]
                if after_tok.type in ('=>', '{'):
                    self.consume('(')
                    params = []
                    if self.current().type != ')':
                        while True:
                            is_ref = bool(self.match('REF'))
                            ptype = self.parse_type() if self.is_type_start() else None
                            if not is_ref and self.match('REF'):
                                is_ref = True
                            pname = self.consume('IDENT').val
                            params.append((ptype, pname, is_ref))
                            if not self.match(','):
                                break
                    self.consume(')')
                    if self.match('=>'):
                        body = self.parse_assign_expr()
                    else:
                        body = self.parse_block_stmt()
                    return LambdaExpr(params, body)

            # Normal parenthesized expression
            self.consume('(')
            expr = self.parse_expression()
            self.consume(')')
            return expr

        raise SyntaxError(f"Unexpected token in expression: {tok.type} ({tok.val!r}) at line {tok.line}")

    def find_matching_paren(self, start_pos):
        depth = 0
        for i in range(start_pos, len(self.tokens)):
            t = self.tokens[i].type
            if t == '(':
                depth += 1
            elif t == ')':
                depth -= 1
                if depth == 0:
                    return i
        return None
