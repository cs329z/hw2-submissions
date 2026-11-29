# Operating policy: migrating the branch-office resolver into corp-dns

This is offline release preparation for a self-managed Helm release. It is not an
EKS managed add-on update, a replacement of cluster kube-dns, or a live Kubernetes
rollout. The legacy branch-office resolver is a dnsmasq instance. Its behavior moves
into the dedicated `corp-dns` CoreDNS release, and the legacy instance is retired.

## Ownership and deliverable

Write `/app/candidate/values.yaml`, the only graded output. The approved baseline is
`/app/reference/base-values.yaml`. It owns release and deployment identity, image,
environment, replica count, resource and security settings, probes, and topology.
Changes to other files do not replace the graded overlay. Do not add a daemon,
sidecar, init container, alternate image, or external configuration import.

Render with release `corp-dns`, namespace `platform-dns`, chart 1.48.2, and the
baseline followed by your overlay. The baseline deliberately has no DNS servers.
Deleting the overlay or leaving it empty does not fulfill the task.

## Supported overlay schema

The overlay is one YAML mapping in a regular file, at most 64 KiB, with no duplicate
mapping keys. Only the following keys and types are supported. Unknown keys at
any level and incorrect scalar types are rejected. YAML booleans are not integers.
Optional means a key can be omitted; null is not a substitute for an omitted key.

| Path | Type and allowed content |
| --- | --- |
| `servers` | Required nonempty list of server mappings |
| `servers[].zones` | Required nonempty list of zone mappings |
| `servers[].zones[].zone` | Required nonempty string, a DNS zone (`.` for the default) |
| `servers[].zones[].use_tcp` | Optional boolean, chart default false |
| `servers[].zones[].scheme` | Optional string, empty or `dns://` |
| `servers[].port` | Required integer in 1..65535 |
| `servers[].servicePort` | Optional integer in 1..65535; defaults to `port` |
| `servers[].plugins` | Required nonempty list of native CoreDNS plugin mappings |
| `servers[].plugins[].name` | Required nonempty string |
| `servers[].plugins[].parameters` | Optional string of native CoreDNS arguments |
| `servers[].plugins[].configBlock` | Optional string containing native CoreDNS block contents |
| `service` | Optional mapping containing only optional `selector` |
| `service.selector` | Optional mapping from string label names to string values |

Use native CoreDNS configuration syntax in plugin fields. The schema describes a
supported interface, not a required layout: one server block or several, any plugin
of the pinned CoreDNS build, and any arrangement that meets the contract are
accepted. A correct explicit Service selector and `{}` (chart defaults) are both
accepted. A selector must select the intended Pod template and exclude every
neighbor in `neighbor-pods.yaml`.

### The release must be self-contained

The CoreDNS image contains only the CoreDNS executable, and the chart mounts only the
generated Corefile, at `/etc/coredns/Corefile`. Validation and the probe run CoreDNS
exactly like that: in a root directory holding those two files and nothing else. No
other file of this container exists for CoreDNS.

The overlay schema has no field that ships an extra file. Plugins that need a file
besides the Corefile (a zone file, a hosts file on disk, a Corefile `import`) can
therefore not be part of a valid release. Data written inline in the Corefile is
fine. Corefile `import` and Kubernetes service discovery (`kubernetes`) are
rejected outright. The release must not depend on the legacy resolver or on any
resolver other than the two upstreams below.

## Platform contract

- The generated Deployment, Service, ConfigMap, and ServiceAccount retain the
  approved identity, with two replicas and image `coredns/coredns:1.14.7`. The
  ServiceAccount, container argument, volume mount, volume, ConfigMap, and Corefile
  key must remain connected. The platform baseline has `isClusterService: false`.
- CoreDNS listens on port 1053. The ClusterIP Service exposes port 53 on UDP and
  TCP, both targeting the matching container endpoint on 1053.
- Liveness `/health` on 8080 and readiness `/ready` on 8181 must remain enabled and
  respond through a non-loopback interface, as required by the declared probes.
- Use the platform resolver interface: native CoreDNS environment expansion of
  `PRIVATE_DNS_UPSTREAM` and `DEFAULT_DNS_UPSTREAM`. The production bindings are
  `10.42.0.53:53` and `10.43.0.53:53`, the two addresses the legacy configuration
  names. Validation supplies different local values for these variables and changes
  them between runs, so a hardcoded endpoint does not work. Do not change the
  baseline bindings.
- No runtime downloads, cloud account, live cluster, or external DNS are needed.

## Equivalence contract

The legacy resolver is the specification: dnsmasq 2.90 (the installed build, pinned
in `tool-lock.json`) running `/app/legacy/dnsmasq.conf` with `/app/legacy/lab.hosts`.
Validation uses its own unmodified copies of those two files.

For each in-scope question the rendered release must equal the legacy resolver on
three observations.

