# Scripting engine: required Lua 5.4 subset

`lua.py` must run Lua scripts exactly like the reference interpreter,
**PUC-Rio Lua 5.4**, for the language subset below. Where this document does
not spell out a detail, the behaviour of Lua 5.4 (see the Lua 5.4 Reference
Manual) is the specification.

```
python3 lua.py SCRIPT.lua
```

runs the script and writes to standard output exactly what `lua5.4 SCRIPT.lua`
writes. Scripts in our test-suite always finish normally (an error that is
not caught by `pcall` does not occur at top level).

## 1. Lexical elements

- Names, all Lua 5.4 keywords (`goto` and labels are **not** used).
- Comments: `-- line` and long comments `--[[ ... ]]`, `--[==[ ... ]==]`.
- Strings: `'...'`, `"..."` with escapes `\n \t \r \a \b \f \v \\ \" \' \z`
  `\ddd` (decimal), `\xXX`, `\u{XXX}`, and line continuation `\` + newline;
  long strings `[[...]]`, `[==[...]==]` (a newline right after the opening
  bracket is skipped). Scripts only contain ASCII outside string escapes.
- Numbers: decimal integers, hexadecimal integers (`0xFF`), decimal floats
  (`3.0`, `.5`, `1e10`, `2E-3`), hexadecimal floats are not used. A decimal
  integer literal that does not fit in 64 bits is a float; a hexadecimal
  integer literal wraps around modulo 2^64 (`0xffffffffffffffff == -1`).

## 2. Values and types

`nil`, booleans, **integers** (64-bit, two's-complement wrap-around on
overflow) and **floats** (IEEE double) as the two number subtypes, strings,
tables, functions (Lua functions with closures/upvalues and built-ins), and
coroutines (`thread`). `type` returns `"nil"`, `"boolean"`, `"number"`,
`"string"`, `"table"`, `"function"`, `"thread"`.

## 3. Statements and expressions

- Chunks, blocks, `do ... end`, `local` (with attribs `<const>` and
  `<close>` **not** used), multiple assignment (`a, b = b, a`), `while`,
  `repeat ... until` (the condition sees the block's locals), `if/elseif/else`,
  numeric `for` (integer loop when start and step are integers, float loop
  otherwise; the loop variable is a fresh local each iteration), generic
  `for` (iterator function, state, control), `break`, `return` (also with
  multiple values and in the middle of a function only as the last
  statement of a block), `function` statements including `a.b.c = ...`
  forms and methods `function obj:m() end`, `local function` (recursive).
- Expressions: all Lua 5.4 operators with their precedence and
  associativity: `or and`, comparisons `< > <= >= ~= ==`, bitwise
  `| ~ & << >>`, concatenation `..` (right associative), `+ -`,
  `* / // %`, unary `not # - ~`, exponentiation `^` (right associative,
  binds tighter than unary minus on its left: `-2^2 == -4`).
- Varargs `...` in functions and in the main chunk, `select('#', ...)`,
  `select(n, ...)` (including negative `n`), `{...}`, `table.pack`.
- Function calls `f(...)`, `f{...}`, `f"str"`, method calls `o:m(...)`,
  multiple results expanded only in the last position of an argument list,
  table constructor, or assignment/return list; parenthesised calls are
  truncated to one value.
- Table constructors with positional fields, `name = v`, `[expr] = v`,
  separators `,` and `;`.

## 4. Arithmetic and conversions (as in Lua 5.4)

- `+ - * // %` on two integers give an integer (wrap-around); with a float
  operand they give a float. `/` and `^` always give floats.
- `//` is floor division; `%` has the sign of the divisor. For integers,
  `a % b == a - (a // b) * b`. For floats, Lua computes C `fmod(a, b)` and,
  if the result is nonzero and its sign differs from `b`'s, adds `b`
  (so `5.5 % -2 == -0.5` and `-1 % math.huge == math.huge`). Integer `//` or
  `%` by zero is an error; float division by zero gives `inf`, `-inf` or
  `nan`, and `^` with a negative base and a non-integer exponent gives `nan`
  (as C `pow` does).
- Bitwise operators work on integers (floats with an exact integer value
  are converted; other floats and all strings are an error); shifts by ≥ 64
  give 0; `>>` is logical; negative shift counts shift the other way.
- Strings are converted to numbers in arithmetic (`"10" + 1 == 11`,
  `"3.0" + 1 == 4.0`, `" 0x10 " + 0 == 16`) and numbers to strings in
  concatenation.
- Comparing an integer with a float compares their exact mathematical
  values. `==` between different types is false; `<` between a number and a
  string is an error.
- **Number to string** (`tostring`, `print`, `..`): integers in decimal;
  floats as with C `printf("%.14g")`, adding `.0` when the result looks like
  an integer (`3.0`, `1e+15`, `-0.0`, `0.1`, `1e+100`); `inf`, `-inf`.
  (`nan` is never printed by the tests.)
