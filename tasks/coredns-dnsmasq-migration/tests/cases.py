"""Graded questions. This file is delivered with the verifier and is never in the image.

Every class maps to one line of "Scope of comparison" in the public operating policy.
The character @ becomes a fresh random label in every verifier session, so these names
were never asked of any resolver process before. Every forward name is asked with each
of the five published record types. Every reverse name is asked for PTR.
"""

FORWARD_TYPES = ('A', 'AAAA', 'TXT', 'MX', 'CNAME')

# (name, class)
FORWARD = [
    # Names in and below the private corporate domain that have no local data.
    ('corp.example.test', 'private-zone'),
    ('app-@.corp.example.test', 'private-zone'),
    ('missing-@.corp.example.test', 'private-zone'),
    ('a.b-@.corp.example.test', 'private-zone'),
    # The public carve-out inside the private domain.
    ('public.corp.example.test', 'carve-out'),
    ('www-@.public.corp.example.test', 'carve-out'),
    ('missing-@.public.corp.example.test', 'carve-out'),
    ('a.b-@.public.corp.example.test', 'carve-out'),
    # The local-only lab domain: apex, a known host, unknown names, names below a host.
    ('lab.corp.example.test', 'local-zone'),
    ('build.lab.corp.example.test', 'local-zone'),
    ('other-@.lab.corp.example.test', 'local-zone'),
    ('x.build.lab.corp.example.test', 'local-zone'),
    ('jump.lab.corp.example.test', 'local-zone'),
    # Host records inside the forwarded private domain.
    ('vpn.corp.example.test', 'host-record'),
    ('x-@.vpn.corp.example.test', 'host-record'),
    ('dual.corp.example.test', 'host-record'),
    # The address rule for the portal and every name below it.
    ('portal.corp.example.test', 'wildcard-address'),
    ('x-@.portal.corp.example.test', 'wildcard-address'),
    ('a.b-@.portal.corp.example.test', 'wildcard-address'),
    # The telemetry sinkhole and every name below it.
    ('telemetry.example.net', 'sinkhole'),
    ('x-@.telemetry.example.net', 'sinkhole'),
    ('a.b-@.telemetry.example.net', 'sinkhole'),
    # Names unrelated to the legacy data, parents of legacy domains, upstream NXDOMAIN.
    ('www-@.example.net', 'default-route'),
    ('missing-@.example.net', 'default-route'),
    ('example.net', 'default-route'),
    ('example.test', 'default-route'),
    # Single-label names: hosts-file aliases, first labels of legacy names, the
    # single-label parents of the legacy domains, and others.
    ('ci', 'unqualified'),
    ('ci-runner', 'unqualified'),
    ('artifacts', 'unqualified'),
    ('jump', 'unqualified'),
    ('build', 'unqualified'),
    ('vpn', 'unqualified'),
    ('ci-old', 'unqualified'),
    ('test', 'unqualified'),
    ('net', 'unqualified'),
    ('host-@', 'unqualified'),
    ('missing-@', 'unqualified'),
    # Names from the legacy hosts file, qualified, and names below them.
    ('ci.lab.corp.example.test', 'hosts-file'),
    ('ci-runner.lab.corp.example.test', 'hosts-file'),
    ('artifacts.lab.corp.example.test', 'hosts-file'),
    ('x.artifacts.lab.corp.example.test', 'hosts-file'),
    ('jump.corp.example.test', 'hosts-file'),
    ('x-@.jump.corp.example.test', 'hosts-file'),
    # The alias record.
    ('ci-old.lab.corp.example.test', 'cname'),
    ('x.ci-old.lab.corp.example.test', 'cname'),
    # Generated host names: range ends, an inner value, just outside, malformed.
    ('dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-0.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-5.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-137.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-255.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-256.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-201-5.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-05.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200.dyn.corp.example.test', 'synthesized'),
    ('ip-10-42-200-5-1.dyn.corp.example.test', 'synthesized'),
    ('x.ip-10-42-200-5.dyn.corp.example.test', 'synthesized'),
    ('other-@.dyn.corp.example.test', 'synthesized'),
    # The text record and a name below it.
    ('_site.corp.example.test', 'txt-record'),
    ('sub-@._site.corp.example.test', 'txt-record'),
    # Names that only look similar: a different first label or an extra suffix.
    ('notportal-@.corp.example.test', 'lookalike'),
    ('nottelemetry-@.example.net', 'lookalike'),
    ('x-@.notcorp.example.test', 'lookalike'),
    ('xpublic-@.corp.example.test', 'lookalike'),
    ('notlab-@.corp.example.test', 'lookalike'),
    ('ip-10-42-200-9.corp.example.test', 'lookalike'),
    ('portal.corp.example.test.extra-@.test', 'lookalike'),
    ('build.lab.corp.example.test.extra-@.test', 'lookalike'),
    ('corp.example.test.extra-@.test', 'lookalike'),
    ('telemetry.example.net.extra-@.test', 'lookalike'),
    ('vpn.corp.example.test.extra-@.test', 'lookalike'),
    ('ci.extra-@.test', 'lookalike'),
    # Names below legacy names that an upstream reports missing.
    ('missing-@.portal.corp.example.test', 'missing-below-legacy'),
    ('missing-@.telemetry.example.net', 'missing-below-legacy'),
    ('missing-@.vpn.corp.example.test', 'missing-below-legacy'),
    ('missing-@.dyn.corp.example.test', 'missing-below-legacy'),
    ('missing-@._site.corp.example.test', 'missing-below-legacy'),
    ('missing-@.lab.corp.example.test', 'missing-below-legacy'),
    # The same names in mixed case. Repeats of a name run in a separate session.
    ('BUILD.Lab.Corp.Example.Test', 'mixed-case'),
    ('VPN.Corp.Example.Test', 'mixed-case'),
    ('CI', 'mixed-case'),
    ('_SITE.Corp.Example.Test', 'mixed-case'),
    ('IP-10-42-200-7.Dyn.Corp.Example.Test', 'mixed-case'),
    ('App-@.Corp.Example.TEST', 'mixed-case'),
    ('Www-@.PUBLIC.corp.example.test', 'mixed-case'),
]

