# Keep Kea's interface table in sync with the kernel

You are working on ISC Kea 3.0.3, a DHCP server written in C++. The source
tree is at `/opt/kea`, already configured and built with Meson into
`/opt/kea/build` and installed under `/usr/local` (`kea-dhcp4` is on `PATH`).
After changing the sources, rebuild and reinstall with:

```
meson compile -C build && meson install -C build && ldconfig
```

This container has `CAP_NET_ADMIN`, so you can create and delete test
interfaces with `ip link` (for example `ip link add d0 type dummy`).

## The problem

Operators reconfigure a running `kea-dhcp4` through its control socket: they
send `config-test` to check a new configuration, then `config-set` to apply it.
Network interfaces come and go while the server is running (VLANs, tunnels,
containers, interfaces that are deleted and re-created). Today Kea's view of
the system's interfaces is frozen at the moment of the last full detection,
which produces wrong answers. Examples reported by users:

- An interface created after Kea started is rejected by `config-test` with
  `interface 'X' doesn't exist in the system`, even though `config-set` with
  the same configuration succeeds.
- An interface that was deleted after Kea started is still accepted by
  `config-test`.
- When an interface is deleted and re-created (possibly with a different
  address), Kea keeps the old interface index and the old address list, so
  the re-created interface is never usable: `config-test` validates the wrong
  addresses and the socket retry logic (`service-sockets-max-retries`) never
  manages to open a socket on it.

## What you need to do

Fix Kea so that:

1. `config-test` gives the same verdict `config-set` would give for the same
   configuration, including after interfaces have been added, removed, or
   removed and re-created (with the same or a different address) while the
   server is running. The `re-detect` setting in `interfaces-config` must keep
   its documented meaning for both commands.
2. `config-test` does not disturb the running server: sockets that are already
   open stay open and keep serving DHCP traffic.
3. The socket retry logic picks up an interface that was replaced (deleted and
   re-created) while retries are in progress and starts serving on it.
4. Everything else keeps working as before: `config-set` and reloads continue
   to follow interface additions, removals and re-creations, invalid
   configurations are still rejected, and DHCPv4 service on unchanged
   interfaces is not interrupted.

The verifier is black-box. It starts `kea-dhcp4` with various configurations,
creates, deletes and re-creates interfaces with `ip link`, sends control
commands over the Unix control socket, and exchanges real DHCPDISCOVER /
DHCPOFFER packets over veth pairs. Keep your changes in the Kea sources under
`/opt/kea/src`; the verifier rebuilds from that tree.
