"""Convenience wrapper; the verifier calls runtime.evaluate directly."""
import sys
from pathlib import Path
from runtime import evaluate

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: python3 run.py SOURCE.d INTEGER')
    print(evaluate(Path(sys.argv[1]).read_text(), int(sys.argv[2])))
