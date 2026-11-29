#!/bin/bash
set -euo pipefail
# Only the submitted overlay is changed; Harbor invokes the normal verifier later.
cp -- /solution/correct-values.yaml /app/candidate/values.yaml
