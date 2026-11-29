# Developer files (not in the image)

Everything here stays outside `environment/`, so the agent never sees it.

- `messages.json`: the readable source of every email and WhatsApp message, with a `dev` note saying which ones matter (m03 to m10 in the spec) and which are distractors.
- `pack.py`: packs `messages.json` into `environment/sim/data.bin` (dropping the `dev` notes) and resets the clock to the first morning. Run it after every change to the messages.
- `make_bad.py`: builds `bad/` (gitignored) from the oracle's output, with one realistic mistake per folder, and scores each with `tests/check.py`. It prints `ok` or `BAD` per run and exits non-zero if any run scores the wrong reward.

## The loop after any change

1. Edit the data (`environment/app/`, `dev/messages.json`), `tests/truth.json`, `solution/solve.sh` or `tests/check.py`.
2. `python3 tasks/project-timeline-planner/dev/pack.py`, if the messages changed.
3. `python3 tasks/project-timeline-planner/dev/make_bad.py`: every line must say `ok`.
4. The Harbor oracle run (see the HW2 guide, Step 5): reward 1.0.

All three work offline.
