# cs329z/deferred-revenue-close

A month-end revenue close pipeline disagrees with the general ledger. The agent must fix it so that, for any close month, its
recognised revenue and deferred revenue rollforward follow the written revenue policy in `environment/docs/revenue_policy.md`.

The verifier (`tests/`) re-runs the agent's pipeline on the visible October export and on three generated later months, and
compares both output files with an independent reference implementation of the policy (`tests/reference.py`).
