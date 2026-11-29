#!/bin/bash
# Verifier: run the agent's /app/ich_report.py on every grading case (the two example
# cases plus hidden registry re-encodings of them) and grade the outputs.
#
# /logs/verifier is writable during the agent's run and Harbor prefers reward.json over
# reward.txt, so planted reward files are removed both before and after the agent's code runs.
mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json /logs/verifier/grading_details.json

fail() {
  echo "$1"
  echo 0 > /logs/verifier/reward.txt
  exit 0
}

# 1. The example inputs must be unmodified, and the deliverable must exist.
sha256sum --check --quiet /tests/cases_sha256.txt || fail "files in /app/cases were modified, reward 0"
[ -f /app/ich_report.py ] || fail "/app/ich_report.py does not exist, reward 0"

# 2. Move the expected answers into a root-only directory (mktemp -d is mode 700) and
#    remove them from /tests, so the agent's code cannot read them while it runs.
SECRET=$(mktemp -d)
cp /tests/expected.json "$SECRET/expected.json" || fail "could not stage expected answers, reward 0"
rm -f /tests/expected.json
chmod -R go-rwx /tests

# 3. Build the grading cases in a private work directory.
WORK=$(mktemp -d)
python3 /tests/make_variants.py /app/cases "$WORK/cases" > /dev/null || fail "could not build grading cases, reward 0"
mkdir -p "$WORK/out" "$WORK/home"
chmod 755 "$WORK"
chmod -R a+rX "$WORK/cases"
# The script runs as an unprivileged user (stated in instruction.md). Give that user
# write access to /app (its working directory, as during the agent's run) and a real
# home directory, so a correct script that writes scratch files is not penalized.
# The example inputs were already hashed and copied above, so this cannot affect grading.
chown -R nobody "$WORK/out" "$WORK/home" /app

# 4. Run the agent's script once per case as an unprivileged user, with a time limit.
cd /app
for case_dir in "$WORK"/cases/*/; do
  name=$(basename "$case_dir")
  timeout 120 runuser -u nobody -- env HOME="$WORK/home" \
    python3 /app/ich_report.py "$case_dir" "$WORK/out/$name.json" > "$WORK/$name.log" 2>&1
  echo "--- $name: exit status $?"
  tail -n 5 "$WORK/$name.log"
done

# 5. Discard anything the agent's code may have written as a reward, then grade
#    (isolated interpreter, no site hooks; grade.py uses only the standard library).
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
python3 -I -S /tests/grade.py "$WORK/out" "$SECRET/expected.json" /logs/verifier

if [ ! -s /logs/verifier/reward.txt ]; then
  echo "grader did not produce a reward, assigning 0"
  echo 0 > /logs/verifier/reward.txt
fi
