#!/usr/bin/env python3
"""Checks that the grader rejects plausible incorrect ports and the starting stub.

Each mutant is the oracle with one behavior changed to a mistake a port could plausibly make.
Every behavior a mutant breaks was checked against the Swift reference fixtures first (the
unmodified oracle passes all of them). Runs inside the task image:

    docker build -t mpx-task tasks/mixpanel-swift-to-node-task/environment
    docker run --rm -v "$PWD/tasks/mixpanel-swift-to-node-task:/task:ro" mpx-task python3 /task/reference/verifier_selftest.py
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ORACLE = (TASK / "solution" / "mixpanel.js").read_text()

NOOP = """
class MixpanelPort {
  constructor() { this.people = { set() {}, increment() {} }; }
  track() {} identify() {} reset() {} registerSuperProperties() {}
  registerSuperPropertiesOnce() {} optOutTracking() {} optInTracking() {} async flush() {}
}
module.exports = { MixpanelPort };
"""

MUTANTS = {
    # Core tracking (v1 behavior)
    "null values sent as JSON null": [
        ('  if (value === null || value === undefined) return "<null>";', "  if (value === null || value === undefined) return null;"),
    ],
    "$ae_ events are not filtered": [
        ('      if (ev.startsWith("$ae_")) return; // automatic events are disabled\n', ""),
    ],
    "super properties take precedence over event properties": [
        ("      Object.assign(p, this.superProperties);\n      if (props) Object.assign(p, props);",
         "      if (props) Object.assign(p, props);\n      Object.assign(p, this.superProperties);"),
    ],
    "registerSuperPropertiesOnce overwrites existing values": [
        ("            if (!present || (hasDefault && objectEquals(updated[k], dflt))) updated[k] = v;", "            updated[k] = v;"),
    ],
    "no $identify event on identity change": [
        ('        this._track("$identify", { $anon_distinct_id: oldDistinctId });\n', ""),
    ],
    "people updates before identify are dropped": [
        ('        mp.persistence.saveEntity("people", r, false);', ""),
    ],
    "reset does not flush first": [
        ("      this._flush();\n      this._async(() => {\n        this.persistence.deleteUserDefaults();",
         "      this._async(() => {\n        this.persistence.deleteUserDefaults();"),
    ],
    "no batching (whole queue in one request)": [
        ("    const batch = this.persistence.loadBatch(type, this.flushBatchSize);",
         "    const batch = this.persistence.loadBatch(type, Infinity);"),
    ],
    # Delivery, failover, and backoff
    "any 2xx status counts as delivered": [
        ("      if (response && response.status === 200) return { ok: true, response };",
         "      if (response && response.status >= 200 && response.status < 300) return { ok: true, response };"),
    ],
    "a failed batch stops the whole flush": [
        ('        } else if (result === "failed") {\n          this._flushNextBatch(types.slice(1));',
         '        } else if (result === "failed") {\n          this._finishFlushPass();'),
    ],
    "backup host also tried after 4xx": [
        ("    const retriable = failure.networkError || !(failure.status >= 400 && failure.status < 500);",
         "    const retriable = true;"),
    ],
    "no backoff after consecutive failures": [
        ("    if (this.networkConsecutiveFailures >= FAILURES_TILL_BACKOFF) {", "    if (false) {"),
    ],
    "Retry-After header ignored": [
        ("    if (parsed !== null) retryTime = parsed;\n", ""),
    ],
    "Retry-After honored only on failures": [
        ("    this._updateRetryDelay(result.response);\n    return result.ok;",
         "    if (result.ok) this.networkRequestsAllowedAfterTime = 0;\n    else this._updateRetryDelay(result.response);\n    return result.ok;"),
    ],
    # Persistence and opt-out
    "queued records not persisted across restart": [
        ("    this.events = this._load(KEYS.events, []);", "    this.events = [];"),
    ],
    "super properties not persisted across restart": [
        ("    this.superProperties = this.persistence.loadSuperProperties();", "    this.superProperties = {};"),
    ],
    "opt-out status not persisted across restart": [
        ("    this.optOutStatus = this.persistence.loadOptOut();", "    this.optOutStatus = null;"),
    ],
    "reset keeps the persisted opt-out status": [
        ("    this.storage.removeItem(KEYS.optOut);\n", ""),
    ],
    "opt-in tracks $opt_in before identifying": [
        ('        if (distinctId != null) this._identify(distinctId);\n        this._track("$opt_in", properties == null ? undefined : properties);',
         '        this._track("$opt_in", properties == null ? undefined : properties);\n        if (distinctId != null) this._identify(distinctId);'),
    ],
    "opt-out does not queue $delete for identified users": [
        ('          this.people._enqueue("$delete", {});\n          this.people._enqueue("$set", { $transactions: [] });\n', ""),
    ],
    "super properties registered while opted out": [
        ("        if (!this._hasOptedOut()) this.superProperties = { ...this.superProperties, ...props };",
         "        this.superProperties = { ...this.superProperties, ...props };"),
    ],
}


def grade(source: str) -> dict:
    with tempfile.TemporaryDirectory() as d:
        impl = Path(d) / "mixpanel.js"
        impl.write_text(source)
        logs = Path(d) / "logs"
        env = {**os.environ, "MIXPANEL_IMPL": str(impl), "VERIFIER_LOGS": str(logs)}
        subprocess.run(["python3", str(TASK / "tests" / "grade.py")], env=env, capture_output=True, check=True)
        return json.loads((logs / "results.json").read_text())


def main() -> None:
    rows = [("oracle (solution/mixpanel.js)", grade(ORACLE)),
            ("starting stub (environment/app/mixpanel.js)", grade((TASK / "environment" / "app" / "mixpanel.js").read_text())),
            ("no-op implementation", grade(NOOP))]
    for name, patches in MUTANTS.items():
        src = ORACLE
        for old, new in patches:
            assert src.count(old) == 1, f"patch for {name!r} does not apply"
            src = src.replace(old, new)
        rows.append((name, grade(src)))

    print(f"{'implementation':58s} {'reward':>7s}  cases passed")
    for name, r in rows:
        passed = sum(c["passed"] for c in r["cases"])
        print(f"{name:58s} {r['reward']:7.3f}  {passed}/{len(r['cases'])}")


if __name__ == "__main__":
    main()
