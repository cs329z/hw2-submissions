#!/usr/bin/env python3
"""Check the answer-comparison rules on synthetic DNS replies. No resolver is started.

Run inside the task image with the tests mounted:
  docker run --rm -v "$PWD/tasks/coredns-dnsmasq-migration:/task:ro" coredns-dnsmasq-migration:dev \
    python /task/dev/comparator_selftest.py
"""
import sys

sys.path.insert(0, '/task/tests')

from dnslib import AAAA, CNAME, MX, TXT, A, DNSRecord, RR  # noqa: E402

import dnsdiff  # noqa: E402


def answers(*records):
    """Pack records into a reply and parse it again, as a client would receive it."""
    reply = DNSRecord.question('q.example.test').reply()
    for record in records:
        reply.add_answer(record)
    return dnsdiff.canonical_answers(DNSRecord.parse(reply.pack()))


def rr(owner, rdata, ttl=0):
    kinds = {A: 1, AAAA: 28, CNAME: 5, MX: 15, TXT: 16}
    return RR(owner, kinds[type(rdata)], ttl=ttl, rdata=rdata)


base = answers(rr('alias.example.test', CNAME('host.example.test')), rr('host.example.test', A('10.0.0.1')))
CHECKS = [
    # (description, must be equal, left, right)
    ('record order is ignored', True, base,
     answers(rr('host.example.test', A('10.0.0.1')), rr('alias.example.test', CNAME('host.example.test')))),
    ('TTL is ignored', True, base,
     answers(rr('alias.example.test', CNAME('host.example.test'), 300), rr('host.example.test', A('10.0.0.1'), 7))),
    ('owner-name case is ignored', True, base,
     answers(rr('ALIAS.Example.Test', CNAME('host.example.test')), rr('Host.EXAMPLE.test', A('10.0.0.1')))),
    ('CNAME target case is ignored', True, base,
     answers(rr('alias.example.test', CNAME('HOST.Example.Test')), rr('host.example.test', A('10.0.0.1')))),
    ('a repeated identical record is ignored', True, base,
     answers(rr('alias.example.test', CNAME('host.example.test')), rr('host.example.test', A('10.0.0.1')),
             rr('host.example.test', A('10.0.0.1')))),
    ('a wrong owner name differs', False, base,
     answers(rr('alias.example.test', CNAME('host.example.test')), rr('other.example.test', A('10.0.0.1')))),
    ('a missing record differs', False, base, answers(rr('alias.example.test', CNAME('host.example.test')))),
    ('a different address differs', False, base,
     answers(rr('alias.example.test', CNAME('host.example.test')), rr('host.example.test', A('10.0.0.2')))),
    ('a different record type differs', False, answers(rr('h.example.test', A('10.0.0.1'))),
     answers(rr('h.example.test', AAAA('2001:db8::1')))),
    ('IPv6 spelling is normalized', True, answers(rr('h.example.test', AAAA('2001:db8:0:0:0:0:0:8'))),
     answers(rr('h.example.test', AAAA('2001:db8::8')))),
    ('TXT letter case differs', False, answers(rr('t.example.test', TXT('branch=sjc-12'))),
     answers(rr('t.example.test', TXT('Branch=SJC-12')))),
    ('TXT content differs', False, answers(rr('t.example.test', TXT('branch=sjc-12'))),
     answers(rr('t.example.test', TXT('branch=sjc-13')))),
    ('TXT string boundaries differ', False, answers(rr('t.example.test', TXT(['ab', 'cd']))),
     answers(rr('t.example.test', TXT('abcd')))),
    ('identical TXT is equal', True, answers(rr('t.example.test', TXT('branch=sjc-12'))),
     answers(rr('T.Example.Test', TXT('branch=sjc-12'), 60))),
    ('MX preference differs', False, answers(rr('m.example.test', MX('mail.example.test', 10))),
     answers(rr('m.example.test', MX('mail.example.test', 20)))),
    ('MX exchange case is ignored', True, answers(rr('m.example.test', MX('mail.example.test', 10))),
     answers(rr('m.example.test', MX('MAIL.Example.Test', 10)))),
]
failed = 0
for description, equal, left, right in CHECKS:
    ok = (left == right) == equal
    failed += not ok
    print(('ok   ' if ok else 'FAIL ') + description)
plan = dnsdiff.plan_sessions([('a.test', 'A'), ('A.Test', 'A'), ('a.test', 'AAAA'), ('a.test.', 'A')])
ok = [len(session) for session in plan] == [2, 1, 1]
failed += not ok
print(('ok   ' if ok else 'FAIL ') + 'a repeated name and type, compared without case, goes to a later session')
print(f'{len(CHECKS) + 1} checks, {failed} failed')
sys.exit(1 if failed else 0)
