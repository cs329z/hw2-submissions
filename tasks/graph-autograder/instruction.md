# Audit the autograder

Programming Assignment 4 (shortest paths) will be released to students soon, and the course staff suspect that its autograder in `/app/autograder/` grades some submissions incorrectly. No student submissions have been collected yet. Audit the autograder against the assignment handout, `/app/spec/ASSIGNMENT.md`, and fix the problems you find.

Requirements:
- Grades follow the handout's grading rules exactly.
- A submission's grade depends only on that submission: not on other submissions in the same run, their order, or the other tests in the suite and their order.
- The command-line interface, report format (see `/app/README.md`) and point values stay the same.
- Do not modify `spec/` or `suite/official.json`.

The autograder will be run on student submissions and test suites in the formats described in the handout and the README. Student code is untrusted: it may do anything a Python function can do.
