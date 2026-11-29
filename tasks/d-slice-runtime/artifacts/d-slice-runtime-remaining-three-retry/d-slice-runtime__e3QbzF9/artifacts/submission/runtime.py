from lexer import tokenize
from d_parser import Parser
from evaluator import Evaluator

def evaluate(source: str, n: int) -> int:
    tokens = tokenize(source)
    parser = Parser(tokens)
    decls = parser.parse_program()
    evaluator = Evaluator()
    res = evaluator.execute_program(decls, n)
    return int(res)
