`/workspace` contains **recordkit**, a small Python library our ingestion service uses to validate and coerce incoming order records (`recordkit/`), its test suite (`tests/`), and a benchmark (`bench/`).

Order ingestion has become CPU-bound inside `Order.validate_many(...)`. Make it faster.

Run the benchmark with:

```bash
cd /workspace && python bench/run_bench.py
```

## Requirements

1. **Speed.** `Order.validate_many` (the `Order` schema in `bench/workload.py`) must run at least **2.6× faster** than the current implementation. It will be measured on a freshly generated 20,000-record batch from `bench/workload.py`'s `make_records`, using an unseen seed, on a single CPU, comparing best-of-several wall times against the original code on the same machine.
2. **Identical behaviour.** For *any* schema built from recordkit's public API and *any* input, results must be exactly what the current implementation produces: the same returned values (including which enum member is chosen), the same `ValidationError`s with the same error locations, codes, messages and order, and the same behaviour of each field's `check()` method. Your version will be compared against the original on a large set of randomized schemas and inputs, not just the benchmark workload.
3. **Keep the public API.** Don't change the signatures of anything exported from `recordkit`, and don't edit `bench/workload.py`. The existing tests in `tests/` must still pass.
4. Pure Python standard library only: no new dependencies, C extensions, threads or subprocesses.

Modify the code in `/workspace/recordkit/` in place.
