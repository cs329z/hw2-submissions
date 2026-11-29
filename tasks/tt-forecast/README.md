# tt-forecast: background for reviewers

The agent forecasts 1,376 professional table tennis matches (senior WTT, May–October 2026)
from raw match history, and passes if its log loss is at most **0.492**: the score of the
rating model the author already runs. This page explains:
- where the data comes from;
- what that rating model is and how it was tuned;
- why it is the bar;
- how we checked that the bar is reachable with only what the agent is given.

## 1. Where the data comes from
The author maintains a table tennis forecasting project. It collects public results
automatically: an updater runs every 6 hours and stores every raw download untouched.

| Source | What it gives |
|---|---|
| WTT (World Table Tennis) public results service | match lists for every WTT event since 2021, and point-by-point logs for most senior matches since January 2025 |
| ITTF results pages | international events outside the WTT series |
| ETTU | European club and championship results |
| Japan T.League, German Bundesliga, China Super League | league matches, some with serve statistics |
| WTT player profiles | birth date, hand, grip and nationality |

The raw files are turned into one match table. An independent audit then checks it
before any model is trained: walkovers, duplicated score rows, the order of rounds
within an event, clocks and time zones. Walkovers are kept separately because no
match was played.

**For this task**, `dev/build_data.py` copies that table and makes three changes:
- every player ID becomes a random ID and names are dropped;
- birth dates are cut to birth years;
- everything from 1 May 2026 on is withheld.

This hides who most players are, but not the world's best. In 4 of 17 earlier runs Gemini
named stars by ID, and all 12 of the guesses we could check were right; two of the final
five also named some. In the runs whose transcripts we audited, the names were not used in
the forecasts. Knowing a name gives no result after 30 April.

Internet use beyond installing packages was rare in the audited runs: one check that
pypi.org was reachable and, in one final attempt (0.480, a pass), a web search for
"0.492" "table tennis", which returned only the query itself. The same attempt and several others
also searched the file system for leftover files and found nothing. The instruction does
not forbid either. That attempt's score is explained by its own code (section 4).

The forecast list keeps only each player's **first match of an event**. Listing a later
round would reveal who won the earlier one.

## 2. The in-house rating model (the bar)
The bar is set by a rating model the author runs in-house. **Its design, inputs and
code are proprietary and deliberately not included** (they are the author's competitive
edge). The task ships only its forecasts for the upcoming
matches, as the oracle (`solution/predictions.csv`). What can be said:
- **Lightweight.** It is plain Python using only the standard library, and runs in
  about 19 seconds on one CPU core.
- **It uses only information the agent also has.** Everything it reads is in the task's
  raw data files.
- **Its settings were tuned in the author's project before this task existed,** on
  senior WTT matches from November 2024 to October 2025. That is inside the history the
  agent receives. The project keeps its later months sealed for a one-time evaluation.

The author is happy to demonstrate the model to course staff on request.

## 3. Why this model is the bar
- **It has a real-world meaning (champion vs challenger).** A pricing desk replaces the
  model it runs only with one at least as good. 0.492 is what the current model scores
  on exactly these matches.
- **It is realistic.** It needs nothing beyond the agent's files and a fraction of the
  agent's 40 minutes.
- **It is not the state of the art.** The author's most accurate model scores 0.456 on
  the same matches when it updates after every match. Frozen on 30 April and trained only on the
  task's files in the task's container, it scores 0.473-0.475 (three runs,
  11 to 13 minutes each; designing and coding it are not counted). It is not the bar
  because its final design was chosen with results that include the forecast months, so its
  score there flatters it. When we made that choice we had a second reason: no Gemini attempt
  had reached 0.476, so the only evidence that it was reachable was private code. That second reason
  no longer holds (section 4, last point).
- **The ladder on these matches:**

  | Forecast | Log loss |
  |---|---|
  | Always 50/50 | 0.693 |
  | Plain Elo (one fixed step size of 32; the best fixed step we tried gives 0.553) | 0.568 |
  | Tuned Elo with larger steps for newcomers (`dev/baseline_elo.py`, included) | 0.516 |
  | **In-house ratings (the bar)** | **0.491** |
  | In-house ratings averaged with tuned Elo | 0.484 |

## 4. Is the bar reachable with only what the agent gets?
The author ran these checks with the private model and reports the results here.
- **Same files, same container, same conditions.** The model was run inside the task's
  own Docker environment on exactly the files in `/app/data`, with ratings frozen at 30
  April like the agent's. It took about 19 seconds and scored 0.4912. (In its own
  project, where it updates after every match, it scores 0.471 on these matches.)
