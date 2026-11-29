try:
    from .lexer import strip_comments_and_tokenize
    from .parser import Parser
    from .evaluator import Evaluator
except ImportError:
    from lexer import strip_comments_and_tokenize
    from parser import Parser
    from evaluator import Evaluator

def evaluate(source: str, n: int) -> int:
    tokens = strip_comments_and_tokenize(source)
    parser = Parser(tokens)
    program = parser.parse_program()
    evaluator = Evaluator(program)
    return evaluator.run(n)
