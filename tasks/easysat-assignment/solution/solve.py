"""Reference solver for easysat-assignment.

The formula hides a linear system over GF(2) inside a circuit of AND/OR gates,
plus some ordinary clauses. The solver never looks for specific gate shapes:

  1. unit propagation and bounded variable elimination (eliminate a variable
     when its non-tautological resolvents don't outnumber its clauses) strip
     the gate variables, which leaves the XOR constraints in direct form,
  2. XOR constraints are recovered by grouping clauses over the same variables,
  3. Gaussian elimination writes every remaining variable as an affine function
     of a few free variables,
  4. the free variables are brute forced against the non-XOR clauses, and
  5. eliminated variables are reconstructed in reverse order.

Usage: python3 solve.py <formula.cnf> <assignment.txt>
"""

import sys
from collections import defaultdict

MAX_FREE_VARS = 24
MAX_RESOLVENT_LEN = 8


class Unsat(Exception):
    pass


def parse_dimacs(path):
    nvars = None
    clauses = []
    current = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            if line.startswith("p"):
                nvars = int(line.split()[2])
                continue
            for tok in line.split():
                lit = int(tok)
                if lit == 0:
                    clauses.append(tuple(current))
                    current = []
                else:
                    current.append(lit)
    if current:
        clauses.append(tuple(current))
    return nvars, clauses


class Formula:
    """Clause database with occurrence lists, unit propagation, and BVE."""

    def __init__(self, clauses):
        self.clauses = {}  # id -> frozenset of literals
        self.ids = {}  # frozenset -> id
        self.occ = defaultdict(set)  # literal -> clause ids
        self.next_id = 0
        self.units = []
        self.stack = []  # ("unit"/"pure", lit) or ("elim", var, clauses)
        for clause in clauses:
            self.add(frozenset(clause))

    def add(self, clause):
        if any(-lit in clause for lit in clause) or clause in self.ids:
            return
        if not clause:
            raise Unsat()
        cid = self.next_id
        self.next_id += 1
        self.clauses[cid] = clause
        self.ids[clause] = cid
        for lit in clause:
            self.occ[lit].add(cid)
        if len(clause) == 1:
            self.units.append(cid)

    def remove(self, cid):
        clause = self.clauses.pop(cid)
        del self.ids[clause]
        for lit in clause:
            self.occ[lit].discard(cid)

    def propagate(self):
        while self.units:
            cid = self.units.pop()
            if cid not in self.clauses:
                continue
            (lit,) = self.clauses[cid]
            self.stack.append(("unit", lit))
            for other in list(self.occ[lit]):
                self.remove(other)
            for other in list(self.occ[-lit]):
                shorter = self.clauses[other] - {-lit}
                self.remove(other)
                self.add(shorter)

    def try_eliminate(self, var):
        pos, neg = list(self.occ[var]), list(self.occ[-var])
        if not pos and not neg:
            return False
        if not pos or not neg:
            lit = var if pos else -var
            self.stack.append(("pure", lit))
            for cid in pos + neg:
                self.remove(cid)
            return True
        bound = len(pos) + len(neg)
        resolvents = set()
        for p in pos:
            for n in neg:
                r = (self.clauses[p] - {var}) | (self.clauses[n] - {-var})
                if any(-lit in r for lit in r):
                    continue
                if len(r) > MAX_RESOLVENT_LEN:
                    return False
                resolvents.add(r)
                if len(resolvents) > bound:
                    return False
        removed = [self.clauses[cid] for cid in pos + neg]
        self.stack.append(("elim", var, removed))
        for cid in pos + neg:
            self.remove(cid)
        for r in resolvents:
            self.add(r)
        self.propagate()
        return True

    def simplify(self):
        self.propagate()
        changed = True
        while changed:
            changed = False
            variables = sorted(
                {abs(lit) for c in self.clauses.values() for lit in c},
                key=lambda v: len(self.occ[v]) + len(self.occ[-v]),
            )
            for var in variables:
                if self.try_eliminate(var):
                    changed = True


