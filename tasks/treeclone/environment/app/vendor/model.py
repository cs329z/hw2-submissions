"""Reference scorer for the vendor's model files (the same code the service runs).

A model file is JSON: {"base": float, "trees": [node, ...]}. A node is either a
leaf {"value": float} or a split {"feature": int, "threshold": float,
"below": node, "above": node}: an applicant goes to "below" when
x[feature] < threshold and to "above" otherwise (so x == threshold is above).
The score is base plus the value of the leaf reached in every tree.
"""

import json


def load(path):
    with open(path) as f:
        return json.load(f)


def score_one(model, x):
    total = model["base"]
    for node in model["trees"]:
        while "value" not in node:
            node = node["below"] if x[node["feature"]] < node["threshold"] else node["above"]
        total += node["value"]
    return total


def make_score(model):
    """The service's batch API: score(points) -> list of floats."""
    def score(points):
        return [score_one(model, x) for x in points]
    return score
