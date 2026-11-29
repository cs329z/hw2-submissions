# Satisfying Assignment for a CNF Formula

`/app/formula.cnf` is a satisfiable Boolean formula in DIMACS CNF format. Its
`p cnf <variables> <clauses>` header gives the number of variables `n`;
variables are numbered 1 to `n`. Find an assignment of true/false to every
variable that satisfies every clause.

Write the assignment to `/app/assignment.txt` as whitespace-separated signed
integers, one literal per variable: `v` means variable `v` is true and `-v`
means it is false. Every variable from 1 to `n` must appear exactly once. A
trailing `0` (as in a DIMACS solution line) is allowed. For example:

```
1 -2 3 -4 ... n
```

Any satisfying assignment is accepted.

You are not allowed to use SAT solvers or other constraint solvers. Do not
install or call existing solver packages or binaries (for example PySAT,
pycosat, CryptoMiniSat, MiniSat, CaDiCaL, Glucose, Z3, or OR-Tools). Write your
own code to find the assignment.
