"""Explicit source-only runtime closure; no engineering fixtures or evaluator files."""
from pathlib import Path
from mc_adapter.release import loads, require, sha, canonical
from .packet import write_new

CORE_PIN = 'b4d0a216a436a50721699f5fd1b433f22d63568d2b410d84a3a6261a52188b6e'
ADAPTER_PIN = '2eeca15abc4e465ac1cf0bb760730b770d56d7e965e334b6bad72c6b385d0173'
CORE_FILES = ('mc_mvp/__init__.py', 'mc_mvp/engine.py', 'mc_mvp/history.py', 'mc_rules_visibility/__init__.py')
ADAPTER_FILES = ('__init__.py', 'adapter.py', 'mapping.py', 'release.py', 'frontier.py')
PUBLIC_FILES = ('__init__.py', '__main__.py', 'packet.py', 'assist.py', 'runtime.py', 'TOOL_GUIDE.md')


def verify_runtime(root=None):
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    verified = {}
    for directory, manifest_name, pin, selected in (
            (root, 'SEMANTIC_VERSION_MANIFEST.json', CORE_PIN, CORE_FILES),
            (root / 'mc_adapter', 'ADAPTER_MANIFEST.json', ADAPTER_PIN, ADAPTER_FILES)):
        raw = (directory / manifest_name).read_bytes()
        require(sha(raw) == pin, 'frozen authority manifest changed')
        registered = {row['path']: row['sha256'] for row in loads(raw)['files']}
        for name in selected:
            require(sha((directory / name).read_bytes()) == registered[name], 'frozen runtime source changed: ' + name)
            verified[(directory / name).relative_to(root).as_posix()] = registered[name]
    return {'verification_scope': 'Runtime import closure only; full owner manifest regression is separate', 'files': verified}


def export_runtime(output):
    source = Path(__file__).resolve().parents[1]
    checked = verify_runtime(source)
    names = [*checked['files'], 'SEMANTIC_VERSION_MANIFEST.json', 'mc_adapter/ADAPTER_MANIFEST.json',
             *('mc_practitioner/' + name for name in PUBLIC_FILES)]
    destination = Path(output)
    destination.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name in names:
        payload = (source / name).read_bytes()
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write_new(path, payload)
        hashes[name] = sha(payload)
    result = {'schema_version': 'mc-practitioner.runtime-export.v1', 'files': hashes,
        'core_manifest_sha256': CORE_PIN, 'adapter_manifest_sha256': ADAPTER_PIN,
        'exclusions': ['core tests and oracle', 'fixtures.py', 'scripts', 'adapter tests', 'prior outputs',
                       'supervisor/capture/staging code', 'evaluator material', 'credentials and scratch homes'],
        'verification': checked}
    write_new(destination / 'RUNTIME_EXPORT.json', canonical(result) + b'\n')
    verify_runtime(destination)
    return result