- `tonumber(s)` and `tonumber(s, base)` as in Lua 5.4 (returns `nil` for
  invalid input), `math.tointeger`, `math.type`.

- **Table keys:** a float key with an integral value is converted to the
  corresponding integer (`t[1.0]` and `t[1]` are the same field, and
  `next`/`pairs` return it as the integer `1`).

## 5. Metatables

`setmetatable`, `getmetatable` (honouring `__metatable`), and the metamethods
`__index` (table or function, chains), `__newindex` (table or function),
`__call`, `__add __sub __mul __div __mod __pow __unm __idiv`,
`__band __bor __bxor __shl __shr __bnot`, `__concat`, `__len`, `__eq`,
`__lt`, `__le`, `__tostring`, `__name` (only via `__tostring` in tests).
When there is no `__le` metamethod, `a <= b` falls back to `not (b < a)`
using `__lt`, as in the reference interpreter (Lua 5.4 built with its default
5.3-compatibility option).
Strings have a metatable whose `__index` is the `string` table
(`("x"):rep(3)`). `rawget`, `rawset`, `rawequal`, `rawlen`.

## 6. Standard library

- Basic: `print`, `type`, `tostring`, `tonumber`, `ipairs`, `pairs`, `next`,
  `select`, `rawget`, `rawset`, `rawequal`, `rawlen`, `setmetatable`,
  `getmetatable`, `assert`, `error`, `pcall`, `unpack` is **not** global (use
  `table.unpack`).
- `string`: `len sub upper lower rep reverse byte char format find match
  gmatch gsub`. Patterns are full **Lua patterns**: character classes `%a %c
  %d %g %l %p %s %u %w %x` (and their upper-case complements), `%` escapes,
  `.`, sets `[...]`/`[^...]` with ranges and classes, quantifiers `* + - ?`,
  anchors `^` (and `$` at the end), captures including position captures
  `()`, back-references `%1`–`%9`, `%b()`, `%f[set]`. `gsub` replacement may
  be a string (with `%0`–`%9` and `%%`), a table, or a function; optional max
  number of replacements; returns the string and the count. `find` supports
  `init` (also negative) and `plain`. `string.format` supports `%d %i %c %x
  %X %o %e %E %f %g %G %q %s %a %%` (`%q` is only used with strings and
  integers) with flags `- + space # 0`, width and
  precision as in C (`%s` uses `tostring`; `%d` requires a number with an
  integer value).
- `table`: `insert` (2 and 3 arguments), `remove` (1 and 2 arguments),
  `concat` (sep, i, j), `sort` (with or without comparator), `unpack` (i, j),
  `pack` (sets `n`).
- `math`: `abs ceil floor fmod max min modf sqrt exp log (with base) sin cos
  tan huge pi maxinteger mininteger tointeger type ult` (`floor`, `ceil` and
  the first result of `modf` are integers when representable;
  `math.tointeger` also accepts strings convertible to an integer).
- `coroutine`: `create resume yield status wrap isyieldable running`
  (yield across `pcall` must work; `status` returns `"suspended"`,
  `"running"`, `"normal"`, `"dead"`).
- `io.write` (writes its arguments with no separator or newline). Like the
  reference interpreter, it writes integers in decimal and floats with C
  `printf("%.14g")` **without** adding `.0` (`io.write(1.0)` writes `1`,
  while `print(1.0)` prints `1.0`).

Library functions return exactly the values Lua 5.4 returns, and no extra
ones: for example, an exhausted `gmatch` iterator returns no values (not
`nil`), and `table.remove` on an empty table returns `nil`. Errors raised by
library functions (bad arguments, invalid patterns, ...) are Lua errors that
`pcall` catches. For `%q`, strings are quoted with Lua 5.4's escapes (`\"`,
`\\`, a backslash before a newline, `\r`, `\0`, and `\ddd` for other control
characters).

## 7. Errors

`error(v)` / `error(v, level)`, `pcall(f, ...)` returning `true, results...`
or `false, error-value`, `assert(v, msg)`. Tests check that errors happen and
inspect error **values**, but they never depend on the text of messages that
your interpreter generates itself (runtime errors such as indexing `nil`),
nor on the `file:line:` position prefix that `error` adds to string messages
at levels 1 and 2. When tests print a message from `error`, it was raised
with level 0 or with a non-string value.

## 8. What the tests never depend on

- the iteration order of `pairs`/`next` over non-sequence keys (tests sort
  keys first or only use sequences);
- the order of assignments in a table constructor (no constructor assigns
  the same key twice);
- `#t` on tables with holes;
- the result of `table.sort` when the comparator is inconsistent, or the
  relative order of elements that compare equal;
- addresses in `tostring` of tables/functions/threads;
- `nan`, the garbage collector, `os`, `io` other than `io.write`, `load`,
  `require`, `string.dump`, `string.pack`, `utf8`, integer/float behaviour of
  `math.random` (not used).
