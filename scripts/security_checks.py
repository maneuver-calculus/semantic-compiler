"""Run focused executable-content checks over the whole clean export, including dotfiles."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import lock_guard
import secret_scan

TOOLS = {
    'gitleaks': ('gitleaks/gitleaks', '8.30.1', 'x64',
                 '551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb'),
    'actionlint': ('rhysd/actionlint', '1.7.12', 'amd64',
                   '8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8'),
}


def provision(folder):
    for tool, (slug, version, arch, pin) in TOOLS.items():
        url = f'https://github.com/{slug}/releases/download/v{version}/{tool}_{version}_linux_{arch}.tar.gz'
        package = folder/(tool+'.tgz')
        with urllib.request.urlopen(url, timeout=60) as r:
            package.write_bytes(r.read())
        lock_guard.need(hashlib.sha256(package.read_bytes()).hexdigest() == pin)
        with tarfile.open(package) as t:
            path = folder/tool
            path.write_bytes(t.extractfile(tool).read())
            path.chmod(0o700)


def static(name, data):
    if name.endswith('.py'):
        for node in ast.walk(ast.parse(data)):
            if isinstance(node, ast.Call):
                fn = node.func
                lock_guard.need(getattr(fn, 'id', '') not in ('exec', 'eval')
                                and not any(k.arg == 'shell' and not
                                            (isinstance(k.value, ast.Constant) and k.value.value is False)
                                            for k in node.keywords))
                if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name):
                    lock_guard.need((fn.value.id, fn.attr) not in
                                    {('pickle','loads'), ('pickle','load'), ('yaml','load'), ('os','system')})
    elif name.endswith(('.js', '.cjs')):
        lock_guard.need(not re.search(rb'\b(?:eval|Function|document\.write)\s*\(|\bimport\s*\(\s*["\x27]https?:', data))
    elif name.startswith('.github/workflows/'):
        lock_guard.need(b'pull_request_target' not in data and b'self-hosted' not in data
                        and b'secrets.' not in data and b'actions/cache' not in data)
        for action in re.findall(rb'uses:\s*(\S+)', data):
            lock_guard.need(action == b'./.github/workflows/build-test.yml'
                            or re.fullmatch(rb'[\w/-]+@[a-f0-9]{40}', action))


def check(folder):
    lock_guard.inventory(ROOT/'locks')
    paths = set(json.loads((ROOT/'MANIFEST.json').read_bytes())['files']) | {'MANIFEST.json'}
    extras = subprocess.check_output(['git', 'ls-files', '-o', '-z'], cwd=ROOT)
    lock_guard.need(not extras)
    for name in paths:
        f = ROOT/name
        lock_guard.need(f.is_file() and not f.is_symlink())
        static(name, f.read_bytes())
    subprocess.run([folder/'actionlint', '-shellcheck=', '-pyflakes='], check=True, cwd=ROOT)
    scanner = folder/'gitleaks'
    pin = hashlib.sha256(scanner.read_bytes()).hexdigest()
    secret_scan.scan(scanner, pin, ROOT)
    print('Full source, Actions, runtime JS, lock and redacted secret checks passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        tools = Path(temp)
        provision(tools)
        check(tools)
