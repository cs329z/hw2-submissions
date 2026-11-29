# plan-diagram-reading

Original task for CS329Z Assignment 2 (Section 4).

The planning file of an office move is lost; only the exported diagram survives
(`plan.png`: 46 task boxes, 93 arrows, drawn by Graphviz and not edited). The
agent must list the direct prerequisites of every task in
`/app/output/prerequisites.csv`. The verifier compares each row with the arrows
the diagram was drawn from; the reward is 1 only when all 46 rows are right.

| path | what it is |
|---|---|
| `instruction.md` | what the agent is told |
| `environment/` | Dockerfile, `plan/plan.png` and `plan/tasks.csv` |
| `solution/solve.py` | reference solution: finds the boxes, reads their names with OCR, removes boxes and arrowheads, thins the lines and follows each one from box to box, continuing along the same smooth curve where lines cross. Its limits are stated at the top of the file |
| `tests/` | verifier and the answer key |
| `dev/make_plan.py` | draws the diagram and writes the task list and answer key (not used at run time; needs Graphviz) |
| `dev/select_diagram.py` | how the diagram was chosen: the first seed whose arrowheads all stand alone, whose arrows never run on top of each other for long, and which the reference solution reads completely |
| `dev/check_task.py` | feeds the verifier correct and deliberately wrong answer sheets |
