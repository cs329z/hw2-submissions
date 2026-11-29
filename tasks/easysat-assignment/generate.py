"""Generate the easysat-assignment formula.

Starts from a planted assignment of 200 base variables and builds:

  * XOR part: 180 linearly independent 4-variable XOR constraints that
    together cover every base variable (20 free dimensions). Each constraint
    is written as a circuit, not as raw clauses: a tree of 2-input XOR
    gadgets, each built from AND/OR gates (Tseitin encoding) in one of four
    randomly chosen forms, with partial XORs shared between constraints. A
    unit clause fixes the circuit output to the constraint's parity.
  * Ordinary part: random 3-SAT clauses over the base variables, satisfied
    by the planted assignment, which pin the 2^20 XOR solutions down to a
    single satisfying assignment (seeds are skipped until this holds).

All variables (base and gate) are renumbered at random and clauses and
literals are shuffled. Writes environment/formula.cnf and tests/formula.cnf,
after checking that the reference solver solves the result and that grouping
clauses by variable set reveals no XOR constraints.

Usage: python3 generate.py [--seed N]
"""

import argparse
import random
import sys
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_DIR / "solution"))
import solve  # noqa: E402

N_BASE = 200
N_FREE = 20
XOR_LEN = 4
N_ORDINARY = 110


class Circuit:
    def __init__(self, rng, value):
        self.rng = rng
        self.value = dict(value)  # var -> bool, base and gate variables
        self.nvars = len(value)
        self.clauses = []
        self.parity_of = {}  # frozenset of base vars -> literal for their XOR

    def lit_value(self, lit):
        return self.value[abs(lit)] == (lit > 0)

    def new_var(self, value):
        self.nvars += 1
        self.value[self.nvars] = value
        return self.nvars

    def and_gate(self, a, b):
        out = self.new_var(self.lit_value(a) and self.lit_value(b))
        self.clauses += [[-out, a], [-out, b], [out, -a, -b]]
        return out

    def or_gate(self, a, b):
        out = self.new_var(self.lit_value(a) or self.lit_value(b))
        self.clauses += [[out, -a], [out, -b], [-out, a, b]]
        return out

    def xor_gadget(self, a, b):
        """Return a literal equal to a XOR b, built from AND/OR gates."""
        if self.rng.random() < 0.5:  # a ^ b == ~a ^ ~b
            a, b = -a, -b
        form = self.rng.randrange(4)
        if form == 0:  # (a & ~b) | (~a & b)
            return self.or_gate(self.and_gate(a, -b), self.and_gate(-a, b))
        if form == 1:  # (a | b) & ~(a & b)
            return self.and_gate(self.or_gate(a, b), -self.and_gate(a, b))
        if form == 2:  # ~((a & b) | (~a & ~b))
            return -self.or_gate(self.and_gate(a, b), self.and_gate(-a, -b))
        # ~((a | ~b) & (~a | b))
        return -self.and_gate(self.or_gate(a, -b), self.or_gate(-a, b))

    def parity(self, base_vars):
        """Literal equal to the XOR of base_vars, reusing shared sub-results."""
        key = frozenset(base_vars)
        if len(key) == 1:
            return next(iter(key))
        if key not in self.parity_of:
            vs = list(key)
            self.rng.shuffle(vs)
            split = self.rng.choice([1, len(vs) // 2]) if len(vs) > 2 else 1
            left = self.parity(vs[:split])
            right = self.parity(vs[split:])
            self.parity_of[key] = self.xor_gadget(left, right)
        return self.parity_of[key]


def build(rng):
    base = list(range(1, N_BASE + 1))
    value = {v: rng.random() < 0.5 for v in base}

    # Independent XOR equations, preferring uncovered variables so every base
    # variable appears in at least one equation.
    basis = {}
    covered = set()
    xors = []
    while len(xors) < N_BASE - N_FREE:
        uncovered = [v for v in base if v not in covered]
        first = rng.choice(uncovered) if uncovered else rng.choice(base)
        vs = [first] + rng.sample([v for v in base if v != first], XOR_LEN - 1)
        row = 0
        for v in vs:
            row |= 1 << v
        while row and (row.bit_length() - 1) in basis:
            row ^= basis[row.bit_length() - 1]
        if not row:
            continue
        basis[row.bit_length() - 1] = row
        covered.update(vs)
        xors.append((vs, sum(value[v] for v in vs) % 2))
    if covered != set(base):
        return None

    circuit = Circuit(rng, value)
    for vs, rhs in xors:
        out = circuit.parity(vs)
        circuit.clauses.append([out if rhs else -out])

    seen = set()
    while len(seen) < N_ORDINARY:
        vs = rng.sample(base, 3)
        clause = [v if rng.random() < 0.5 else -v for v in vs]
        key = frozenset(clause)
        if key in seen or not any(value[abs(l)] == (l > 0) for l in clause):
            continue
        seen.add(key)
        circuit.clauses.append(clause)

    assert all(any(circuit.lit_value(l) for l in c) for c in circuit.clauses)
    ordinary = [tuple(c) for c in circuit.clauses[-N_ORDINARY:]]
    if count_solutions(xors, ordinary) != 1:
        return None
    return circuit.nvars, circuit.clauses


def count_solutions(xors, ordinary):
    """Count base-variable solutions of the XOR system + ordinary clauses."""
    pivots = solve.gaussian_elimination(xors)
    free = [v for v in range(1, N_BASE + 1) if v not in pivots]
    bit = {v: i for i, v in enumerate(free)}
    affine = {v: (1 << bit[v], 0) for v in free}
    for p, (row, rhs) in pivots.items():
        affine[p] = (sum(1 << bit[v] for v in free if row >> v & 1), rhs)
    checks = [[(affine[abs(l)][0], (l > 0) ^ affine[abs(l)][1]) for l in c] for c in ordinary]
    return sum(
        all(any((d & m).bit_count() & 1 == t for d, t in lits) for lits in checks)
        for m in range(1 << len(free))
    )


def write_dimacs(path, nvars, clauses):
    with open(path, "w") as f:
        f.write(f"p cnf {nvars} {len(clauses)}\n")
        for clause in clauses:
            f.write(" ".join(map(str, clause)) + " 0\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=329)
    args = parser.parse_args()

    seed = args.seed
    while (built := build(random.Random(seed))) is None:
        seed += 1
    nvars, clauses = built

    # Hide which variables are base vs gate: renumber and shuffle everything.
    rng = random.Random(seed + 10**6)
    perm = list(range(1, nvars + 1))
    rng.shuffle(perm)
    clauses = [[perm[abs(l) - 1] * (1 if l > 0 else -1) for l in c] for c in clauses]
    for c in clauses:
        rng.shuffle(c)
    rng.shuffle(clauses)

    raw_xors, _ = solve.extract_xors([tuple(c) for c in clauses if len(c) > 1])
    assert not [x for x in raw_xors if len(x[0]) >= 3], "XORs visible without simplification"

    values = solve.solve(nvars, [tuple(c) for c in clauses])
    assert all(any(values[abs(l)] == (l > 0) for l in c) for c in clauses)

    for out in (TASK_DIR / "environment" / "formula.cnf", TASK_DIR / "tests" / "formula.cnf"):
        write_dimacs(out, nvars, clauses)
    sizes = {}
    for c in clauses:
        sizes[len(c)] = sizes.get(len(c), 0) + 1
    print(f"seed {seed}: {len(clauses)} clauses over {nvars} variables "
          f"({N_BASE} base + {nvars - N_BASE} gate); clause sizes {dict(sorted(sizes.items()))}")


if __name__ == "__main__":
    main()
