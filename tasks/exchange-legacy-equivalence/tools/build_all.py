"""Regenerate every derived file of the task from the reference in solution/harborx.

usage: python tools/build_all.py [--cases]      (--cases also rebuilds tests/fuzz_cases.json.gz)
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_buggy                       # noqa: E402
import make_shipped_tests               # noqa: E402


def main():
    # 1. the certified reference that the verifier times and compares against (rule 20)
    target = os.path.join(ROOT, "tests", "ref_harborx")
    if os.path.isdir(target):
        shutil.rmtree(target)
    shutil.copytree(make_buggy.REFERENCE, target, ignore=shutil.ignore_patterns("__pycache__"))
    # 2. the legacy core sources (compiled to bytecode and deleted during the image build)
    legacy = os.path.join(ROOT, "environment", "legacy_src", "legacy_core")
    if os.path.isdir(legacy):
        shutil.rmtree(legacy)
    os.makedirs(legacy)
    with open(os.path.join(HERE, "alt_model.py"), encoding="utf-8") as handle:
        model = handle.read()
    with open(os.path.join(HERE, "legacy_wrapper.py"), encoding="utf-8") as handle:
        wrapper = handle.read()
    with open(os.path.join(legacy, "__init__.py"), "w", encoding="utf-8") as handle:
        handle.write(model + "\n\n" + wrapper)
    # 3. what the agent gets
    make_buggy.build(os.path.join(ROOT, "environment", "app"), list(make_buggy.DEVIATIONS))
    make_shipped_tests.main(os.path.join(ROOT, "environment", "app", "tests", "test_core.py"))
    if "--cases" in sys.argv:
        subprocess.check_call([sys.executable, "-B", os.path.join(HERE, "build_cases.py"), "600", "70000"])
    for folder, dirs, _ in os.walk(ROOT):
        for name in list(dirs):
            if name == "__pycache__":
                shutil.rmtree(os.path.join(folder, name))
                dirs.remove(name)
    print("built: tests/ref_harborx, environment/app/harborx (%d deviations), environment/app/tests" % len(make_buggy.DEVIATIONS))


if __name__ == "__main__":
    main()
