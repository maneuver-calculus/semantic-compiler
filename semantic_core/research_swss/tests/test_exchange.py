import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from research_swss.contracts import record
from research_swss.store import ResearchStore
from research_swss.exchange import export_world, import_world


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = ResearchStore(self.root / 'world')
        source = record('source', 'source', {'text': 'Exact text\n', 'blob': self.store.put_blob(b'Exact text\n'),
                        'origin': 'synthetic', 'inspected_extent': 'complete'})
        self.store.commit('capture', [source], expected_head=self.store.head)

    def test_roundtrip_preserves_canonical_records_history_and_bytes(self):
        archive = export_world(self.store)
        restored = import_world(archive, self.root / 'restored')
        self.assertEqual(restored.all_records(), self.store.all_records())
        self.assertEqual(restored.head, self.store.head)
        self.assertEqual(restored.receipt('capture'), self.store.receipt('capture'))
        self.assertEqual(restored.read_blob(restored.get('source')['data']['blob']), b'Exact text\n')

    def test_revoked_history_is_not_smuggled_in_database_export(self):
        self.store.commit('deny', [record('policy', 'deny', {'target': 'source', 'denied': ['owner']})],
                          expected_head=self.store.head)
        with self.assertRaises(PermissionError):
            export_world(self.store)

    def test_existing_destination_never_overwritten(self):
        with self.assertRaises(ValueError):
            import_world(export_world(self.store), self.store.directory)

    def test_path_traversal_package_refused_before_destination_created(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            archive.writestr('../outside.txt', 'attack')
        with self.assertRaises(ValueError):
            import_world(data.getvalue(), self.root / 'unsafe')
        self.assertFalse((self.root / 'unsafe').exists())

    def test_tampered_database_digest_refused(self):
        original = zipfile.ZipFile(io.BytesIO(export_world(self.store)))
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w') as archive:
            for name in original.namelist():
                data = original.read(name)
                if name == 'history.sqlite3':
                    data += b'changed'
                archive.writestr(name, data)
        with self.assertRaises(ValueError):
            import_world(output.getvalue(), self.root / 'tampered')

    def test_public_export_is_unavailable(self):
        with self.assertRaises(PermissionError):
            export_world(self.store, purpose='public')

    def test_collision_audit_does_not_disclose_private_proposal(self):
        shared = ResearchStore(self.root / 'shared')
        public = record('source', 'visible', {'text': 'Visible', 'blob': shared.put_blob(b'Visible'),
                        'origin': 'synthetic', 'inspected_extent': 'complete'}, access=['owner', 'reader'])
        shared.commit('same-op', [public], expected_head=shared.head)
        private = record('source', 'PRIVATE-COLLISION-ID', {'text': 'SECRET_COLLISION_CANARY',
                         'blob': shared.put_blob(b'SECRET_COLLISION_CANARY'), 'origin': 'synthetic',
                         'inspected_extent': 'complete'})
        self.assertEqual(shared.commit('same-op', [private], expected_head=shared.head)['status'], 'rejected')
        with self.assertRaises(PermissionError):
            export_world(shared, principal='reader')
        restored = import_world(export_world(shared), self.root / 'owner-restore')
        self.assertEqual(restored.read_blob(private['data']['blob']), b'SECRET_COLLISION_CANARY')

    def test_conflicted_proposal_bytes_survive_complete_restore(self):
        pending = record('source', 'pending', {'text': 'Pending exact bytes',
                         'blob': self.store.put_blob(b'Pending exact bytes'), 'origin': 'synthetic',
                         'inspected_extent': 'complete'})
        self.assertEqual(self.store.commit('stale', [pending], expected_head='0' * 64)['status'], 'conflict')
        restored = import_world(export_world(self.store), self.root / 'pending-restore')
        self.assertEqual(restored.receipt('stale'), self.store.receipt('stale'))
        self.assertEqual(restored.read_blob(pending['data']['blob']), b'Pending exact bytes')

    def test_retained_missing_blob_refuses_incomplete_package(self):
        pending = record('source', 'missing', {'text': 'Missing bytes', 'blob': 'a' * 64,
                         'origin': 'synthetic', 'inspected_extent': 'complete'})
        self.store.commit('missing', [pending], expected_head='0' * 64)
        with self.assertRaises(ValueError):
            export_world(self.store)


if __name__ == '__main__':
    unittest.main()
