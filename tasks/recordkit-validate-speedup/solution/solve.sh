#!/bin/bash
# Reference solution: teach the schema compiler to emit enum (Choice) fields.
#
# The benchmark schema contains Choice fields at every level (top level,
# inside the nested Address/LineItem schemas, and inside ListOf). The compiler
# raised UnsupportedField for Choice, so Schema silently fell back to the slow
# interpreted backend for the *whole* Order schema. Emitting Choice in the
# compiler -- with an exact-type value table plus a memo of Choice.check for
# str/int inputs (only when the enum has no custom _missing_, which could be
# impure) -- lets the entire schema run compiled while deferring every
# non-trivial case to Choice.check, so behaviour is unchanged.
set -euo pipefail
cp /solution/files/_compiler.py /workspace/recordkit/_compiler.py
cd /workspace && python -m pytest -q -p no:cacheprovider tests
python bench/run_bench.py --n 20000 --repeat 3
