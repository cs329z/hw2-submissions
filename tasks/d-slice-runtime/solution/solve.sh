#!/bin/sh
set -eu
case "$(uname -m)" in
    aarch64|arm64)
        arch=aarch64
        sha=f2b24edc254d4b9944234f641de3c4b3a36d5752639ec30cb2bbe122931b2283
        ;;
    x86_64)
        arch=x86_64
        sha=35805db60f47fd1a162b2035da84d96beec37e6d1e7b1edf60498a90acfaedce
        ;;
    *) echo 'Unsupported LDC platform' >&2; exit 1 ;;
esac
archive="/tmp/ldc2-1.43.0-linux-${arch}.tar.xz"
if ! printf '%s  %s\n' "$sha" "$archive" | sha256sum -c - >/dev/null 2>&1; then
    curl --fail --location --retry 3 \
        "https://github.com/ldc-developers/ldc/releases/download/v1.43.0/ldc2-1.43.0-linux-${arch}.tar.xz" \
        --output "$archive"
fi
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
python3 - "$archive" <<'PY'
from pathlib import Path
import shutil, sys, tarfile, tempfile
with tempfile.TemporaryDirectory(prefix='ldc-install-') as tmp:
    with tarfile.open(sys.argv[1]) as archive:
        archive.extractall(tmp)
    shutil.copytree(next(Path(tmp).iterdir()), '/app/submission/.ldc',
                    symlinks=True, dirs_exist_ok=True)
PY
cp /solution/ldc_runtime.py /app/submission/runtime.py
/app/submission/.ldc/bin/ldc2 --version
