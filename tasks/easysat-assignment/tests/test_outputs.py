"""Check /app/assignment.txt against the verifier's own copy of the formula."""

import sys
from pathlib import Path

FORMULA = Path("/tests/formula.cnf")
ASSIGNMENT = Path("/app/assignment.txt")


def parse_dimacs(path):
    nvars = None
    clauses = []
    current = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue
        if line.startswith("p"):
            nvars = int(line.split()[2])
            continue
        for tok in line.split():
            lit = int(tok)
            if lit == 0:
                clauses.append(current)
                current = []
            else:
                current.append(lit)
    return nvars, clauses


def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)


def main():
    nvars, clauses = parse_dimacs(FORMULA)

    if not ASSIGNMENT.is_file():
        fail(f"{ASSIGNMENT} does not exist")

    tokens = ASSIGNMENT.read_text().split()
    if tokens and tokens[-1] == "0":
        tokens = tokens[:-1]
    try:
        literals = [int(tok) for tok in tokens]
    except ValueError:
        fail("assignment must contain only integers")

    values = {}
    for lit in literals:
        var = abs(lit)
        if not 1 <= var <= nvars:
            fail(f"literal {lit} is out of range 1..{nvars}")
        if var in values:
            fail(f"variable {var} is assigned more than once")
        values[var] = lit > 0
    missing = sorted(set(range(1, nvars + 1)) - set(values))
    if missing:
        fail(f"variables not assigned: {missing}")

    unsatisfied = [
        c for c in clauses if not any(values[abs(lit)] == (lit > 0) for lit in c)
    ]
    if unsatisfied:
        fail(f"{len(unsatisfied)} of {len(clauses)} clauses unsatisfied, e.g. {unsatisfied[0]}")

    print(f"PASS: all {len(clauses)} clauses satisfied")


if __name__ == "__main__":
    main()
