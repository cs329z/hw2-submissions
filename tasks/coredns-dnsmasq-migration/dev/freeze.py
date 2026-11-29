#!/usr/bin/env python3
"""Create/check immutable evaluation inputs; never includes run/report bookkeeping."""
import argparse
import hashlib
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TASK = ROOT / "tasks/coredns-dnsmasq-migration"
MANIFEST = TASK / "dev/frozen-inputs.json"

# Files that must stay byte-identical: the public copy the agent sees and the copy
# the verifier trusts. The probe and the verifier share one comparison core.
PAIRS = [
    ("environment/seed/tools/dnsdiff.py", "tests/dnsdiff.py"),
    ("environment/seed/legacy/dnsmasq.conf", "tests/trusted/legacy/dnsmasq.conf"),
    ("environment/seed/legacy/lab.hosts", "tests/trusted/legacy/lab.hosts"),
    ("environment/seed/reference/base-values.yaml", "tests/trusted/base-values.yaml"),
    ("environment/seed/reference/neighbor-pods.yaml", "tests/trusted/neighbor-pods.yaml"),
    ("environment/seed/reference/site-profile.json", "tests/trusted/site-profile.json"),
    ("environment/seed/vendor/coredns-1.48.2.tgz", "tests/trusted/coredns-1.48.2.tgz"),
    ("environment/tool-lock.json", "tests/trusted/tool-lock.json"),
]


def settings():
    """Effective evaluation settings that are fixed together with the files."""
    task = tomllib.loads((TASK / "task.toml").read_text())
    return {
        "agent_import_path": "pinned_agent:MiniSweAgent",
        "model": "gemini/gemini-3.8-flash",
        "n_attempts": 5,
        "n_concurrent": 1,
        "agent_timeout_sec": task["agent"]["timeout_sec"],
        "verifier_timeout_sec": task["verifier"]["timeout_sec"],
        "build_timeout_sec": task["environment"]["build_timeout_sec"],
        "oracle_job": "coredns-dnsmasq-migration-oracle",
        "model_job": "coredns-dnsmasq-migration-gemini",
    }


def snapshot():
    for public, trusted in PAIRS:
        if (TASK / public).read_bytes() != (TASK / trusted).read_bytes():
            raise SystemExit(f"Public and trusted copies differ: {public} vs {trusted}")
    files = [TASK / "instruction.md", TASK / "task.toml"]
    for directory in ("environment", "tests", "solution"):
        files.extend(p for p in (TASK / directory).rglob("*") if p.is_file()
                     and "__pycache__" not in p.parts and p.suffix != ".pyc")
    files.extend(ROOT / name for name in
                 ("pinned_agent.py", "pyproject.toml", "uv.lock",
                  "cs329z_assignment2_evaluation.pdf", "check_submission.py"))
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(files)}
    fixed = settings()
    identity = hashlib.sha256(json.dumps({"files": hashes, "settings": fixed}, sort_keys=True,
                                         separators=(",", ":")).encode()).hexdigest()
    return {"sha256": identity, "settings": fixed, "files": hashes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "check", "show"))
    args = parser.parse_args()
    current = snapshot()
    if args.action == "create":
        with MANIFEST.open("x") as stream:
            json.dump(current, stream, indent=2)
            stream.write("\n")
    elif args.action == "check":
        previous = json.loads(MANIFEST.read_text())
        if previous != current:
            changed = sorted(k for k in previous["files"].keys() | current["files"].keys()
                             if previous["files"].get(k) != current["files"].get(k))
            if previous.get("settings") != current["settings"]:
                changed.append("settings")
            raise SystemExit("Frozen inputs changed: " + ", ".join(changed))
    print(current["sha256"])
