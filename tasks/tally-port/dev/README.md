# tally-port development tools

Not used by Harbor at run time. They regenerate and check the hidden test set.

```bash
# from the repository root
cd tasks/tally-port
docker build -t tally-port-env:dev environment

# 1. Generate the test inputs (deterministic) -> dev/cases_in.json
uv run --no-project python dev/gen_cases.py

# 2. Record the compiled binary's behavior on every input -> tests/cases.json
docker run --rm -v "$PWD/dev:/dev_tools" -v "$PWD/tests:/out" tally-port-env:dev \
  python3 /dev_tools/compute_expected.py /dev_tools/cases_in.json /out/cases.json /app/bin/tally

# 3. Mutation test: the reference must get reward 1, each of 92 one-bug
#    variants (realistic porting mistakes) must get reward 0
uv run --no-project --python 3.12 python dev/mutants.py
```

The binary built for linux/arm64 and linux/amd64 produced identical output on
all 763 cases, as did the uncompiled source.

`summarize_runs.py JOB_DIR` prints the per-attempt table used in the report.
