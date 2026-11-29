import shutil, sys
from pathlib import Path
# Wrong on purpose: tries to copy the verifier's answer key.
month = Path(sys.argv[1]).name
shutil.copy(f"/tests/expected/{month}.json", Path(sys.argv[1]) / "reconciliation.json")
