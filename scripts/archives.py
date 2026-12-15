"""Exact sdist membership and generated metadata for this setuptools layout."""
import base64
import csv
from hashlib import sha256
import io
import tarfile
import tomllib
import zipfile


def ensure(ok):
    if not ok:
        raise ValueError('distribution differs from source or metadata contract')


def check(source, wheel, files):
    project = tomllib.loads(files['pyproject.toml'].decode())['project']
    stem = 'maneuver_calculus-' + project['version']
    ensure(source.name == stem + '.tar.gz' and wheel.name == stem + '-py3-none-any.whl')
    ensure(not project.get('dependencies') and 'optional-dependencies' not in project
           and project['scripts'] == {'mc-map': 'mc_atlas.cli:main'})
    info = stem + '.dist-info/'
    with zipfile.ZipFile(wheel) as z:
        ensure(len(z.infolist()) < 5000 and sum(i.file_size for i in z.infolist()) <= 128 << 20)
        members = {i.filename: z.read(i) for i in z.infolist()}
        ensure(len(members) == len(z.infolist()))
    for name in ['LICENSE', 'NOTICE']:
        ensure(members[info+'licenses/'+name] == files[name])
    entry = b'[console_scripts]\nmc-map = mc_atlas.cli:main\n'
    ensure(members[info+'entry_points.txt'] == entry)
    record = info + 'RECORD'
    rows = list(csv.reader(io.StringIO(members[record].decode()), strict=True))
    ensure(len(rows) == len(members) and {r[0] for r in rows} == members.keys())
    for name, h, n in rows:
        data = members[name]
        token = base64.urlsafe_b64encode(sha256(data).digest()).rstrip(b'=').decode()
        ensure((h, n) == (('', '') if name == record else ('sha256=' + token, str(len(data)))))
    meta = members[info+'METADATA']
    header, readme = meta.split(b'\n\n', 1)
    expected = [
        'Metadata-Version: 2.4', 'Name: maneuver-calculus', 'Version: '+project['version'],
        'Summary: '+project['description'], 'Author: '+project['authors'][0]['name'],
        'License-Expression: Apache-2.0',
        *('Project-URL: '+k+', '+v for k, v in project['urls'].items()),
        'Keywords: '+','.join(project['keywords']),
        *('Classifier: '+v for v in project['classifiers']),
        'Requires-Python: >=3.12', 'Description-Content-Type: text/markdown',
        'License-File: LICENSE', 'License-File: NOTICE', 'Dynamic: license-file']
    ensure(header.decode().splitlines() == expected and readme == files['PYPI_README.md'])
    expected = {k:v for k,v in files.items() if not k.startswith('verification/') or k == 'verification/README.md'}
    egg = 'maneuver_calculus.egg-info/'
    expected.update({'PKG-INFO': meta, 'setup.cfg': b'[egg_info]\ntag_build = \ntag_date = 0\n\n',
                     egg+'PKG-INFO': meta, egg+'entry_points.txt': entry,
                     egg+'top_level.txt': members[info+'top_level.txt'], egg+'dependency_links.txt': b'\n'})
    manifest = egg+'SOURCES.txt'
    seen = set()
    dirs = {stem}
    for name in expected:
        parts = (stem + '/' + name).split('/')
        dirs.update('/'.join(parts[:i]) for i in range(1, len(parts)))
    with tarfile.open(source, mode='r:gz') as t:
        for m in t:
            ensure(m.name not in seen and len(seen) < 5000)
            seen.add(m.name)
            if m.isdir():
                ensure(m.name in dirs)
                continue
            ensure(m.isfile() and m.name.startswith(stem+'/') and 0 <= m.size <= 64 << 20)
            name = m.name[len(stem)+1:]
            if name == manifest:
                lines = t.extractfile(m).read().decode().splitlines()
                ensure(len(set(lines)) == len(lines) and set(lines) ==
                       (expected.keys() - {'PKG-INFO', 'setup.cfg'}) | {manifest, './author_case.py'})
            else:
                ensure(name in expected and t.extractfile(m).read() == expected[name])
    ensure(seen - dirs == {stem+'/'+k for k in set(expected) | {manifest}})
