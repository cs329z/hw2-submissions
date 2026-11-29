# Native AMD64 validation of v2 after the revision, run 45096486139

Selected files from the GitHub Actions artifact `coredns-native-amd64-45096486139-1`
(artifact 14783359213, SHA-256 `67e04fe2179dd1d8c1e66995021e29abde79016b94be35bab2f3e5c7bcb42cc5`,
GitHub reports expiry on 2026-12-23).

- Run: <https://github.com/amulyaparthasarathy/cs329z-hw2/actions/runs/45096486139>
- Dispatched on branch `v2-dnsmasq-migration` at commit `38e03f79194e63e3667353bcdb6926f66205d244`.
- Task input identity `e916613c6663ceaa04499799b5239279fd04bfc04fc060cca170c46af65b871f` (see `setup.txt`).
- Runner `ubuntu-24.04`, host `x86_64`, image `linux/amd64`. No emulation.
- Clean build with `--pull --no-cache`; dnsmasq executable hash equals the locked AMD64 value.
- 45 of 45 controls as expected (8 reward 1, 37 reward 0).
- Separate Harbor oracle: reward 1, 1,860 comparisons, no exception.
- No model inference ran in this workflow.
