#!/bin/bash
# Oracle: install the conforming implementation of the package and the corrected unit tests.
# (tools/make_buggy.py in the task folder lists, edit by edit, how the shipped code differs from it.)
set -euo pipefail

cp -r /solution/harborx/. /app/harborx/
cp /solution/tests/test_core.py /app/tests/test_core.py
