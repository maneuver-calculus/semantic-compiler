"""Permission-checked private restore packages; no public publishing route."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import zipfile

from mc_mvp.history import canonical, digest
from .contracts import PROFILE, authorized, policies, referenced_blobs, research_records, validate_record
from .store import ResearchStore

FORMAT = 'research-world/0.1-m1'
MAX_PACKAGE = 64 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_FILES = 4096


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _snapshot_records(path):
    connection = sqlite3.connect(path)
    try:
        events = [json.loads(row[0]) for row in connection.execute('SELECT payload FROM events ORDER BY seq')]
        entries = [json.loads(row[0]) for row in connection.execute('SELECT payload FROM world_audit ORDER BY seq')]
        records = research_records(events)
        if len(records) != len(events):
            raise ValueError('non-research history requires an explicit export adapter')
        return records, entries
    finally:
        connection.close()


def _authorize_snapshot(records, entries, principal):
    by_revision = {r['revision']: r for r in records}
    denied = policies(records)
    if any(not authorized(r, principal, by_revision, denied) for r in records):
        raise PermissionError('complete private restoration is not authorized')
    retained = list(records)
    for item in entries:
        if item['kind'] not in ('research_changeset', 'research_operation_collision'):
            raise ValueError('unsupported audit family requires an explicit export adapter')
        batch = item['data']['proposal']
        try:
            for value in batch:
                validate_record(value)
        except (ValueError, TypeError, KeyError) as error:
            raise ValueError('retained malformed proposal cannot be packaged safely') from error
        proposed = dict(by_revision)
        proposed.update({r['revision']: r for r in batch})
        if any(not authorized(r, principal, proposed, denied) for r in batch):
            raise PermissionError('complete private restoration is not authorized')
        metadata = item['data'].get('metadata')
        if metadata and item['data'].get('actor') != principal:
            raise PermissionError('unscoped operation metadata is not authorized')
        def check_embedded(value):
            if isinstance(value, dict):
                if {'type', 'id', 'revision', 'data', 'access', 'refs'} <= set(value):
                    validate_record(value)
                    if not authorized(value, principal, proposed, denied):
                        raise PermissionError('retained metadata is not authorized')
                    retained.append(value)
                else:
                    for child in value.values(): check_embedded(child)
            elif isinstance(value, list):
                for child in value: check_embedded(child)
        check_embedded(metadata)
        retained.extend(batch)
    return retained


def _check_closure(store, principal):
    store.verify()
    records, entries = _snapshot_records(store.session.path)
    retained = _authorize_snapshot(records, entries, principal)
    for item in retained:
        for blob in referenced_blobs(item):
            store.read_blob(blob)
    return records


def export_world(store, *, principal='owner', purpose='private_restore'):
    if purpose != 'private_restore':
        raise PermissionError('only complete authorized private restoration is supported in M1')
    # Backup provides a consistent SQLite snapshot while another writer may run.
    with tempfile.TemporaryDirectory(prefix='swss-export-') as scratch:
        directory = Path(scratch)
        path = directory / 'history.sqlite3'
        source = sqlite3.connect(store.session.path)
        target = sqlite3.connect(path)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        # Refuse mixing operational-world raw payloads with unscoped research export.
        connection = sqlite3.connect(path)
        try:
            if connection.execute('SELECT COUNT(*) FROM world_sources').fetchone()[0]:
                raise ValueError('operational-world sources require an explicit export adapter')
        finally:
            connection.close()
        # Copy all referenced blobs, including retained unsuccessful proposals.
        records, entries = _snapshot_records(path)
        retained = _authorize_snapshot(records, entries, principal)
        blobs = set()
        for item in retained:
            blobs.update(referenced_blobs(item))
        (directory / 'blobs').mkdir()
        for blob in blobs:
            (directory / 'blobs' / blob).write_bytes(store.read_blob(blob))
        frozen = ResearchStore(directory)
        records = _check_closure(frozen, principal)
        payloads = {'history.sqlite3': path.read_bytes()}
        for blob in sorted(blobs):
            payloads['blobs/' + blob] = frozen.read_blob(blob)
        manifest = {'format': FORMAT, 'profile': PROFILE, 'purpose': purpose,
                    'head': frozen.head, 'records_digest': digest(records), 'omissions': [],
                    'files': {name: {'sha256': _sha(data), 'bytes': len(data)} for name, data in payloads.items()}}
        result = io.BytesIO()
        with zipfile.ZipFile(result, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('manifest.json', canonical(manifest))
            for name, data in payloads.items():
                archive.writestr(name, data)
        if len(result.getvalue()) > MAX_PACKAGE or sum(map(len, payloads.values())) > MAX_EXPANDED:
            raise ValueError('package exceeds supported limits')
        # Recheck current policy after freezing, not only old snapshot permissions.
        _check_closure(store, principal)
        return result.getvalue()


def import_world(package, destination, *, principal='owner'):
    destination = Path(destination).absolute()
    if destination.exists():
        raise ValueError('destination must be a new isolated world')
    if not isinstance(package, bytes) or len(package) > MAX_PACKAGE:
        raise ValueError('package exceeds supported size')
    try:
        archive = zipfile.ZipFile(io.BytesIO(package))
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if (len(names) > MAX_FILES or len(set(names)) != len(names)
                or sum(i.file_size for i in infos) > MAX_EXPANDED
                or any(not re.fullmatch(r'(manifest\.json|history\.sqlite3|blobs/[0-9a-f]{64})', n) for n in names)
                or any((i.external_attr >> 16) & 0o170000 == 0o120000 for i in infos)):
            raise ValueError('unsafe or oversized archive')
        manifest = json.loads(archive.read('manifest.json'))
        if (manifest.get('format') != FORMAT or manifest.get('profile') != PROFILE
                or manifest.get('purpose') != 'private_restore' or manifest.get('omissions') != []
                or set(names) != {'manifest.json', *manifest.get('files', {})}):
            raise ValueError('unsupported or incomplete restore manifest')
        if 'history.sqlite3' not in manifest['files']:
            raise ValueError('missing canonical history')
        files = {}
        for name, entry in manifest['files'].items():
            data = archive.read(name)
            if len(data) != entry['bytes'] or _sha(data) != entry['sha256']:
                raise ValueError('package digest mismatch')
            files[name] = data
    except (zipfile.BadZipFile, KeyError, TypeError, json.JSONDecodeError, RuntimeError) as error:
        raise ValueError('invalid restore package') from error
    finally:
        if 'archive' in locals():
            archive.close()
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.swss-import-', dir=destination.parent))
    try:
        (staging / 'blobs').mkdir()
        for name, data in files.items():
            (staging / name).write_bytes(data)
        # Never execute imported schema triggers: first require the exact supported schema.
        probe = sqlite3.connect(f'file:{(staging / "history.sqlite3").as_posix()}?mode=ro', uri=True)
        try:
            schema = probe.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()
        finally:
            probe.close()
        with tempfile.TemporaryDirectory(prefix='swss-schema-') as empty:
            blank = ResearchStore(empty)
            connection = sqlite3.connect(blank.session.path)
            try:
                expected = connection.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()
            finally:
                connection.close()
        if schema != expected:
            raise ValueError('unsupported SQLite schema')
        restored = ResearchStore(staging)
        records = _check_closure(restored, principal)
        if restored.head != manifest['head'] or digest(records) != manifest['records_digest']:
            raise ValueError('canonical restoration mismatch')
        os.rename(staging, destination)
        return ResearchStore(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
