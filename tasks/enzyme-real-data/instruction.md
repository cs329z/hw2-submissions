# Forecast two experimental systems from sparse real measurements

A lab recorded real time-course measurements on two different experimental
systems, but the experiments were run on different days by different people and
the notebooks that explained them are gone. All that survives is a string of
numbers for each system. A new collaborator needs a model that **predicts what
each system does at later times**, so that follow-up experiments can be planned
without repeating the work.

## The data

`/app/data/system_1.csv` and `/app/data/system_2.csv`, each with columns

    run,channel,time,value

* a **run** is one independent experiment of that system;
* a **channel** is one measured quantity. Channel `ch_2` in one run of a system is
  the same quantity as `ch_2` in another run of that system, and the units of
  `value` are the same for a given channel throughout the system;
* `time` is in the same (unstated) unit throughout; the first measurement of a run
  is not necessarily at time 0 and runs need not use the same time points;
* each `(run, channel)` series has had its **last few measurements withheld**.

These are real, noisy measurements. No experimental metadata beyond these tables
is supplied. Build and validate a forecasting model from the visible measurements.
Both empirical and mechanistic approaches are acceptable; identifying the original
publication or recovering a unique physical mechanism is not required.

## Deliverable: `/app/submission/model.py`

    def predict(system, run, channel, time):
        """Predicted measured value of `channel` in `run` of `system` at `time`."""

`system` is `"system_1"` or `"system_2"`; `run` and `channel` are the strings that
appear in the CSV; `time` is a float, in the CSV's time unit. The scorer calls it
at the withheld times, which are all later than that series' last visible point.

Use only the standard library, numpy and scipy. Your submitted model must be
self-contained: bake fitted constants into the source. During evaluation, reads
under `/app`, `/tests`, and `/logs`, network access, and subprocesses are blocked.
Predictions must be deterministic finite floats. Evaluation runs the full query
batch twice in fresh processes, allowing 240 seconds per batch.
`python /app/check_format.py` checks the format only and says nothing about accuracy.

Your working budget is limited and can run out without warning. Whatever is in
`/app/submission/model.py` at that moment is what gets scored, and no file scores
zero, so save a working model early and overwrite it as you improve it.

## Scoring

For each system the verifier compares `predict` with the withheld **real** measurements,
in units of the measurement noise. Let `z` be the mean of
`((prediction - measurement) / sigma)^2` over the withheld points, where `sigma` is
the measurement noise for that point as estimated by the experimenters who originally
published these data.

Two anchors, from the same points:

* `z_full`: twice the value of `z` that the **mechanistic model fitted by those
  original authors** achieves on these points, but never below `1 + 3*sqrt(2/n)` for
  `n` withheld points (an approximate noise-based tolerance, not a confidence guarantee).
  Reaching it earns full credit.
* `z_zero`: the value of `z` for the **persistence** forecast, which repeats each
  series' last visible value forever. Doing no better than that earns no credit.

    credit = clip( ln(z_zero / z) / ln(z_zero / z_full), 0, 1 )

The reward is the mean of the two systems' credits, in [0, 1].

The withheld points lie beyond the visible data in time. Assess how your model
extrapolates, rather than relying only on its fit to the observed points. Python
3.12 with numpy and scipy is installed. The sandbox has no general internet access;
the supplied measurements are the available fitting data.
