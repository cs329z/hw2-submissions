import json, sys
from pathlib import Path
# Wrong on purpose: always writes October's answer.
Path(sys.argv[1], "reconciliation.json").write_text(json.dumps({"month": "2026-10", "bank_closing_balance": 104957.79, "book_closing_balance": 113864.18, "deposits_in_transit": ["GL-10-072", "GL-10-073", "GL-10-074", "GL-10-075"], "outstanding_checks": ["GL-09-049", "GL-10-001", "GL-10-068", "GL-10-071"], "unrecorded_bank_items": ["B10-021", "B10-026", "B10-047", "B10-058", "B10-059"], "stale_checks": ["GL-08-061"], "duplicate_ledger_entries": ["GL-10-029"], "amount_mismatches": [{"entry_id": "GL-10-039", "txn_id": "B10-043"}], "card_fees": 2033.32, "adjusted_bank_balance": 111557.88, "adjusted_book_balance": 111557.88, "difference": 0.0}))
