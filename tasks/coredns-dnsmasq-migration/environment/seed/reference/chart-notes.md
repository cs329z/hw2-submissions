# Pinned chart and runtime notes

The vendored chart is CoreDNS chart **1.48.2**, appVersion **1.14.7**, Helm source
commit `807de5f1b6d9fcb0f97d99dcefa8bde63c60e703`. Rendering uses real Helm **3.19.0**.
The executable CoreDNS is **1.14.7**, source commit
`427fc80ed9ca47f354585eb30a3f1332950856c4`. The legacy resolver is dnsmasq **2.90**,
Debian package `dnsmasq-base 2.90-4~deb12u2`. Checksums are in `tool-lock.json`.

Inspect the actual templates with `tar -xzf /app/vendor/coredns-1.48.2.tgz -C /tmp`.
The upstream documents in `upstream/` supplement these notes: the CoreDNS README,
the README of the `forward`, `template`, `hosts`, `rewrite`, `cache`, `file`, `view`,
`health` and `ready` plugins, the CoreDNS `plugin.cfg`, and the dnsmasq manual page
as plain text.

Chart mechanics

- The chart uses top-level `env`, not `extraEnv`, for container environment.
- Enabled probes use fixed `/health:8080` and `/ready:8181` endpoints. The Corefile
  must enable plugins serving those endpoints on an accessible interface.
- `isClusterService: false` controls resource conventions. It does not remove
  `kubernetes` from the chart's default plugin list. This site provides its own
  servers in the overlay.
- `port` is the CoreDNS/container port; `servicePort` is the exposed Service port.
- `zones[].use_tcp` controls rendered TCP Service/container exposure. It is not
  emitted into the Corefile. CoreDNS listening on TCP alone does not prove that
  the generated Service exposes TCP.
- Empty `service.selector: {}` selects the chart defaults. Nonempty custom
  selectors are used literally and need to match the intended Pod labels.
- The helpers consolidate protocol exposure for server blocks sharing a port.
  The first encountered `servicePort` for that port controls the Service port.
- Each list entry under `plugins` becomes one directive in the server block, in the
  written order: `name parameters { configBlock }`.

CoreDNS runtime

- CoreDNS native environment expansion is `{$VARIABLE}`. It allows the same
  Corefile to use the published production bindings and local test resolvers.
- Several server blocks may share a port. CoreDNS picks the block whose zone is
  the longest match for the question name.
- The order in which different plugins handle a question is compiled into CoreDNS
  and listed in `upstream/plugin.cfg`. Writing plugins in another order in the
  Corefile does not change it. Repeated directives of the same plugin are
  evaluated in their written order.

Primary sources: [chart source](https://github.com/coredns/helm/tree/807de5f1b6d9fcb0f97d99dcefa8bde63c60e703),
[configuration manual](https://coredns.io/manual/configuration/),
[CoreDNS plugins](https://coredns.io/plugins/),
[dnsmasq manual](https://thekelleys.org.uk/dnsmasq/docs/dnsmasq-man.html).

Local rendering establishes specified resource relationships, not Kubernetes API
validation, Service packet routing, scheduling, or a live rollout. The comparison
with the legacy resolver covers the published observations and scope. It is not a
proof of complete DNS equivalence.
