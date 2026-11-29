"""Comparison core shared by the public probe and the grading verifier.

Two byte-identical copies exist: /app/tools/dnsdiff.py (public) and /tests/dnsdiff.py
(delivered with the verifier). This file defines how a resolver is observed. It
contains no list of graded names.

One "session" starts two fresh local test resolvers ("private" and "default"), then
one resolver under observation, asks a list of questions once each, and stops
everything. The legacy dnsmasq and the candidate CoreDNS are never running at the
same time.

For every question three things are observed:

  rcode     the DNS response code;
  answers   the answer section as a set of (owner, class, type, data) records;
  upstream  which test resolver received this exact question during the session:
            "private", "default", "private+default" or "neither".

Answer comparison rules, identical in the probe and in the verifier:
  * DNS names (owners, and the targets of CNAME, PTR, NS and MX) compare without case.
  * TTL, record order and repeated identical records are ignored.
  * A and AAAA data compare as addresses.
  * TXT data compares as exact bytes, including letter case and string boundaries.
  * MX preference is part of the data.

The upstream observation covers the original question only (same name without case,
same type). Any other question a resolver sends upstream is reported as "auxiliary"
for diagnosis and is not compared.
"""
from __future__ import annotations

import http.client
import ipaddress
import os
import re
import shutil
import signal
import socket
import socketserver
import struct
import subprocess
import threading
import time
from pathlib import Path

from dnslib import A, AAAA, CLASS, PTR, QTYPE, RCODE, RR, DNSBuffer, DNSRecord

COREDNS = '/usr/local/bin/coredns'
DNSMASQ = '/usr/sbin/dnsmasq'
CANDIDATE_PORT = 1053
HEALTH = (8080, '/health')
READY = (8181, '/ready')

# The legacy configuration names the production resolvers by address. A session
# replaces them with the two local test resolvers.
PRODUCTION = {'private': '10.42.0.53', 'default': '10.43.0.53'}
# The one line of the legacy configuration that names another file.
HOSTS_DIRECTIVE = 'addn-hosts=/app/legacy/lab.hosts'

QUERY_TIMEOUT = 2.0        # seconds to wait for one reply
QUERY_ATTEMPTS = 2         # one retry; the upstream observation is a membership test
MAX_SILENT = 4             # unanswered questions tolerated before a session is aborted
SESSION_SECONDS = 60.0     # default wall-clock budget for the question phase of one session
STARTUP_SECONDS = 15.0     # time allowed for a resolver to start listening
SETTLE_SECONDS = 0.3       # lets a late upstream query arrive before receipts are read


class SetupProblem(Exception):
    """The local test resolvers or the legacy reference could not be observed."""


class CandidateProblem(Exception):
    """The candidate did not start, or stopped answering. `partial` holds what was seen."""

    def __init__(self, message, partial=None):
        super().__init__(message)
        self.partial = partial or []


