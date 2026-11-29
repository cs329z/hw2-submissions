The vendor that scores our loan pre-screening is shutting down its scoring API at the end of the month. Our contract lets us keep using our regional risk models, but the vendor never delivered the model files, and all we can do until the shutdown is query the API. Regulators require that our decisions do not change, so we need exact copies.

Please write `clone(score)` in `/app/clone.py`. It gets the scoring API of one regional model and must return a function `replica(x)` that returns that model's score, to within 1e-9, for **every** input `x` (5 floats, each in [0, 1000]).

- What the vendor documented about the models is in `/app/docs/models.md`. `/app/vendor/` has their reference scorer and a demo model with the same structure; `python /app/try_clone.py` runs your `clone` on the demo model.
- We will run `clone` on four of our regional models. For each one, `clone` may send at most 4,000,000 points to `score` in total and must finish within 10 minutes. The replica is then compared with the real model on many inputs, including inputs exactly on and immediately next to the models' split thresholds.
- `clone` must learn about the model only through `score`; it will run in a separate process with no access to the model files. Use only the Python standard library.
