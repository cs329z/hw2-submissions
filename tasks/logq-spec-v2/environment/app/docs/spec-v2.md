# logq filter language, version 2 (DRAFT)

Version 2 is the behavior of the Observability dashboard's query bar. The
`logq` command line and Python library must behave the same way, so a query
saved in one gives the same results in the other. Where this document differs
from [version 1](spec-v1.md), this document wins. `CHANGELOG.md` lists the
differences.

**Status: draft.** The dashboard team has not finished writing this up.
Everything stated here is correct, but the draft does not cover every
detail, and wherever it is silent the dashboard's actual behavior is the
definition. The dashboard's query engine is available as a command-line
tool, `dashq`, with the same interface as `logq` (section 6), for checking
what the dashboard does.

A filter is evaluated against one log record, a JSON object, and is either
true or false for it.

## 1. Lexical structure

1.1 **Whitespace.** Spaces and tabs separate tokens and are otherwise ignored.

1.2 **Keywords.** `and`, `or`, `not`, `in`, `true` and `false` are keywords.
Keywords are case-insensitive: `AND`, `And` and `and` are the same keyword.
A keyword is never a field name or a bareword.

1.3 **Paths.** A path is an identifier (`[A-Za-z_][A-Za-z0-9_]*`), or several
identifiers joined by `.` with no whitespace: `user.region`. Paths are
case-sensitive.

1.4 **Numbers.** A number is an optional `-`, one or more digits, and an
optional fraction (`.` followed by one or more digits): `503`, `-2`, `0.25`.
A number may end in a duration suffix, which multiplies it to milliseconds:
`ms` (×1), `s` (×1000), `m` (×60000), `h` (×3600000). So `1.5s` is the number
1500 and `2m` is 120000. Suffixes are lowercase. A number must not be
immediately followed by a letter, digit, `_` or `.` other than as part of the
forms above: `5x`, `1.`, `1.2.3`, `5e2` and `3sec` are invalid numbers.

1.5 **Strings.** A string is enclosed in double quotes. Inside a string, a
backslash starts an escape sequence:

| Escape | Meaning |
|---|---|
| `\"` | a double quote |
| `\\` | a backslash |
| `\n` | a newline |
| `\t` | a tab |
| `\*` | a literal `*` (see 4.8) |
| `\?` | a literal `?` (see 4.8) |

Any other character after a backslash is an invalid escape. A string with no
closing quote, including one whose last character is a lone backslash, is an
unterminated string.

1.6 **Operators and punctuation.** `=`, `!=`, `<`, `<=`, `>`, `>=`, `~`, `(`,
`)`, `[`, `]` and `,`. Tokens are read longest first, so `<=` is one token and
`==` is two `=` tokens. Any other character outside a string, such as a lone
`!` or `-` not followed by a digit, is an unexpected character.

1.7 **Columns.** Positions in a query are columns, as the dashboard reports
them. The first character is column 1, and in ASCII text each character is
one column.

## 2. Grammar

```
query      := or_expr
or_expr    := and_expr ( "or" and_expr )*
and_expr   := not_expr ( "and" not_expr )*
not_expr   := "not" not_expr | primary
primary    := "(" or_expr ")" | function | comparison
function   := "exists" "(" path ")"
comparison := path op value | path "~" string | path "in" list
op         := "=" | "!=" | "<" | "<=" | ">" | ">="
value      := number | string | bareword | "true" | "false"
bareword   := an identifier that is not a keyword (no dots)
list       := "[" value ( "," value )* "]"
```

2.1 **Precedence.** `not` binds tighter than `and`, and `and` binds tighter
than `or`. `a = 1 or b = 1 and c = 1` means `a = 1 or (b = 1 and c = 1)`, and
`not a = 1 and b = 1` means `(not a = 1) and b = 1`. Parentheses override
precedence.

2.2 **Values.** A bareword is a string: `level = error` is the same as
`level = "error"`. `true` and `false` are booleans. A list holds at least one
value.

2.3 **Functions.** `exists` is the only function. An identifier followed by
`(` that is not `exists` is an unknown function. Function names are
case-sensitive.

## 3. Field lookup

3.1 A path is looked up by following each identifier as a key into nested
objects. The field is **missing** if any key is absent or any value along the
way, other than the last, is not an object. Paths do not reach into arrays:
`items.id` is missing when `items` is an array.

3.2 Comparisons (section 4) treat a field whose value is `null` exactly like
a missing field.

3.3 `exists(path)` is true when the record has the field.

## 4. Comparisons

