# Repair the documentation migration converter

Our documentation site is moving from HTML exports to Markdown files. The
existing converter in /app/submission runs, but some documents lose formatting
or acquire unintended Markdown syntax. Repair it so all supported content and
structure survive conversion, including interactions between nested lists,
quotes, code, links, and tables.

Read /app/SPEC.md for the exact supported subset and output contract. The HTML
tree parser, JSON interface, and existing renderer are supplied. You may change
any submission file or use a different implementation.

Run public examples with python /app/test_public.py. For your own examples,
python /app/semantic_check.py INPUT.json OUTPUT.json compares source content
with the rendered Markdown structure. It uses a Markdown parser and reports
structural differences. Different correct Markdown spellings are accepted.

Each invocation reads {"html":"...", "base_url":"https://.../"} from stdin and
writes {"markdown":"..."} to stdout. Only /app/submission is copied for grading;
include all required files there. The submitted converter must use Python 3.12
and the standard library and cannot invoke an external HTML-to-Markdown program.
