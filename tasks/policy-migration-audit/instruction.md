# Audit the policy migration tool

`/app/policytool` converts a legacy firewall policy (ordered destination NAT, then
ordered source NAT, then an ACL with groups, wildcard masks and call/return
chains) into a flat first-match rule list for a target that has no translation
stage. Its `migrate` command is known to change packet decisions for some valid
policies. It contains four independent defects, each a small mistake in the
migration code that affects a different part of the documented behavior. The
migration modules are delivered compiled, without source, as a vendor would ship
them, so this is a black-box audit against the specification. `/app/CONTRACT.md`
defines the intended behavior, and the `evaluate` command is correct for both
policy formats, so it can serve as ground truth.

Find the defects and prove each one. Write `/app/findings.json`, a JSON list of at
most 6 findings of the form

```
{"policy": <valid legacy v1 policy>, "packet": {"src": ..., "dst": ..., "protocol": ..., "port": ...}}
```

Every finding must be a real counterexample: for that packet, the legacy policy
and the flat policy written by `migrate` decide differently. Together the findings
must expose all four defects. A defect counts as exposed when a version of the tool
with only that defect, the other three corrected, still gets one of your packets
wrong; findings that all trigger the same defect expose one defect.

The exact rules for valid policies, packets and the deliverable are in
`/app/CONTRACT.md`. Only `/app/findings.json` is graded, against the original
tool; you may add anything under `/app` while you work, and repairing the tool is
not required. No reference implementation, source of the migration modules, or
tests are present in the image.
