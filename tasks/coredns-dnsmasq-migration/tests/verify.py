"""Verify one immutable overlay snapshot using real Helm, real CoreDNS and real dnsmasq.

The platform contract is checked on the rendered resources. DNS behavior is then
compared, question by question, with the legacy dnsmasq running a trusted copy of
its configuration. Trusted files arrive with /tests after the actor phase. This
logical independence is not a claim of adversarial isolation from a root actor in
the same container.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import tempfile
import traceback
from pathlib import Path, PurePosixPath

import yaml
from runtime import check_runtime

HERE = Path(__file__).resolve().parent
TRUSTED = HERE / 'trusted'
LOG = Path('/logs/verifier')
CANDIDATE = Path('/app/candidate/values.yaml')


class CandidateError(Exception):
    pass


class SetupError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CandidateError(message)


class UniqueLoader(yaml.SafeLoader):
    pass


def mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise CandidateError('YAML mapping keys must be strings')
        if key in result:
            raise CandidateError(f'duplicate YAML key: {key}')
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def fields(value, allowed, required, label):
    require(type(value) is dict, f'{label} must be a mapping')
    require(not (set(value) - set(allowed)), f'{label}: unsupported fields {set(value) - set(allowed)}')
    require(set(required) <= set(value), f'{label}: missing required fields {set(required) - set(value)}')


def schema(value):
    fields(value, ('servers', 'service'), ('servers',), 'overlay')
    if 'service' in value:
        fields(value['service'], ('selector',), (), 'service')
        selector = value['service'].get('selector', {})
        require(type(selector) is dict, 'service.selector must be a mapping')
        require(all(type(k) is str and type(v) is str for k, v in selector.items()),
                'service.selector keys and values must be strings')
    require(type(value['servers']) is list and bool(value['servers']), 'servers must be a nonempty list')
    for i, server in enumerate(value['servers']):
        label = f'servers[{i}]'
        fields(server, ('zones', 'port', 'servicePort', 'plugins'), ('zones', 'port', 'plugins'), label)
        for key in ('port', 'servicePort'):
            if key in server:
                require(type(server[key]) is int and 1 <= server[key] <= 65535, f'{label}.{key} must be an integer port')
        require(type(server['zones']) is list and bool(server['zones']), f'{label}.zones must be a nonempty list')
        for zone in server['zones']:
            fields(zone, ('zone', 'use_tcp', 'scheme'), ('zone',), f'{label}.zone')
            require(type(zone['zone']) is str and bool(zone['zone']), 'zone must be a nonempty string')
            require(type(zone.get('use_tcp', False)) is bool, 'use_tcp must be boolean')
            require(zone.get('scheme', '') in ('', 'dns://'), 'supported schemes are empty and dns://')
        require(type(server['plugins']) is list and bool(server['plugins']), f'{label}.plugins must be a nonempty list')
        for plugin in server['plugins']:
            fields(plugin, ('name', 'parameters', 'configBlock'), ('name',), f'{label}.plugin')
            require(type(plugin['name']) is str and bool(plugin['name']), 'plugin.name must be a nonempty string')
            for key in ('parameters', 'configBlock'):
                require(type(plugin.get(key, '')) is str, f'plugin.{key} must be a string')


def snapshot(destination):
    try:
        fd = os.open(CANDIDATE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as source:
            info = os.fstat(source.fileno())
            require(stat.S_ISREG(info.st_mode), 'candidate must be a regular file')
            require(info.st_size <= 65536, 'candidate exceeds 65536 bytes')
            data = source.read(65537)
            require(len(data) <= 65536, 'candidate exceeds 65536 bytes')
    except OSError as exc:
        raise CandidateError(f'cannot read candidate: {exc}') from exc
    try:
        value = yaml.load(data.decode('utf-8'), Loader=UniqueLoader)
    except (yaml.YAMLError, UnicodeError, RecursionError) as exc:
        raise CandidateError(f'invalid YAML: {exc}') from exc
    schema(value)
    destination.write_bytes(data)
    (LOG / 'candidate.yaml').write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def check_tools():
    lock = json.loads((TRUSTED / 'tool-lock.json').read_text())
    arch = lock['architecture_mapping'].get(platform.machine())
    if not arch:
        raise SetupError(f'unsupported machine: {platform.machine()}')
    checked = {}
    for name in ('helm', 'coredns'):
        path = Path('/usr/local/bin') / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != lock['tools'][name]['platforms'][arch]['binary_sha256']:
            raise SetupError(f'{name} binary identity mismatch')
        checked[name] = digest
    # The legacy reference is one exact dnsmasq build, pinned per architecture.
    digest = hashlib.sha256(Path(lock['dnsmasq']['path']).read_bytes()).hexdigest()
    if digest != lock['dnsmasq']['platforms'][arch]['binary_sha256']:
        raise SetupError('dnsmasq binary identity mismatch')
    checked['dnsmasq'] = digest
    for name, expected in lock['trusted_legacy'].items():
        if hashlib.sha256((TRUSTED / 'legacy' / name).read_bytes()).hexdigest() != expected:
            raise SetupError(f'trusted legacy file identity mismatch: {name}')
    chart_digest = hashlib.sha256((TRUSTED / 'coredns-1.48.2.tgz').read_bytes()).hexdigest()
    if chart_digest != lock['chart']['sha256']:
        raise SetupError('trusted chart identity mismatch')
    return {'architecture': arch, 'binaries': checked, 'chart_sha256': chart_digest}


def render(candidate, work):
    command = ['/usr/local/bin/helm', 'template', 'corp-dns', str(TRUSTED / 'coredns-1.48.2.tgz'),
               '--namespace', 'platform-dns', '-f', str(TRUSTED / 'base-values.yaml'), '-f', str(candidate)]
    (LOG / 'render-command.json').write_text(json.dumps(command, indent=2) + '\n')
    result = subprocess.run(command, cwd=work, env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': str(work)},
                            text=True, capture_output=True, timeout=20)
    (LOG / 'rendered.yaml').write_text(result.stdout)
    (LOG / 'helm-stderr.txt').write_text(result.stderr)
    require(result.returncode == 0, f'Helm rejected overlay: {result.stderr[-2000:]}')
    try:
        return [d for d in yaml.load_all(result.stdout, Loader=UniqueLoader) if d is not None]
    except yaml.YAMLError as exc:
        raise CandidateError(f'rendered YAML invalid: {exc}') from exc


def graph(documents):
    profile = json.loads((TRUSTED / 'site-profile.json').read_text())
    base = yaml.safe_load((TRUSTED / 'base-values.yaml').read_text())
    neighbor = yaml.safe_load((TRUSTED / 'neighbor-pods.yaml').read_text())['metadata']['labels']
    indexed = {}
    for obj in documents:
        require(type(obj) is dict, 'rendered resource must be a mapping')
        meta = obj.get('metadata', {})
        key = (obj.get('kind'), meta.get('namespace', 'platform-dns'), meta.get('name'))
        require(key not in indexed, f'duplicate rendered resource {key}')
        indexed[key] = obj
    wanted = {(kind, 'platform-dns', 'corp-dns') for kind in ('ServiceAccount', 'ConfigMap', 'Service', 'Deployment')}
    require(set(indexed) == wanted, f'expected dedicated service resource graph; got {list(indexed)}')
    def resource(kind):
        return indexed[kind, 'platform-dns', 'corp-dns']
    for obj in documents:
        labels = obj['metadata'].get('labels', {})
        require(labels.get('app.kubernetes.io/instance') == profile['release'], 'release identity mismatch')
        require('kubernetes.io/cluster-service' not in labels and 'k8s-app' not in labels, 'must not claim cluster DNS ownership')
    deployment = resource('Deployment')['spec']
    require(deployment['replicas'] == profile['replicas'], 'replicas must remain two')
    pod = deployment['template']
    labels = pod['metadata']['labels']
    require(labels.get('app.kubernetes.io/instance') == 'corp-dns', 'Pod release identity mismatch')
    require('k8s-app' not in labels, 'Pod must not claim cluster kube-dns identity')
    match = lambda selector, target: bool(selector) and all(target.get(k) == v for k, v in selector.items())
    require(match(deployment['selector']['matchLabels'], labels), 'Deployment selector misses its Pod template')
    spec = pod['spec']
    require(spec['serviceAccountName'] == resource('ServiceAccount')['metadata']['name'], 'ServiceAccount relationship broken')
    require(spec.get('automountServiceAccountToken') is False, 'API token must remain disabled')
    require(not spec.get('initContainers') and not spec.get('hostNetwork', False), 'unexpected deployment topology')
    require(len(spec['containers']) == 1, 'only the approved CoreDNS container is supported')
    container = spec['containers'][0]
    require(container['image'] == profile['image'] and container['name'] == 'coredns', 'approved image/container identity changed')
    require(not container.get('command'), 'CoreDNS entrypoint must remain unchanged')
    require(container['resources'] == base['resources'], 'approved resource policy changed')
    require(container['securityContext'] == base['securityContext'], 'approved security policy changed')
    require({e['name']: e.get('value') for e in container['env']} == profile['env'], 'production resolver bindings changed')
    require(len(container['env']) == len(profile['env']), 'duplicate resolver environment bindings')
    for probe, requirement in (('livenessProbe', profile['health']), ('readinessProbe', profile['ready'])):
        require(container.get(probe, {}).get('httpGet') == dict(requirement, scheme='HTTP'), f'{probe} endpoint changed')
    service = resource('Service')['spec']
    require(service['type'] == 'ClusterIP', 'service must be ClusterIP')
    require(match(service['selector'], labels), 'Service selector misses intended Pods')
    require(not match(service['selector'], neighbor), 'Service selector includes canary Pods')
    exposed = []
    for port in service['ports']:
        protocol = port.get('protocol', 'TCP')
        target = port['targetPort']
        candidates = [p for p in container['ports'] if p.get('protocol', 'TCP') == protocol and
                      (p.get('name') == target if isinstance(target, str) else p.get('containerPort') == target)]
        require(len(candidates) == 1, f'Service target {target}/{protocol} does not resolve uniquely')
        exposed.append((port['port'], candidates[0]['containerPort'], protocol))
    require(set(exposed) == {(53, 1053, 'UDP'), (53, 1053, 'TCP')} and len(exposed) == 2,
            f'require UDP and TCP 53 -> 1053; got {exposed}')
    args = container['args']
    require(len(args) == 2 and args[0] == '-conf', 'expected declared CoreDNS configuration argument')
    config_path = PurePosixPath(args[1])
    mounts = [m for m in container['volumeMounts'] if config_path.is_relative_to(PurePosixPath(m['mountPath']))]
    require(len(mounts) == 1 and len(container['volumeMounts']) == 1, 'ambiguous or additional configuration mount')
    mount = mounts[0]
    require(not mount.get('subPath'), 'unexpected configuration subPath')
    volumes = [v for v in spec['volumes'] if v['name'] == mount['name']]
    require(len(volumes) == 1 and len(spec['volumes']) == 1, 'configuration volume relationship broken')
    source = volumes[0]['configMap']
    configmap = indexed.get(('ConfigMap', 'platform-dns', source['name']))
    require(configmap is not None, 'configuration ConfigMap does not exist')
    relative = str(config_path.relative_to(PurePosixPath(mount['mountPath'])))
    items = [item for item in source['items'] if item['path'] == relative]
    require(len(items) == 1 and items[0]['key'] in configmap['data'], 'configuration key/path relationship broken')
    corefile = configmap['data'][items[0]['key']]
    require(type(corefile) is str and bool(corefile.strip()), 'consumed Corefile is empty')
    # These two directives are excluded by the public policy. DNS behavior itself is
    # never inferred from keywords: it is exercised below, in a root directory that
    # holds only the CoreDNS executable and this Corefile.
    require(not re.search(r'(?m)^\s*(?:import|kubernetes)\s', corefile),
            'Corefile import and Kubernetes discovery are outside the published contract')
    (LOG / 'Corefile').write_text(corefile)
    return corefile, {'resources': [list(k) for k in indexed], 'service_ports': exposed,
                      'selector': service['selector'], 'config_argument': args[1],
                      'configmap': source['name'], 'key': items[0]['key']}


def main():
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / 'reward.txt').write_text('0\n')
    results = {'reward': 0, 'checks': [], 'status': 'running'}
    stage = 'tools'
    try:
        results['tools'] = check_tools()
        results['checks'].append('tool identities')
        with tempfile.TemporaryDirectory(prefix='coredns-verifier-') as directory:
            work = Path(directory)
            stage = 'snapshot/schema'
            candidate = work / 'values.yaml'
            results['candidate_sha256'] = snapshot(candidate)
            results['checks'].append('bounded snapshot and supported schema')
            stage = 'Helm rendering'
            docs = render(candidate, work)
            results['checks'].append('trusted Helm render')
            stage = 'resource graph'
            try:
                corefile, details = graph(docs)
            except (KeyError, TypeError, IndexError, ValueError) as exc:
                raise CandidateError(f'rendered resource graph has invalid shape: {exc}') from exc
            results['graph'] = details
            results['checks'].append('deployment, Service, probes, environment and configuration graph')
            stage = 'DNS comparison with the legacy resolver'
            results['comparison'] = check_runtime(corefile, work, LOG, CandidateError, SetupError)
            results['checks'].append('rcode, answer set and upstream role equal to legacy dnsmasq for every case; '
                                     'two resolver profiles; UDP/TCP; non-loopback health and ready probes')
        results.update(reward=1, status='passed')
        (LOG / 'reward.txt').write_text('1\n')
    except CandidateError as exc:
        results.update(status='candidate_failure', stage=stage, diagnostic=str(exc))
    except Exception as exc:
        results.update(status='setup_failure', stage=stage, diagnostic=f'{type(exc).__name__}: {exc}',
                       traceback=traceback.format_exc())
    (LOG / 'checks.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
