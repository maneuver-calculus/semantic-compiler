"""Independent reproduction checks for the previously reported export findings."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from research_swss.contracts import record
from research_swss.store import ResearchStore
from research_swss import exchange


class IndependentExchangeRepairTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.store=ResearchStore(self.root/'world')
        self.visible=self.source('visible','Reader-authorized original.',access=('owner','reader'))
        self.assertEqual(self.store.commit('same-op',[self.visible],expected_head=self.store.head)['status'],'accepted')

    def source(self,object_id,text,*,access=('owner',)):
        return record('source',object_id,{'text':text,'blob':self.store.put_blob(text.encode()),'origin':'synthetic independent repair reproduction','inspected_extent':'complete synthetic text'},access=access)

    def test_collision_private_proposal_refuses_reader_package(self):
        hidden=self.source('PRIVATE-COLLISION-ID','SECRET_COLLISION_CANARY')
        receipt=self.store.commit('same-op',[hidden],expected_head=self.store.head)
        self.assertEqual(receipt['status'],'rejected')
        with self.assertRaises(PermissionError):
            exchange.export_world(self.store,principal='reader')

    def test_owner_restore_preserves_collision_proposal_bytes(self):
        hidden=self.source('PRIVATE-COLLISION-ID','SECRET_COLLISION_CANARY')
        self.store.commit('same-op',[hidden],expected_head=self.store.head)
        restored=exchange.import_world(exchange.export_world(self.store),self.root/'restored')
        self.assertEqual(restored.session.audit(),self.store.session.audit())
        self.assertEqual(restored.read_blob(hidden['data']['blob']),b'SECRET_COLLISION_CANARY')
        with self.assertRaises(KeyError):
            restored.get(hidden['id'])

    def test_stale_proposal_retains_staged_original_on_restore(self):
        failed=self.source('failed-source','Exact staged failed-proposal bytes.\r\n')
        receipt=self.store.commit('stale-source',[failed],expected_head='0'*64)
        self.assertEqual(receipt['status'],'conflict')
        restored=exchange.import_world(exchange.export_world(self.store),self.root/'restored')
        self.assertEqual(restored.receipt('stale-source'),receipt)
        self.assertEqual(restored.read_blob(failed['data']['blob']),b'Exact staged failed-proposal bytes.\r\n')

    def test_unsupported_audit_payload_is_refused(self):
        self.store.session._record_audit('legacy_external_run',{'text':'UNSCOPED-RAW-AUDIT-CANARY'})
        self.store.verify()
        with self.assertRaisesRegex(ValueError,'unsupported audit family'):
            exchange.export_world(self.store)

    def test_retained_malformed_proposal_is_refused(self):
        bad=dict(self.visible)
        bad['unexpected']='MALFORMED-PROPOSAL-CANARY'
        receipt=self.store.commit('malformed',[bad],expected_head=self.store.head)
        self.assertEqual(receipt['status'],'rejected')
        with self.assertRaisesRegex(ValueError,'malformed proposal'):
            exchange.export_world(self.store)

    def test_concurrent_acceptance_does_not_change_frozen_package(self):
        original_records=self.store.all_records()
        original_head=self.store.head
        new=self.source('later-source','CONCURRENT-LATER-SOURCE')
        read_snapshot=exchange._snapshot_records
        injected=False
        def advance_live(path):
            nonlocal injected
            result=read_snapshot(path)
            if not injected and Path(path).resolve()!=self.store.session.path.resolve():
                injected=True
                self.assertEqual(self.store.commit('concurrent',[new],expected_head=self.store.head)['status'],'accepted')
            return result
        with patch.object(exchange,'_snapshot_records',side_effect=advance_live):
            package=exchange.export_world(self.store)
        self.assertTrue(injected)
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            self.assertNotIn('blobs/'+new['data']['blob'],archive.namelist())
        restored=exchange.import_world(package,self.root/'frozen')
        self.assertEqual(restored.head,original_head)
        self.assertEqual(restored.all_records(),original_records)
        self.assertEqual(self.store.get(new['id']),new)

    def test_revocation_after_snapshot_prevents_returned_package(self):
        read_snapshot=exchange._snapshot_records
        injected=False
        def revoke_live(path):
            nonlocal injected
            result=read_snapshot(path)
            if not injected and Path(path).resolve()!=self.store.session.path.resolve():
                injected=True
                policy=record('policy','late-revocation',{'target':'visible','denied':['owner']})
                self.assertEqual(self.store.commit('revoke',[policy],expected_head=self.store.head)['status'],'accepted')
            return result
        with patch.object(exchange,'_snapshot_records',side_effect=revoke_live):
            with self.assertRaises(PermissionError):
                exchange.export_world(self.store)
        self.assertTrue(injected)


if __name__=='__main__':
    unittest.main()
