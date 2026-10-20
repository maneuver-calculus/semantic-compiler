"""Independent deterministic verification race; no provider or live generation."""
from contextlib import contextmanager, closing
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from research_swss.contracts import record
from research_swss.store import ResearchStore
from test_journey import seed


class VerificationSnapshotReviewTests(unittest.TestCase):
    def test_accepted_append_between_prefix_and_audit_does_not_invent_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            reader = ResearchStore(directory)
            seed(reader)
            with closing(sqlite3.connect(reader.session.path)) as db:
                self.assertEqual(db.execute('PRAGMA journal_mode=WAL').fetchone()[0], 'wal')
            writer = ResearchStore(directory)
            before = reader.head
            original = reader.session._db
            injected = []
            class InterleavedConnection:
                def __init__(self, db):
                    self.db = db
                def execute(self, sql, *args, **kwargs):
                    if 'SELECT payload FROM world_audit' in sql and not injected:
                        proposal = record('job', 'concurrent-job',
                                          {'state': 'completed', 'operation_id': 'competing-append'})
                        injected.append(writer.commit('competing-append', [proposal], expected_head=before))
                    return self.db.execute(sql, *args, **kwargs)
                def __getattr__(self, name):
                    return getattr(self.db, name)
            @contextmanager
            def interleaved_db():
                with original() as db:
                    yield InterleavedConnection(db)
            with patch.object(reader.session, '_db', interleaved_db):
                reader.verify()
            self.assertEqual(len(injected), 1)
            self.assertEqual(injected[0]['status'], 'accepted')
            reader.verify()
            self.assertEqual(reader.get('concurrent-job')['data']['operation_id'], 'competing-append')


if __name__ == '__main__':
    unittest.main()
