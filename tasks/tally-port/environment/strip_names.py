"""Rename tally.py's own identifiers to opaque names before compiling.

A release build of a C program carries no function or variable names, but a
Cython binary keeps every Python identifier in its string table (e.g. a
function called div_half_up would give away the rounding rule). This script
renames the module's own functions, classes, variables, parameters and
attributes to _0, _1, ... so the compiled binary exposes only its messages and
the standard-library names it uses. String literals are never touched.

    python3 strip_names.py tally.py > out/tally.py
"""

import ast
import io
import sys
import tokenize

source = open(sys.argv[1], encoding="utf-8").read()
tree = ast.parse(source)

own = set()
for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        own.add(node.name)
    elif isinstance(node, ast.arg):
        own.add(node.arg)
    elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        own.add(node.id)
    elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
        own.add(node.attr)

# Never rename a name that also refers to something outside this module:
# attributes of imported modules or built-in objects, keyword arguments of
# library calls, imported names, builtins and dunders.
own_attrs = {node.attr for node in ast.walk(tree)
             if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)}
keep = {"self", "__name__", "__init__", "super"}
for node in ast.walk(tree):
    if isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Store):
        if node.attr not in own_attrs:
            keep.add(node.attr)
    elif isinstance(node, ast.keyword) and node.arg:
        keep.add(node.arg)
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        keep.update(alias.asname or alias.name for alias in node.names)
# A name used both as our attribute and as a library attribute (e.g. `date`,
# also datetime.date) stays as is.
library_attrs = {
    node.attr
    for node in ast.walk(tree)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
    and node.value.id in ("datetime", "json", "re", "sys")
}
keep |= library_attrs | set(dir(__builtins__))

names = sorted(own - keep)
mapping = {name: "_%d" % i for i, name in enumerate(names)}

tokens = []
for tok in tokenize.generate_tokens(io.StringIO(source).readline):
    if tok.type == tokenize.NAME and tok.string in mapping:
        tok = tok._replace(string=mapping[tok.string])
    elif tok.type == tokenize.COMMENT:
        tok = tok._replace(string="#")
    tokens.append(tok)
sys.stdout.write(tokenize.untokenize(tokens))
