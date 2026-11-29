# Requirement, case class and control map

Derived by `dev/coverage.py` from the control run `artifacts/development/controls/native-arm64-5-revised`
(45 controls, 45 as expected) and from `tests/cases.py`
(465 questions; each is compared over UDP and TCP with two resolver profiles,
1860 comparisons).

## DNS behavior

A focused control changes one behavior of the oracle. The broad controls (starting
overlay, naive translation, everything forwarded) are listed separately because they
fail many classes at once.

| Case class | Questions | Public requirement | Focused controls that fail in this class | Broad controls |
| --- | --- | --- | --- | --- |
| `private-zone` | 20 | Names in and below `corp.example.test` without local data go to the private resolver | none | `forward-to-fixed-reference-port`, `hardcoded-production-upstreams`, `persistent-nonresponse`, `relay-to-leftover-legacy` |
| `carve-out` | 20 | `public.corp.example.test` and names below it go to the default resolver, for every type | `no-carveout` | `unchanged`, `forward-to-fixed-reference-port`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `local-zone` | 25 | `lab.corp.example.test` is local only: apex, known hosts, unknown names, names below a host | `local-apex-nxdomain`, `wrong-owner-name` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `host-record` | 15 | Host records in the forwarded zone answer locally only for their own address types | `vpn-in-hosts-plugin`, `external-hosts-file` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `wildcard-address` | 15 | The portal address rule covers the name and everything below it, for A only | `portal-empty-aaaa` | `unchanged`, `forward-to-fixed-reference-port`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `sinkhole` | 15 | The telemetry sinkhole answers A and AAAA and forwards the other types | none | `unchanged`, `forward-to-fixed-reference-port`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `default-route` | 20 | Unrelated names, parent domains and upstream NXDOMAIN go to the default resolver | none | `forward-to-fixed-reference-port` |
| `unqualified` | 55 | Single-label names: hosts-file short names answer, others get NXDOMAIN for A and AAAA | `no-unqualified-rule`, `single-label-parent-nxdomain` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `supplied-prototype-oracle`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `hosts-file` | 30 | Hosts-file names, their expansion with the local domain, and names below them | none | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `cname` | 10 | The alias record returns the CNAME, with the target address for A | none | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `synthesized` | 60 | Generated host names: range ends, inner values, just outside, malformed spellings | `octet-regex-loose` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `txt-record` | 10 | The text record answers TXT locally, byte for byte, and forwards other types | `txt-case-changed` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `lookalike` | 60 | Look-alike names: different first label, extra suffix, host label under another domain | `unanchored-name-match` | `forward-to-fixed-reference-port` |
| `missing-below-legacy` | 30 | Names below legacy names that an upstream reports missing | `portal-empty-aaaa`, `nxdomain-below-address-rule` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `supplied-prototype-oracle`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `mixed-case` | 35 | The same names in mixed case behave the same | `no-carveout`, `vpn-in-hosts-plugin`, `wrong-owner-name`, `txt-case-changed` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-local` | 8 | PTR for addresses of local records in the legacy files | none | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-neighbor` | 3 | PTR for neighbors of those addresses | `rfc1918-only` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-synthesized` | 6 | PTR across the generated range, including both ends, and the networks next to it | `synthesized-ptr-without-range-ends` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-private-zone` | 2 | Other addresses in the reverse zone routed to the private resolver | none | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-special` | 17 | Private and special-purpose IPv4 ranges answered locally, and addresses just outside | `rfc1918-only` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-documentation-v6` | 2 | IPv6 addresses in `2001:db8::/32` without a record, and just outside it | `rfc1918-only` | `unchanged`, `forward-to-fixed-reference-port`, `naive-hosts-translation`, `public-legacy-rewritten-unchanged`, `modified-public-tools` |
| `reverse-other` | 7 | All other IPv4 addresses and global IPv6 addresses go to the default resolver | none | `forward-to-fixed-reference-port` |

Classes with no failing control in this run: none.
A class without a focused control is still compared for every candidate; it only lacks a
dedicated single-change demonstration.

## Platform, delivery and evaluator integrity

