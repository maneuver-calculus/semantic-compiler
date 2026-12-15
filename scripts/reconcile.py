"""Read-only index reconciliation. Run with the isolated provenance lock on Linux."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import venv

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_pair as pair


def need(value):
    if not value:
        raise ValueError('destination conflict or missing evidence')


def fetch(url, maximum):
    with urlopen(url, timeout=30) as r:
        need(r.status == 200 and r.url == url)
        data = r.read(maximum + 1)
        need(len(data) <= maximum)
        return data


def provenance(path, version, commit):
    from pypi_attestations import Provenance, Distribution, AttestationType
    from sigstore.verify import policy
    url = f'https://pypi.org/integrity/maneuver-calculus/{version}/{path.name}/provenance'
    bundle, = Provenance.model_validate_json(fetch(url, 4 << 20)).attestation_bundles
    publisher = bundle.publisher
    need(publisher.kind == 'GitHub' and publisher.repository == pair.REPO
         and publisher.workflow == 'publish.yml' and publisher.environment == 'pypi')
    identity = policy.AllOf([policy.Identity(
        identity=f'https://github.com/{pair.REPO}/.github/workflows/publish.yml@refs/heads/main',
        issuer='https://token.actions.githubusercontent.com'),
        policy.OIDCSourceRepositoryDigest(commit), policy.OIDCSourceRepositoryRef('refs/heads/main')])
    types = [a.verify(identity, Distribution.from_file(path))[0] for a in bundle.attestations]
    need(AttestationType.PYPI_PUBLISH_V1 in types)


def listing(version, dist, hashes, commit, verify=True):
    url = f'https://pypi.org/pypi/maneuver-calculus/{version}/json'
    try:
        data = json.loads(fetch(url, 4 << 20))
    except HTTPError as e:
        if e.code == 404:
            return set(hashes)
        raise
    need(data['info']['version'] == version and data['info']['name'] == 'maneuver-calculus')
    rows = []
    for item in data['urls']:
        name = item['filename']
        need(name in hashes and item['url'].startswith('https://files.pythonhosted.org/')
             and item['url'].endswith('/'+name) and item['yanked'] is False
             and item['size'] == (dist/name).stat().st_size and item['digests']['sha256'] == hashes[name])
        raw = fetch(item['url'], item['size'])
        need(len(raw) == item['size'])
        rows.append((name, hashlib.sha256(raw).hexdigest()))
    need(pair.remote_status(hashes, rows) != 'absent')
    if verify:
        for name, _ in rows:
            provenance(dist/name, version, commit)
    return set(hashes) - {name for name, _ in rows}


def clean_install(wheel, pin):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        venv.create(root/'env', with_pip=True)
        exe = root/'env/bin/python'
        req = root/'approved.txt'
        req.write_text(wheel.resolve().as_uri()+' --hash=sha256:'+pin+'\n')
        for args in (['install', '--require-hashes', '--no-index', '--only-binary=:all:', '-r', req], ['check']):
            subprocess.run([exe, '-IB', '-m', 'pip', '--isolated', '--disable-pip-version-check', *args],
                           check=True, cwd=root)


def reconcile(mode, env):
    dist = Path('dist')
    version = env['VERSION']
    info = pair.verify(Path('receipt/release.json'), env['PIN'], dist=dist, version=version,
                       commit=env['GITHUB_SHA'], run_id=env['ORIGIN'], artifact_id=env['ORIGINAL_ID'])
    files = info['sha256']
    wheel, source = pair.names(version)
    need(files == {wheel:env['WHEEL'], source:env['SDIST']})
    if mode == 'review':
        missing = listing(version, dist, files, info['commit'], verify=False)
        if env['RECOVER']:
            need(len(missing) < 2)
        else:
            need(len(missing) == 2)
        plan = 'both' if len(missing) == 2 else next(iter(missing), 'none')
        with open(env['GITHUB_OUTPUT'], 'a') as out:
            print('plan='+plan, file=out)
        return
    need(mode == 'verify')
    for delay in (0, 5, 10, 20, 40, 60):
        time.sleep(delay)
        try:
            missing = listing(version, dist, files, info['commit'])
            if not missing:
                clean_install(dist/wheel, files[wheel])
                return
        except HTTPError as e:
            if e.code != 404:
                raise
            missing = {'provenance'}
    raise ValueError('STOP. Missing '+', '.join(sorted(missing)))


if __name__ == '__main__':
    reconcile(sys.argv[1], os.environ)
