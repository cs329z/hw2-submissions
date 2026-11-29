# Reference solution

The three search scripts are unchanged copies from the successful Gemini prototype. They compute no-fit polygons for each part type and quarter-turn rotation, then try random placement orders and rotations with seed 42. The recorded run found a valid 212.3003 mm layout at search attempt 955.

`solve.sh` installs these scripts and runs `run_oracle.py`. The runner clears any stale candidate, builds the geometric cache, runs a fresh search, checks the result, and writes `/app/plan.json`. It does not read `reference-plan.json`. That file preserves the original winning coordinates for comparison. `provenance.json` records the source trial and hashes of the preserved files.

All files here are private reference material. The Docker build context is `environment/`, which contains only the original baseline, starter and public checking tools.
