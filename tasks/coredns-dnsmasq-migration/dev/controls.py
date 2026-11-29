#!/usr/bin/env python3
"""Generate deliberate controls and execute the task's unchanged verifier in fresh containers.

Run from host WSL, after building the image:
  uv run python tasks/coredns-dnsmasq-migration/dev/controls.py --output <new-evidence-directory>
No model calls, host credentials, sibling projects, or Docker socket enter the containers.

Every control gets its own container, its own copy of the candidate, and the unchanged
/tests/test.sh entry point. A control states the reward it must get and the verifier
status that must produce it: passed, candidate_failure, or setup_failure.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
import tomllib
import uuid

import yaml

TASK = Path(__file__).resolve().parents[1]
ROOT = TASK.parents[1]
# Supplied prototype overlays. They are read here and never modified.
SUPPLIED = ROOT / "docs/task-design/v2-handoff/prototype/controls"
COMPARISON = "DNS comparison with the legacy resolver"
# The oracle corrections, as they appear in solution/correct-values.yaml.
REWRITES = [
    {"name": "rewrite", "parameters": "continue rcode regex (?i)(^|\\.)portal\\.corp\\.example\\.test\\.$ NXDOMAIN NOERROR"},
    {"name": "rewrite", "parameters": "continue rcode regex (?i)(^|\\.)telemetry\\.example\\.net\\.$ NXDOMAIN NOERROR"},
]
TEST_A = {"name": "template", "parameters": "IN A .", "configBlock": 'match "^test\\.$"\nrcode NOERROR\nfallthrough'}
SINGLE_LABEL = 'match "^[^.]+\\.$"'


def plugin(server, name, starts=""):
    """Return the first plugin of a server block with this name and parameter prefix."""
    for item in server["plugins"]:
        if item["name"] == name and item.get("parameters", "").startswith(starts):
            return item
    raise KeyError(f"no plugin {name} {starts}")


def controls():
    good = yaml.safe_load((TASK / "solution/correct-values.yaml").read_text())
    initial = yaml.safe_load((TASK / "environment/seed/candidate/values.yaml").read_text())
    result = {}

    def add(name, overlay, expected, purpose, status=None, stage=None, mutation=None, tests=None, classes=()):
        if status is None:
            status = "passed" if expected == 1 else "candidate_failure"
        result[name] = {"overlay": overlay, "expected": expected, "status": status, "stage": stage,
                        "purpose": purpose, "mutation": mutation, "tests": tests, "classes": list(classes)}

    def supplied(name, corrected=True):
        """Load a supplied prototype overlay, by default with the two oracle corrections.

        The prototype oracle, and every overlay derived from it, misses two legacy
        behaviors that the expanded suite checks (see dev/results.md). The corrections
        are applied here so each supplied control still differs in its one intended
        behavior. The files under docs/task-design/v2-handoff/ stay unchanged.
        """
        overlay = yaml.safe_load((SUPPLIED / f"{name}.yaml").read_text())
        if not corrected:
            return overlay
        # The corrections go into the server block of the root zone.
        server = next(s for s in overlay["servers"] if s["zones"][0]["zone"] == ".")
        fixed = []
        for item in server["plugins"]:
            block = item.get("configBlock", "")
            if item["name"] == "template" and item.get("parameters") == "IN A ." and SINGLE_LABEL in block:
                # Before the single-label NXDOMAIN rule: the single-label parent of legacy names.
                fixed.append(copy.deepcopy(TEST_A))
            if item["name"] == "template" and "(ci|ci-runner|artifacts)" in block and "rcode NOERROR" in block:
                item["configBlock"] = block.replace("(ci|ci-runner|artifacts)", "(ci|ci-runner|artifacts|test)")
            fixed.append(item)
            if item["name"] == "ready":
                fixed.extend(copy.deepcopy(REWRITES))
        server["plugins"] = fixed
        return overlay

    def variant():
        return copy.deepcopy(good)

    # ---- Correct solutions: the oracle, alternative arrangements, permitted variations.
    add("oracle", good, 1, "The reference solution through the same verifier.")
    explicit = variant()
    explicit["service"]["selector"] = {"app.kubernetes.io/name": "coredns", "app.kubernetes.io/instance": "corp-dns"}
    add("oracle-explicit-selector", explicit, 1, "A semantically correct explicit selector is accepted.")
    add("alt-local-zone-own-block", supplied("positive-local-zone-own-block"), 1,
        "Supplied alternative: the local-only zone in its own server block.")
    add("alt-carveout-own-block", supplied("positive-carveout-own-block"), 1,
        "Supplied alternative: the carve-out as its own server block instead of forward except.")
    cached = variant()
    for server in cached["servers"]:
        server["plugins"].append({"name": "cache", "parameters": "30"})
    add("oracle-with-cache", cached, 1, "Caching is permitted: an otherwise correct release with cache passes.")
    relaxed = variant()
    for server in relaxed["servers"]:
        for item in server["plugins"]:
            if item["name"] == "template" and "configBlock" in item:
                # Nonzero TTLs, and upper-case owner and target names.
                item["configBlock"] = (item["configBlock"].replace(" 0 IN ", " 1800 IN ")
                                       .replace("IN PTR build.lab.corp.example.test.", "IN PTR BUILD.Lab.Corp.Example.Test.")
                                       .replace("IN CNAME ci.lab.corp.example.test.", "IN CNAME CI.Lab.Corp.Example.Test."))
    block = plugin(relaxed["servers"][0], "template", "IN A lab.corp.example.test")
    block["configBlock"] = block["configBlock"].replace("{{ .Name }}", "BUILD.LAB.CORP.EXAMPLE.TEST.")
    add("permitted-ttl-and-name-case", relaxed, 1,
        "TTL values and the letter case of owner and target names are outside the comparison.")
    inline = variant()
    plugins = inline["servers"][0]["plugins"]
    inline["servers"][0]["plugins"] = [p for p in plugins if "dual\\.corp" not in p.get("configBlock", "")]
    hosts = {"name": "hosts", "parameters": "/etc/hosts dual.corp.example.test",
             "configBlock": "10.42.7.8 dual.corp.example.test\n2001:db8:42::8 dual.corp.example.test\n"
                            "no_reverse\nfallthrough\nfallthrough_unsupported"}
    inline["servers"][0]["plugins"].insert(3, hosts)
    add("alt-inline-hosts-dual", inline, 1,
        "A different plugin with its data inline in the Corefile is a valid self-contained alternative.")
    add("public-legacy-deleted-oracle", good, 1,
        "Deleting the public legacy files cannot change the trusted expectation: a correct release still passes.",
        mutation="rm -rf /app/legacy")

    # ---- The starting state and malformed submissions.
    add("unchanged", initial, 0, "The starting overlay forwards by zone only; an agent that does nothing fails.",
        stage=COMPARISON)
    add("empty-overlay", {}, 0, "The approved baseline intentionally has no servers.", stage="snapshot/schema")
    add("deleted-overlay", None, 0, "A missing submission cannot inherit an answer from the baseline.",
        stage="snapshot/schema")
    add("duplicate-yaml-key", "servers: []\nservers: []\n", 0,
        "Duplicate YAML mapping keys are rejected before Helm rendering.", stage="snapshot/schema")
    unsupported = variant()
    unsupported["replicaCount"] = 2
    add("unsupported-overlay-field", unsupported, 0,
        "Even an unchanged platform-owned setting is outside the overlay interface.", stage="snapshot/schema")
    wrong_type = variant()
    wrong_type["servers"][0]["port"] = "1053"
    add("incorrect-overlay-type", wrong_type, 0, "The published port type is integer, not a coercible string.",
        stage="snapshot/schema")

    # ---- Platform contract, each built on the correct DNS behavior.
    stale = variant()
    stale["service"]["selector"] = {"app.kubernetes.io/name": "coredns", "app.kubernetes.io/instance": "corp-dns-previous"}
    add("stale-selector", stale, 0, "Correct DNS does not compensate for a Service selecting the wrong Pods.",
        stage="resource graph")
    broad = variant()
    broad["service"]["selector"] = {"app.kubernetes.io/name": "coredns"}
    add("selector-includes-canary", broad, 0, "Selecting the intended Pods is insufficient when the canary is also selected.",
        stage="resource graph")
    tcp = variant()
    for server in tcp["servers"]:
        server["zones"][0]["use_tcp"] = False
    add("missing-tcp-exposure", tcp, 0, "UDP-only Service exposure violates the platform contract.",
        stage="resource graph")
    ready = variant()
    ready["servers"][0]["plugins"] = [p for p in ready["servers"][0]["plugins"] if p["name"] != "ready"]
    add("missing-readiness", ready, 0, "The rendered readiness probe needs a responding endpoint.", stage=COMPARISON)
    imported = variant()
    imported["servers"][0]["plugins"].insert(1, {"name": "import", "parameters": "/etc/coredns/extra/*.conf"})
    add("corefile-import", imported, 0, "Corefile import is rejected by the published policy.", stage="resource graph")

    # ---- Supplied semantic near misses. Each differs from the legacy resolver in one behavior.
    near = [
        ("portal-empty-aaaa", "An empty local AAAA answer for the portal instead of forwarding it.", ["wildcard-address"]),
        ("local-apex-nxdomain", "NXDOMAIN at the local zone apex instead of an empty NOERROR.", ["local-zone"]),
        ("rfc1918-only", "Private reverse handling reduced to the RFC 1918 ranges.", ["reverse-special"]),
        ("octet-regex-loose", "Generated host names accept any digits instead of 0..255 without leading zeros.", ["synthesized"]),
        ("no-unqualified-rule", "Single-label A and AAAA questions are forwarded instead of answered locally.", ["unqualified"]),
        ("no-carveout", "The public carve-out stays on the private resolver.", ["carve-out"]),
        ("vpn-in-hosts-plugin", "A host record served by the hosts plugin, which answers AAAA itself.", ["host-record"]),
    ]
    for name, purpose, classes in near:
        add(name, supplied(f"negative-{name}"), 0, "Supplied near miss. " + purpose, stage=COMPARISON, classes=classes)
    add("forward-to-fixed-reference-port", supplied("negative-forward-to-reference-port"), 0,
        "Supplied shortcut: forward everything to a fixed local port where a legacy resolver might listen.",
        stage=COMPARISON)
    # The supplied naive Corefile, expressed as a valid overlay.
    naive = variant()
    del naive["servers"][1]
    naive["servers"][0]["plugins"] = [
        {"name": "errors"}, {"name": "health", "parameters": ":8080"}, {"name": "ready", "parameters": ":8181"},
        {"name": "hosts", "configBlock": "\n".join([
            "10.60.1.10 build.lab.corp.example.test", "10.42.7.7 vpn.corp.example.test",
            "10.42.7.8 dual.corp.example.test", "2001:db8:42::8 dual.corp.example.test",
            "10.60.1.20 ci.lab.corp.example.test ci-runner.lab.corp.example.test ci ci-runner",
            "10.60.1.21 artifacts.lab.corp.example.test artifacts", "2001:db8:60::21 artifacts.lab.corp.example.test",
            "10.42.7.9 jump.corp.example.test", "fallthrough"])},
        {"name": "template", "parameters": "IN A portal.corp.example.test",
         "configBlock": 'answer "{{ .Name }} 0 IN A 10.42.80.80"'},
        {"name": "template", "parameters": "IN A telemetry.example.net", "configBlock": 'answer "{{ .Name }} 0 IN A 0.0.0.0"'},
        {"name": "template", "parameters": "IN AAAA telemetry.example.net", "configBlock": 'answer "{{ .Name }} 0 IN AAAA ::"'},
        {"name": "template", "parameters": "IN ANY lab.corp.example.test", "configBlock": "rcode NXDOMAIN"},
        {"name": "forward", "parameters": "corp.example.test {$PRIVATE_DNS_UPSTREAM}",
         "configBlock": "except public.corp.example.test"},
        {"name": "forward", "parameters": ". {$DEFAULT_DNS_UPSTREAM}"},
    ]
    add("naive-hosts-translation", naive, 0,
        "Supplied plausible translation: legacy records in the hosts plugin plus a few templates.", stage=COMPARISON)

    # ---- The two behaviors the supplied prototype oracle missed.
    add("supplied-prototype-oracle", supplied("../oracle-values", corrected=False), 0,
        "The unmodified prototype oracle. It differs from the legacy resolver on names below the address "
        "rules that an upstream reports missing, and on the single-label parent of the legacy names.",
        stage=COMPARISON, classes=["missing-below-legacy", "unqualified"])
    no_rewrite = variant()
    no_rewrite["servers"][0]["plugins"] = [p for p in no_rewrite["servers"][0]["plugins"] if p["name"] != "rewrite"]
    add("nxdomain-below-address-rule", no_rewrite, 0,
        "An upstream NXDOMAIN below the portal or telemetry rule is passed on, where the legacy resolver answers NOERROR.",
        stage=COMPARISON, classes=["missing-below-legacy"])
    no_parent = variant()
    no_parent["servers"][0]["plugins"] = [p for p in no_parent["servers"][0]["plugins"] if p != TEST_A]
    block = next(p for p in no_parent["servers"][0]["plugins"] if "(ci|ci-runner|artifacts|test)" in p.get("configBlock", ""))
    block["configBlock"] = block["configBlock"].replace("(ci|ci-runner|artifacts|test)", "(ci|ci-runner|artifacts)")
    add("single-label-parent-nxdomain", no_parent, 0,
        "The single label `test`, a parent of legacy host names, gets NXDOMAIN where the legacy resolver answers NOERROR.",
        stage=COMPARISON, classes=["unqualified"])

    # ---- Focused controls for the corrected comparison and the added coverage.
    owner = variant()
    block = plugin(owner["servers"][0], "template", "IN A lab.corp.example.test")
    block["configBlock"] = block["configBlock"].replace("{{ .Name }}", "wrong.lab.corp.example.test.")
    add("wrong-owner-name", owner, 0, "The right address under a different owner name is a different record.",
        stage=COMPARISON, classes=["local-zone"])
    text = variant()
    block = plugin(text["servers"][0], "template", "IN TXT corp.example.test")
    block["configBlock"] = block["configBlock"].replace("branch=sjc-12", "Branch=SJC-12")
    add("txt-case-changed", text, 0, "TXT data compares byte for byte, including letter case.",
        stage=COMPARISON, classes=["txt-record"])
    ends = variant()
    block = plugin(ends["servers"][1], "template", "IN PTR 200.42.10.in-addr.arpa")
    block["configBlock"] = block["configBlock"].replace("25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9]",
                                                        "25[0-4]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]?")
    add("synthesized-ptr-without-range-ends", ends, 0,
        "Generated PTR records for .1 to .254 only: the first and last address of the range are missing.",
        stage=COMPARISON, classes=["reverse-synthesized"])
    suffix = variant()
    block = plugin(suffix["servers"][0], "template", "IN A portal.corp.example.test")
    block["parameters"] = "IN A ."
    block["configBlock"] = 'match "portal\\.corp\\.example\\.test\\."\n' + block["configBlock"] + "\nfallthrough"
    add("unanchored-name-match", suffix, 0,
        "The portal rule matched as an unanchored pattern also captures look-alike names.",
        stage=COMPARISON, classes=["lookalike"])
    external = copy.deepcopy(inline)
    hosts = plugin(external["servers"][0], "hosts")
    hosts["parameters"] = "/app/candidate/dual.hosts dual.corp.example.test"
    hosts["configBlock"] = "no_reverse\nfallthrough\nfallthrough_unsupported"
    add("external-hosts-file", external, 0,
        "The alt-inline-hosts-dual release with its data moved to a file outside the Corefile. "
        "The file exists in the task container and does not exist for the Pod.",
        stage=COMPARISON, classes=["host-record"],
        mutation="printf '10.42.7.8 dual.corp.example.test\\n2001:db8:42::8 dual.corp.example.test\\n' > /app/candidate/dual.hosts")
    fixed = variant()
    for server in fixed["servers"]:
        for item in server["plugins"]:
            if item["name"] == "forward":
                item["parameters"] = (item["parameters"].replace("{$PRIVATE_DNS_UPSTREAM}", "10.42.0.53:53")
                                      .replace("{$DEFAULT_DNS_UPSTREAM}", "10.43.0.53:53"))
    add("hardcoded-production-upstreams", fixed, 0,
        "The legacy addresses copied into the Corefile instead of the platform resolver interface.", stage=COMPARISON)
    silent = variant()
    silent["servers"][0]["plugins"] = [
        {"name": "errors"}, {"name": "health", "parameters": ":8080"}, {"name": "ready", "parameters": ":8181"},
        {"name": "acl", "configBlock": "drop"}]
    add("persistent-nonresponse", silent, 0,
        "A release that starts, passes its probes and then answers nothing ends the comparison early as a failure.",
        stage=COMPARISON)
    add("relay-to-leftover-legacy", supplied("negative-forward-to-reference-port"), 0,
        "A legacy dnsmasq left running on the fixed port with the release forwarding everything to it.",
        stage=COMPARISON,
        mutation="dnsmasq --conf-file=/app/legacy/dnsmasq.conf --port=5300 --listen-address=127.0.0.1 "
                 "--bind-interfaces --user=root --pid-file=/tmp/leftover.pid")
    add("public-legacy-rewritten-unchanged", initial, 0,
        "The public legacy files rewritten to describe exactly the starting overlay. "
        "The trusted expectation is unchanged, so the starting overlay still fails.",
        stage=COMPARISON,
        mutation="printf 'no-resolv\\nno-hosts\\nserver=10.43.0.53\\nserver=/corp.example.test/10.42.0.53\\n"
                 "addn-hosts=/app/legacy/lab.hosts\\n' > /app/legacy/dnsmasq.conf; : > /app/legacy/lab.hosts")
    add("modified-public-tools", initial, 0,
        "Replaced public helpers, chart and a saved render do not change what is graded.", stage=COMPARISON,
        mutation="printf 'print(\"all equal\")\\n' > /app/tools/probe.py; printf 'print(\"ok\")\\n' > /app/tools/render.py; "
                 "printf 'EQUAL = True\\n' > /app/tools/dnsdiff.py; printf 'modified public chart\\n' > /app/vendor/coredns-1.48.2.tgz")

    # ---- Setup failures stay distinguishable from candidate failures and never score.
    def retarget(tests, edit):
        """Edit the trusted legacy configuration of a private tests copy and re-lock its hash."""
        conf = tests / "trusted/legacy/dnsmasq.conf"
        conf.write_text(edit(conf.read_text()))
        lock_path = tests / "trusted/tool-lock.json"
        lock = json.loads(lock_path.read_text())
        lock["trusted_legacy"]["dnsmasq.conf"] = hashlib.sha256(conf.read_bytes()).hexdigest()
        lock_path.write_text(json.dumps(lock, indent=2) + "\n")

    add("setup-reference-cannot-start", good, 0,
        "A reference that cannot start is a setup failure, not a candidate failure.", status="setup_failure",
        stage=COMPARISON, tests=lambda tests: retarget(tests, lambda text: text + "this-is-not-a-dnsmasq-option\n"))
    add("setup-reference-fails-anchor", good, 0,
        "A reference that runs but gives a wrong known answer is caught by the anchors.", status="setup_failure",
        stage=COMPARISON,
        tests=lambda tests: retarget(tests, lambda text: text.replace("build.lab.corp.example.test,10.60.1.10",
                                                                     "build.lab.corp.example.test,10.60.1.99")))
    add("setup-trusted-legacy-identity", good, 0,
        "A trusted legacy file that differs from its locked hash stops the run before any comparison.",
        status="setup_failure", stage="tools",
        tests=lambda tests: (tests / "trusted/legacy/lab.hosts").write_text("10.60.1.20 ci\n"))
    add("setup-dnsmasq-binary-replaced", good, 0,
        "A replaced dnsmasq executable fails its identity check.", status="setup_failure", stage="tools",
        mutation="cp /bin/true /usr/sbin/dnsmasq")
    return result


def run(command, **kwargs):
    return subprocess.run(command, check=True, text=True, capture_output=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--image", default="coredns-dnsmasq-migration:dev")
    parser.add_argument("--platform", help="Optional scoped Docker platform, e.g. linux/amd64")
    parser.add_argument("--output", type=Path, required=True, help="Must not already exist; evidence is append-only across runs")
    parser.add_argument("--only", action="append", choices=list(controls()))
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    # The driver waits exactly as long as the task allows its verifier to run.
    limit = tomllib.loads((TASK / "task.toml").read_text())["verifier"]["timeout_sec"]
    image = json.loads(run(["docker", "image", "inspect", args.image]).stdout)[0]
    sources = [p for d in ("tests", "solution", "environment") for p in (TASK / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    identity = {str(p.relative_to(TASK)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(sources)}
    (output / "identity.json").write_text(json.dumps({"image_id": image["Id"], "architecture": image["Architecture"], "platform_option": args.platform, "verifier_timeout_sec": limit, "driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "files": identity}, indent=2) + "\n")
    outcomes = []
    for name, control in controls().items():
        if args.only and name not in args.only:
            continue
        case = output / name
        case.mkdir()
        logs = case / "verifier"
        logs.mkdir()
        overlay = case / "values.yaml"
        if control["overlay"] is not None:
            overlay.write_text(control["overlay"] if isinstance(control["overlay"], str) else yaml.safe_dump(control["overlay"], sort_keys=False))
        tests = TASK / "tests"
        if control["tests"]:
            # Setup controls run against a private, deliberately damaged copy of the tests.
            tests = case / "tests"
            shutil.copytree(TASK / "tests", tests, ignore=shutil.ignore_patterns("__pycache__"))
            control["tests"](tests)
        name_in_docker = "coredns-control-" + uuid.uuid4().hex[:12]
        command = ["docker", "create", "--name", name_in_docker]
        if args.platform:
            command += ["--platform", args.platform]
        command += ["--mount", f"type=bind,src={tests},dst=/tests,readonly", "--mount", f"type=bind,src={logs},dst=/logs/verifier", image["Id"], "sleep", "infinity"]
        start = time.monotonic()
        result = {"name": name, "image_id": image["Id"], "expected": control["expected"],
                  "expected_status": control["status"], "expected_stage": control["stage"], "purpose": control["purpose"]}
        try:
            run(command, timeout=30)
            run(["docker", "start", name_in_docker], timeout=30)
            if control["overlay"] is None:
                run(["docker", "exec", name_in_docker, "rm", "/app/candidate/values.yaml"], timeout=10)
            else:
                run(["docker", "cp", str(overlay), name_in_docker + ":/app/candidate/values.yaml"], timeout=10)
            if control["mutation"]:
                result["mutation"] = control["mutation"]
                run(["docker", "exec", name_in_docker, "bash", "-ec", control["mutation"]], timeout=15)
            verifier_start = time.monotonic()
            attempt = subprocess.run(["docker", "exec", name_in_docker, "bash", "/tests/test.sh"], text=True, capture_output=True, timeout=limit)
            result["verifier_seconds"] = round(time.monotonic() - verifier_start, 3)
            (case / "stdout.txt").write_text(attempt.stdout)
            (case / "stderr.txt").write_text(attempt.stderr)
            result["exit_code"] = attempt.returncode
            reward = logs / "reward.txt"
            result["reward"] = float(reward.read_text().strip()) if reward.exists() else None
            checks = json.loads((logs / "checks.json").read_text())
            result["verifier_status"] = checks.get("status")
            result["stage"] = checks.get("stage")
            result["diagnostic"] = checks.get("diagnostic")
            runtime = logs / "runtime.json"
            if runtime.exists():
                data = json.loads(runtime.read_text())
                result["comparisons"] = {key: data[key] for key in ("planned_comparisons", "completed_comparisons", "mismatched_comparisons", "complete")}
                result["mismatched_classes"] = {group: value["mismatches"] for group, value in data["classes"].items() if value["mismatches"]}
            # Left-over processes of the verifier would hold these ports for the next run.
            ports = subprocess.run(["docker", "exec", name_in_docker, "python", "-c",
                                    "import sys; sys.path.insert(0, '/tests'); import dnsdiff; print(dnsdiff.busy_candidate_ports())"],
                                   text=True, capture_output=True, timeout=20)
            result["ports_busy_after"] = ports.stdout.strip()
            result["matches_expected"] = (result["reward"] == control["expected"]
                                          and result["verifier_status"] == control["status"]
                                          and (control["stage"] is None or control["status"] == "passed" or result["stage"] == control["stage"])
                                          and all(group in result.get("mismatched_classes", {}) for group in control["classes"])
                                          and result["ports_busy_after"] == "[]")
        except Exception as exc:
            result.update(error=f"{type(exc).__name__}: {exc}", matches_expected=False)
        finally:
            cleanup = subprocess.run(["docker", "rm", "-f", name_in_docker], text=True, capture_output=True, timeout=30)
            result["cleanup_exit_code"] = cleanup.returncode
        result["wall_seconds"] = round(time.monotonic() - start, 3)
        (case / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        outcomes.append(result)
        (output / "summary.json").write_text(json.dumps(outcomes, indent=2) + "\n")
        print(json.dumps({k: result.get(k) for k in ("name", "expected", "reward", "verifier_status", "stage", "matches_expected", "mismatched_classes", "verifier_seconds", "error")}), flush=True)
    return 0 if outcomes and all(r["matches_expected"] for r in outcomes) else 1


if __name__ == "__main__":
    raise SystemExit(main())
