# Shortest-paths autograder

Grades student solutions to Programming Assignment 4 (`spec/ASSIGNMENT.md`).

## Layout

```
autograder/     the autograder package
spec/           the assignment handout given to students (grading rules included)
suite/          test suites; official.json is the suite used for real grades
```

A submission is a directory containing the student's `solution.py` plus any helper modules it imports (see `spec/ASSIGNMENT.md`). Submissions can live anywhere; the student's name is the directory name.

## Usage

```
python3 -m autograder [--suite SUITE] [--output REPORT] [--quiet] SUBMISSION_DIR...
```

- `SUBMISSION_DIR`: one or more submission directories. Submissions are graded and reported in the order given.
- `--suite`: test suite JSON (default `suite/official.json`).
- `--output`: write the JSON report to this file.
- `--quiet`: do not print the summary table.

Example: `python3 -m autograder /srv/pa4/alice /srv/pa4/bob --output report.json`

## Suite format

```json
{
  "graphs": {"campus": {"A": {"B": 2}, "B": {}}},
  "tests": [
    {"name": "campus_A_B", "graph": "campus", "source": "A", "target": "B",
     "distance_points": 6, "path_points": 9}
  ]
}
```

Several tests may share one named graph. Each test awards `distance_points` and `path_points` as described under "Grading" in `spec/ASSIGNMENT.md`.

## Report format

```json
{
  "suite": "suite/official.json",
  "max_score": 100,
  "results": [
    {
      "student": "alice",
      "score": 100,
      "max_score": 100,
      "error": null,
      "tests": [
        {"name": "campus_A_F", "distance_points": 6, "path_points": 9,
         "max_points": 15, "status": "ok"}
      ]
    }
  ]
}
```

`results` follows the order of the submission directories on the command line, and `tests` follows the suite order. `error` is set (and every test scores 0) when a submission cannot be loaded, for example a missing file or a syntax error.
