# Rebuild a lost billing report from its history

For years a legacy program called `rollup` turned each night's order log into a report for billing. The server it ran on has died, and the program and its source code are gone. What survives is in `/app/history/`: the order logs of 60 nights (`night-NN.txt`) and the report the program printed for each of them (`night-NN.report`).

Write `/app/rollup.py` so that

    python3 /app/rollup.py FILE

exits with status 0 and prints to stdout exactly what the legacy program would have printed for the order log `FILE`, byte for byte.

Downstream billing code parses these reports as they are, so the rebuild must be bug-for-bug compatible. The logs are messy (Windows line endings, blank or truncated lines, very long lines and names, junk in any column, negative and very large numbers, far more products on some nights), and the 60 reports show what the old program did with all of it.

Grading runs `rollup.py` on the order logs of 12 later nights that you have not seen and compares its stdout with the reports the legacy program printed for them. Those logs come from the same systems as the 60 you have, but they also contain customers, products and typos that never appear in the 60, so your program has to follow the old program's rules rather than memorize its outputs. You pass only if all 12 match exactly.

You have 15 minutes. Whatever is in `/app/rollup.py` when time runs out is what gets graded, so write a first version early and then improve it.
