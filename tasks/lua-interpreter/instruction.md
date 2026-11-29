# Build an embedded Lua scripting engine in pure Python

Our product lets customers write small automation scripts in Lua. The
deployment targets cannot install native packages, so we need the scripting
engine as **pure Python, standard library only**.

Implement `/app/lua.py`, an interpreter for the Lua 5.4 subset described in
`/app/LUA_SUBSET.md`, so that

```bash
python3 /app/lua.py SCRIPT.lua
```

writes to standard output **exactly** what the reference interpreter
(PUC-Rio Lua 5.4, `lua5.4 SCRIPT.lua`) writes for the same script. The
subset is large: the full expression and statement syntax, integers and
floats with Lua's conversion and formatting rules, closures, varargs,
metatables and metamethods, Lua patterns, `string.format`, the `table`,
`math`, and `coroutine` libraries, and `pcall`/`error`. Where the subset
document leaves a detail open, Lua 5.4's behaviour is the specification.

- Standard library only: the program is run as `python3 -I -S /app/lua.py
  SCRIPT.lua`, so third-party packages are not importable.
- `/app/examples/` has sample scripts with the exact output of the reference
  interpreter (`NAME.lua` → `NAME.out`). They cover only a small part of the
  subset.
- Each script must finish within 60 seconds.

## How it will be checked

`/app/lua.py` is run on a few dozen other Lua scripts that together exercise
every part of `LUA_SUBSET.md` (each focuses on one area, plus a few small
programs such as a JSON encoder/decoder and arbitrary-precision arithmetic).
The standard output of each must be byte-for-byte identical to the reference
interpreter's. The task passes only if every script matches.