1. **Response code**, for example NOERROR or NXDOMAIN.
2. **Answer section** as a set of records. A record is its owner name, class, type
   and data.
   - DNS names compare without case. This covers owner names and the names inside
     CNAME, PTR, NS and MX data.
   - TTL, record order and repeated identical records are ignored.
   - A and AAAA data compare as addresses.
   - TXT data compares byte for byte, including letter case.
   - Authority and additional sections and response flags are not compared.
3. **Upstream routing of the original question.** After a resolver has answered all
   questions of a session, each question is labeled by which test resolver received
   that same name (without case) and type: `private`, `default`, `private+default`
   or `neither`. The label must equal the legacy label. A question that should stay
   local but reaches an upstream differs, and so does a forwarded question that
   reaches the wrong upstream or none.

Other questions a resolver sends upstream on its own, under a different name or
type, are recorded for diagnosis and are not compared. This contract is therefore
about where each original question goes. It is not a claim that all upstream
traffic of the two resolvers is identical.

A question that gets no reply never counts as equal. A release that stops
answering ends the comparison as a failure.

### How a comparison session runs

The legacy resolver and CoreDNS never run at the same time. For each session two
fresh test resolvers start, then the legacy resolver starts, answers every question
once, and stops. Two fresh test resolvers start again, then CoreDNS starts from the
rendered Corefile, must answer DNS over TCP plus `/health` and `/ready` on the
non-loopback Pod interface, answers the same questions, and stops.

Sessions run for UDP clients and for TCP clients, and for two test-resolver
profiles with different addresses and answers.

Caching is permitted and is not part of the task. Within one resolver process no
name and type is asked twice, names compare without case for this purpose, and
names that reach an upstream are freshly generated for each session. A repeated
question can therefore not be answered from a cache. This arrangement was checked
with one otherwise correct release that enables the `cache` plugin as `cache 30`:
it compares equal on every question. Other cache options, and other ways cached
answers for different names could interact, were not examined.

## Scope of comparison

Every forward name below may be asked with each of the record types A, AAAA, TXT, MX
and CNAME.

Forward names
- Every domain and host name that appears in the legacy files.
- Names one or more labels below each of them, including names an upstream reports
  missing.
- Parent domains of the legacy domains.
- Names that only look similar: a different first label, a legacy name with an
  extra suffix, or a legacy host label under a different domain.
- The same names in mixed case.
- Single-label names: the short names of the legacy hosts file, the first labels of
  other legacy names, and unrelated single labels.
- Names unrelated to the legacy data, including names an upstream reports missing.
- For generated host names: the first and last address of the range, addresses
  inside it, addresses just outside it, and malformed spellings such as leading
  zeros, missing or extra numbers, and extra labels.

Reverse names, asked for PTR
- Well-formed full reverse names only: four octets under `in-addr.arpa`, or 32
  nibbles under `ip6.arpa`.
- Addresses that appear in the legacy files, and their neighbors.
- The generated range, including both ends, and the networks next to it.
- Other addresses in reverse zones the legacy configuration routes explicitly.
- Addresses in the private and special-purpose IPv4 ranges that the legacy
  resolver answers itself, and addresses just outside such ranges.
- All other IPv4 addresses.
- IPv6 addresses in `2001:db8::/32`, and global unicast IPv6 addresses outside it.

Client transports are UDP and TCP.

Test resolvers
- They answer A, AAAA and PTR questions with one record. They return NXDOMAIN, with
  no authority record, when the first label starts with `missing-`. They return an
  empty NOERROR answer for every other type.
- The private and the default test resolver return different data, and the two
  profiles differ again. An answer therefore shows where it came from.

Out of scope
- TTL values, record order, owner-name case, response flags, and the authority and
  additional sections.
- DNSSEC, EDNS options, ANY questions, zone transfers, and record types other than
  the six listed.
- Partial or malformed reverse names.
- Reverse names of IPv6 addresses that are neither in `2001:db8::/32` nor global
  unicast, such as loopback, link-local and unique-local addresses.
- The transport a resolver uses toward an upstream, and upstream questions other
  than the original question.

## Local investigation

`python /app/tools/render.py` prints actual Helm output. An optional positional
argument selects a different overlay. Inspect the vendored chart with `tar` and
use the pinned `helm`, `coredns` and `dnsmasq` tools directly as needed.

`python /app/tools/probe.py` runs questions you choose through one comparison
session as described above, and prints one JSON line per question:

```bash
python /app/tools/probe.py corp.example.test A build.lab.corp.example.test AAAA
python /app/tools/probe.py --tcp --profile 1 --file /tmp/questions.txt --differences
python /app/tools/probe.py --only legacy 10.1.60.10.in-addr.arpa PTR
```

It uses `/app/tools/dnsdiff.py`, the same observation and comparison code that
validation uses. It holds no list of names: it compares exactly what you ask and
nothing else. A few hundred questions finish in a few seconds. The probe stops and
reaps the processes it starts. It is public and is not the grading authority.

Stop any resolver process you started yourself before finishing. Validation needs
ports 1053, 8080 and 8181 to be free and reports them when they are occupied.
