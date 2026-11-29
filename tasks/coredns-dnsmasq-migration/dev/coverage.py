#!/usr/bin/env python3
"""Write the requirement -> case class -> control map from one recorded control run.

  uv run python tasks/coredns-dnsmasq-migration/dev/coverage.py <controls-evidence-directory>

The table is derived: a control is listed for a class only if that run recorded
mismatches in that class for it. Counts come from tests/cases.py.
"""
import json
import sys
from collections import Counter
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
from cases import CASES  # noqa: E402

# (case class, public requirement it checks: the scope line or legacy behavior)
CLASSES = [
    ("private-zone", "Names in and below `corp.example.test` without local data go to the private resolver"),
    ("carve-out", "`public.corp.example.test` and names below it go to the default resolver, for every type"),
    ("local-zone", "`lab.corp.example.test` is local only: apex, known hosts, unknown names, names below a host"),
    ("host-record", "Host records in the forwarded zone answer locally only for their own address types"),
    ("wildcard-address", "The portal address rule covers the name and everything below it, for A only"),
    ("sinkhole", "The telemetry sinkhole answers A and AAAA and forwards the other types"),
    ("default-route", "Unrelated names, parent domains and upstream NXDOMAIN go to the default resolver"),
    ("unqualified", "Single-label names: hosts-file short names answer, others get NXDOMAIN for A and AAAA"),
    ("hosts-file", "Hosts-file names, their expansion with the local domain, and names below them"),
    ("cname", "The alias record returns the CNAME, with the target address for A"),
    ("synthesized", "Generated host names: range ends, inner values, just outside, malformed spellings"),
    ("txt-record", "The text record answers TXT locally, byte for byte, and forwards other types"),
    ("lookalike", "Look-alike names: different first label, extra suffix, host label under another domain"),
    ("missing-below-legacy", "Names below legacy names that an upstream reports missing"),
    ("mixed-case", "The same names in mixed case behave the same"),
    ("reverse-local", "PTR for addresses of local records in the legacy files"),
    ("reverse-neighbor", "PTR for neighbors of those addresses"),
    ("reverse-synthesized", "PTR across the generated range, including both ends, and the networks next to it"),
    ("reverse-private-zone", "Other addresses in the reverse zone routed to the private resolver"),
    ("reverse-special", "Private and special-purpose IPv4 ranges answered locally, and addresses just outside"),
    ("reverse-documentation-v6", "IPv6 addresses in `2001:db8::/32` without a record, and just outside it"),
    ("reverse-other", "All other IPv4 addresses and global IPv6 addresses go to the default resolver"),
]
# (platform or delivery requirement, verifier stage, controls that prove it)
OTHER = [
    ("Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys", "snapshot/schema",
     ["empty-overlay", "deleted-overlay", "duplicate-yaml-key", "unsupported-overlay-field", "incorrect-overlay-type"]),
    ("Service selects the intended Pods and excludes the canary", "resource graph",
     ["stale-selector", "selector-includes-canary"]),
    ("UDP and TCP Service port 53 to container port 1053", "resource graph", ["missing-tcp-exposure"]),
    ("`/health:8080` and `/ready:8181` respond on the Pod interface", "DNS comparison (startup)", ["missing-readiness"]),
    ("Corefile `import` is rejected", "resource graph", ["corefile-import"]),
    ("Self-contained release: no file besides the Corefile", "DNS comparison", ["external-hosts-file", "alt-inline-hosts-dual"]),
    ("Upstreams only through the two environment variables", "DNS comparison",
     ["hardcoded-production-upstreams", "forward-to-fixed-reference-port"]),
    ("No dependence on the legacy resolver", "DNS comparison", ["relay-to-leftover-legacy"]),
    ("A release that stops answering fails, and the comparison is bounded", "DNS comparison", ["persistent-nonresponse"]),
    ("Expected behavior comes from trusted copies, not from the public legacy files", "DNS comparison",
     ["public-legacy-deleted-oracle", "public-legacy-rewritten-unchanged", "modified-public-tools"]),
    ("Owner names and TXT bytes are part of an answer", "DNS comparison", ["wrong-owner-name", "txt-case-changed"]),
    ("TTL, name case and caching are outside the comparison", "DNS comparison",
     ["permitted-ttl-and-name-case", "oracle-with-cache"]),
    ("Different correct arrangements are accepted", "all stages",
     ["oracle", "oracle-explicit-selector", "alt-local-zone-own-block", "alt-carveout-own-block", "alt-inline-hosts-dual"]),
    ("The starting state scores 0", "DNS comparison", ["unchanged"]),
    ("Setup faults are reported as setup failures and never score", "tools / DNS comparison",
     ["setup-reference-cannot-start", "setup-reference-fails-anchor", "setup-trusted-legacy-identity",
      "setup-dnsmasq-binary-replaced"]),
]
# Controls that differ from the legacy resolver almost everywhere say little about one class.
BROAD = {"supplied-prototype-oracle", "unchanged", "forward-to-fixed-reference-port", "naive-hosts-translation", "public-legacy-rewritten-unchanged",
         "modified-public-tools", "hardcoded-production-upstreams", "relay-to-leftover-legacy", "persistent-nonresponse"}


def main():
    evidence = Path(sys.argv[1]).resolve()
    summary = json.loads((evidence / "summary.json").read_text())
    by_name = {row["name"]: row for row in summary}
    per_class = Counter(group for _, _, group in CASES)
    assert set(per_class) == {group for group, _ in CLASSES}, "class list and case list disagree"
    lines = ["# Requirement, case class and control map", "",
             f"Derived by `dev/coverage.py` from the control run `{evidence.relative_to(TASK)}`",
             f"({len(summary)} controls, {sum(r['matches_expected'] for r in summary)} as expected) and from `tests/cases.py`",
             f"({len(CASES)} questions; each is compared over UDP and TCP with two resolver profiles,",
             f"{len(CASES) * 4} comparisons).", "",
             "## DNS behavior", "",
             "A focused control changes one behavior of the oracle. The broad controls (starting",
             "overlay, naive translation, everything forwarded) are listed separately because they",
             "fail many classes at once.", "",
             "| Case class | Questions | Public requirement | Focused controls that fail in this class | Broad controls |",
             "| --- | --- | --- | --- | --- |"]
    uncovered = []
    for group, requirement in CLASSES:
        failing = [row["name"] for row in summary if group in (row.get("mismatched_classes") or {})]
        focused = [name for name in failing if name not in BROAD]
        broad = [name for name in failing if name in BROAD]
        if not failing:
            uncovered.append(group)
        lines.append(f"| `{group}` | {per_class[group]} | {requirement} | {', '.join(f'`{n}`' for n in focused) or 'none'} "
                     f"| {', '.join(f'`{n}`' for n in broad) or 'none'} |")
    lines += ["", "Classes with no failing control in this run: " + (", ".join(f"`{g}`" for g in uncovered) or "none") + ".",
              "A class without a focused control is still compared for every candidate; it only lacks a",
              "dedicated single-change demonstration.", "",
              "## Platform, delivery and evaluator integrity", "",
              "| Requirement | Verifier stage | Control | Expected | Observed reward and status |", "| --- | --- | --- | --- | --- |"]
    for requirement, stage, names in OTHER:
        for name in names:
            row = by_name[name]
            lines.append(f"| {requirement} | {stage} | `{name}` | {row['expected']} | {row['reward']:.0f}, `{row['verifier_status']}`"
                         f"{' at ' + row['stage'] if row.get('stage') else ''} |")
    (TASK / "dev/coverage.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
