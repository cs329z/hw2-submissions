# Migrate the branch-office resolver into the corp-dns release

The branch office still resolves names through a legacy dnsmasq instance that is
being retired. Move its behavior into the self-managed `corp-dns` CoreDNS Helm
release so that DNS clients and the upstream resolvers observe no change.

Write the site overlay at **`/app/candidate/values.yaml`**. This is the only graded
output. The approved platform baseline is `/app/reference/base-values.yaml`. The
overlay may contain only `servers` and `service.selector`, with the types documented
in `/app/reference/operating-policy.md`. Read that policy completely: it defines the
comparison, its scope, and the platform contract in full.

## The legacy resolver is the specification

Its configuration is `/app/legacy/dnsmasq.conf` with the hosts file
`/app/legacy/lab.hosts`. The same `dnsmasq` build is installed, so you can run the
legacy resolver and observe it. Where your reading of the files and the running
resolver disagree, the running resolver is authoritative.

For every in-scope question, the rendered CoreDNS release must equal the legacy
resolver on three observations:

1. **Response code.**
2. **Answer section**, compared as a set of records: owner name, class, type and
   data. DNS names compare without case. TTL, record order and repeated identical
   records are ignored. TXT data must match byte for byte.
3. **Upstream routing** of the original question: whether the private resolver, the
   default resolver, both, or neither received that same name and type.

In scope are A, AAAA, TXT, MX and CNAME questions for forward names, PTR questions
for reverse names, and UDP and TCP clients. The kinds of names are listed under
"Scope of comparison" in the operating policy. Every listed kind is checked, and the
result is all or nothing: one differing question fails the migration.

The legacy configuration names the production resolvers by address: `10.42.0.53` is
the private resolver and `10.43.0.53` is the default resolver. The CoreDNS release
must reach them only through `{$PRIVATE_DNS_UPSTREAM}` and `{$DEFAULT_DNS_UPSTREAM}`.
Validation binds both variables to local test resolvers whose addresses and answers
differ between runs.

The legacy resolver will not exist after the migration, and it is not running during
validation. CoreDNS is validated the way its Pod runs: it can read only its own
executable and the generated Corefile. A release that depends on the legacy
resolver, on any other file, or on any other resolver is invalid.

## Platform contract

The release must still render as `corp-dns` in `platform-dns`, run the approved
CoreDNS image with two replicas and the declared configuration wiring, and expose
UDP and TCP Service port 53 to CoreDNS port 1053. Its Service must select the
intended Pods and exclude the neighboring canary. Liveness `/health:8080` and
readiness `/ready:8181` must respond on the Pod interface. Preserve the
platform-owned settings.

## Tools

Real `helm`, `coredns` and `dnsmasq` executables, Python, PyYAML and dnslib are
installed. The pinned chart is `/app/vendor/coredns-1.48.2.tgz`. Version-matched
dnsmasq and CoreDNS documentation is in `/app/reference/upstream/`.

- `python /app/tools/render.py` prints the Helm output for the candidate overlay.
- `python /app/tools/probe.py NAME TYPE [NAME TYPE ...]` asks questions that you
  choose of the legacy resolver and then of your rendered release, with the same
  kind of local test resolvers validation uses. It prints the three observations
  from both sides and whether they are equal. Run it with `--help` for options.

The probe answers only the questions you ask. Choosing questions that cover the
scope is part of the task. Stop every process you start before finishing. You have
30 minutes, and each shell command is limited to 30 seconds.

This is offline preparation of a self-managed Helm release. No live cluster, cloud
account or external DNS is required. Any server-block organization and any correct
explicit or default Service selector is acceptable. Editing helpers, baseline
files, legacy files, binaries or saved output does not change what is graded.
