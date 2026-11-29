import sys
from awk_lexer import Token, Lexer, LexerError

class ParseError(Exception):
    def __init__(self, msg, line, col=0, token=None):
        super().__init__(msg)
        self.msg = msg
        self.line = line
        self.col = col
        self.token = token

# AST Nodes
class Node:
    pass

class Program(Node):
    def __init__(self, items):
        self.items = items # list of FuncDef, BeginBlock, EndBlock, PatternAction

class FuncDef(Node):
    def __init__(self, name, params, body, line):
        self.name = name
        self.params = params
        self.body = body
        self.line = line

class BeginBlock(Node):
    def __init__(self, body, line):
        self.body = body
        self.line = line

class EndBlock(Node):
    def __init__(self, body, line):
        self.body = body
        self.line = line

class PatternAction(Node):
    def __init__(self, pattern, action, line):
        self.pattern = pattern # None, Expr, or RangePattern
        self.action = action   # None (default print $0) or Block
        self.line = line

class RangePattern(Node):
    def __init__(self, pat1, pat2, line):
        self.pat1 = pat1
        self.pat2 = pat2
        self.line = line

class Block(Node):
    def __init__(self, stmts, line):
        self.stmts = stmts
        self.line = line

class If(Node):
    def __init__(self, cond, then_b, else_b, line):
        self.cond = cond
        self.then_b = then_b
        self.else_b = else_b
        self.line = line

class While(Node):
    def __init__(self, cond, body, line):
        self.cond = cond
        self.body = body
        self.line = line

class DoWhile(Node):
    def __init__(self, body, cond, line):
        self.body = body
        self.cond = cond
        self.line = line

class For(Node):
    def __init__(self, init, cond, step, body, line):
        self.init = init
        self.cond = cond
        self.step = step
        self.body = body
        self.line = line

class ForIn(Node):
    def __init__(self, var, array, body, line):
        self.var = var
        self.array = array
        self.body = body
        self.line = line

class Break(Node):
    def __init__(self, line):
        self.line = line

class Continue(Node):
    def __init__(self, line):
        self.line = line

class Next(Node):
    def __init__(self, line):
        self.line = line

class NextFile(Node):
    def __init__(self, line):
        self.line = line

