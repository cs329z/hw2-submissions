# easysat-assignment

The agent gets `/app/formula.cnf`, a satisfiable CNF formula with 1,814
variables and 5,132 clauses. It must write a satisfying assignment to
`/app/assignment.txt` without using an existing SAT or constraint solver.

## How the formula is built (`generate.py`)

The formula starts from a planted assignment of 200 base variables.

- **Hidden XOR system:** 180 linearly independent 4-variable XOR constraints
  that together cover all 200 base variables, leaving 20 free dimensions.
  - Each constraint is written as a circuit, not as raw clauses: a tree of
    2-input XOR gadgets built from AND/OR gates (Tseitin encoding).
  - Each gadget uses one of four randomly chosen forms:
    `(a∧¬b)∨(¬a∧b)`, `(a∨b)∧¬(a∧b)`, `¬((a∧b)∨(¬a∧¬b))` and
    `¬((a∨¬b)∧(¬a∨b))`, with inputs sometimes both negated.
  - Partial XORs are shared between constraints.
  - A unit clause fixes each circuit's output to its constraint's parity.
  - This adds 1,614 gate variables.
- **Ordinary clauses:** 110 random 3-SAT clauses over the base variables,
  satisfied by the planted assignment. Seeds are skipped until the formula has
  exactly one satisfying assignment.

All variables, base and gate, are renumbered at random, and clauses and
literals are shuffled. Every clause has 1 to 3 literals, and grouping clauses
by variable set reveals no XOR constraints; `generate.py` asserts this.

Regenerate with `python3 generate.py` (default seed 329; seed 330 is the first
that passes). This rewrites both `environment/formula.cnf` and the verifier's
copy `tests/formula.cnf`.

## Intended solution path (`solution/solve.py`)

The oracle doesn't look for specific gate shapes:

1. Unit propagation and bounded variable elimination (eliminate a variable
   when its non-tautological resolvents don't outnumber its clauses) remove the
   gate variables. Eliminating the gates leaves the XOR constraints in direct
   form, as clause groups over the same variables.
2. Grouping clauses by variable set recovers about 170 XOR constraints.
3. Gaussian elimination over GF(2) writes the remaining variables as affine
   functions of the free variables.
4. Brute force the free variables against the non-XOR clauses.
5. Reconstruct the eliminated variables in reverse order.

The oracle runs in under 1 second. Recognising the gate patterns directly and
rebuilding each XOR is an equally valid route.

## Why generic search fails

Parity constraints are a classic hard case for resolution, and so for DPLL and
CDCL, and also for local search. The gate encoding also hides the
clause-grouping shortcut that an earlier, direct-encoding version of this task
exposed. Measured on this formula on a laptop, with a 300-second limit each:

| Method | Result |
|---|---|
| Python DPLL (unit propagation + most-frequent-variable branching) | timeout, 17k nodes |
| WalkSAT in Python | timeout, 39.7M flips, best 51 unsatisfied clauses |
| MiniSat 2.2 (native CDCL, via PySAT) | timeout |
| Glucose 4 (native CDCL, via PySAT) | timeout |
| CaDiCaL 1.9.5 (native CDCL, via PySAT) | SAT in 223.5 s, 4.7M conflicts |

A state-of-the-art native CDCL solver eventually gets through. A homemade one
would need millions of conflicts with comparable heuristics, which is far
beyond what an agent can write and run within the 900-second agent timeout.
CryptoMiniSat (Gaussian elimination built in) is also likely to solve it. The
instructions forbid both.

## Verification

`tests/test_outputs.py` reads the formula from `/tests/formula.cnf`. This copy
is uploaded only after the agent finishes, so editing `/app/formula.cnf` has no
effect. The test checks that every variable 1..n is assigned exactly once and
that every clause is satisfied. Reward is binary. The no-solver rule in the
instructions is not checked automatically; check trajectories for solver
installs or imports.
