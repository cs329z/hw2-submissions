"""D scripting runtime entry point."""

from lexer import tokenize
from parser import Parser
from evaluator import Interpreter


def evaluate(source: str, n: int) -> int:
    """Execute long entry(int n) in a fresh program environment.

    Return an integer, or raise an exception for required invalid programs.
    """
    tokens = tokenize(source)
    parser = Parser(tokens)
    program = parser.parse_program()
    interpreter = Interpreter()
    return interpreter.run(program, n)
