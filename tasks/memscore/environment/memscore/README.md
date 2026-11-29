# memscore (legacy scorer)

`memscore-legacy` turns recorded judge verdicts into memory-benchmark scores. It is
modelled on the Memora benchmark: a user tells an assistant things over a series of dated
sessions, some of those things are later changed or deleted, and the assistant is asked
dated questions. An LLM judge has already recorded verdicts for the checks of each
question. The scorer turns those verdicts into scores. It never calls a model.

This README was written after the scorer's source code was lost. It describes the data
format and what the scorer computes in general terms. Where it doesn't say, the legacy
scorer's behavior is the reference.

## Running it

The legacy scorer runs as a service. `memscore-legacy --data <dir> [--out <file>]` sends it
a dataset and scores every sub-directory of `<dir>` that contains a `questions.json`. It
writes the results to `results.json` in the current directory, or to `<file>`.

## Data

```
data/<persona>/
    sessions/session_<n>.json
    questions.json
    judgments.json
```

**Sessions.** `<n>` in a session's file name is its session number. Dates are written
year-month-day without zero padding, for example `2025-3-9`.

```json
{"date": "2025-3-9",
 "operations": [
   {"op": "add",    "id": "f1", "text": "lives in Oslo"},
   {"op": "update", "id": "f1", "text": "lives in Bergen"},
   {"op": "delete", "id": "f2"}
 ]}
```

**Questions.** `questions.json` holds a list of questions. A question has an `id`, a
`task` (`remembering`, `reasoning` or `recommending`), a `date`, a `text` and a list of
checks, `criteria`. A check has an `id`, an `item` and a `value`, which is a fact text
about that item. A check may also have `"avoid": true`. The judge was then asked whether
the answer avoided the fact, instead of whether it mentioned it.

```json
{"id": "q1", "task": "recommending", "date": "2025-5-2", "text": "...",
 "criteria": [{"id": "c1", "item": "f1", "value": "lives in Bergen"},
              {"id": "c2", "item": "f4", "value": "dislikes spicy food", "avoid": true}]}
```

**Judgments.** `judgments.json` maps each question id to an object that maps check ids
to the judge's recorded verdict, `true` or `false`. Not every check has a recorded
verdict.

## What the scorer computes

- **Memory.** Replaying a persona's sessions applies their operations to a memory that
  maps item ids to texts: `add` puts an item's text in memory, `update` changes it and
  `delete` removes the item.
- **Questions** are scored against the persona's memory at the time of the question.
- **Checks.** A check is a *presence check* if its item is in that memory with a
  text that matches the check's value, and a *forgetting check* otherwise: the fact was changed or
  removed, so the answer should no longer rely on it. A presence check is met when its
  verdict is `true`, a forgetting check when its verdict is `false`.
- **FAMA.** For a question with `P` presence checks and `F` forgetting checks, FAMA
  credits the share of presence checks that are met and subtracts a penalty for the
  forgetting checks that are not met. The penalty weighs more the larger the share of
  forgetting checks among the question's checks, and FAMA is never below 0. The exact
  formula wasn't recorded.
- **Task score.** 100 times the average FAMA of the task's questions.

## Output

```json
{"alex": {
   "questions": {"q7": {"fama": 0.6666666666666666, "n_presence": 3, "n_forgetting": 1}},
   "tasks": {"remembering": 61.25, "reasoning": 77.08333333333333, "recommending": 49.5}}}
```

`n_presence` and `n_forgetting` are `P` and `F`. `fama` and the task scores are plain
floats, not rounded.
