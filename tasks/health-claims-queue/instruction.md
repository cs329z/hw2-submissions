# Adjudicate the pending claims queue

You are a claims processor at Northwind Health Plan, working the exception queue: pending
medical claims the automated system could not decide on its own. Adjudicate **every**
pending claim line (approve or deny it and record the amounts) exactly as the claims
adjudication manual in `/app/plan_policy.md` specifies.

Use the `claims` command-line tool to look up claims, members, families, and the fee
schedule, and to record each decision (`claims --help` lists the commands). The claims data
is stored in `/app/claims.db`. Prior-authorization letters, eligibility notices, and fee
schedule updates are in `/app/inbox/`. Some pending claims are corrected claims that
replace earlier claims; the manual explains how to handle them, including history claims
they affect.

Your work is graded on the final state of the claims system, line by line. For each
pending claim line, and for each history line that the manual requires you to void or
re-adjudicate, the following must match the manual:

- its status (approved, denied, or void), and the denial reason code for denied lines;
- the deductible, copay, coinsurance, and plan-pays amounts, to the cent.

Do not change a claim's original details (member, provider, dates, claim type, the claim it
replaces, or any line's service code, modifier, or billed amount), and do not change history lines the
manual does not require you to change. Your score is the fraction of these lines handled
correctly; each history line changed when it should not have been counts as one more line
handled incorrectly.
