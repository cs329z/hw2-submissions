A retailer lost the source of its advertising settlement service. Finance retained 120 historical exports, each pairing the original event batch with the final statement sent to partners. Rebuild a standalone service that reproduces the statements for new batches. Each batch has an independent ledger.

Your materials are `/app/schema.md` and `/app/archive/*.json`. A statement is aggregated across campaigns and customers in the same billing pool and period. Finance did not retain an order-by-order reconciliation.

Read one UTF-8 JSON input object from stdin and emit one UTF-8 JSON report object on stdout. Use Python 3.12 and its standard library. Deliver your program with `python /app/submit.py < your_program.py`. The receipt is always `RECEIVED`. You may replace your delivery until the session ends.

After submission, each of 150 unseen batches is processed in a fresh invocation with a four-second time limit. The verifier compares the entire report, including row order and integer types. Reward is 1 if all 150 match; otherwise it is 0.

