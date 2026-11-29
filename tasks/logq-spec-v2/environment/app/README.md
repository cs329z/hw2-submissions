# logq

Filter JSON-lines logs from the command line or from Python.

```
$ logq 'level = error and status >= 500' samples/app.log
```

```python
import logq

f = logq.compile('level = error and status >= 500')
f.matches({"level": "error", "status": 503})  # True
```

The query language is defined in `docs/` (`spec-v1.md`, `spec-v2.md`).

## Layout

```
logq/lexer.py      tokens
logq/parser.py     tokens -> syntax tree (logq/ast.py)
logq/evaluator.py  syntax tree + record -> bool
logq/glob.py       `~` patterns
logq/cli.py        command line
tests/             unit tests
samples/app.log    example input
```

## Tests

```
python -m unittest discover -s tests
```
