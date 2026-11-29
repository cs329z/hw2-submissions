"""Public policy adapter. This process never receives a game's hidden state."""
import importlib.util
import json
from pathlib import Path
import sys


def main():
    source = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(source.parent))
    spec = importlib.util.spec_from_file_location("coin_submission", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    policy = getattr(module, "quote", None)
    if not callable(policy):
        raise TypeError("trader.py must expose a callable quote(observation)")
    for line in sys.stdin:
        observation = json.loads(line)
        result = policy(observation)
        print(json.dumps(result, allow_nan=False, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