- **No hidden knowledge needed.** The model's settings come from the author's project,
  so they were also re-tuned from scratch using only the task's data files:
  - freeze at 1 November 2025;
  - score the six months before the cutoff the way the task does;
  - search the settings;
  - forecast the upcoming matches.

  The result was **0.4874 (reward 1)**, slightly better than the author's own settings,
  in 7.1 minutes on one CPU core, well inside the agent's 40 minutes. The search ranges
  came from the author's project, but no setting value and no result after 30 April 2026
  was used.
- **Other routes clear it too.** Averaging the in-house forecasts with a tuned Elo scores
  0.484, so the bar does not require one particular method.
- **A public method clears it too.** One of the final five attempts scored 0.480 with a
  regularised Bradley-Terry model on the task's files. Refitting its submitted recipe to
  convergence, on the same files and without the results, scores 0.476. So neither the
  private model nor anything outside `/app/data` is needed.
- **Caveat.** Some of the model's design choices were finalised in November 2026, after
  the forecast months were played. They were tuned only on the year to October 2025,
  with the later months sealed.

## 5. History of the bar (disclosed in the report)
| Round | Bar | Gemini 3.8 Flash | Where the runs are |
|---|---|---|---|
| Pilots | 0.516 (tuned Elo) | 1 of 2 passed | `dev/pilot/tt-pilot1` |
| First official round | 0.516 | 4 of 5 passed | `dev/pilot/round1-bar0516` |
| Former official five (instruction without the time paragraph) | 0.492 | 1 of 5 (0.486; failures 0.498, 0.498, 0.513, 0.513) | `dev/pilot/round2-bar0492` |
| Rerun of it, unchanged | 0.492 | 2 of 5 (0.481, 0.492; failures 0.501, 0.502, 0.503) | `dev/pilot/rerun-check` |
| Time paragraph, first test (another job ran on the machine at times) | 0.492 | 0 of 5 (0.504 to 0.553) | `dev/pilot/timebudget` |
| Tried at the best model's score | 0.476 | 0 of 5 (0.504 to 0.518), repeated: 0 of 5 (0.496 to 0.526) | `dev/pilot/bar0476-a`, `bar0476-b` |
| Same, told to use most of the time and try several model families | 0.476 | 0 of 5 (0.485 to 0.519) | scores only (transcripts not included) |
| Time paragraph | 0.492 | 0 of 5 (0.499 to 0.539) | `dev/pilot/bar0492-time` |
| Wording test, alternating: without the time paragraph | 0.492 | 0 of 5 (0.493 to 0.500) | `dev/pilot/wording-test` |
| Wording test, alternating: with it | 0.492 | 1 of 5 (0.486; failures 0.495 to 0.516) | `dev/pilot/wording-test` |
| **Final, corrected instruction** | 0.492 | **2 of 5** (0.480, 0.492; failures 0.497, 0.502, 0.511) | `artifacts/` |

Every set we ran is listed, apart from one stopped within a minute of starting and never
scored. Besides the final one they total 52 attempts: 5 of the 7 at 0.516 passed
(1 pilot, 4 in the first round), and 5 of the other 45 scored 0.492 or lower. The final five
were declared official before they started.

**Why the final five passed or failed** (from reading every step of all five transcripts).
The two passes used Bradley-Terry ratings fitted jointly to the history, frozen at the cutoff; one passed by 0.0002, which is
far less than the score's sampling error (about 0.013). The three failures were, in our judgement, weak modelling:
two used online rating models plus a gradient-boosted model, one a Bradley-Terry model whose checks were on the wrong matches. One treated
players with no history as average and its own check (0.4928) already missed the bar; one never
got its own checks under 0.505; one tuned on matches of any round and never scored the weights it submitted. Attempts used 12 to 20 of the 40
minutes; none lost for lack of time. We found no misreading of the task.

**Why the bar is 0.492.** The tuned Elo is too low to mean "useful" to a firm that already runs a
better model, so after the first round the bar was raised to that model's own score. We then tried
0.476, the score of the author's best model, and went back (see section 3). We had seen Gemini's scores
at each step, so these choices were not blind. Each bar is a model's score, rounded up.

**What changed in the instruction.** Earlier versions said "a standard Elo rating tuned on the history
scores 0.516". That was misleading: that Elo gives newcomers larger steps, and a standard one scores
0.553 at best here. Several attempts looked for past matches on which their own Elo scored 0.516, and
checked themselves on the wrong ones. The sentence is gone. The instruction now also states the
working time and the 30-second limit on a single command. In an alternating test of ten attempts that
paragraph made no difference we could show (mean 0.496 without it, 0.501 with it, p = 0.40).