def extract_xors(clauses):
    """Split clauses into XOR constraints (vars, rhs) and other clauses.

    A clause over variables V is falsified by exactly one assignment of V. A
    group of 2^(k-1) clauses over the same k variables whose falsifying
    assignments all have the same parity encodes "XOR of V = other parity".
    """
    groups = defaultdict(list)
    for clause in clauses:
        groups[frozenset(abs(l) for l in clause)].append(clause)

    xors, ordinary = [], []
    for variables, group in groups.items():
        k = len(variables)
        forbidden = {tuple(sorted((abs(l), l < 0) for l in c)) for c in group}
        parities = {sum(value for _, value in a) % 2 for a in forbidden}
        if k >= 2 and len(forbidden) == 2 ** (k - 1) and len(parities) == 1:
            xors.append((sorted(variables), 1 - parities.pop()))
        else:
            ordinary.extend(group)
    return xors, ordinary


def gaussian_elimination(xors):
    """Return {pivot var: (row mask, rhs)} in reduced row echelon form."""
    pivots = {}
    for variables, rhs in xors:
        row = 0
        for v in variables:
            row ^= 1 << v
        for p, (prow, prhs) in pivots.items():
            if row >> p & 1:
                row ^= prow
                rhs ^= prhs
        if row == 0:
            if rhs:
                raise Unsat()
            continue
        p = row.bit_length() - 1
        for q, (qrow, qrhs) in list(pivots.items()):
            if qrow >> p & 1:
                pivots[q] = (qrow ^ row, qrhs ^ rhs)
        pivots[p] = (row, rhs)
    return pivots


def solve_reduced(clauses):
    """Solve XOR-heavy clauses: Gaussian elimination + brute force."""
    xors, ordinary = extract_xors(clauses)
    pivots = gaussian_elimination(xors)
    variables = {abs(l) for c in clauses for l in c}
    free = sorted(variables - set(pivots))
    if len(free) > MAX_FREE_VARS:
        raise RuntimeError(f"{len(free)} free variables; too many to brute force")

    free_bit = {v: i for i, v in enumerate(free)}
    affine = {v: (1 << free_bit[v], 0) for v in free}
    for p, (row, rhs) in pivots.items():
        affine[p] = (sum(1 << free_bit[v] for v in free if row >> v & 1), rhs)

    # A literal is true iff parity(dep & m) == target.
    checks = [
        [(affine[abs(l)][0], (l > 0) ^ affine[abs(l)][1]) for l in c] for c in ordinary
    ]
    for m in range(1 << len(free)):
        for lits in checks:
            for dep, target in lits:
                if (dep & m).bit_count() & 1 == target:
                    break
            else:
                break
        else:
            return {
                v: bool((dep & m).bit_count() & 1 ^ const)
                for v, (dep, const) in affine.items()
            }
    raise Unsat()


def _satisfied(clause, values):
    return any(values[abs(l)] == (l > 0) for l in clause)


def solve(nvars, clauses):
    formula = Formula(clauses)
    formula.simplify()
    values = solve_reduced(list(formula.clauses.values()))

    on_stack = {abs(e[1]) for e in formula.stack}
    for v in range(1, nvars + 1):
        if v not in values and v not in on_stack:
            values[v] = False
    for entry in reversed(formula.stack):
        if entry[0] in ("unit", "pure"):
            values[abs(entry[1])] = entry[1] > 0
        else:
            _, var, removed = entry
            values[var] = False
            if not all(_satisfied(c, values) for c in removed):
                values[var] = True
    assert all(_satisfied(c, values) for c in clauses), "reconstruction failed"
    return values


def main():
    nvars, clauses = parse_dimacs(sys.argv[1])
    values = solve(nvars, clauses)
    with open(sys.argv[2], "w") as f:
        f.write(" ".join(str(v if values[v] else -v) for v in range(1, nvars + 1)))
        f.write("\n")


if __name__ == "__main__":
    main()
