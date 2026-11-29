Implement a small spreadsheet engine in `/app/sheet.py`, using only the Python standard library.

It is run as `python /app/sheet.py INPUT.json OUTPUT.json`. `INPUT.json` holds what a user typed into the cells of one sheet; your program must write the computed value of every one of those cells to `OUTPUT.json`. Example sheets with their expected outputs are in `/app/examples/` (`*.input.json` and `*.expected.json`). Your program will be run on many other sheets, and must follow every rule below exactly. Each sheet must be finished within 10 seconds.

## 1. Input and output

- Input: `{"cells": {"A1": "5", "B1": "=A1*2", "C1": "hello"}}`. Every value is the raw text the user typed into that cell.
- Cells are named by a column letter `A`-`Z` and a row number `1`-`99` (`A1` ... `Z99`). Input cell names are upper case. Cells that are not in the input are **empty**.
- Output: a JSON object with exactly one entry per input cell, e.g. `{"A1": 5, "B1": 10, "C1": "hello"}`:
  - a number is written as a JSON number, text as a JSON string, a boolean as `true` / `false`;
  - an error is written as an object `{"error": "#DIV/0!"}` (see section 7).
- All numbers are 64-bit floating-point numbers (like Python's `float`). Inside formulas, numbers are compared exactly (`=999999999999999<1e15` is `TRUE`). Only when your output is checked are numbers accepted within a relative tolerance of 1e-9 (absolute 1e-9 near zero).

## 2. Non-formula cells

| Typed text | Value |
|---|---|
| a number such as `5`, `-3.5`, `+2`, `.5`, `1e3`, `1.5E-2` (surrounding spaces are ignored) | that number |
| `TRUE` or `FALSE` in any letter case (surrounding spaces ignored) | that boolean |
| starts with an apostrophe, e.g. `'123` | the text after the apostrophe (`123`) |
| starts with `=` | a formula (section 3) |
| anything else, e.g. `hello` or `12abc` | that text, unchanged |

"A number" here and everywhere below means text matching: optional sign, digits with an optional decimal point (or a decimal point followed by digits), and an optional exponent (`e` or `E`, optional sign, digits). Nothing else (no `inf`, `nan`, hex, or thousands separators).

## 3. Formulas

A formula is the text after the `=`. Spaces outside string literals are ignored.

- Literals: numbers (`3`, `2.5`, `.5`, `1e-3`), strings in double quotes (`"a""b"` is the text `a"b`), `TRUE` and `FALSE` (any case).
- A reference `B7` is the value of that cell (letters and row in any case: `b7` = `B7`). A `$` may stand before the column and/or the row (`$B$7`, `B$7`, `$B7`); it does not change the value. A `$` anywhere else (e.g. `=$A`, `=A$$1`, `=$5`) does not follow the grammar (`#PARSE!`). A reference to a non-existent cell (`AA1`, `A100`, `A0`) gives `#REF!`.
- A range `A1:B3` is the rectangle between two corners (in any order). A range with a corner outside `A1`-`Z99` (e.g. `Y1:AA2`) gives `#REF!`, wherever it appears. Ranges are only allowed as function arguments; anywhere else (`=A1:B2`, `=A1:B2+1`) they give `#VALUE!`. The cells of a range are taken **row by row**: `A1:B2` is `A1, B1, A2, B2`.
- A function call `NAME(arg, arg, ...)` (name in any case, see section 6). A word that is not a function call, a reference, `TRUE` or `FALSE` (e.g. `=foo`) gives `#NAME?`.
- Operators, from **lowest** to **highest** precedence:
  1. comparison: `=  <>  <  <=  >  >=`
  2. text concatenation: `&`
  3. `+  -`
  4. `*  /`
  5. power: `^`
  6. unary minus and unary plus: `-x`, `+x`
- All binary operators are **left-associative** (so `=2^3^2` is `(2^3)^2 = 64`, and `=1<2<3` is `(1<2)<3`).
- Unary minus binds **tighter** than `^` (so `=-2^2` is `(-2)^2 = 4`, while `=2^-1` is `0.5`).
- Parentheses work as usual.
- A formula that does not follow this grammar (e.g. `=`, `=1+`, `=(1`, `=SUM(1,,2)`, `=1 2`) gives `#PARSE!`.
- A formula whose result is an empty cell (e.g. `=Z99` when Z99 is empty) has the value `0`: it is written as `0`, and other formulas that use it see the number `0` (not an empty cell; e.g. `COUNT` counts it).

## 4. Converting values

| Needed | From an empty cell | From a number | From text | From a boolean |
|---|---|---|---|---|
| a number (arithmetic, unary minus) | 0 | itself | the number if the text is a number (section 2), otherwise `#VALUE!` | `TRUE` = 1, `FALSE` = 0 |
| text (`&`, `LEN`, `CONCAT`) | `""` | integers without a decimal point (`3`, `-12`) if their absolute value is below 1e15, otherwise Python's `repr` (`0.5`, `0.1`, `1e+20`) | itself | `"TRUE"` / `"FALSE"` |
| a boolean (`IF`, `NOT`, direct `AND` / `OR` arguments) | `FALSE` | non-zero = `TRUE` | `#VALUE!` | itself |

## 5. Comparisons

- An empty cell compared with a number counts as `0`, with text as `""`, with a boolean as `FALSE`; two empty cells are equal.
- Values of different types are ordered **numbers < text < booleans** (so `=1<"a"` and `="z"<FALSE` are `TRUE`, and `=1="1"` is `FALSE`).
- Text is compared **case-insensitively** (`="a"="A"` is `TRUE`, `="b">"A"` is `TRUE`), otherwise character by character.
- Booleans: `FALSE < TRUE`.

## 6. Functions

In these rules, an argument that is a range **or a single cell reference** (like `A1`), possibly inside parentheses (`(A1)`, `((A1:B2))`), is a *reference argument*; its cells are *referenced values*. Every other argument (a literal or a computed expression such as `A1+0`) is a *direct argument*.

| Function | Rule |
|---|---|
| `SUM`, `AVERAGE`, `MIN`, `MAX` (at least 1 argument) | Use numbers only. Referenced values that are text, booleans or empty are **ignored**. Direct arguments are **converted** to numbers (section 4), so `=SUM("3", TRUE)` is 4 and `=SUM("x")` is `#VALUE!`. `AVERAGE` with no numbers gives `#DIV/0!`; `MIN` / `MAX` with no numbers give `0`. |
| `COUNT` (at least 1) | The number of values that are numbers (referenced or direct). Errors are not passed on, just not counted. |
| `COUNTA` (at least 1) | The number of values that are not empty (errors are counted, not passed on). |
| `IF(cond, a)` or `IF(cond, a, b)` | `cond` converted to a boolean. Only the chosen branch is evaluated (so `=IF(TRUE, 1, 1/0)` is 1). If `cond` is false and there is no `b`, the result is `FALSE`. |
| `AND`, `OR` (at least 1) | Referenced booleans are used, referenced numbers are converted (non-zero = `TRUE`), referenced text and empty cells are ignored. Direct arguments are converted to booleans (section 4). If no value is left, the result is `#VALUE!`. |
| `NOT(x)` | `x` converted to a boolean, negated. |
| `ROUND(x, n)` | `x` and `n` converted to numbers; `n` is truncated toward zero to an integer; it may be negative (`ROUND(1234, -2)` is 1200) and any size (`ROUND(0.5, 400)` is 0.5, `ROUND(123, -400)` is 0). Rounds **halves away from zero** (`ROUND(2.5, 0)` is 3, `ROUND(-2.5, 0)` is -3), working on the shortest decimal form of `x` (Python's `repr`), so `ROUND(1.005, 2)` is 1.01. |
| `ABS(x)` | `x` converted to a number, absolute value. |
| `LEN(x)` | the number of characters of `x` converted to text. |
| `CONCAT(...)` (at least 1) | all values (referenced and direct, in order) converted to text and joined. |
| `IFERROR(x, y)` | the value of `x`, or the value of `y` if `x` is an error. |
| `COUNTIF(area, criterion)` | the number of cells in `area` that match `criterion` (see *Criteria* below). |
| `SUMIF(area, criterion)` or `SUMIF(area, criterion, sum_area)` | the sum of the numbers in `sum_area` (default: `area`) at the positions where `area` matches. Non-numbers there are ignored; an error there is passed on. |
| `AVERAGEIF(area, criterion)` or `AVERAGEIF(area, criterion, avg_area)` | like `SUMIF`, but the average; `#DIV/0!` if no number is picked. |
| `VLOOKUP(key, table, col)` or `VLOOKUP(key, table, col, approx)` | looks up `key` in the first column of `table` and returns the value in column `col` (1 = first column) of the found row (an empty cell there gives `0`). `approx` is converted to a boolean and **defaults to `TRUE`**. Exact (`approx` false): the first row from the top whose first-column value equals `key`. Approximate (`approx` true): among the rows whose first-column value is ≤ `key`, the one with the largest first-column value (if several rows have that value, the one furthest down). Only first-column values of the same type as `key` (number, text, boolean) take part; comparisons follow section 5. No row found: `#N/A`. |
| `LEFT(text)`, `LEFT(text, k)`, `RIGHT(text)`, `RIGHT(text, k)` | the first / last `k` characters (default 1; `k` converted to a number and truncated toward zero; more than the length gives the whole text; negative `k` gives `#VALUE!`). |
| `MID(text, start, k)` | `k` characters starting at position `start` (1 = first character); `start` and `k` truncated toward zero; `start` < 1 or `k` < 0 gives `#VALUE!`; past the end gives fewer characters (or `""`). |
| `UPPER(text)`, `LOWER(text)` | upper / lower case. |
| `TRIM(text)` | removes spaces at the start and end, and replaces every run of several spaces inside by a single space (only the space character counts). |
| `SUBSTITUTE(text, old, new)` or `SUBSTITUTE(text, old, new, k)` | replaces every occurrence of `old` by `new`, or only the `k`-th occurrence. Occurrences are found from the left without overlapping (each search continues after the end of the previous occurrence, so `"aaaa"` contains `"aa"` twice). Matching is **case-sensitive**. If `old` is `""`, or there is no `k`-th occurrence, the text is unchanged. `k` < 1 gives `#VALUE!`. |

All arguments of `LEFT`, `RIGHT`, `MID`, `UPPER`, `LOWER`, `TRIM` and `SUBSTITUTE` are single values: text arguments are converted to text and number arguments to numbers (section 4), left to right.

For `COUNTIF`, `SUMIF` and `AVERAGEIF`, `area`, `sum_area` and `avg_area` must be reference arguments (otherwise `#VALUE!`), and `sum_area` / `avg_area` must have the same number of rows and columns as `area` (otherwise `#VALUE!`); cells are paired row by row. For `VLOOKUP`, `table` must be a range (otherwise `#VALUE!`); `col` < 1 gives `#VALUE!`, `col` larger than the number of columns of `table` gives `#REF!`. An empty `key` counts as `0`.

### Criteria

A criterion is a single value (an error in it is passed on). A number criterion `5` means `"=5"`, a boolean criterion `TRUE` means `"=TRUE"`, an empty cell means `""`. A text criterion starts with an optional operator (`<=`, `>=`, `<>`, `<`, `>`, `=`; the longest one that fits; none means `=`), followed by the *operand* (the rest of the text). A cell holding an error never matches. Then:

- **Empty operand** (`""` or `"="`): matches empty cells and cells whose value is the text `""`. `"<>"` matches every other cell.
- **Operand is a number** (section 2, e.g. `">=5"`, `"=1e2"`, `"< 3"`; a number too large for a float, e.g. `">1e400"`, makes the whole function `#NUM!`): a cell takes part if its value is a number or text that is a number. With `=`, it matches if equal; with `<`, `<=`, `>`, `>=`, if the comparison holds. Booleans and other text never match these.
- **Operand is `TRUE` or `FALSE`** (any case): with `=`, matches booleans with that value; `<`, `<=`, `>`, `>=` match nothing.
- **Any other operand** (text): with `=`, matches text cells equal to the operand **ignoring case**, where `*` in the operand stands for any text (also none), `?` for exactly one character, and `~` makes the next character literal (`~*`, `~?`, `~~`). With `<`, `<=`, `>`, `>=`: matches text cells by case-insensitive comparison with the operand (no wildcards).
- **`<>` (with any operand)**: matches exactly the cells (without errors) that `=` with the same operand does **not** match, including empty cells, text, numbers and booleans.

Calling a function with the wrong number of arguments gives `#VALUE!` (before any argument is evaluated). An unknown function name gives `#NAME?` (its arguments are not evaluated). Checks that a function makes on its arguments after they are handled (for example `k` < 0 in `LEFT`, `start` < 1 in `MID`, `col` < 1 in `VLOOKUP`, mismatched area sizes in `SUMIF`) come only after **all** of its arguments have been handled by the propagation rule of section 7.

## 7. Errors

| Error | When |
|---|---|
| `#DIV/0!` | division by zero (also by an empty cell); `AVERAGE` with no numbers |
| `#VALUE!` | a conversion that fails (sections 4 and 6), a wrong number of function arguments, a range outside a function argument |
| `#REF!` | a reference to a non-existent cell |
| `#NAME?` | an unknown function or word |
| `#NUM!` | `0` raised to a negative power; a negative number raised to a non-integer power; any operation or function whose result would be infinite (too large for a 64-bit float, e.g. `=10^400`, `=1e308*10`, `=SUM(1e308,1e308)`); a number that is itself too large (`1e400`, typed or in a formula, or text converted to a number) |
| `#PARSE!` | a formula that does not follow the grammar of section 3 |
| `#N/A` | `VLOOKUP` found no row |
| `#CYCLE!` | a cell that is part of a circular reference |

- **Propagation.** If a value that an operator or function needs is an error, the result is that error, unless a rule above says otherwise (`COUNT`, `COUNTA`, `IFERROR`, and the branch of `IF` that is not chosen). Operands and arguments are handled **left to right** (cells of a range row by row), and the **first problem wins**: either an error value, or a failed conversion (which counts as `#VALUE!` at that position). For example, `=1/0+"x"` is `#DIV/0!` and `="x"+1/0` is `#VALUE!`.
- **Circular references.** Build a graph with an edge from every formula cell to every cell it references, counting **all** references in its formula (in every branch of every `IF`, and every cell of every range), but not references to non-existent cells. Every cell on a cycle of this graph (including a cell that references itself) is `#CYCLE!`. A cell that is not on a cycle but uses a `#CYCLE!` cell gets the error by normal propagation (so `IFERROR` can catch it).
- A cell whose formula gives an error shows that error; cells that use it get it by propagation.
