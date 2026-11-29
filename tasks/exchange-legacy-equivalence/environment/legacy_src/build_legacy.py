"""Image build step: compile the certified legacy core to bytecode only, then remove its sources.

usage (Dockerfile): python /opt/legacy_build/build_legacy.py [SOURCE_DIR] [TARGET_DIR]
"""
import os
import py_compile
import shutil
import sys

SOURCE = sys.argv[1] if len(sys.argv) > 1 else "/opt/legacy_build/legacy_core"
TARGET = sys.argv[2] if len(sys.argv) > 2 else "/app/legacy_core"

os.makedirs(TARGET, exist_ok=True)
for name in sorted(os.listdir(SOURCE)):
    if name.endswith(".py"):
        module = name[:-3]
        py_compile.compile(os.path.join(SOURCE, name), cfile=os.path.join(TARGET, module + ".pyc"),
                           dfile="<legacy_core>/%s" % module, doraise=True, optimize=2)
if SOURCE.startswith("/opt/legacy_build"):
    shutil.rmtree("/opt/legacy_build")
print("legacy_core compiled:", sorted(os.listdir(TARGET)))