class Fixture:
    """One local test resolver. It answers A, AAAA and PTR and records every question."""

    def __init__(self, role, profile):
        self.role = role
        self.profile = profile
        self.receipts = []
        self.lock = threading.Lock()
        fixture = self

        class UDP(socketserver.BaseRequestHandler):
            def handle(self):
                data, sock = self.request
                try:
                    sock.sendto(fixture.answer(data, 'udp'), self.client_address)
                except Exception:
                    return

        class TCP(socketserver.BaseRequestHandler):
            def handle(self):
                # DNS over TCP puts a two-byte length in front of each message.
                self.request.settimeout(2)
                try:
                    while True:
                        head = self.read(2)
                        size = struct.unpack('!H', head)[0]
                        reply = fixture.answer(self.read(size), 'tcp')
                        self.request.sendall(struct.pack('!H', len(reply)) + reply)
                except Exception:
                    return

            def read(self, size):
                data = b''
                while len(data) < size:
                    chunk = self.request.recv(size - len(data))
                    if not chunk:
                        raise EOFError('connection closed')
                    data += chunk
                return data

        class UDPServer(socketserver.ThreadingUDPServer):
            daemon_threads = True
            allow_reuse_address = True

        class TCPServer(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = True

        # UDP and TCP share one port number. The kernel picks a free UDP port, but the
        # same TCP port can be busy, so try again with a new port instead of failing.
        for _ in range(50):
            self.udp = UDPServer(('127.0.0.1', 0), UDP)
            self.port = self.udp.server_address[1]
            try:
                self.tcp = TCPServer(('127.0.0.1', self.port), TCP)
                break
            except OSError:
                self.udp.server_close()
        else:
            raise SetupProblem('could not bind a UDP and TCP port pair for a test resolver')
        self.threads = []
        for server in (self.udp, self.tcp):
            thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .02}, daemon=True)
            thread.start()
            self.threads.append(thread)

    @property
    def endpoint(self):
        return f'127.0.0.1:{self.port}'

    def value(self, kind):
        """The data this resolver returns. It differs by role and by profile."""
        number = (1 if self.role == 'private' else 2) + 10 * self.profile
        if kind == 'A':
            return f'192.0.2.{number}'
        if kind == 'AAAA':
            return f'2001:db8::{number}'
        if kind == 'PTR':
            return f'ptr-{self.role}-{self.profile}.fixture.test.'
        return None

    def answer(self, packet, transport):
        query = DNSRecord.parse(packet)
        name = str(query.q.qname).lower()
        kind = QTYPE.get(query.q.qtype)
        with self.lock:
            self.receipts.append((name, kind, transport))
        reply = query.reply()
        if name.split('.')[0].startswith('missing-'):
            reply.header.rcode = RCODE.NXDOMAIN
        elif kind == 'A':
            reply.add_answer(RR(query.q.qname, query.q.qtype, ttl=37, rdata=A(self.value('A'))))
        elif kind == 'AAAA':
            reply.add_answer(RR(query.q.qname, query.q.qtype, ttl=37, rdata=AAAA(self.value('AAAA'))))
        elif kind == 'PTR':
            reply.add_answer(RR(query.q.qname, query.q.qtype, ttl=37, rdata=PTR(self.value('PTR'))))
        # Every other type gets an empty NOERROR reply.
        return reply.pack()

    def snapshot(self):
        with self.lock:
            return list(self.receipts)

    def close(self):
        for server in (self.udp, self.tcp):
            server.shutdown()
            server.server_close()
        for thread in self.threads:
            thread.join(timeout=2)


def canonical_name(name):
    return str(name).lower().rstrip('.') + '.'


def canonical_record(record):
    """Return (owner, class, type, data) for one resource record, ready for comparison."""
    kind = QTYPE.get(record.rtype)
    data = record.rdata
    if kind in ('A', 'AAAA'):
        value = str(ipaddress.ip_address(str(data)))
    elif kind in ('CNAME', 'PTR', 'NS'):
        value = canonical_name(data.label)
    elif kind == 'MX':
        value = f'{data.preference} {canonical_name(data.label)}'
    elif kind == 'TXT':
        # Exact bytes. latin-1 maps each byte to one character, so nothing is lost.
        value = ' '.join('"' + chunk.decode('latin-1').replace('\\', '\\\\').replace('"', '\\"') + '"'
                         for chunk in data.data)
    else:
        buffer = DNSBuffer()
        data.pack(buffer)
        value = 'hex:' + buffer.data.hex()
    return (canonical_name(record.rname), str(CLASS.get(record.rclass)), str(kind), value)


def canonical_answers(reply):
    """The answer section as a set, so order and repeated records do not matter."""
    return frozenset(canonical_record(record) for record in reply.rr)


def ask(host, port, name, kind, tcp):
    """Ask one question. Return (rcode, answers), or None when no reply arrived."""
    for _ in range(QUERY_ATTEMPTS):
        try:
            raw = DNSRecord.question(name, kind).send(host, port, tcp=tcp, timeout=QUERY_TIMEOUT)
            reply = DNSRecord.parse(raw)
        except Exception:
            continue
        return (str(RCODE.get(reply.header.rcode)), canonical_answers(reply))
    return None


def question_key(name, kind):
    return (canonical_name(name), kind.upper())


def plan_sessions(questions):
    """Split questions into sessions so that no session asks the same name and type twice.

    Names compare without case. A resolver may cache, so a repeated question could be
    answered without reaching an upstream. Asking each question at most once per
    resolver process removes that one effect. It is not a general guarantee about
    every interaction a cache could have between different questions.
    """
    sessions = []
    for question in questions:
        key = question_key(question[0], question[1])
        for session in sessions:
            if key not in session['keys']:
                break
        else:
            session = {'keys': set(), 'questions': []}
            sessions.append(session)
        session['keys'].add(key)
        session['questions'].append(question)
    return [session['questions'] for session in sessions]


def container_address():
    """A non-loopback IPv4 address of this container, where a Pod's probes would connect."""
    for entry in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
        value = entry[4][0]
        if not ipaddress.ip_address(value).is_loopback:
            return value
    raise SetupProblem('no non-loopback IPv4 interface found')