class Exit(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line

class Return(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line

class Delete(Node):
    def __init__(self, array, subs, line):
        self.array = array
        self.subs = subs # list of exprs, or empty for whole array
        self.line = line

class Print(Node):
    def __init__(self, exprs, redirect_op, redirect_dest, line):
        self.exprs = exprs
        self.redirect_op = redirect_op # None, '>', '>>', '|'
        self.redirect_dest = redirect_dest
        self.line = line

class Printf(Node):
    def __init__(self, exprs, redirect_op, redirect_dest, line):
        self.exprs = exprs
        self.redirect_op = redirect_op
        self.redirect_dest = redirect_dest
        self.line = line

class ExprStmt(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line

class EmptyStmt(Node):
    def __init__(self, line):
        self.line = line

# Expressions
class Number(Node):
    def __init__(self, val, line):
        self.val = val
        self.line = line

class String(Node):
    def __init__(self, val, line):
        self.val = val
        self.line = line

class Regex(Node):
    def __init__(self, val, line):
        self.val = val
        self.line = line

class Var(Node):
    def __init__(self, name, line):
        self.name = name
        self.line = line

class Field(Node):
    def __init__(self, expr, line):
        self.expr = expr
        self.line = line

class ArraySubscript(Node):
    def __init__(self, name, subs, line):
        self.name = name
        self.subs = subs
        self.line = line

class InArray(Node):
    def __init__(self, subs, array_name, line):
        self.subs = subs
        self.array_name = array_name
        self.line = line

class Unary(Node):
    def __init__(self, op, expr, line):
        self.op = op
        self.expr = expr
        self.line = line

class Postfix(Node):
    def __init__(self, op, expr, line):
        self.op = op
        self.expr = expr
        self.line = line

class Binary(Node):
    def __init__(self, op, left, right, line):
        self.op = op
        self.left = left
        self.right = right
        self.line = line

class Concat(Node):
    def __init__(self, left, right, line):
        self.left = left
        self.right = right
        self.line = line

class Assign(Node):
    def __init__(self, target, op, expr, line):
        self.target = target
        self.op = op
        self.expr = expr
        self.line = line

class Ternary(Node):
    def __init__(self, cond, true_expr, false_expr, line):
        self.cond = cond
        self.true_expr = true_expr
        self.false_expr = false_expr
        self.line = line

class FuncCall(Node):
    def __init__(self, name, args, line):
        self.name = name
        self.args = args
        self.line = line

class BuiltinCall(Node):
    def __init__(self, name, args, line):
        self.name = name
        self.args = args
        self.line = line

class Getline(Node):
    def __init__(self, var, redirect_op, redirect_dest, line):
        self.var = var # None, Var, Field, or ArraySubscript
        self.redirect_op = redirect_op # None, '<', '|'
        self.redirect_dest = redirect_dest
        self.line = line

BUILTIN_FUNCS = {
    'atan2', 'cos', 'exp', 'log', 'sin', 'sqrt', 'int',
    'rand', 'srand', 'substr', 'index', 'length', 'split',
    'sub', 'gsub', 'sprintf', 'match', 'tolower', 'toupper',
    'close', 'fflush', 'system'
}

class Parser:
    def __init__(self, tokens, source=""):
        self.tokens = tokens
        self.src = source
        self.pos = 0

    def cur(self):
        return self.tokens[self.pos]

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.type != 'EOF':
            self.pos += 1
        return tok

    def match(self, *types):
        if self.cur().type in types:
            return self.advance()
        return None

    def expect(self, type_):
        tok = self.match(type_)
        if not tok:
            cur_tok = self.cur()
            raise ParseError(f"syntax error", cur_tok.line, cur_tok.col, cur_tok)
        return tok

    def skip_newlines_and_semis(self):
        while self.cur().type in ('NEWLINE', 'SEMI'):
            self.advance()

    def parse_program(self):
        items = []
        self.skip_newlines_and_semis()
        while self.cur().type != 'EOF':
            item = self.parse_item()
            if item:
                items.append(item)
            self.skip_newlines_and_semis()
        return Program(items)

    def parse_item(self):
        tok = self.cur()
        line = tok.line

        # function definition
        if tok.type == 'FUNCTION':
            self.advance()
            name_tok = self.expect('NAME')
            self.expect('LPAREN')
            params = []
            while self.cur().type != 'RPAREN' and self.cur().type != 'EOF':
                ptok = self.expect('NAME')
                params.append(ptok.val)
                if not self.match('COMMA'):
                    break
            self.expect('RPAREN')
            self.skip_newlines_and_semis()
            body = self.parse_block()
            return FuncDef(name_tok.val, params, body, line)

        # BEGIN
        if tok.type == 'BEGIN':
            self.advance()
            self.skip_newlines_and_semis()
            body = self.parse_block()
            return BeginBlock(body, line)

        # END
        if tok.type == 'END':
            self.advance()
            self.skip_newlines_and_semis()
            body = self.parse_block()
            return EndBlock(body, line)

        # Action only: { ... }
        if tok.type == 'LBRACE':
            action = self.parse_block()
            return PatternAction(None, action, line)

        # Pattern or Pattern { Action } or Pat1, Pat2 { Action }
        pat1 = self.parse_expr()
        if self.match('COMMA'):
            pat2 = self.parse_expr()
            pattern = RangePattern(pat1, pat2, line)
        else:
            pattern = pat1

        self.skip_newlines_and_semis()
        if self.cur().type == 'LBRACE':
            action = self.parse_block()
        else:
            # Default action: print $0
            action = None
        return PatternAction(pattern, action, line)

    def parse_block(self):
        tok = self.expect('LBRACE')
        line = tok.line
        stmts = []
        self.skip_newlines_and_semis()
        while self.cur().type != 'RBRACE' and self.cur().type != 'EOF':
            stmt = self.parse_stmt()
            if stmt:
                stmts.append(stmt)
            self.skip_newlines_and_semis()
        self.expect('RBRACE')
        return Block(stmts, line)

    def parse_stmt(self):
        tok = self.cur()
        line = tok.line

        if tok.type == 'SEMI':
            self.advance()
            return EmptyStmt(line)

        if tok.type == 'LBRACE':
            return self.parse_block()

        if tok.type == 'IF':
            self.advance()
            self.expect('LPAREN')
            cond = self.parse_expr()
            self.expect('RPAREN')
            self.skip_newlines_and_semis()
            then_b = self.parse_stmt()
            else_b = None
            self.skip_newlines_and_semis()
            if self.match('ELSE'):
                self.skip_newlines_and_semis()
                else_b = self.parse_stmt()
            return If(cond, then_b, else_b, line)

        if tok.type == 'WHILE':
            self.advance()
            self.expect('LPAREN')
            cond = self.parse_expr()
            self.expect('RPAREN')
            self.skip_newlines_and_semis()
            body = self.parse_stmt()
            return While(cond, body, line)

        if tok.type == 'DO':
            self.advance()
            self.skip_newlines_and_semis()
            body = self.parse_stmt()
            self.skip_newlines_and_semis()
            self.expect('WHILE')
            self.expect('LPAREN')
            cond = self.parse_expr()
            self.expect('RPAREN')
            return DoWhile(body, cond, line)

        if tok.type == 'FOR':
            self.advance()
            self.expect('LPAREN')
            # Check for: for (var in array)
            if self.cur().type == 'NAME' and self.peek(1).type == 'IN':
                var_tok = self.advance()
                self.advance() # 'IN'
                arr_tok = self.expect('NAME')
                self.expect('RPAREN')
                self.skip_newlines_and_semis()
                body = self.parse_stmt()
                return ForIn(var_tok.val, arr_tok.val, body, line)

            # for (init; cond; step)
            init = None
            if self.cur().type != 'SEMI':
                init = self.parse_expr()
            self.expect('SEMI')
            cond = None
            if self.cur().type != 'SEMI':
                cond = self.parse_expr()
            self.expect('SEMI')
            step = None
            if self.cur().type != 'RPAREN':
                step = self.parse_expr()
            self.expect('RPAREN')
            self.skip_newlines_and_semis()
            body = self.parse_stmt()
            return For(init, cond, step, body, line)

        if tok.type == 'BREAK':
            self.advance()
            return Break(line)

        if tok.type == 'CONTINUE':
            self.advance()
            return Continue(line)

        if tok.type == 'NEXT':
            self.advance()
            return Next(line)

        if tok.type == 'NEXTFILE':
            self.advance()
            return NextFile(line)

        if tok.type == 'EXIT':
            self.advance()
            expr = None
            if self.cur().type not in ('SEMI', 'NEWLINE', 'RBRACE', 'EOF'):
                expr = self.parse_expr()
            return Exit(expr, line)

        if tok.type == 'RETURN':
            self.advance()
            expr = None
            if self.cur().type not in ('SEMI', 'NEWLINE', 'RBRACE', 'EOF'):
                expr = self.parse_expr()
            return Return(expr, line)

        if tok.type == 'DELETE':
            self.advance()
            arr_tok = self.expect('NAME')
            subs = []
            if self.match('LBRACKET'):
                while True:
                    subs.append(self.parse_expr())
                    if not self.match('COMMA'):
                        break
                self.expect('RBRACKET')
            return Delete(arr_tok.val, subs, line)

        if tok.type == 'PRINT':
            self.advance()
            exprs = []
            redirect_op = None
            redirect_dest = None
            # print can have empty exprs (defaults to $0)
            while self.cur().type not in ('SEMI', 'NEWLINE', 'RBRACE', 'EOF', 'GT', 'APPEND', 'PIPE'):
                exprs.append(self.parse_expr(allow_redirection=False, in_print_arg=True))
                if not self.match('COMMA'):
                    break
            if self.cur().type in ('GT', 'APPEND', 'PIPE'):
                red_tok = self.advance()
                redirect_op = red_tok.val
                redirect_dest = self.parse_expr()
            return Print(exprs, redirect_op, redirect_dest, line)

        if tok.type == 'PRINTF':
            self.advance()
            exprs = []
            redirect_op = None
            redirect_dest = None
            while self.cur().type not in ('SEMI', 'NEWLINE', 'RBRACE', 'EOF', 'GT', 'APPEND', 'PIPE'):
                exprs.append(self.parse_expr(allow_redirection=False, in_print_arg=True))
                if not self.match('COMMA'):
                    break
            if self.cur().type in ('GT', 'APPEND', 'PIPE'):
                red_tok = self.advance()
                redirect_op = red_tok.val
                redirect_dest = self.parse_expr()
            return Printf(exprs, redirect_op, redirect_dest, line)

        # Expression statement
        expr = self.parse_expr()
        return ExprStmt(expr, line)

    # Expression parsing with Pratt / precedence levels
    # Precedence levels:
    # 1: Assignment (=, +=, -=, *=, /=, %=, ^=)
    # 2: Ternary (? :)
    # 3: Logical OR (||)
    # 4: Logical AND (&&)
    # 5: in array
    # 6: Match (~, !~)
    # 7: Relational (==, !=, <, <=, >, >=)
    # 8: Concat (adjacent)
    # 9: Add/Sub (+, -)
    # 10: Mul/Div/Mod (*, /, %)
    # 11: Unary (+, -, !, ++, --, $)
    # 12: Pow (^)
    # 13: Postfix (++, --)
    # 14: Primary

    def parse_expr(self, min_prec=1, allow_redirection=True, in_print_arg=False):
        left = self.parse_unary()
        line = self.cur().line

        # Postfix ++ / --
        while self.cur().type in ('INCR', 'DECR'):
            op_tok = self.advance()
            left = Postfix(op_tok.val, left, op_tok.line)

        # getline redirection: e.g. cmd | getline [var]
        # or left is getline, check for < dest
        if isinstance(left, Getline) and left.redirect_op is None and self.match('LT'):
            dest = self.parse_unary()
            left.redirect_op = '<'
            left.redirect_dest = dest

        # Binary operators loop
        while True:
            tok = self.cur()

            # Pipe to getline: expr | getline [var]
            if tok.type == 'PIPE' and self.peek(1).type == 'GETLINE':
                if min_prec > 1:
                    break
                self.advance() # PIPE
                gline_tok = self.advance() # GETLINE
                var = None
                if self.can_start_primary(self.cur().type):
                    var = self.parse_primary()
                left = Getline(var, '|', left, gline_tok.line)
                continue

            prec = self.get_prec(tok.type, allow_redirection, in_print_arg)
            if prec > 0:
                if prec < min_prec:
                    break
            elif min_prec <= 8 and self.can_start_concat(tok.type) and tok.type not in ('SEMI', 'NEWLINE', 'RBRACE', 'RPAREN', 'RBRACKET', 'COMMA', 'COLON'):
                right = self.parse_expr(min_prec=9, allow_redirection=allow_redirection)
                left = Concat(left, right, line)
                continue
            else:
                break

            op_tok = self.advance()
            op = op_tok.val

            if op_tok.type in ('ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN',
                               'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN'):
                # Right-associative
                right = self.parse_expr(prec, allow_redirection)
                left = Assign(left, op, right, op_tok.line)
            elif op_tok.type == 'QUESTION':
                true_e = self.parse_expr(1, allow_redirection)
                self.expect('COLON')
                false_e = self.parse_expr(prec, allow_redirection)
                left = Ternary(left, true_e, false_e, op_tok.line)
            elif op_tok.type == 'IN':
                arr_tok = self.expect('NAME')
                if isinstance(left, list):
                    left = InArray(left, arr_tok.val, op_tok.line)
                else:
                    left = InArray([left], arr_tok.val, op_tok.line)
            elif op_tok.type == 'POW':
                # Right-associative
                right = self.parse_expr(prec, allow_redirection)
                left = Binary(op, left, right, op_tok.line)
            else:
                # Left-associative
                right = self.parse_expr(prec + 1, allow_redirection)
                left = Binary(op, left, right, op_tok.line)

        return left

    def can_start_concat(self, ttype):
        return ttype in ('NAME', 'NUMBER', 'STRING', 'REGEX', 'DOLLAR', 'LPAREN', 'GETLINE')

    def can_start_primary(self, ttype):
        return ttype in ('NAME', 'NUMBER', 'STRING', 'REGEX', 'DOLLAR',
                         'LPAREN', 'INCR', 'DECR', 'PLUS', 'MINUS', 'NOT', 'GETLINE')

    def get_prec(self, ttype, allow_redirection, in_print_arg=False):
        if ttype in ('ASSIGN', 'ADD_ASSIGN', 'SUB_ASSIGN', 'MUL_ASSIGN',
                     'DIV_ASSIGN', 'MOD_ASSIGN', 'POW_ASSIGN'):
            return 1
        if ttype == 'QUESTION':
            return 2
        if ttype == 'OR':
            return 3
        if ttype == 'AND':
            return 4
        if ttype == 'IN':
            return 5
        if in_print_arg and ttype in ('MATCH', 'NOT_MATCH', 'EQ', 'NE', 'LT', 'LE', 'GE'):
            return 0
        if ttype in ('MATCH', 'NOT_MATCH'):
            return 6
        if ttype in ('EQ', 'NE', 'LT', 'LE', 'GE'):
            return 7
        if ttype == 'GT':
            # GT can be redirection in print/printf
            if allow_redirection:
                return 7
            return 0 # do not consume as binary op
        if ttype in ('PLUS', 'MINUS'):
            return 9
        if ttype in ('MUL', 'DIV', 'MOD'):
            return 10
        if ttype == 'POW':
            return 12
        return 0

    def parse_unary(self):
        tok = self.cur()
        line = tok.line

        if tok.type in ('PLUS', 'MINUS', 'NOT', 'INCR', 'DECR'):
            self.advance()
            operand = self.parse_unary()
            return Unary(tok.val, operand, line)

        if tok.type == 'DOLLAR':
            self.advance()
            operand = self.parse_unary()
            return Field(operand, line)

        if tok.type == 'GETLINE':
            self.advance()
            var = None
            if self.can_start_primary(self.cur().type) and self.cur().type not in ('LT', 'PIPE', 'SEMI', 'NEWLINE', 'RBRACE', 'RPAREN', 'RBRACKET', 'COMMA'):
                var = self.parse_primary()
            redirect_op = None
            redirect_dest = None
            if self.match('LT'):
                redirect_op = '<'
                redirect_dest = self.parse_unary()
            return Getline(var, redirect_op, redirect_dest, line)

        return self.parse_primary()

    def parse_primary(self):
        tok = self.cur()
        line = tok.line

        if tok.type == 'NUMBER':
            self.advance()
            return Number(tok.val, line)

        if tok.type == 'STRING':
            self.advance()
            return String(tok.val, line)

        if tok.type == 'REGEX':
            self.advance()
            return Regex(tok.val, line)

        if tok.type == 'LPAREN':
            self.advance()
            # Could be (e1, e2, ...) in array, or simple (expr)
            first = self.parse_expr()
            if self.cur().type == 'COMMA':
                exprs = [first]
                while self.match('COMMA'):
                    exprs.append(self.parse_expr())
                self.expect('RPAREN')
                if self.cur().type == 'IN':
                    # handled by precedence loop
                    return exprs
                raise ParseError("syntax error in comma expression outside subscript/in", line)
            self.expect('RPAREN')
            return first

        if tok.type == 'NAME':
            name = tok.val
            self.advance()

            # Check for function call
            if self.match('LPAREN'):
                args = []
                while self.cur().type != 'RPAREN' and self.cur().type != 'EOF':
                    args.append(self.parse_expr())
                    if not self.match('COMMA'):
                        break
                self.expect('RPAREN')
                if name in BUILTIN_FUNCS:
                    return BuiltinCall(name, args, line)
                return FuncCall(name, args, line)

            # Check for array subscript
            if self.match('LBRACKET'):
                subs = []
                while True:
                    subs.append(self.parse_expr())
                    if not self.match('COMMA'):
                        break
                self.expect('RBRACKET')
                return ArraySubscript(name, subs, line)

            # Special case: length without parens
            if name == 'length' and self.cur().type not in ('LPAREN', 'LBRACKET'):
                return BuiltinCall('length', [], line)

            return Var(name, line)

        raise ParseError(f"syntax error", line, tok.col, tok)
