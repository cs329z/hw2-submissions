"""Implement the documented D subset here; additional Python modules are allowed."""

from lexer import tokenize
from parser import Parser
from ast_nodes import FuncDecl, VarDecl, LiteralExpr
from evaluator import Scope, FunctionCallable
from evaluator_impl import Interpreter

def evaluate(source: str, n: int) -> int:
    """Execute long entry(int n) in a fresh program environment.

    Return an integer, or raise an exception for required invalid programs.
    """
    tokens = tokenize(source)
    parser = Parser(tokens)
    prog = parser.parse_program()

    interp = Interpreter()
    # First pass: register all functions and global variables in global_scope
    entry_fn = None
    for decl in prog.declarations:
        if isinstance(decl, FuncDecl):
            if decl.body is not None:
                fn = FunctionCallable(decl, interp.global_scope)
                interp.global_scope.define(decl.name, fn)
                if decl.name == 'entry':
                    entry_fn = fn
        elif isinstance(decl, VarDecl):
            interp.exec_var_decl(decl, interp.global_scope)
        else:
            raise SyntaxError(f"Unexpected top-level declaration: {type(decl).__name__}")

    if entry_fn is None:
        raise NameError("No entry function found")

    result = interp.call_function(entry_fn, [LiteralExpr('int', n)], interp.global_scope)
    return int(result)
