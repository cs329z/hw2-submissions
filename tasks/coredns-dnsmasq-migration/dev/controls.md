# Deterministic verifier controls

Run from a normal host WSL shell at the repository root after building the task image:

```bash
docker build -t coredns-dnsmasq-migration:dev tasks/coredns-dnsmasq-migration/environment
uv run python tasks/coredns-dnsmasq-migration/dev/controls.py \
  --output tasks/coredns-dnsmasq-migration/artifacts/development/controls/<new-run-name>
```

The output directory must not already exist. Every control gets a fresh container,
the unchanged `/tests/test.sh` entry point, a private log directory, and its own
candidate snapshot. Only the task's tests and the control's evidence directory
are mounted. The driver copies each deliberate candidate into the container,
records the image and source identities, collects reward and diagnostics, and
removes only that container. No model calls are made. The driver waits for the
verifier exactly as long as `task.toml` allows (`[verifier] timeout_sec`).

A control passes only when four things hold: the reward, the verifier status
(`passed`, `candidate_failure` or `setup_failure`), the stage that produced it, and,
for single-change controls, mismatches in the intended case class. After every
control the driver also checks that ports 1053, 8080 and 8181 are free again.

## Groups

**Correct solutions (reward 1).** The oracle; the oracle with an explicit selector;
the two supplied alternative arrangements (local zone in its own server block,
carve-out as its own server block); the oracle with `cache`; nonzero TTLs with
upper-case owner and target names; one host served by the `hosts` plugin with its
data inline; and the oracle with the public legacy files deleted.

**Starting state and malformed submissions (reward 0).** The unchanged starting
overlay, an empty or deleted overlay, duplicate YAML keys, an unsupported field,
and a wrong scalar type.

**Platform contract (reward 0).** Stale selector, selector that includes the
canary, missing TCP exposure, missing readiness, and a Corefile `import`. Each is
built on the correct DNS behavior, so only the platform fault can cause the failure.

**Semantic near misses (reward 0).** The eight supplied wrong overlays, plus the
supplied naive `hosts` translation converted from a Corefile into an overlay. Each
differs from the legacy resolver in one behavior.

**Focused controls for the corrected comparison (reward 0).** Wrong owner name,
changed TXT letter case, generated PTR records without the range ends, an
unanchored name match, an external hosts file, hardcoded production upstreams, a
release that never answers, a leftover legacy resolver that the release relays to,
public legacy files rewritten to match the starting overlay, and replaced public
tools.

**Setup faults (reward 0, status `setup_failure`).** A trusted reference
configuration that cannot start, one that starts but gives a wrong anchor answer, a
trusted file that differs from its locked hash, and a replaced dnsmasq executable.
These run against a private damaged copy of `tests/`, or damage the executable in
the container. They show that a broken evaluator is never reported as a model
failure and never scores.

## Related checks

- `dev/comparator_selftest.py` checks the answer-comparison rules on synthetic DNS
  replies: order, TTL, name case and repeated records are ignored; owner, address,
  TXT bytes and MX preference are not.
- `dev/coverage.py <run>` writes `dev/coverage.md`, the requirement to case class to
  control map, from a recorded run.

`--only` can select named controls. `--platform linux/amd64` scopes an emulation
check to each Docker container; it needs QEMU `binfmt` registration on the host.
A successful native run does not itself establish AMD64 runtime compatibility.
Control evidence records observed results, not course grading predictions.

Per-question records (`observations.jsonl`) and resolver logs (`sessions/`) of
control runs are kept out of Git by `artifacts/development/controls/.gitignore`
because they add about 1 MB per control. Harbor trials keep them.
