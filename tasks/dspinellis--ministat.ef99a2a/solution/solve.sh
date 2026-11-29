#!/bin/bash
# Oracle: build ministat from the original upstream source (dspinellis/ministat@ef99a2a)
# and provide the compile.sh the task asks for. (The ProgramBench Harbor adapter's oracle instead
# smuggles the reference binary through base64 as an "internal ceiling check"; building from the
# real source is a stronger check that the hidden tests are passable by a genuine build.)
set -euo pipefail

mkdir -p /workspace/src
cp /solution/src/ministat.c /solution/src/queue.h /workspace/src/

cat > /workspace/compile.sh <<'EOF'
#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
gcc -O2 -D_GNU_SOURCE -Isrc -o executable src/ministat.c -lm
EOF
chmod +x /workspace/compile.sh

