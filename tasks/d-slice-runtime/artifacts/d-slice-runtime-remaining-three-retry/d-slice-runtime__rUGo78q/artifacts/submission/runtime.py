"""Implement the documented D subset here."""
from lexer import lex
from parser import Parser
from evaluator import Evaluator


def evaluate(source: str, n: int) -> int:
    """Execute long entry(int n) in a fresh program environment.

    Return an integer, or raise an exception for required invalid programs.
    """
    tokens = lex(source)
    parser = Parser(tokens)
    program = parser.parse_program()
    evaluator = Evaluator(program)
    return evaluator.run_entry(n)
