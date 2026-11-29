# Forecast the upcoming table tennis matches

You work for a sports analytics firm that prices professional table tennis
matches. Using the match history provided, estimate for each upcoming match the
probability that player A beats player B.

## Data (`/app/data/`)
- `matches_history.csv`: every singles match we have before 1 May 2026, oldest
  first (about 186,000 matches, 2018 to April 2026). Sources include the WTT
  series (senior and youth), ITTF events, the ETTU, and the Japanese, German
  and Chinese leagues. Each row has the event (`event_id`, `event_name`,
  `event_type`, `tier`, location), `gender`, `round`, the start time
  (`start_local`, and `start_utc` when known), `best_of`, the two players
  (`a_id`, `b_id`) and their associations (`a_org`, `b_org`), the `winner`
  (`A` or `B`), and, when known, the game and point scores, duration and serve
  statistics.
- `players.csv`: player facts where known (gender, birth year, playing hand, grip,
  nationality).
- `events.csv`: events with their location, dates and UTC offset.
- `irregular_results.csv`: walkovers and other irregular results before 1 May
  2026; these are not in `matches_history.csv`.
- `upcoming_matches.csv`: the 1,376 matches to forecast, played between 1 May and
  31 October 2026 in the WTT Series and WTT Feeder Series. Results are not
  included. Each player's later matches in the same event are not listed, and
  no results from after 30 April 2026 are available to you.

Player IDs are consistent across all files.

## What to deliver
Write `/app/output/predictions.csv` with the header `match_id,p_a` and exactly
one row for every row of `upcoming_matches.csv`, where `p_a` is your
probability (a number from 0 to 1) that player A wins.

## How it is scored
Your predictions are scored by log loss on the actual results: the average of
`-ln(p)`, where `p` is the probability you gave to the player who actually won
(clipped to the range 1e-6 to 1 - 1e-6). Lower is better; always answering 0.5
scores about 0.693. **The task is passed if your log loss is at most 0.492.**
That is the score of the rating model we already run in-house, given the same
history and the same matches; a new model replaces it only if it is at least as
good.
Do not modify the files in `/app/data/`.

## Working time
You have about 40 minutes in total. Any single shell command is stopped after 30
seconds, so longer jobs must run in the background (for example with `nohup`).
You may install Python packages with pip.
