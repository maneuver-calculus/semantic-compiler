"""Review lock changes separately. Never send requirements files to a resolver for auditing."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    'development.lock': 'c0b5502a215e45fd221a6b3df29b6f08df38b45dd423ef5dc4b18dd7dd463878',
    'ontology.lock': '9f62b143340b05963d28353c2e1e0fd7a88c18e384a5203bb196049bd9c862d6',
    'package-lock.json': '4d58438ba8897ff9bd4db19f6f137f99a2ac687a86aa3aa04b80228a7edcaeeb',
    'package.json': '97c989ed9f9e34412bbae8723182635ee354da3697762413894cdd2627704698',
    'provenance.lock': '9002a7d5099c57ed7eef0378ddc37c2bdd8e6860529475dbfa06f165b98de7f8',
    'release.lock': 'cca4d081a889a4e526ac55dfe558fafb1fe779cd4655f207a93c4b07c7b1d307',
    'security.lock': 'b8039a276a94bb685803444ce1f007cba15d1cff1e0e1b07ff1fcd8282453ef7',
}


def need(ok):
    if not ok:
        raise ValueError('unapproved lock, skipped inventory or incomplete advisory lookup')


def inventory(root):
    need({p.name for p in root.iterdir()} == PINS.keys())
    pins = {}
    for name, pin in PINS.items():
        f = root/name
        need(f.is_file() and not f.is_symlink() and sha256(f.read_bytes()).hexdigest() == pin)
        if not name.endswith('.lock'):
            continue
        for line in f.read_text(encoding='utf-8').splitlines():
            if line.startswith('#') or name == 'development.lock' and line == '-r ontology.lock':
                continue
            row = re.fullmatch(r'([a-z0-9-]+)==([0-9.]+)(?: ; sys_platform == "linux")?'
                               r'((?: --hash=sha256:[a-f0-9]{64})+)', line)
            need(row)
            pins.setdefault(row.group(1, 2), set()).update(row[3].split(' --hash=sha256:')[1:])
    node = json.loads((root/'package-lock.json').read_bytes())['packages']
    modules = {k.removeprefix('node_modules/'):v for k,v in node.items() if k}
    need(set(modules) == {'playwright', 'playwright-core'})
    return pins, modules


def request(url, body=None):
    req = urllib.request.Request(url, body, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=35) as response:
        need(response.status == 200 and response.url.startswith('https://'))
        return json.load(response)


def check_python(item):
    (name, version), hashes = item
    data = request(f'https://pypi.org/pypi/{name}/{version}/json')
    need(re.sub('[-_.]+', '-', data['info']['name'].lower()) == name and data['info']['version'] == version)
    need(hashes and hashes <= {u['digests']['sha256'] for u in data['urls']
                              if u['packagetype'] == 'bdist_wheel' and u['filename'].endswith('.whl')
                              and u['yanked'] is False})
    advisories = data['vulnerabilities']
    need(isinstance(advisories, list))
    return [name+' '+version+' '+row['id'] for row in advisories if not row.get('withdrawn')]


def audit(root):
    # Check the union, including conditional rows, without evaluating host markers.
    pins, modules = inventory(root)
    with ThreadPoolExecutor(6) as pool:
        issues = [item for rows in pool.map(check_python, sorted(pins.items())) for item in rows]
    for name, row in modules.items():
        info = request('https://registry.npmjs.org/'+name+'/'+row['version'])
        need(info['dist']['integrity'] == row['integrity'] and info['dist']['tarball'] == row['resolved'])
    body = json.dumps({k:[v['version']] for k,v in modules.items()}).encode()
    report = request('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk', body)
    need(isinstance(report, dict))
    print(f'Checked {len(pins)} Python pins and {len(modules)} Node pins including conditional dependencies')
    if issues or report:
        print('Hold for review', issues, sorted(report))
        raise ValueError('advisory present, including unknown severity')


if __name__ == '__main__':
    if sys.argv[1:] == ['--audit']:
        audit(ROOT/'locks')
    else:
        inventory(ROOT/'locks')
