"""Read-only repository inspection with explicit bounded selected-file coverage."""
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import os
import re
import subprocess
from .capture import canonical, digest, stable_id, revision, prior, prior_receipt
from .contracts import record

_SECRET = re.compile(r'(^|/)(\.git|\.aws|\.codex|\.env[^/]*|\.npmrc|\.pypirc|\.netrc|auth\.json|credentials[^/]*|id_rsa|id_ed25519|secrets?[^/]*|[^/]+\.(pem|p12|pfx|key))(/|$)', re.I)


def safe_relative_path(value):
    value = str(value).replace('\\', '/')
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ':' in value or '..' in path.parts or _SECRET.search(value):
        raise ValueError('Unsafe or credential-bearing source path')
    return path.as_posix()


def _git(root, *args):
    proc = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'safe.directory=' + str(root).replace('\\','/'), '-C', str(root), *args], capture_output=True, timeout=30)
    return proc.stdout.decode('utf-8', 'replace').strip() if proc.returncode == 0 else None


def inspect_repository(root, *, paths, origin=None, max_bytes=2_000_000):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Source collection is inaccessible')
    base_commit = _git(root, 'rev-parse', 'HEAD') if (root / '.git').exists() else None
    files = []
    for value in sorted(set(paths)):
        relative = safe_relative_path(value)
        path = root / relative
        resolved = path.resolve()
        if not resolved.is_relative_to(root) or path.is_symlink():
            raise ValueError('Source path escapes the authorized collection')
        if not path.is_file():
            files.append({'path': relative, 'status': 'unavailable'})
            continue
        if path.stat().st_size > max_bytes:
            files.append({'path': relative, 'status': 'excluded', 'reason': 'selected-file byte budget'})
            continue
        content = path.read_bytes()
        files.append({'path': relative, 'status': 'captured', 'sha256': digest(content), 'bytes': len(content)})
    manifest_digest = digest(canonical(files))
    overlay = []
    if base_commit:
        # Hash changed selected bytes independently of the Git base. No diff text or credentials are emitted.
        for item in files:
            if item['status'] != 'captured':
                continue
            proc = subprocess.run(['git', '-C', str(root), 'show', base_commit + ':' + item['path']], capture_output=True, timeout=30)
            base_digest = digest(proc.stdout) if proc.returncode == 0 else None
            if base_digest != item['sha256']:
                overlay.append({'path': item['path'], 'base_sha256': base_digest, 'sha256': item['sha256'], 'kind': 'modified' if base_digest else 'untracked'})
    return {'root': str(root), 'origin': origin, 'base_commit': base_commit,
        'ref': _git(root, 'symbolic-ref', '--short', 'HEAD') if base_commit else None,
        'manifest': files, 'manifest_digest': manifest_digest, 'overlay': overlay,
        'overlay_digest': digest(canonical(overlay)), 'observed_at': datetime.now(timezone.utc).isoformat(),
        'inspection': 'selected files only; remaining tree not semantically inspected', 'coverage': 'bounded_selected_files'}


def refresh_repository(store, root, *, repository_id, operation_id, paths, origin=None, access=('owner',), actor='owner', expected_head=None):
    snapshot = inspect_repository(root, paths=paths, origin=origin)
    request = {'repository_id': repository_id, 'manifest': snapshot['manifest'], 'base_commit': snapshot['base_commit'], 'overlay': snapshot['overlay'], 'access': list(access), 'actor': actor, 'origin': origin}
    request_digest = digest(canonical(request))
    existing = prior_receipt(store, operation_id)
    if existing is not None:
        if existing.get('metadata', {}).get('repository_request_digest') != request_digest:
            raise ValueError('Operation ID reused with changed repository capture')
        records = [store.get(i, principal=actor, revision=r) for i, r in existing.get('metadata', {}).get('objects', [])]
        return {'receipt': existing, 'snapshot': records[0]['data'], 'sources': [x for x in records if x['type'] == 'source'], 'occurrences': [x for x in records if x['type'] == 'occurrence'], 'changed_paths': existing['metadata']['changed_paths']}
    old = prior(store, repository_id, actor)
    old_files = {x['path']: x.get('sha256') for x in old['data'].get('manifest', [])} if old else {}
    changed = [x['path'] for x in snapshot['manifest'] if x.get('sha256') != old_files.get(x['path'])]
    removed = sorted(set(old_files) - {x['path'] for x in snapshot['manifest']})
    changed = sorted(set(changed + removed))
    records = [record('repository', repository_id, snapshot, parents=[old['revision']] if old else (), access=access, actor=actor, revision=revision(operation_id, repository_id))]
    sources, occurrences = [], []
    for item in snapshot['manifest']:
        if item['status'] != 'captured':
            continue
        content = (Path(root) / item['path']).read_bytes()
        if digest(content) != item['sha256']:
            raise ValueError('Source changed during capture')
        source_id = stable_id('source', repository_id + '\0' + item['path'])
        previous = prior(store, source_id, actor)
        text = content.decode('utf-8', 'replace')
        source = record('source', source_id, {'text': text, 'blob': store.put_blob(content), 'origin': origin or str(Path(root) / item['path']), 'inspected_extent': {'bytes': len(content), 'scope': 'whole selected file; no execution'}, 'metadata': {'repository_id': repository_id, 'path': item['path'], 'base_commit': snapshot['base_commit'], 'overlay_digest': snapshot['overlay_digest']}}, parents=[previous['revision']] if previous else (), access=access, actor=actor, revision=revision(operation_id, source_id))
        occurrence_id = stable_id('occurrence', repository_id + '\0' + item['path'] + '\0' + records[0]['revision'])
        occurrence = record('occurrence', occurrence_id, {'source_id': source_id, 'source_revision': source['revision'], 'repository_id': repository_id, 'snapshot': records[0]['revision'], 'path': item['path'], 'anchor': {'kind': 'bytes', 'start': 0, 'end': len(content), 'sha256': item['sha256']}, 'lineage': {'origin': origin, 'independent_warrant': False}}, refs=[source['revision'], records[0]['revision']], access=access, actor=actor, revision=revision(operation_id, occurrence_id))
        sources.append(source)
        occurrences.append(occurrence)
        records.extend([source, occurrence])
    receipt = store.commit(operation_id, records, expected_head=expected_head or store.head, actor=actor,
        metadata={'repository_request_digest': request_digest, 'changed_paths': changed, 'objects': [[r['id'], r['revision']] for r in records]})
    return {'receipt': receipt, 'snapshot': snapshot, 'sources': sources, 'occurrences': occurrences, 'changed_paths': changed}
