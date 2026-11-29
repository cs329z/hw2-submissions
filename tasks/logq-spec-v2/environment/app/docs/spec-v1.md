# logq filter language, version 1

Superseded by [version 2](spec-v2.md). Kept for reference.

A filter is evaluated against one log record, a JSON object, and is either
true or false for it.

## Syntax

```
query      := term ( ("and" | "or") term )*
term       := "not" term | "(" query ")" | comparison
comparison := path op value | path "~" string | path "in" list
op         := "=" | "!=" | "<" | "<=" | ">" | ">="
value      := number | string | bareword
list       := "[" value ( "," value )* "]"
```

- `and` and `or` have the same precedence and are applied left to right.
- Keywords (`and`, `or`, `not`, `in`) are lowercase.
- A path is a field name, or several joined by `.` to reach into nested
  objects: `user.region`.
- Numbers are unsigned: `503`, `0.25`.
- Strings are enclosed in double quotes and cannot contain a double quote.
- A bareword is an unquoted word used as a string: `level = error`.

## Evaluation

- Values are compared as JSON values. Ordering comparisons between values of
  different types are false.
- A missing field is not equal to anything, so `!=` is true for it and every
  other comparison is false.
- `path ~ "pattern"` is true when the field is a string containing the
  pattern; `*` in the pattern matches any run of characters.
- `path in [a, b]` is true when the field equals one of the listed values.

## Errors

`logq.compile` raises `logq.QueryError` for an invalid query. The command
line prints `logq: error: <message>` and exits with status 1.