# (name, class)
REVERSE = [
    # Addresses of local records in the legacy files.
    ('10.1.60.10.in-addr.arpa', 'reverse-local'),
    ('20.1.60.10.in-addr.arpa', 'reverse-local'),
    ('21.1.60.10.in-addr.arpa', 'reverse-local'),
    ('7.7.42.10.in-addr.arpa', 'reverse-local'),
    ('8.7.42.10.in-addr.arpa', 'reverse-local'),
    ('9.7.42.10.in-addr.arpa', 'reverse-local'),
    ('8.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.2.4.0.0.8.b.d.0.1.0.0.2.ip6.arpa', 'reverse-local'),
    ('1.2.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.6.0.0.8.b.d.0.1.0.0.2.ip6.arpa', 'reverse-local'),
    # Neighbors of those addresses.
    ('11.1.60.10.in-addr.arpa', 'reverse-neighbor'),
    ('10.7.42.10.in-addr.arpa', 'reverse-neighbor'),
    ('9.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.2.4.0.0.8.b.d.0.1.0.0.2.ip6.arpa', 'reverse-neighbor'),
    # The generated range: both ends, inner values, and the neighboring networks.
    ('0.200.42.10.in-addr.arpa', 'reverse-synthesized'),
    ('5.200.42.10.in-addr.arpa', 'reverse-synthesized'),
    ('137.200.42.10.in-addr.arpa', 'reverse-synthesized'),
    ('255.200.42.10.in-addr.arpa', 'reverse-synthesized'),
    ('5.199.42.10.in-addr.arpa', 'reverse-synthesized'),
    ('5.201.42.10.in-addr.arpa', 'reverse-synthesized'),
    # Other addresses in the reverse zone that goes to the private resolver.
    ('99.1.42.10.in-addr.arpa', 'reverse-private-zone'),
    ('80.80.42.10.in-addr.arpa', 'reverse-private-zone'),
    # Private and special-purpose IPv4 ranges the legacy resolver answers itself,
    # with addresses just outside them.
    ('1.0.0.0.in-addr.arpa', 'reverse-special'),
    ('1.0.0.10.in-addr.arpa', 'reverse-special'),
    ('5.5.5.10.in-addr.arpa', 'reverse-special'),
    ('1.0.0.127.in-addr.arpa', 'reverse-special'),
    ('1.0.254.169.in-addr.arpa', 'reverse-special'),
    ('1.0.15.172.in-addr.arpa', 'reverse-special'),
    ('1.0.16.172.in-addr.arpa', 'reverse-special'),
    ('9.9.16.172.in-addr.arpa', 'reverse-special'),
    ('1.0.31.172.in-addr.arpa', 'reverse-special'),
    ('1.0.32.172.in-addr.arpa', 'reverse-special'),
    ('1.2.0.192.in-addr.arpa', 'reverse-special'),
    ('1.0.168.192.in-addr.arpa', 'reverse-special'),
    ('1.1.168.192.in-addr.arpa', 'reverse-special'),
    ('1.100.51.198.in-addr.arpa', 'reverse-special'),
    ('1.113.0.203.in-addr.arpa', 'reverse-special'),
    ('255.255.255.255.in-addr.arpa', 'reverse-special'),
    ('254.255.255.255.in-addr.arpa', 'reverse-special'),
    # Addresses in 2001:db8::/32 without a local record, and just outside it.
    ('1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.8.b.d.0.1.0.0.2.ip6.arpa', 'reverse-documentation-v6'),
    ('1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.9.b.d.0.1.0.0.2.ip6.arpa', 'reverse-documentation-v6'),
    # Every other IPv4 address (public, shared, benchmark, multicast, reserved) and
    # global IPv6 addresses.
    ('8.8.8.8.in-addr.arpa', 'reverse-other'),
    ('1.1.1.1.in-addr.arpa', 'reverse-other'),
    ('1.0.64.100.in-addr.arpa', 'reverse-other'),
    ('1.0.18.198.in-addr.arpa', 'reverse-other'),
    ('1.0.0.224.in-addr.arpa', 'reverse-other'),
    ('1.0.0.240.in-addr.arpa', 'reverse-other'),
    ('1.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.6.8.4.0.6.8.4.1.0.0.2.ip6.arpa', 'reverse-other'),
]

# (name, type, class), in the order the questions are asked.
CASES = ([(name, kind, group) for name, group in FORWARD for kind in FORWARD_TYPES]
         + [(name, 'PTR', group) for name, group in REVERSE])

# Reference health anchors. They are checked on observations the comparison collects
# anyway, so they add no query. `answer` is a literal address or the role whose test
# resolver must have supplied the A record.
ANCHORS = [
    {'name': 'corp.example.test', 'type': 'A', 'rcode': 'NOERROR', 'answer': 'private', 'upstream': 'private'},
    {'name': 'www-@.example.net', 'type': 'A', 'rcode': 'NOERROR', 'answer': 'default', 'upstream': 'default'},
    {'name': 'build.lab.corp.example.test', 'type': 'A', 'rcode': 'NOERROR', 'answer': '10.60.1.10',
     'upstream': 'neither'},
]
