"""Build-time installer. Archives, packages and executables are verified independently."""
import hashlib
import io
import json
import pathlib
import platform
import subprocess
import tarfile
import time
import urllib.error
import urllib.request

lock = json.loads(pathlib.Path('/tmp/tool-lock.json').read_text())
arch = lock['architecture_mapping'][platform.machine()]


def fetch(urls, sha256, label):
    """Download from the first URL that works and require the locked SHA-256."""
    problem = None
    for attempt in range(4):
        for url in urls:
            try:
                with urllib.request.urlopen(url, timeout=60) as response:
                    blob = response.read()
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                problem = exc
                continue
            assert hashlib.sha256(blob).hexdigest() == sha256, label + ' checksum'
            return blob
        time.sleep(2 ** attempt)
    raise RuntimeError(f'could not download {label}: {problem}')


for name, tool in lock['tools'].items():
    spec = tool['platforms'][arch]
    blob = fetch([spec['url']], spec['archive_sha256'], name + ' archive')
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as archive:
        executable = archive.extractfile(spec['member']).read()
    assert hashlib.sha256(executable).hexdigest() == spec['binary_sha256'], name + ' binary checksum'
    target = pathlib.Path('/usr/local/bin') / name
    target.write_bytes(executable)
    target.chmod(0o755)

# The legacy resolver: one exact Debian build of dnsmasq and the libraries it links.
dnsmasq = lock['dnsmasq']
spec = dnsmasq['platforms'][arch]
folder = pathlib.Path('/tmp/dnsmasq-packages')
folder.mkdir()
files = []
for package in spec['packages']:
    path = folder / f'{package["package"]}.deb'
    path.write_bytes(fetch(package['urls'], package['sha256'], package['package']))
    files.append(str(path))
subprocess.run(['dpkg', '--install', *files], check=True, stdout=subprocess.DEVNULL)
binary = pathlib.Path(dnsmasq['path']).read_bytes()
assert hashlib.sha256(binary).hexdigest() == spec['binary_sha256'], 'dnsmasq binary checksum'
for path in files:
    pathlib.Path(path).unlink()
folder.rmdir()
