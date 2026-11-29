#!/bin/bash
# Regenerates every expected output from the real Mixpanel Swift SDK.
#
# Requires macOS with Xcode/Swift (the SDK's persistence and networking use Apple Foundation)
# and Docker (for Node.js). Run from anywhere:
#
#     bash tasks/mixpanel-swift-to-node-task/reference/generate_fixtures.sh
set -euo pipefail

REF="$(cd "$(dirname "$0")" && pwd)"
TASK="$(dirname "$REF")"
RAW="$REF/raw"
NODE_IMAGE="node:22.12.0-bookworm-slim"
mkdir -p "$RAW"

python3 "$REF/generate_cases.py"

(cd "$REF/swift-harness" && swift build -c debug)
HARNESS="$REF/swift-harness/.build/debug/MixpanelHarness"

"$HARNESS" "$TASK/tests/fixtures/cases.json" "$RAW/swift_raw_run1.json"
"$HARNESS" "$TASK/tests/fixtures/cases.json" "$RAW/swift_raw_run2.json"
"$HARNESS" "$REF/examples.json" "$RAW/swift_raw_examples.json"

normalize() {
  docker run --rm -v "$TASK:/task" -w /task "$NODE_IMAGE" node reference/normalize_raw.js "$1"
}

normalize "reference/raw/swift_raw_run1.json" > "$RAW/normalized_run1.json"
normalize "reference/raw/swift_raw_run2.json" > "$RAW/normalized_run2.json"
if ! cmp -s "$RAW/normalized_run1.json" "$RAW/normalized_run2.json"; then
  echo "ERROR: two Swift runs produced different normalized output; fixtures are not deterministic" >&2
  exit 1
fi
echo "Two independent Swift runs produced identical normalized output."

cp "$RAW/normalized_run1.json" "$TASK/tests/fixtures/expected.json"

normalize "reference/raw/swift_raw_examples.json" > "$RAW/normalized_examples.json"
python3 - "$REF" "$TASK" <<'EOF'
import json, sys
from pathlib import Path
ref, task = Path(sys.argv[1]), Path(sys.argv[2])
examples = json.loads((ref / "examples.json").read_text())["cases"]
expected = json.loads((ref / "raw" / "normalized_examples.json").read_text())
out = task / "environment" / "app" / "examples"
out.mkdir(parents=True, exist_ok=True)
for case in examples:
    public = {k: case[k] for k in ("config", "responses", "operations") if k in case}
    (out / f"{case['id']}.json").write_text(json.dumps(public, indent=2, ensure_ascii=False) + "\n")
    (out / f"{case['id']}.expected.json").write_text(json.dumps({"requests": expected[case["id"]]}, indent=2, ensure_ascii=False) + "\n")
print(f"wrote {len(examples)} public examples to {out}")
EOF
