from lexer import tokenize
from parser import Parser
from evaluator import Interpreter

def evaluate(source: str, n: int) -> int:
    """Execute long entry(int n) in a fresh program environment.

    Return an integer, or raise an exception for required invalid programs.
    """
    tokens = tokenize(source)
    p = Parser(tokens)
    prog = p.parse_program()
    interp = Interpreter(prog)
    return interp.run(n)
