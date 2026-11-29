#!/bin/bash
# Reference solution: apply the patch and rebuild/install Kea.
set -euo pipefail
cd /opt/kea
git apply /solution/fix.patch
meson compile -C build -j 4
meson install -C build
ldconfig
