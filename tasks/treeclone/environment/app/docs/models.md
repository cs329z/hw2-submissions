# Vendor risk models (from the vendor's integration guide)

Every regional model scores an applicant described by 5 features `x[0] .. x[4]`,
each scaled to the range [0, 1000].

A model is a gradient-boosted ensemble of regression trees:

- score = base + the sum of the outputs of all trees (at most 30 trees);
- every tree has depth at most 3 (at most 8 leaves);
- a split on feature f with threshold t sends x to its `below` branch when
  `x[f] < t` and to its `above` branch otherwise (so `x[f] == t` goes above);
- thresholds are arbitrary floating-point numbers. Different trees can split the
  same feature at thresholds that are very close together;
- leaf outputs are arbitrary floating-point numbers.

The scoring API takes a batch: `score(points)` gets a list of points (each a list
of 5 floats) and returns the list of their scores.

`/app/vendor/model.py` is the vendor's reference scorer and `/app/vendor/demo_model.json`
is the one model file they gave us, a demo model with the same structure.
