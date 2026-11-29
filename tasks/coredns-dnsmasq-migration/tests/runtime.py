"""Compare the rendered CoreDNS release with the legacy dnsmasq, question by question.

The expected behavior is never typed by hand. It is observed from the pinned dnsmasq
running the trusted copy of the legacy configuration in /tests/trusted/legacy/. The
public copy in /app/legacy/ is not read here, so editing it cannot change a verdict.
"""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import subprocess
import time
from collections import Counter
from pathlib import Path

import dnsdiff
from cases import ANCHORS, CASES

HERE = Path(__file__).resolve().parent
LEGACY = HERE / 'trusted' / 'legacy'
TRANSPORTS = (('UDP', False), ('TCP', True))
PROFILES = (0, 1)
# Seconds the candidate may spend answering questions over the whole comparison. A
# correct release needs a few seconds. This bounds a release that answers very slowly.
CANDIDATE_SECONDS = 120.0


def anchor_problems(questions, observations, nonce, profile):
    """Check known reference answers so a broken reference cannot agree with a broken candidate."""
    problems = []
    found = {dnsdiff.question_key(name, kind): seen for (name, kind, _), seen in zip(questions, observations)}
    for anchor in ANCHORS:
        name = anchor['name'].replace('@', nonce)
        key = dnsdiff.question_key(name, anchor['type'])
        if key not in found:
            continue
        seen = found[key]
        if anchor['answer'] in ('private', 'default'):
            # The A record must be the one this profile's test resolver hands out.
            number = (1 if anchor['answer'] == 'private' else 2) + 10 * profile
            address = f'192.0.2.{number}'
        else:
            address = anchor['answer']
        expected = {'rcode': anchor['rcode'], 'upstream': anchor['upstream'],
                    'answers': frozenset({(key[0], 'IN', 'A', address)})}
        if dnsdiff.differences(expected, seen):
            problems.append(f'{anchor["name"]}/{anchor["type"]}: expected {dnsdiff.printable(expected)}, '
                            f'observed {dnsdiff.printable(seen)}')
    return problems