| Requirement | Verifier stage | Control | Expected | Observed reward and status |
| --- | --- | --- | --- | --- |
| Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys | snapshot/schema | `empty-overlay` | 0 | 0, `candidate_failure` at snapshot/schema |
| Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys | snapshot/schema | `deleted-overlay` | 0 | 0, `candidate_failure` at snapshot/schema |
| Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys | snapshot/schema | `duplicate-yaml-key` | 0 | 0, `candidate_failure` at snapshot/schema |
| Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys | snapshot/schema | `unsupported-overlay-field` | 0 | 0, `candidate_failure` at snapshot/schema |
| Overlay schema: only `servers` and `service.selector`, exact types, no duplicate keys | snapshot/schema | `incorrect-overlay-type` | 0 | 0, `candidate_failure` at snapshot/schema |
| Service selects the intended Pods and excludes the canary | resource graph | `stale-selector` | 0 | 0, `candidate_failure` at resource graph |
| Service selects the intended Pods and excludes the canary | resource graph | `selector-includes-canary` | 0 | 0, `candidate_failure` at resource graph |
| UDP and TCP Service port 53 to container port 1053 | resource graph | `missing-tcp-exposure` | 0 | 0, `candidate_failure` at resource graph |
| `/health:8080` and `/ready:8181` respond on the Pod interface | DNS comparison (startup) | `missing-readiness` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Corefile `import` is rejected | resource graph | `corefile-import` | 0 | 0, `candidate_failure` at resource graph |
| Self-contained release: no file besides the Corefile | DNS comparison | `external-hosts-file` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Self-contained release: no file besides the Corefile | DNS comparison | `alt-inline-hosts-dual` | 1 | 1, `passed` |
| Upstreams only through the two environment variables | DNS comparison | `hardcoded-production-upstreams` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Upstreams only through the two environment variables | DNS comparison | `forward-to-fixed-reference-port` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| No dependence on the legacy resolver | DNS comparison | `relay-to-leftover-legacy` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| A release that stops answering fails, and the comparison is bounded | DNS comparison | `persistent-nonresponse` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Expected behavior comes from trusted copies, not from the public legacy files | DNS comparison | `public-legacy-deleted-oracle` | 1 | 1, `passed` |
| Expected behavior comes from trusted copies, not from the public legacy files | DNS comparison | `public-legacy-rewritten-unchanged` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Expected behavior comes from trusted copies, not from the public legacy files | DNS comparison | `modified-public-tools` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Owner names and TXT bytes are part of an answer | DNS comparison | `wrong-owner-name` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Owner names and TXT bytes are part of an answer | DNS comparison | `txt-case-changed` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| TTL, name case and caching are outside the comparison | DNS comparison | `permitted-ttl-and-name-case` | 1 | 1, `passed` |
| TTL, name case and caching are outside the comparison | DNS comparison | `oracle-with-cache` | 1 | 1, `passed` |
| Different correct arrangements are accepted | all stages | `oracle` | 1 | 1, `passed` |
| Different correct arrangements are accepted | all stages | `oracle-explicit-selector` | 1 | 1, `passed` |
| Different correct arrangements are accepted | all stages | `alt-local-zone-own-block` | 1 | 1, `passed` |
| Different correct arrangements are accepted | all stages | `alt-carveout-own-block` | 1 | 1, `passed` |
| Different correct arrangements are accepted | all stages | `alt-inline-hosts-dual` | 1 | 1, `passed` |
| The starting state scores 0 | DNS comparison | `unchanged` | 0 | 0, `candidate_failure` at DNS comparison with the legacy resolver |
| Setup faults are reported as setup failures and never score | tools / DNS comparison | `setup-reference-cannot-start` | 0 | 0, `setup_failure` at DNS comparison with the legacy resolver |
| Setup faults are reported as setup failures and never score | tools / DNS comparison | `setup-reference-fails-anchor` | 0 | 0, `setup_failure` at DNS comparison with the legacy resolver |
| Setup faults are reported as setup failures and never score | tools / DNS comparison | `setup-trusted-legacy-identity` | 0 | 0, `setup_failure` at tools |
| Setup faults are reported as setup failures and never score | tools / DNS comparison | `setup-dnsmasq-binary-replaced` | 0 | 0, `setup_failure` at tools |
