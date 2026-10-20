"""One native WorldSession authority, immutable byte custody, authorized folds."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

from mc_mvp import History
from mc_world.pipeline import WorldSession
from .contracts import authorized, blob_bytes, policies, record, research_records


class _NoExtraction:
    provider_info = {'kind': 'scripted_test_double', 'name': 'research-store-no-extraction', 'version': '1'}

    def extract(self, *args, **kwargs):
        raise RuntimeError('research persistence does not perform extraction')


class ResearchStore:
    record = staticmethod(record)

    def __init__(self, directory):
        self.directory = Path(directory).absolute()
        self.session = WorldSession(self.directory, _NoExtraction())

    @property
    def head(self):
        self.verify()
        events = History(self.session.path).events
        return events[-1]['id'] if events else '0' * 64

    def verify(self):
        return self.session._verify()

    def commit(self, operation_id, records, *, expected_head, actor='owner', metadata=None):
        return self.session.commit_changeset(operation_id, records, expected_head=expected_head,
                                            actor=actor, metadata=metadata)

    def all_records(self):
        self.verify()
        return research_records(History(self.session.path).events)

    def list_records(self, kind=None, *, principal='owner', latest=True):
        records = self.all_records()
        revisions = {r['revision']: r for r in records}
        denied = policies(records)
        if latest:
            records = list({r['id']: r for r in records}.values())
        return [r for r in records if (kind is None or r['type'] == kind)
                and authorized(r, principal, revisions, denied)]

    def get(self, object_id, *, principal='owner', revision=None):
        for item in self.list_records(principal=principal, latest=revision is None):
            if item['id'] == object_id and (revision is None or item['revision'] == revision):
                return item
        raise KeyError(object_id)

    def receipt(self, operation_id):
        self.verify()
        for entry in self.session.audit()['entries']:
            if entry['kind'] == 'research_changeset' and entry['data']['operation_id'] == operation_id:
                return entry['data']
        raise KeyError(operation_id)

    def put_blob(self, data):
        if not isinstance(data, bytes):
            raise ValueError('blob must be bytes')
        blob = hashlib.sha256(data).hexdigest()
        directory = self.directory / 'blobs'
        directory.mkdir(exist_ok=True)
        target = directory / blob
        if target.exists():
            self.read_blob(blob)
            return blob
        # Write/fsync fully before atomic publication; an orphan is harmless.
        fd, temp = tempfile.mkstemp(prefix='.staging-', dir=directory)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temp, target)
            except FileExistsError:
                self.read_blob(blob)
        finally:
            os.unlink(temp)
        return blob

    def read_blob(self, digest):
        return blob_bytes(self.directory, digest)

    def rebuild_indexes(self):
        self.verify()
        return {'status': 'rebuilt', 'records': len(self.all_records()), 'indexes': 'history-fold'}
