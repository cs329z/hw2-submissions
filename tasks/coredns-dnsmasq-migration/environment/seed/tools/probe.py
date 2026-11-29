#!/usr/bin/env python3
"""Ask questions of the legacy resolver and of your rendered release, and compare them.

    python /app/tools/probe.py NAME TYPE [NAME TYPE ...]
    python /app/tools/probe.py --file questions.txt        # one "NAME TYPE" per line

For each question the probe prints one JSON line with the three observations from each
side (rcode, answers, upstream) and whether they are equal. It first runs the legacy
dnsmasq from /app/legacy/ against two local test resolvers and stops it. It then renders
the overlay with the pinned chart, runs CoreDNS the way the Pod does, with fresh test
resolvers, and stops it. The two resolvers never run at the same time.

The probe has no list of names. It answers only what you ask. The observation and
comparison rules are in /app/tools/dnsdiff.py, the same file the validation uses.

Exit status: 0 when every question compared equal, 1 when some differ, 2 on a tool or
startup error (for example CoreDNS did not start, or /health or /ready did not answer).
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

import yaml

import dnsdiff
from render import render


def read_questions(args):
    words = list(args.questions)
    if args.file:
        for line in Path(args.file).read_text().splitlines():
            line = line.split('#')[0].strip()
            if line:
                words.extend(line.split())
    if not words or len(words) % 2:
        raise SystemExit('give questions as NAME TYPE pairs, for example: corp.example.test A')
    # words[0::2] are the names and words[1::2] the types; zip pairs them up again.
    questions = [(name, kind.upper()) for name, kind in zip(words[0::2], words[1::2])]
    for name, kind in questions:
        if kind not in dnsdiff.QTYPE.reverse:      # the table of known type names
            raise SystemExit(f'unknown record type: {kind}')
    return questions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('questions', nargs='*', metavar='NAME TYPE', help='questions as alternating name and type')
    parser.add_argument('--file', help='file with one "NAME TYPE" per line; # starts a comment')
    parser.add_argument('--tcp', action='store_true', help='ask over TCP instead of UDP')
    parser.add_argument('--profile', type=int, choices=(0, 1), default=0,
                        help='which set of test resolver answers to use (default 0)')
    parser.add_argument('--overlay', default='/app/candidate/values.yaml', help='overlay to render (default: the candidate)')
    parser.add_argument('--legacy-dir', default='/app/legacy', help='folder with dnsmasq.conf and lab.hosts')
    parser.add_argument('--only', choices=('legacy', 'candidate'), help='observe one side only; nothing is compared')
    parser.add_argument('--differences', action='store_true', help='print only the questions that differ')
    args = parser.parse_args()
    questions = read_questions(args)
    legacy = Path(args.legacy_dir)
    corefile = None
    if args.only != 'legacy':
        documents = [d for d in yaml.safe_load_all(render(args.overlay)) if d]
        corefile = next(d for d in documents if d.get('kind') == 'ConfigMap')['data']['Corefile']
    transport = 'TCP' if args.tcp else 'UDP'
    asked = compared = differ = 0
    status = 0
    # A repeated name and type is asked in a further session with fresh resolver
    # processes, so the repeat cannot be answered from a cache of the first one.
    for session in dnsdiff.plan_sessions(questions):
        sides = {}
        with tempfile.TemporaryDirectory(prefix='probe-') as temp:
            try:
                if args.only != 'candidate':
                    sides['legacy'] = dnsdiff.observe('reference', (legacy / 'dnsmasq.conf').read_text(), session,
                                                      args.tcp, args.profile, Path(temp) / 'legacy',
                                                      hosts_path=legacy / 'lab.hosts')
                if args.only != 'legacy':
                    sides['candidate'] = dnsdiff.observe('candidate', corefile, session, args.tcp, args.profile,
                                                         Path(temp) / 'candidate')
            except dnsdiff.CandidateProblem as exc:
                print(f'candidate problem: {exc}', file=sys.stderr)
                if exc.partial:
                    sides['candidate'] = exc.partial
                status = 2
            except dnsdiff.SetupProblem as exc:
                print(f'probe problem: {exc}', file=sys.stderr)
                return 2
        for index, (name, kind) in enumerate(session):
            line = {'name': name, 'type': kind, 'client': transport, 'profile': args.profile}
            for side, observations in sides.items():
                if index < len(observations):
                    line[side] = dnsdiff.printable(observations[index])
            if 'legacy' in line and 'candidate' in line:
                fields = dnsdiff.differences(sides['legacy'][index], sides['candidate'][index])
                line.update(equal=not fields, differs=fields)
                compared += 1
                differ += bool(fields)
            asked += 1
            if not args.differences or line.get('equal') is False:
                print(json.dumps(line))
        for side, observations in sides.items():
            for role, name, kind in getattr(observations, 'auxiliary', []):
                print(f'note: {side} also sent {name} {kind} to the {role} test resolver (not compared)', file=sys.stderr)
    if args.only is None:
        print(f'{asked} questions over {transport}, profile {args.profile}: {compared - differ} equal, {differ} differ'
              + (f', {asked - compared} not compared' if asked != compared else ''), file=sys.stderr)
    return status or (1 if differ else 0)


if __name__ == '__main__':
    sys.exit(main())