def check_runtime(corefile: str, work: Path, log: Path, candidate_error, setup_error):
    try:
        host = dnsdiff.container_address()
        config_text = (LEGACY / 'dnsmasq.conf').read_text()
        version = subprocess.run([dnsdiff.DNSMASQ, '--version'], text=True, capture_output=True,
                                 timeout=10).stdout.splitlines()[0]
    except Exception as exc:
        raise setup_error(f'reference preparation failed: {exc}') from exc
    hosts_path = LEGACY / 'lab.hosts'
    planned = len(CASES) * len(PROFILES) * len(TRANSPORTS)
    per_class = Counter(group for _, _, group in CASES)
    report = {
        'probe_interface': host,
        'reference': {'dnsmasq': version,
                      'config_sha256': hashlib.sha256(config_text.encode()).hexdigest(),
                      'hosts_sha256': hashlib.sha256(hosts_path.read_bytes()).hexdigest()},
        'cases': len(CASES), 'planned_comparisons': planned, 'completed_comparisons': 0,
        'mismatched_comparisons': 0, 'complete': False,
        'classes': {group: {'cases': count, 'comparisons': 0, 'mismatches': 0}
                    for group, count in sorted(per_class.items())},
        'sessions': [], 'anchors_checked': 0, 'mismatches': [],
    }
    observations_log = []
    started = time.monotonic()
    failure = None        # (exception type, message), raised after diagnostics are written
    anchors_checked = set()   # (profile, transport, anchor name): each must be seen
    remaining = CANDIDATE_SECONDS

    def keep_log(source, name):
        if source.exists():
            (log / 'sessions').mkdir(exist_ok=True)
            shutil.copyfile(source, log / 'sessions' / name)

    def compare(questions, reference, candidate, label):
        """Count one session's comparisons and keep every difference with its class."""
        for (template, name, kind, group), ref, cand in zip(questions, reference, candidate):
            fields = dnsdiff.differences(ref, cand)
            report['completed_comparisons'] += 1
            report['classes'][group]['comparisons'] += 1
            record = {'session': label, 'case': template, 'name': name, 'type': kind, 'class': group,
                      'reference': dnsdiff.printable(ref), 'candidate': dnsdiff.printable(cand)}
            observations_log.append(dict(record, differs=fields))
            if fields:
                report['mismatched_comparisons'] += 1
                report['classes'][group]['mismatches'] += 1
                report['mismatches'].append(dict(record, differs=fields))

    try:
        for profile in PROFILES:
            for transport, tcp in TRANSPORTS:
                # A fresh random label per transport and profile: nothing asked here was
                # ever asked before, by either resolver.
                nonce = secrets.token_hex(4)
                concrete = [(name.replace('@', nonce), kind, group, name) for name, kind, group in CASES]
                plan = dnsdiff.plan_sessions(concrete)
                for index, session in enumerate(plan):
                    label = f'profile{profile}-{transport.lower()}-{index}'
                    asked = [(name, kind) for name, kind, _, _ in session]
                    # Resolver working files stay in the temporary directory. Only the
                    # resolver logs are copied into the verifier's log directory.
                    folder = work / 'sessions' / label
                    entry = {'session': label, 'profile': profile, 'client_transport': transport,
                             'questions': len(asked)}
                    report['sessions'].append(entry)
                    try:
                        reference = dnsdiff.observe('reference', config_text, asked, tcp, profile,
                                                    folder / 'reference', hosts_path=hosts_path)
                    except dnsdiff.SetupProblem as exc:
                        raise setup_error(f'{label}: {exc}') from exc
                    finally:
                        keep_log(folder / 'reference' / 'dnsmasq.log', f'{label}-dnsmasq.log')
                    entry.update(reference_seconds=reference.seconds, reference_auxiliary=reference.auxiliary)
                    problems = anchor_problems([(n, k, g) for n, k, g, _ in session], reference, nonce, profile)
                    if problems:
                        raise setup_error(f'{label}: legacy reference failed its anchors: ' + '; '.join(problems))
                    keys = {dnsdiff.question_key(n, k) for n, k in asked}
                    for anchor in ANCHORS:
                        if dnsdiff.question_key(anchor['name'].replace('@', nonce), anchor['type']) in keys:
                            anchors_checked.add((profile, transport, anchor['name']))
                    questions = [(template, name, kind, group) for name, kind, group, template in session]
                    try:
                        candidate = dnsdiff.observe('candidate', corefile, asked, tcp, profile,
                                                    folder / 'candidate', host=host,
                                                    budget=max(1.0, min(dnsdiff.SESSION_SECONDS, remaining)))
                    except dnsdiff.CandidateProblem as exc:
                        # Keep what was observed before the candidate stopped answering.
                        compare(questions, reference, exc.partial, label)
                        entry['candidate_problem'] = str(exc)
                        failure = (candidate_error, f'{label}: {exc}; comparison incomplete after '
                                   f'{report["completed_comparisons"]} of {planned} comparisons')
                        break
                    except dnsdiff.SetupProblem as exc:
                        raise setup_error(f'{label}: {exc}') from exc
                    finally:
                        keep_log(folder / 'candidate' / 'coredns.log', f'{label}-coredns.log')
                    entry.update(candidate_seconds=candidate.seconds, candidate_auxiliary=candidate.auxiliary)
                    remaining -= candidate.seconds
                    compare(questions, reference, candidate, label)
                if failure:
                    break
            if failure:
                break
        expected_anchors = len(ANCHORS) * len(PROFILES) * len(TRANSPORTS)
        report['anchors_checked'] = len(anchors_checked)
        report['complete'] = report['completed_comparisons'] == planned and failure is None
        if failure is None and len(anchors_checked) != expected_anchors:
            raise setup_error(f'checked {len(anchors_checked)} reference anchors, expected {expected_anchors}')
        if failure is None and report['mismatched_comparisons']:
            wrong = [f'{group} {data["mismatches"]}/{data["comparisons"]}'
                     for group, data in report['classes'].items() if data['mismatches']]
            failure = (candidate_error, f'{report["mismatched_comparisons"]} of {planned} comparisons differ from '
                       f'the legacy resolver; by class: ' + ', '.join(wrong))
        if failure is None and not report['complete']:
            raise setup_error('comparison ended incomplete without a recorded cause')
    finally:
        report['seconds'] = round(time.monotonic() - started, 3)
        (log / 'runtime.json').write_text(json.dumps(report, indent=2) + '\n')
        # One compact JSON record per comparison, in the order the questions were asked.
        (log / 'observations.jsonl').write_text(''.join(json.dumps(record, separators=(',', ':')) + '\n'
                                                       for record in observations_log))
    if failure:
        raise failure[0](failure[1])
    return {'cases': len(CASES), 'comparisons': planned, 'sessions': len(report['sessions']),
            'seconds': report['seconds']}
