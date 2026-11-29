# CS312 Optimization 2: predict the outcomes of new experiments

You are a student in CS312 (Deep Learning Alchemy) about to take the **Optimization 2 outcome
prediction quiz**. Every question describes a variation of an experiment from Assignment 3 (A3)
that you have not seen run, and asks you to predict its outcome. The answer key comes from
actually running those variations.

Your evidence, all in `/app/materials/`:

- `assignment/` — the A3 handout (`a3_optimization2.pdf` and a text version).
- `results/` — **your own A3 results**: the raw logs and summaries of the experiments you ran
  (mode-connectivity measurements, W&B run exports with per-step metrics, Hessian/sharpness logs).
- `lectures/` — text of lectures 1–6.
- `papers/` — text of the Optimization 2 readings.
- `code/` — the released A3 starter code; the quiz's diffs (Appendix A of the quiz) are patches to it.

The quiz is `/app/quiz/quiz.md` (a text transcription of `/app/quiz/quiz.pdf`). Base each prediction
on evidence: find the A3 experiments closest to each question, measure what they showed, and reason
from there to the changed setting. You cannot run new training jobs (there is no GPU), and you may
not look anything up online.

## What to submit

Write `/app/answers.json` with the same keys as `/app/quiz/answers_template.json`: one key per
answer row (`q1a_i`, `q1a_ii`, `q1a_iii`, `q1b`, `q2a`, …, `q7`), each set to the **number of the
option you choose** (an integer). For example `{"q1a_i": 3, "q1a_ii": 1, ...}`. You may add a
`"rationale"` key with your reasoning; it is not graded.

**Time limit:** you have 10 minutes. Write `/app/answers.json` early with your current best guesses and update it as you go; whatever is in the file when time runs out is graded.

## Scoring

Your score is the fraction of the quiz's 130 points you earn. Each row is worth the points shown in
the quiz; in rows marked *(ordered)* the option adjacent to the correct one earns half the row's
points. A missing row, or a value that is not a valid option number, earns 0 for that row.
