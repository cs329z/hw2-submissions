# Policy pipeline migration contract

The repository's appliance applies destination translation, then source
translation, then a stateful-invocation (but packet-stateless) ACL. `migrate`
converts such a legacy policy for a flat target without a translation stage and
is under audit: it changes the decision for some packets of some valid policies.
This document defines the intended behavior. `evaluate` implements it correctly
for both formats; the migration modules are compiled and have no source here. This is a finite, explicitly specified model, not a full router
emulator.

## Packet and NAT semantics

A packet is `{src,dst,protocol,port}`. Addresses use the declared IPv4 or IPv6
family. Protocol is `tcp`, `udp`, or `icmp`; TCP/UDP ports are 0..65535 and ICMP
uses port 0.

Each policy has an ordered `nat` list. Each destination-NAT rule has exactly
`dst` (CIDR), `protocol` (`tcp`, `udp`, `icmp`, or `*`), `ports` (`*` or
inclusive `[lo,hi]`), `to_dst` (CIDR of the same family and prefix length as
`dst`), and `to_port` (`null` or an integer). The first matching rule applies
and later rules are ignored. It replaces the destination network bits with
`to_dst`'s network bits, preserving host bits. If `to_port` is not null, the
matched port interval is shifted: `new_port = to_port + (old_port - lo)`.
Valid inputs guarantee the shifted range remains in bounds and use `to_port`
only with TCP/UDP and explicit ports. With no match, the packet is unchanged.

A policy may also have an ordered `snat` list, absent or empty by default. Each
source-NAT rule has exactly `src` (CIDR), `protocol`, `ports`, `to_src` (CIDR
of the same family and prefix length as `src`), and `to_port`, with the same
types and bounds as the destination-NAT fields. After the destination-NAT
stage, the first source-NAT rule matching the current source, protocol, and
current port applies once; later rules are ignored. It replaces source network
bits with `to_src`'s network bits while preserving host bits, and applies the
same port shift rule to the current port. Thus a port can be shifted once in
each stage. The two stages run in order exactly once before ACL evaluation;
ACLs see the packet after both translations. Source NAT does not change the
destination or protocol, and destination NAT does not change the source.

## Legacy policy (version 1)

Version 1 has `nat` and optional `snat` fields plus the rule-chain structure in
the example. The ACL portion has `family`, `entry`, `default`, `groups`, and
`chains`.

Groups are the union of `include` expressions minus the union of `exclude`
expressions. Expressions are `*`, a family-matching CIDR, a wildcard-mask
object, or `@group`; nested group references use each referenced group's
already-subtracted set. Group references are acyclic. Empty groups and
overlapping expressions are valid.

A wildcard-mask expression has shape `{"address": A, "wildcard": W}`. Both
fields are canonical addresses in the declared family. A 1 bit in `W` means any
value at that bit; a 0 bit requires the packet address bit to equal `A`. `A`
must be zero wherever `W` is one. Wildcard masks may be non-contiguous and may
have any number of free bits, so one expression can denote more addresses than
can be listed (for example 2^24 IPv4 or 2^80 IPv6 addresses). For
example, `{"address":"10.0.0.5","wildcard":"0.255.0.0"}` matches exactly
`10.0.0.5`, `10.1.0.5`, ..., `10.255.0.5`. The same expression form is allowed
in both ACL rule address fields and in group include/exclude lists; NAT fields
remain CIDRs.

Each ACL rule has exactly `src`, `dst`, `protocol`, `ports`, and `target`.
Address expressions follow the group rules above. Protocol is `tcp`, `udp`,
`icmp`, or `*`; ports are `*` or inclusive `[lo,hi]`. All four predicates must
match the packet after both translation stages.

Rules run in order. A matching `allow` or `deny` is terminal globally. A
matching `return` ends this chain invocation and resumes after the caller's jump;
at the entry chain it uses `default`. A matching `{"jump":"name"}` calls the
chain and resumes after the call if the callee returns or falls off its end.
Calls are function calls, not tail jumps. A callee terminal action ends the
whole evaluation. The call graph is acyclic but may share callees and call a
chain multiple times. There is no global visited set. Falling off the entry
uses `default`. Unreachable chains and groups are allowed.

## Flat policy (version 2)

The flat target has no translation stage. Version 2 has exactly `version`,
`family`, `default`, and `rules`; it has no `nat` or `snat`. Its rules are matched
against the packet exactly as it arrives, before any translation. `family` equals
the legacy family. `default` is `allow` or `deny` and need not equal the legacy
default. Each flat rule has exactly `src`, `dst`, `protocol`, `ports`, and
`action`. `src` and `dst` are each one wildcard-mask object
`{"address": A, "wildcard": W}` in the declared family, with `A` zero wherever
`W` is one; no CIDR strings, groups, or `*`. Protocol is tcp/udp/icmp (never
`*`); ports are an inclusive `[lo,hi]`; ICMP ports must be `[0,0]`; action is
allow/deny. First matching rule wins, otherwise use `default`.

Migration must therefore fold both translation stages into the rules: for EVERY
arriving packet, the flat decision on the packet as it arrives must equal the
legacy decision, which is the legacy ACL applied to that packet after destination
NAT and then source NAT. The output need not minimize rules, and any rule order
or decomposition with the same decisions is accepted.

## Commands and bounds

From `/app`:

```
python -m policytool evaluate POLICY.json PACKETS.json
python -m policytool migrate LEGACY.json OUTPUT.json
```

`evaluate` supports v1 (translate, then ACL) and v2 (no translation) and prints
exactly `{"actions":[...]}` in packet order; a packet file is a JSON list of
packets. `migrate` writes v2 and prints exactly `{"version":2,"rules":N}`.

A legacy policy is valid when it follows the schemas above and these bounds: at
most 8 rules in each translation stage, 48 ACL rules in total, 12 groups with at
most 4 `include` and 4 `exclude` entries each, group nesting depth 3 (a group may
reference a group that references a group), acyclic chain calls of depth at most
8, and strict CIDRs (no host bits set). The top-level keys are exactly `version`
(1), `family` (4 or 6), `nat`, optional `snat`, `entry`, `default`, `groups`, and
`chains`. There is no bound on wildcard bits.

## Audit deliverable

Write `/app/findings.json`: a JSON list of 1 to 6 findings, at most 1 MiB. Each
finding is exactly `{"policy": P, "packet": K}`, where `P` is a valid legacy
policy and `K` a valid packet of its family. A finding is a counterexample when
the legacy decision for `K` under `P` differs from the decision that the flat
policy produced by the original `migrate` gives for `K`.

`migrate` contains four independent defects. A defect is exposed by a finding when
a tool that has only that one defect (the other three corrected) still decides the
finding's packet wrongly. The deliverable is accepted when every finding is a
counterexample of the original tool and each of the four defects is exposed by at
least one finding. Several findings that expose the same defect count once, so six
arbitrary failures are not enough; a finding that depends on two defects at once
may expose neither on its own.