def free_tcp_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def busy_candidate_ports():
    """Return the candidate ports that some other process already holds."""
    busy = []
    for port, kind in ((CANDIDATE_PORT, socket.SOCK_DGRAM), (CANDIDATE_PORT, socket.SOCK_STREAM),
                       (HEALTH[0], socket.SOCK_STREAM), (READY[0], socket.SOCK_STREAM)):
        with socket.socket(socket.AF_INET, kind) as sock:
            if kind == socket.SOCK_STREAM:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(('0.0.0.0', port))
            except OSError:
                busy.append(f'{port}/{"tcp" if kind == socket.SOCK_STREAM else "udp"}')
    return busy


def http_ok(host, port, path):
    connection = http.client.HTTPConnection(host, port, timeout=.5)
    try:
        connection.request('GET', path)
        response = connection.getresponse()
        response.read(8192)
        return response.status == 200
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def tcp_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=.5):
            return True
    except OSError:
        return False


def stop(process):
    """Stop a resolver and everything in its process group, then reap it."""
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=3)
        except (subprocess.TimeoutExpired, ProcessLookupError):
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=3)
    else:
        process.wait()


def tail(path, size=1500):
    try:
        return Path(path).read_text(errors='replace')[-size:]
    except OSError:
        return ''


def reference_config(config_text, hosts_path, private, default):
    """Bind the legacy configuration to one hosts file and to the two test resolvers."""
    lines = config_text.splitlines()
    if lines.count(HOSTS_DIRECTIVE) != 1:
        raise SetupProblem(f'legacy configuration must contain exactly one line "{HOSTS_DIRECTIVE}"')
    text = '\n'.join(f'addn-hosts={hosts_path}' if line == HOSTS_DIRECTIVE else line for line in lines) + '\n'
    for role, fixture in (('private', private), ('default', default)):
        # Replace the address only where it stands alone, not inside 10.42.0.0/16.
        pattern = r'(?<![0-9.])' + re.escape(PRODUCTION[role]) + r'(?![0-9./])'
        text, count = re.subn(pattern, f'127.0.0.1#{fixture.port}', text)
        if count == 0:
            raise SetupProblem(f'legacy configuration does not name the {role} resolver {PRODUCTION[role]}')
    return text


def start_reference(config_text, hosts_path, private, default, work):
    """Start the legacy dnsmasq on a free loopback port. Return (process, host, port)."""
    work.mkdir(parents=True, exist_ok=True)
    hosts_copy = work / 'lab.hosts'
    shutil.copyfile(hosts_path, hosts_copy)
    config = work / 'dnsmasq.conf'
    config.write_text(reference_config(config_text, hosts_copy, private, default))
    port = free_tcp_port()
    # --user=root keeps dnsmasq from changing user, which a default container forbids.
    # --keep-in-foreground lets this process stop it. --log-queries only adds logging.
    command = [DNSMASQ, '--keep-in-foreground', f'--conf-file={config}', f'--port={port}',
               '--listen-address=127.0.0.1', '--bind-interfaces', '--pid-file', '--user=root',
               '--log-queries', f'--log-facility={work / "dnsmasq.log"}']
    with (work / 'dnsmasq-stderr.txt').open('w') as output:
        process = subprocess.Popen(command, cwd=work, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True)
    deadline = time.monotonic() + STARTUP_SECONDS
    while not tcp_open('127.0.0.1', port):
        if process.poll() is not None or time.monotonic() >= deadline:
            stop(process)
            raise SetupProblem('legacy dnsmasq did not start: ' + tail(work / 'dnsmasq-stderr.txt', 600))
        time.sleep(.05)
    return process, '127.0.0.1', port


def start_candidate(corefile, private, default, work, host):
    """Start CoreDNS the way the Pod does and wait for DNS, /health and /ready on `host`.

    The CoreDNS image holds only the executable, and the chart mounts only the generated
    Corefile. The process therefore runs in a root directory that contains exactly those
    two files, so configuration that needs any other file cannot work here either.
    """
    busy = busy_candidate_ports()
    if busy:
        raise CandidateProblem('ports already in use before CoreDNS startup: ' + ', '.join(busy)
                               + '; stop every resolver process you started')
    pod = work / 'pod'
    (pod / 'etc/coredns').mkdir(parents=True, exist_ok=True)
    (pod / 'etc/coredns/Corefile').write_text(corefile)
    binary = pod / 'coredns'
    if not binary.exists():
        try:
            os.link(COREDNS, binary)        # same filesystem: no copy needed
        except OSError:
            shutil.copy2(COREDNS, binary)
    env = {'PATH': '/', 'HOME': '/', 'PRIVATE_DNS_UPSTREAM': private.endpoint,
           'DEFAULT_DNS_UPSTREAM': default.endpoint}
    log = work / 'coredns.log'
    with log.open('w') as output:
        process = subprocess.Popen(['/usr/sbin/chroot', str(pod), '/coredns', '-conf', '/etc/coredns/Corefile'],
                                   cwd=pod, env=env, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True)
    deadline = time.monotonic() + STARTUP_SECONDS
    while True:
        if process.poll() is not None:
            stop(process)
            raise CandidateProblem('CoreDNS exited during startup: ' + tail(log))
        state = {'dns_tcp_1053': tcp_open(host, CANDIDATE_PORT),
                 'health_8080': http_ok(host, *HEALTH), 'ready_8181': http_ok(host, *READY)}
        if all(state.values()):
            return process, host, CANDIDATE_PORT
        if time.monotonic() >= deadline:
            stop(process)
            raise CandidateProblem(f'CoreDNS is not serving on the Pod interface {host}: {state}; log: ' + tail(log, 600))
        time.sleep(.05)