4.1 **Missing fields.** Every comparison on a missing field is false. This
includes `!=`, `~` and `in`. (So `region != eu` is false for a record without
`region`, while `not region = eu` is true.)

4.2 **Equality** (`=`) between a field value and a literal:

- Two numbers are equal when numerically equal (`1` equals `1.0`). All
  numbers, in records and in queries, are 64-bit floating point values.
- Two strings are equal when identical. Comparison is case-sensitive.
- Two booleans are equal when identical.
- A number and a string are equal when the string is a numeric string (4.4)
  whose number is equal to the number. Otherwise they are not equal.
- A boolean is never equal to a number or a string. In particular `true` is
  not equal to `1`.
- An object is not equal to anything.

For a field that is present and is not an array, `!=` is true exactly when
`=` is false. Arrays are covered in 4.5.

4.3 **Ordering** (`<`, `<=`, `>`, `>=`):

- Two numbers compare numerically.
- Two strings compare lexicographically, character by character.
- A number and a numeric string (4.4) compare numerically.
- Every other combination is false, including any comparison involving a
  boolean or an object.

4.4 **Numeric strings.** A string is numeric when the dashboard can read it
as a number: `"503"`, `"-1"` and `"0.75"` are numeric, and `"abc"` and
`"1.5s"` are not. Coercion happens only between a number and a string; two
strings are always compared as strings.

4.5 **Arrays.** When the field is an array, `=`, `<`, `<=`, `>`, `>=`, `~` and
`in` are true when at least one element satisfies the comparison. Elements
are compared by the same rules as single values; elements that are `null`,
arrays or objects never satisfy these comparisons.

4.6 **Lists.** `path in [v1, v2, ...]` is true exactly when
`path = v1 or path = v2 or ...` is true.

4.7 **Literal types.** The literal's type comes from how it is written:
`503` and `1.5s` are numbers, `"503"` and `error` are strings, `true` is a
boolean. Escapes in a string used with `=` or another comparison simply
produce their characters: `"a\*b"` is the string `a*b`.

4.8 **Patterns** (`~`). The right side of `~` must be a string. The pattern
matches when it matches the **entire** field value:

- `*` matches any sequence of characters, including none.
- `?` matches exactly one character.
- `\*` and `\?` match a literal `*` and `?`.
- No other character is special: `.`, `[`, `+` and `(` are not wildcards.

A `~` comparison on a number, boolean or object is false.

## 5. Errors

5.1 `logq.compile` raises `logq.QueryError` for an invalid query. Errors are
raised when compiling, never when matching. The error has an integer
attribute `column`, and `str(error)` starts with `column N: ` followed by a
human-readable message (the message text is not part of this spec).

5.2 The column (1.7) of an error is:

| Error | Column |
|---|---|
| Unexpected character | that character |
| Unterminated string | the opening quote |
| Invalid escape | the backslash |
| Invalid number | the first character of the number (including `-`) |
| Unknown function | the first character of the function name |
| Right side of `~` is not a string | the first character of that token |
| Any other unexpected token | the first character of that token |
| Query ends too early | one past the last character |

5.3 The whole query is tokenized before it is parsed. If tokenizing fails,
that error is reported, even when a parse error would occur earlier in the
query.

## 6. Command line

```
logq [--count] [--fields LIST] [--sort [-]FIELD] QUERY [FILE ...]
```

Options come before QUERY, in any order.

`logq` is also available as `python -m logq`.

6.1 Records are read from each FILE in order, or from standard input if no
FILE is given. A FILE of `-` means standard input.

6.2 Each line is one JSON object. Blank lines are ignored. A line that is not
valid JSON, or is valid JSON but not an object, is skipped with a warning on
standard error.

6.3 Each matching line is printed to standard output exactly as it appeared
in the input. With `--count`, only the number of matching lines is printed.

6.4 **`--fields LIST`.** `LIST` is a comma-separated list of paths (1.3), such
as `--fields path,user.region`. Instead of the original line, each matching
record is printed as a one-line JSON object holding just those fields, keyed
by path, in the order listed. Fields the record doesn't have
are left out. The JSON is written the way the dashboard writes it.

6.5 **`--sort FIELD`.** Matching records are printed in order of the value of
`FIELD` (a path), ascending; `--sort -FIELD` sorts descending. Records with
equal values keep their input order. `--sort` can be combined with
`--fields`.

6.6 Exit status: `0` if at least one line matched, `1` if none matched, `2`
if the query or an option is invalid, or a FILE cannot be read. For an invalid query,
`logq` prints `logq: error: column N: <message>` to standard error and
nothing to standard output.
