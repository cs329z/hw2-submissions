# D reference reading guide

The agent starts with an empty runtime interface, not a compiler implementation.
The task's `instruction.md` defines the required subset. This folder preserves all
48 pages linked by the official language-reference navigation, including features
outside this task. HTML files retain the original page contents; matching `.txt`
files extract the main article for terminal reading. `manifest.json` records
source URLs and SHA256 hashes. The accompanying documentation license is retained
in `LICENSE.txt`.

Suggested reading order:

1. [Arrays and strings](arrays.txt): slices, copying, concatenation, length, strings.
2. [Functions](function.txt): parameters, nested functions, delegates, closures.
3. [Statements](statement.txt): loops, foreach, scope guards, return/break/continue.
4. [Expressions](expression.txt): operators, casts, evaluation, array expressions.
5. [Types](type.txt), [declarations](declaration.txt), [lexical rules](lex.txt).
6. [Grammar](grammar.txt) when implementing the parser.

Search individual files instead of dumping the entire specification:

```sh
grep -n -i 'slicing\|copying\|strings' /app/docs/arrays.txt
grep -n -i 'closure\|delegate\|nested' /app/docs/function.txt
grep -n -i 'scope guard\|foreach' /app/docs/statement.txt
```

Official online index: https://dlang.org/spec/spec.html
Snapshot date: 2026-11-23. Behavioral reference: LDC 1.43.0.