def observe(resolver, config, questions, tcp, profile, work, hosts_path=None, host=None, budget=SESSION_SECONDS):
    """Run one session and return a list of observations, one per question.

    resolver   'reference' (config is the dnsmasq configuration text, hosts_path its
               hosts file) or 'candidate' (config is the Corefile text).
    questions  list of (name, type); no name and type may repeat within a session.
    budget     seconds allowed for the question phase before the session is aborted.
    Each observation is a dict with rcode, answers (a frozenset) and upstream.
    The result also carries `auxiliary`: upstream questions that were not asked here.
    """
    keys = [question_key(name, kind) for name, kind in questions]
    if len(set(keys)) != len(keys):
        raise SetupProblem('a session must not ask the same name and type twice')
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    private = Fixture('private', profile)
    try:
        default = Fixture('default', profile)
    except BaseException:
        private.close()
        raise
    process = None
    try:
        if resolver == 'reference':
            process, address, port = start_reference(config, hosts_path, private, default, work)
        else:
            process, address, port = start_candidate(config, private, default, work, host or container_address())
        replies = []
        silent = 0
        aborted = None
        started = time.monotonic()
        for name, kind in questions:
            reply = ask(address, port, name, kind, tcp)
            replies.append(reply)
            if reply is None:
                silent += 1
            if silent >= MAX_SILENT:
                aborted = f'{silent} questions got no reply'
            elif time.monotonic() - started > budget:
                aborted = f'question phase exceeded its budget of {budget:.0f} seconds'
            elif process.poll() is not None:
                aborted = 'resolver process exited'
            if aborted:
                break
        time.sleep(SETTLE_SECONDS)
        seen = {'private': private.snapshot(), 'default': default.snapshot()}
        # Sets of (name, type) each test resolver received, ignoring its transport.
        received = {role: {(name, kind) for name, kind, _ in items} for role, items in seen.items()}
        observations = []
        for key, reply in zip(keys, replies):
            roles = [role for role in ('private', 'default') if key in received[role]]
            observations.append({'rcode': reply[0] if reply else 'NO-REPLY',
                                 'answers': reply[1] if reply else frozenset(),
                                 'upstream': '+'.join(roles) if roles else 'neither'})
        asked = set(keys)
        auxiliary = sorted({(role, name, kind) for role, items in seen.items()
                            for name, kind, _ in items if (name, kind) not in asked})
        result = Session(observations, auxiliary, round(time.monotonic() - started, 3))
        if resolver == 'reference' and (aborted or any(reply is None for reply in replies)):
            # The reference must answer everything, or there is nothing to compare with.
            reason = aborted or 'a question got no reply'
            raise SetupProblem(f'legacy dnsmasq stopped answering: {reason}; ' + tail(work / 'dnsmasq.log', 400))
        if aborted:
            # The session is incomplete. `result` holds the observations made so far.
            raise CandidateProblem(f'CoreDNS stopped answering: {aborted}', result)
        # A single unanswered candidate question stays in the result as NO-REPLY,
        # which never equals a reference observation.
        return result
    finally:
        if process is not None:
            stop(process)
        private.close()
        default.close()


class Session(list):
    """A list of observations with the auxiliary upstream questions and the duration."""

    def __init__(self, observations, auxiliary, seconds):
        super().__init__(observations)
        self.auxiliary = auxiliary
        self.seconds = seconds


def differences(reference, candidate):
    """Name the observations that differ between two sides of one question."""
    return [field for field in ('rcode', 'answers', 'upstream') if reference[field] != candidate[field]]


def printable(observation):
    """An observation with its answer set turned into a sorted list for JSON output."""
    return {'rcode': observation['rcode'], 'answers': sorted(list(record) for record in observation['answers']),
            'upstream': observation['upstream']}
