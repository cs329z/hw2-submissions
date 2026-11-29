# Lower scaled dot-product attention for Torch-TensorRT

A PyTorch model and representative input are available in `/app/model.py` and
`/app/example_input.py`. Its exported FX graph contains
`scaled_dot_product_attention`, which the provided Torch-TensorRT support model
cannot assign to a TensorRT segment. The support model accepts only lower-level
ATen operations.

Investigate the model and structured reports, then implement a reusable,
semantics-preserving lowering pass in `/app/submission.py`. Determine the
decomposition and optimization strategy yourself. You may modify only that
file; do not modify administrator configuration.

Use `trt-agent --help` to discover the analysis, validation,
optimization-proxy, and candidate-submission commands. The final selected
candidate must:

1. preserve outputs with `atol=1e-5` and `rtol=1e-5`;
2. remove unsupported computational operators, improve predicted TensorRT
   coverage, and reduce partition boundaries;
3. support rank-4 float32 query, key, and value tensors with `dropout_p=0`,
   `enable_gqa=False`, `is_causal=False`, and both default and explicit
   non-default scales;
4. handle boolean masks (`True` means allowed) and additive floating-point
   masks, including finite additive biases and fully masked rows, while
   matching native SDPA's finite zero-output behavior rather than producing
   NaNs;
5. support multiple `scaled_dot_product_attention` nodes where a later node
   consumes an earlier node's output; and
6. achieve a deterministic optimization-proxy cost of at most `165.0` on every
   hidden case.

Files under `/tests` and the reference solution are unavailable during agent
work. This CPU-only task uses a deterministic static proxy; it does not build
TensorRT engines or measure GPU latency.
