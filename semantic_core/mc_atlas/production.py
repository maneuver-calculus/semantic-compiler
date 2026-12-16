"""Offline production stages. Only the sealed manifest for each stage is accepted."""
import hashlib
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from .errors import MappingError

PACKAGE = Path(__file__).resolve().parent


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _path(base, name, stage):
    path = PurePosixPath(name)
    if (not path.parts or path.is_absolute() or '..' in path.parts or '\\' in name
            or ':' in name or path.as_posix() != name):
        raise MappingError('unsafe-path', stage)
    item = base / name
    if any(p.is_symlink() for p in (item, *item.parents)):
        raise MappingError('symlink-refused', stage)
    return item


def _artifacts(root):
    for p in sorted(root.rglob('*')):
        if p.is_symlink():
            raise MappingError('symlink-refused', 'outputs')
        if p.is_file():
            name = p.relative_to(root).as_posix()
            yield dict(role=name, path=name, version='1', sha256=digest(p))


def _validate(doc, stage, base, source, previous, checks):
    roots = {'source': source, 'previous': previous, 'package': PACKAGE, 'manifest': base}
    roles = set()
    for group in ('tools', 'inputs'):
        for item in doc[group]:
            role = item['role']
            if role in roles or not item['version']:
                raise MappingError('duplicate-or-invalid-role', stage)
            roles.add(role)
            root = roots[item.get('root', 'package' if group == 'tools' else 'manifest')]
            if root is None:
                raise MappingError('supply-source-root', stage, 3)
            f = _path(root, item['path'], stage)
            if not f.is_file():
                raise MappingError('missing-' + role, stage, 3)
            actual = digest(f)
            if actual != item['sha256']:
                raise MappingError('mismatch-' + role, stage)
            checks.append(dict(name=role, expected=item['sha256'], actual=actual, outcome='pass'))


def _run(stage, manifest, out, source):
    if stage not in ('prepare', 'replay', 'verify'):
        raise MappingError('invalid-stage', 'arguments', 2)
    if manifest.is_symlink() or any(p.is_symlink() for p in manifest.parents):
        raise MappingError('symlink-refused', stage)
    raw = manifest.read_bytes()
    try:
        doc = json.loads(raw.decode('utf-8'))
    except ValueError:
        raise MappingError('invalid-manifest', stage, 2) from None
    if (not isinstance(doc, dict) or doc.get('schema') != 'mc-production/1'
            or doc.get('kind') not in ('fixture', 'frozen')):
        raise MappingError('unsupported-schema', stage, 2)
    kind = doc['kind']
    if kind == 'fixture':
        from . import production_fixture as impl
    else:
        from . import production_frozen as impl
    pin = hashlib.sha256(raw).hexdigest()
    if pin != impl.LOCKS.get(stage):
        raise MappingError('unapproved-manifest', stage)
    if not __debug__:
        raise MappingError('enable-python-assertions', stage, 3)
    if out.is_symlink() or any(p.is_symlink() for p in out.parents):
        raise MappingError('symlink-refused', stage)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise MappingError('choose-empty-output', stage, 5)
    if source is None:
        raise MappingError('supply-source-root', stage, 3)
    if source.is_symlink() or any(p.is_symlink() for p in source.parents):
        raise MappingError('symlink-refused', stage)
    if not source.is_dir():
        raise MappingError('missing-source-root', stage, 3)
    previous = out.parent / ('packet' if stage == 'replay' else 'generated')
    checks = [dict(name='approved-manifest', expected=impl.LOCKS[stage], actual=pin, outcome='pass')]
    _validate(doc, stage, manifest.parent, source, previous, checks)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as work:
        temp = Path(work) / 'output'
        temp.mkdir(mode=0o700)
        limits = impl.execute(stage, doc, manifest.parent, temp, source, previous, checks)
        outputs = list(_artifacts(temp))
        if not outputs:
            raise MappingError('no-stage-output', stage)
        result = dict(schema='mc-production-result/1', stage=stage, kind=kind,
                      manifest_sha256=pin, status={'prepare': 'awaiting-review',
                      'replay': 'generated', 'verify': 'verified-' + kind}[stage],
                      outputs=outputs, checks=checks, limitations=limits)
        json.dumps(result, allow_nan=False)
        temp.replace(out)
    return result


def run(stage, manifest, out, *, source_root=None):
    """Validate sealed inputs and promote the complete stage with one rename."""
    try:
        return _run(stage, Path(manifest).absolute(), Path(out).absolute(),
                    None if source_root is None else Path(source_root).absolute())
    except MappingError:
        raise
    except (ImportError, FileNotFoundError):
        raise MappingError('restore-missing-prerequisite', stage, 3) from None
    except OSError:
        raise MappingError('check-output-access', stage, 5) from None
    except (KeyError, ValueError, TypeError, AssertionError, IndexError, RuntimeError):
        raise MappingError('check-selection-and-source-integrity', stage) from None
