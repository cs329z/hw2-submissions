# Implement an embedded D scripting runtime

We need a small, dependency-free scripting engine for a Python application. Its
scripts use a defined subset of the D language, especially slices, strings,
closures, and deterministic cleanup. Implement the runtime from the provided
entry-point skeleton. No parser, evaluator, or compiler implementation is supplied.

Start with [the offline reading guide](/app/docs/START_HERE.md). The complete
official D language-reference snapshot is available locally as both HTML and
searchable text. It documents the language semantics; the feature list below
defines the required subset for this task. You do not need to read every page.
The public examples are demonstrations, not the full acceptance suite.

## Deliverable and interface

Implement `evaluate(source: str, n: int) -> int` in
`/app/submission/runtime.py`. Each input is a complete D source string containing
`long entry(int n)` and any helper declarations. Execute that function with the
provided integer input and return its integer result. Each `evaluate` call starts
with fresh program globals, even when the host calls it repeatedly in one process.

You may add Python modules under `/app/submission`. Your submitted implementation
must run using Python 3.10+ and its standard library only. The host embeds it in a
process without external evaluator/compiler services. Do not invoke external
processes, load native libraries through ctypes/cffi, use the network, install
packages, or delegate evaluation to an existing D implementation at execution
time. These operations are disabled by the verifier. Only your `.py` files are
copied into the evaluation directory. Development-time tools are available;
delivery must be a self-contained Python implementation. Parsing, interpretation,
and translation into Python are all acceptable approaches.

Do not print from `evaluate`. On the required syntax or runtime errors below,
raise an ordinary Python exception. Its type and message are not prescribed.
The provided optional CLI wrapper lets you test a program with:

```sh
python3 /app/submission/run.py /app/public/slices.d 5
python3 /app/public/smoke.py
```

## Required language features

All features below may be combined. Follow ordinary D semantics, not Python's
semantics when they differ. The reference behavior was checked with LDC 1.43.0.

### Scalars, expressions, and functions

- Types: `int` (signed 32-bit), `long` (signed 64-bit), `bool`, `char` (an unsigned
  UTF-8 code unit), `string`, `void`, `size_t`, and inferred `auto` variables.
- Decimal and hexadecimal integer literals, `L` suffix, character/string literals
  and ordinary escapes (`\0`, `\n`, escaped quotes and backslash), `true`, `false`,
  and `null` for empty dynamic arrays. ASCII identifiers; UTF-8 string contents.
- Parentheses; arithmetic `+ - * / %`; comparisons; `&& || !`; bitwise `& | ^ ~`,
  shifts `<< >>`; ternary `?:`; assignments and compound arithmetic assignments;
  prefix/postfix increment/decrement; casts such as `cast(int)wide`.
  Integer division truncates toward zero, and remainder follows that division.
  Logical operators and the ternary operator short-circuit.
- Globals, local declarations, lexical block scope and legal global/local shadowing, ordinary
  functions, forward calls, recursion, and `ref` parameters. Pass ordinary
  scalars by value. Support `void` helper functions and function calls used as
  statements. Global arithmetic values default to zero.
  D forbids shadowing another local in the same function's enclosing scopes;
  valid inputs do not contain that forbidden pattern.
- Whitespace, line/block comments, and D's nested `/+ ... +/` comments. A simple
  optional `module name;` declaration can precede the program.

### Arrays and slices

- One-dimensional integer dynamic arrays (`int[]`) and static arrays (`int[N]`),
  array literals, indexing, `.length`, `auto` variables, and array-returning helpers.
- `a[lo .. hi]`, `a[]`, and `$` for the length of the indexed/sliced array. Upper
  bounds are exclusive. Empty slices are valid, including `a[$ .. $]`. Evaluate
  bounds once. Slice positions refer to the current view, including nested views.
- Slices share backing storage. Assignment and by-value parameter passing copy
  the dynamic-array descriptor, not its elements. Rebinding a parameter's slice
  does not rebind the caller's variable; element writes remain shared. A `ref`
  parameter can rebind the caller's descriptor. Returned dynamic storage and
  captured arrays must remain alive.
- Static-array assignment copies elements; slicing a static array produces a
  shared view. `.dup` creates an independent copy for these element types.
- Slice element assignment, scalar slice fill (`a[1..3] = n`), and equal-length
  slice copy (`a[1..3] = b[]`). Copying does not alias the source elements.
- `~` concatenation, `~=` append of elements/arrays, default empty dynamic arrays,
  and assigning dynamic-array `.length`. Newly grown integer elements are zero.
- Array `==`/`!=` compare contents. Tests do not depend on allocator capacity or
  on whether append/length growth reallocates shared storage. Slice copies do
  not overlap. No dangling views of returned stack-allocated static arrays occur.

### Strings

- D `string` values are immutable UTF-8 byte sequences with a stored length;
  embedded zero bytes are valid. `.length` counts bytes, not Unicode characters.
- Indexing, slicing, `$`, concatenation, append/rebinding, equality by contents,
  passing and returning strings. Comparing a `char[]` with a string compares bytes.
- `string.dup` creates a mutable `char[]`; `.idup` creates an independent immutable
  string. Mutating either copied buffer must not change the other.

### Control flow, iteration, and cleanup

- Blocks, `if`/`else`, `while`, `do`/`while`, ordinary `for`, `break`, `continue`,
  and `return`, including nesting.
- `foreach` and `foreach_reverse` over arrays and integer ranges `lo .. hi`.
  Support optional index/value pairs, inferred or explicitly typed loop variables,
  and `ref` value iteration. Value iteration must not mutate source elements.
- `scope(exit) statement` or `scope(exit) { ... }`. Register guards only when
  reached; run them in reverse order on leaving that block normally or through
  `return`, `break`, or `continue`. Unwind only scopes that the control transfer
  exits. A loop-body block has a fresh activation each iteration. Guards read
  captured variables' current values at cleanup time. Save a return expression's
  value before running the guards; a returned slice still shares its elements.
- Guards do not themselves transfer control. Exception handling and
  `scope(success)`/`scope(failure)` are outside this subset.

### Closures and delegates

- Delegate types such as `int delegate(int)`, typed arrow lambdas
  `(int x) => x + bias`, block delegates `delegate(int x) { ... }`, and nested
  named functions. Pass delegates as arguments and call them like functions.
- Capture lexical variables by reference, preserving their storage after the
  defining function returns. Captured mutation persists across calls. Separate
  factory calls have separate environments. Caller-side name shadowing does not
  change a function's lexical bindings. Captured slices preserve storage aliasing.

### Required failures

- Raise on out-of-bounds array indexing, invalid slice endpoints or reversed
  ranges, failed `assert(condition)`, and malformed expression syntax such as a
  missing operand. Do not silently use Python's negative indexing or slice clipping.

## Boundaries and acceptance

Programs are small and deterministic; loops terminate. Arithmetic stays in range
apart from explicitly requested integer narrowing casts. There is no undefined
behavior or reliance on expression-order ambiguities. The subset does not require
imports/standard-library calls, classes, structs, associative arrays, templates,
floating-point arithmetic, pointers, inline assembly, concurrency, or full D
compiler conformance. Out-of-subset syntax need not be supported.

The verifier exercises the listed behaviors with independent programs and multiple
inputs, including combinations and error cases. It checks returned values and
failure behavior, not implementation text or AST structure. Reward is 1 only if
all checks pass, otherwise 0. Changing public tests or documentation cannot change
the verifier's answers. Complete the runtime, test it, and fix failures before
finishing.
