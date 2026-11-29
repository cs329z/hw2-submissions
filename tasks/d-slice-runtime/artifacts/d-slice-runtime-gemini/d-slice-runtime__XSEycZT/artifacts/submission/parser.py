"""D subset recursive descent parser."""

from lexer import Token
from ast_nodes import (
    BasicTypeNode, ArrayTypeNode, DelegateTypeNode,
    ProgramNode, ParamNode, FunctionDeclNode, VarDeclNode, MultiVarDeclNode,
    BlockNode, ExprStmtNode, IfStmtNode, WhileStmtNode, DoWhileStmtNode, ForStmtNode,
    ForeachVarNode, RangeNode, ForeachStmtNode, ScopeExitNode, ReturnNode, BreakNode, ContinueNode,
    AssertNode, EmptyStmtNode,
    IntLitNode, CharLitNode, StringLitNode, BoolLitNode, NullLitNode, DollarNode, IdentNode,
    ArrayLitNode, LambdaNode, BinaryOpNode, UnaryOpNode, TernaryNode, AssignNode,
    PrefixIncDecNode, PostfixIncDecNode, CallNode, IndexNode, SliceNode, MemberAccessNode, CastNode,
)

TYPE_KEYWORDS = {'INT', 'LONG', 'BOOL', 'CHAR', 'STRING', 'VOID', 'SIZE_T', 'AUTO'}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def match(self, *types: str) -> bool:
        if self.current().type in types:
            self.pos += 1
            return True
        return False

    def expect(self, token_type: str) -> Token:
        tok = self.current()
        if tok.type != token_type:
            raise SyntaxError(f"Expected '{token_type}' but got '{tok.type}' ({tok.value}) at line {tok.line}, col {tok.col}")
        self.pos += 1
        return tok

    # --- Program & Declarations ---

    def parse_program(self) -> ProgramNode:
        module_name = None
        if self.match('MODULE'):
            parts = [self.expect('IDENTIFIER').value]
            while self.match('.'):
                parts.append(self.expect('IDENTIFIER').value)
            self.expect(';')
            module_name = '.'.join(parts)

        declarations = []
        while self.current().type != 'EOF':
            decl = self.parse_top_level_declaration()
            if decl is not None:
                declarations.append(decl)
        return ProgramNode(module_name, declarations)

    def parse_top_level_declaration(self):
        if self.is_type_start(self.current()):
            type_node = self.parse_type()
            name = self.expect('IDENTIFIER').value
            if self.current().type == '(':
                # Function declaration
                return self.parse_function_tail(type_node, name)
            else:
                # Variable declaration
                return self.parse_var_decl_tail(type_node, name)
        raise SyntaxError(f"Unexpected token in top-level declaration: {self.current()}")

    def is_type_start(self, tok: Token) -> bool:
        return tok.type in TYPE_KEYWORDS

    def parse_type(self):
        tok = self.current()
        if tok.type in TYPE_KEYWORDS:
            self.pos += 1
            node = BasicTypeNode(tok.value)
        else:
            raise SyntaxError(f"Expected type keyword but got {tok}")

        # Suffixes: [] or [ N ]
        while self.current().type == '[':
            self.pos += 1
            if self.current().type == ']':
                self.pos += 1
                node = ArrayTypeNode(node, None)
            else:
                size_tok = self.expect('INT_LITERAL')
                self.expect(']')
                node = ArrayTypeNode(node, size_tok.value)

        # Delegate suffix: e.g. int delegate(int, int)
        if self.match('DELEGATE', 'FUNCTION'):
            self.expect('(')
            param_types = []
            if self.current().type != ')':
                param_types.append(self.parse_type())
                while self.match(','):
                    param_types.append(self.parse_type())
            self.expect(')')
            node = DelegateTypeNode(node, param_types)

        return node

    def parse_function_tail(self, return_type, name: str):
        self.expect('(')
        params = []
        if self.current().type != ')':
            params.append(self.parse_param())
            while self.match(','):
                params.append(self.parse_param())
        self.expect(')')
        if self.match(';'):
            return None  # Function prototype
        body = self.parse_block()
        return FunctionDeclNode(return_type, name, params, body)

    def parse_param(self) -> ParamNode:
        is_ref = self.match('REF')
        type_node = self.parse_type()
        name = self.expect('IDENTIFIER').value
        return ParamNode(type_node, name, is_ref)

    def parse_var_decl_tail(self, type_node, first_name: str) -> MultiVarDeclNode:
        # Check if first_name has static array syntax: name[N]
        if self.match('['):
            size_tok = self.expect('INT_LITERAL')
            self.expect(']')
            type_node = ArrayTypeNode(type_node, size_tok.value)

        declarators = []
        init_expr = None
        if self.match('='):
            init_expr = self.parse_assignment()
        declarators.append((first_name, init_expr))

        while self.match(','):
            vname = self.expect('IDENTIFIER').value
            vtype = type_node
            if self.match('['):
                size_tok = self.expect('INT_LITERAL')
                self.expect(']')
                vtype = ArrayTypeNode(type_node, size_tok.value)
            vinit = None
            if self.match('='):
                vinit = self.parse_assignment()
            declarators.append((vname, vinit))

        self.expect(';')
        return MultiVarDeclNode(type_node, declarators)

    # --- Statements ---

    def parse_block(self) -> BlockNode:
        self.expect('{')
        stmts = []
        while self.current().type != '}' and self.current().type != 'EOF':
            stmts.append(self.parse_statement())
        self.expect('}')
        return BlockNode(stmts)

    def parse_statement(self):
        tok = self.current()

        if tok.type == '{':
            return self.parse_block()
        if tok.type == 'IF':
            return self.parse_if()
        if tok.type == 'WHILE':
            return self.parse_while()
        if tok.type == 'DO':
            return self.parse_do_while()
        if tok.type == 'FOR':
            return self.parse_for()
        if tok.type == 'FOREACH':
            return self.parse_foreach(is_reverse=False)
        if tok.type == 'FOREACH_REVERSE':
            return self.parse_foreach(is_reverse=True)
        if tok.type == 'SCOPE':
            return self.parse_scope_exit()
        if tok.type == 'BREAK':
            self.pos += 1
            self.expect(';')
            return BreakNode()
        if tok.type == 'CONTINUE':
            self.pos += 1
            self.expect(';')
            return ContinueNode()
        if tok.type == 'RETURN':
            self.pos += 1
            expr = None
            if self.current().type != ';':
                expr = self.parse_expression()
            self.expect(';')
            return ReturnNode(expr)
        if tok.type == 'ASSERT':
            return self.parse_assert()
        if tok.type == ';':
            self.pos += 1
            return EmptyStmtNode()

        # Check if declaration (starts with type)
        if self.is_type_start(tok):
            type_node = self.parse_type()
            name = self.expect('IDENTIFIER').value
            if self.current().type == '(':
                # Nested function
                fn = self.parse_function_tail(type_node, name)
                return fn if fn is not None else EmptyStmtNode()
            else:
                return self.parse_var_decl_tail(type_node, name)

        # Expression statement
        expr = self.parse_expression()
        self.expect(';')
        return ExprStmtNode(expr)

    def parse_if(self) -> IfStmtNode:
        self.expect('IF')
        self.expect('(')
        cond = self.parse_expression()
        self.expect(')')
        then_stmt = self.parse_statement()
        else_stmt = None
        if self.match('ELSE'):
            else_stmt = self.parse_statement()
        return IfStmtNode(cond, then_stmt, else_stmt)

    def parse_while(self) -> WhileStmtNode:
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_expression()
        self.expect(')')
        body = self.parse_statement()
        return WhileStmtNode(cond, body)

    def parse_do_while(self) -> DoWhileStmtNode:
        self.expect('DO')
        body = self.parse_statement()
        self.expect('WHILE')
        self.expect('(')
        cond = self.parse_expression()
        self.expect(')')
        self.expect(';')
        return DoWhileStmtNode(body, cond)

    def parse_for(self) -> ForStmtNode:
        self.expect('FOR')
        self.expect('(')

        # Init
        init = None
        if self.current().type == ';':
            self.pos += 1
        elif self.is_type_start(self.current()):
            type_node = self.parse_type()
            name = self.expect('IDENTIFIER').value
            init = self.parse_var_decl_tail(type_node, name)
        else:
            init = self.parse_expression()
            self.expect(';')

        # Cond
        cond = None
        if self.current().type != ';':
            cond = self.parse_expression()
        self.expect(';')

        # Step
        step = None
        if self.current().type != ')':
            step = self.parse_expression()
        self.expect(')')

        body = self.parse_statement()
        return ForStmtNode(init, cond, step, body)

    def parse_foreach(self, is_reverse: bool) -> ForeachStmtNode:
        self.expect('FOREACH_REVERSE' if is_reverse else 'FOREACH')
        self.expect('(')

        # Loop variables: [ref] [type] name [, [ref] [type] name]
        vars = [self.parse_foreach_var()]
        while self.match(','):
            vars.append(self.parse_foreach_var())

        self.expect(';')

        # Iterable: range (lo .. hi) or array expr
        first_expr = self.parse_assignment()
        if self.match('..'):
            second_expr = self.parse_assignment()
            iterable = RangeNode(first_expr, second_expr)
        else:
            iterable = first_expr

        self.expect(')')
        body = self.parse_statement()
        return ForeachStmtNode(vars, iterable, body, is_reverse)

    def parse_foreach_var(self) -> ForeachVarNode:
        is_ref = self.match('REF')
        if self.is_type_start(self.current()):
            type_node = self.parse_type()
            name = self.expect('IDENTIFIER').value
        else:
            type_node = BasicTypeNode('auto')
            name = self.expect('IDENTIFIER').value
        return ForeachVarNode(type_node, name, is_ref)

    def parse_scope_exit(self) -> ScopeExitNode:
        self.expect('SCOPE')
        self.expect('(')
        self.expect('EXIT')
        self.expect(')')
        stmt = self.parse_statement()
        return ScopeExitNode(stmt)

    def parse_assert(self) -> AssertNode:
        self.expect('ASSERT')
        self.expect('(')
        cond = self.parse_assignment()
        msg = None
        if self.match(','):
            msg = self.parse_assignment()
        self.expect(')')
        self.expect(';')
        return AssertNode(cond, msg)

    # --- Expressions ---

    def parse_expression(self):
        expr = self.parse_assignment()
        while self.match(','):
            right = self.parse_assignment()
            expr = BinaryOpNode(',', expr, right)
        return expr

    def parse_assignment(self):
        expr = self.parse_ternary()
        ASSIGN_OPS = {'=', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '~=', '<<=', '>>='}
        if self.current().type in ASSIGN_OPS:
            op = self.current().type
            self.pos += 1
            val = self.parse_assignment()  # right-associative
            return AssignNode(op, expr, val)
        return expr

    def parse_ternary(self):
        cond = self.parse_logical_or()
        if self.match('?'):
            then_expr = self.parse_expression()
            self.expect(':')
            else_expr = self.parse_ternary()
            return TernaryNode(cond, then_expr, else_expr)
        return cond

    def parse_logical_or(self):
        left = self.parse_logical_and()
        while self.match('||'):
            right = self.parse_logical_and()
            left = BinaryOpNode('||', left, right)
        return left

    def parse_logical_and(self):
        left = self.parse_bitwise_or()
        while self.match('&&'):
            right = self.parse_bitwise_or()
            left = BinaryOpNode('&&', left, right)
        return left

    def parse_bitwise_or(self):
        left = self.parse_bitwise_xor()
        while self.match('|'):
            right = self.parse_bitwise_xor()
            left = BinaryOpNode('|', left, right)
        return left

    def parse_bitwise_xor(self):
        left = self.parse_bitwise_and()
        while self.match('^'):
            right = self.parse_bitwise_and()
            left = BinaryOpNode('^', left, right)
        return left

    def parse_bitwise_and(self):
        left = self.parse_equality()
        while self.match('&'):
            right = self.parse_equality()
            left = BinaryOpNode('&', left, right)
        return left

    def parse_equality(self):
        left = self.parse_relational()
        while self.current().type in ('==', '!='):
            op = self.current().type
            self.pos += 1
            right = self.parse_relational()
            left = BinaryOpNode(op, left, right)
        return left

    def parse_relational(self):
        left = self.parse_shift()
        while self.current().type in ('<', '<=', '>', '>='):
            op = self.current().type
            self.pos += 1
            right = self.parse_shift()
            left = BinaryOpNode(op, left, right)
        return left

    def parse_shift(self):
        left = self.parse_additive()
        while self.current().type in ('<<', '>>'):
            op = self.current().type
            self.pos += 1
            right = self.parse_additive()
            left = BinaryOpNode(op, left, right)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.current().type in ('+', '-', '~'):
            op = self.current().type
            self.pos += 1
            right = self.parse_multiplicative()
            left = BinaryOpNode(op, left, right)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.current().type in ('*', '/', '%'):
            op = self.current().type
            self.pos += 1
            right = self.parse_unary()
            left = BinaryOpNode(op, left, right)
        return left

    def parse_unary(self):
        tok = self.current()
        if tok.type in ('+', '-', '!', '~'):
            op = tok.type
            self.pos += 1
            sub = self.parse_unary()
            return UnaryOpNode(op, sub)
        if tok.type in ('++', '--'):
            op = tok.type
            self.pos += 1
            sub = self.parse_unary()
            return PrefixIncDecNode(op, sub)
        if tok.type == '&':
            self.pos += 1
            sub = self.parse_unary()
            return UnaryOpNode('&', sub)
        if tok.type == 'CAST':
            self.pos += 1
            self.expect('(')
            target_type = self.parse_type()
            self.expect(')')
            sub = self.parse_unary()
            return CastNode(target_type, sub)

        return self.parse_postfix()

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            tok = self.current()
            if tok.type == '(':
                # Function call
                self.pos += 1
                args = []
                if self.current().type != ')':
                    args.append(self.parse_assignment())
                    while self.match(','):
                        args.append(self.parse_assignment())
                self.expect(')')
                node = CallNode(node, args)
            elif tok.type == '[':
                # Indexing or slicing: a[], a[lo .. hi], a[idx]
                self.pos += 1
                if self.match(']'):
                    node = SliceNode(node, None, None)
                else:
                    first = self.parse_assignment()
                    if self.match('..'):
                        second = self.parse_assignment()
                        self.expect(']')
                        node = SliceNode(node, first, second)
                    else:
                        self.expect(']')
                        node = IndexNode(node, first)
            elif tok.type == '.':
                self.pos += 1
                member = self.expect('IDENTIFIER').value
                node = MemberAccessNode(node, member)
            elif tok.type in ('++', '--'):
                op = tok.type
                self.pos += 1
                node = PostfixIncDecNode(op, node)
            else:
                break
        return node

    def is_lambda_ahead(self) -> bool:
        # Check if matching ')' is followed by '=>' or '{'
        saved_pos = self.pos
        assert self.tokens[saved_pos].type == '('
        depth = 1
        p = saved_pos + 1
        while p < len(self.tokens) and depth > 0:
            if self.tokens[p].type == '(':
                depth += 1
            elif self.tokens[p].type == ')':
                depth -= 1
            p += 1
        if depth == 0 and p < len(self.tokens):
            if self.tokens[p].type in ('=>', '{'):
                return True
        return False

    def parse_primary(self):
        tok = self.current()

        if tok.type == 'INT_LITERAL':
            self.pos += 1
            return IntLitNode(tok.value)
        if tok.type == 'CHAR_LITERAL':
            self.pos += 1
            return CharLitNode(tok.value)
        if tok.type == 'STRING_LITERAL':
            self.pos += 1
            return StringLitNode(tok.value)
        if tok.type == 'TRUE':
            self.pos += 1
            return BoolLitNode(True)
        if tok.type == 'FALSE':
            self.pos += 1
            return BoolLitNode(False)
        if tok.type == 'NULL':
            self.pos += 1
            return NullLitNode()
        if tok.type == '$':
            self.pos += 1
            return DollarNode()

        if tok.type == '[':
            # Array literal
            self.pos += 1
            elements = []
            if self.current().type != ']':
                elements.append(self.parse_assignment())
                while self.match(','):
                    elements.append(self.parse_assignment())
            self.expect(']')
            return ArrayLitNode(elements)

        if tok.type in ('DELEGATE', 'FUNCTION'):
            # delegate [type] [ ( params ) ] { body } or => expr
            self.pos += 1
            ret_type = None
            if self.is_type_start(self.current()):
                ret_type = self.parse_type()
            params = []
            if self.match('('):
                if self.current().type != ')':
                    params.append(self.parse_param())
                    while self.match(','):
                        params.append(self.parse_param())
                self.expect(')')
            if self.match('=>'):
                body = self.parse_assignment()
            else:
                body = self.parse_block()
            return LambdaNode(params, body, ret_type)

        if tok.type == '{':
            # Block literal: { ... } (zero-param delegate)
            block = self.parse_block()
            return LambdaNode([], block, None)

        if tok.type == '(':
            if self.is_lambda_ahead():
                # Lambda: (params) => expr or (params) { body }
                self.pos += 1
                params = []
                if self.current().type != ')':
                    params.append(self.parse_param())
                    while self.match(','):
                        params.append(self.parse_param())
                self.expect(')')
                if self.match('=>'):
                    body = self.parse_assignment()
                else:
                    body = self.parse_block()
                return LambdaNode(params, body, None)
            else:
                # Ordinary parenthesized expression
                self.pos += 1
                expr = self.parse_expression()
                self.expect(')')
                return expr

        if tok.type == 'IDENTIFIER':
            name = tok.value
            self.pos += 1
            if self.match('=>'):
                # Single-arg lambda: x => expr
                param = ParamNode(BasicTypeNode('auto'), name, False)
                body = self.parse_assignment()
                return LambdaNode([param], body, None)
            return IdentNode(name)

        raise SyntaxError(f"Unexpected token in expression: {tok.type} ('{tok.value}') at line {tok.line}, col {tok.col}")
