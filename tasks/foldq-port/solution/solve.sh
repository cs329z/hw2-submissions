#!/bin/bash
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
cp "$root/main.go" "$root/fold.go" "$root/go.mod" "$work/"
(
  cd "$work"
  export GOTOOLCHAIN=local
  export GOPROXY=off
  export GOSUMDB=off
  go build -o /app/foldq .
)
