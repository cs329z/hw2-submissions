# Notebook merge regression suite

The task asks the agent to design compact input and assertion fixtures for the
retrieval workflow from two Colab forks. The original notebooks and single-passage
snapshots remain available as context. The deliverable is `/app/suite.json`.

`environment/run_suite.py` validates the declarative fixture format, checks
assertions against a correct implementation, and reports which public practice
bugs survive. A restart breakdown shows detections made by restart
assertions. The verifier evaluates the submitted suite against two correct
implementations and the public and held-out buggy implementations. Each assertion
targets an observable property of ranking, relevance, checkpoint placement, or
encoding. The restart phase uses the actual checkpoint produced on the first run.

In the task container, start from the public example and use the scorecard.

```sh
cp starter_suite.json suite.json
python practice_scorecard.py suite.json
```

The command runs the standard practice scorecard and two supplemental restart
diagnostics. The diagnostics are local feedback and have no effect on grading.

Validate the oracle from the assignment repository.

```sh
uv run harbor run \
  --path tasks/notebook-checkpoint-merge \
  --agent oracle \
  --job-name notebook-checkpoint-merge-oracle \
  --jobs-dir tasks/notebook-checkpoint-merge/artifacts \
  --yes
```
