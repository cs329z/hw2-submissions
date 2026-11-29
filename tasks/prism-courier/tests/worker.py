"""Separate process for candidate execution; stdout is a JSON result only."""
import contextlib
import importlib.util
import json
import sys
from pathlib import Path

if __name__ == '__main__':
    level = json.load(sys.stdin)
    sys.path.insert(0,str(Path(sys.argv[1]).parent))
    with contextlib.redirect_stdout(sys.stderr):
        spec = importlib.util.spec_from_file_location('candidate',sys.argv[1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        actions = module.plan(level)
    print(json.dumps(actions))
