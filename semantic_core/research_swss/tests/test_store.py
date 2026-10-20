import hashlib
import sqlite3
import tempfile
import unittest
from contextlib import closing, contextmanager
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from mc_mvp import History
from research_swss.contracts import record, semantic_diff
from research_swss.store import ResearchStore


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ResearchStore(self.tmp.name)

    def source(self, name='source', access=('owner',), text='exact source'):
        blob = self.store.put_blob(text.encode())
        return record('source', name, dict(text=text, blob=blob, origin='test', inspected_extent='complete'), access=access)

    def commit(self, name, records, **kwargs):
        return self.store.commit(name, records, expected_head=self.store.head, **kwargs)

    def test_native_custody_reopen_and_idempotency(self):
        src = self.source()
        old = self.store.head
        receipt = self.commit('capture', [src])
        self.assertEqual(receipt['status'], 'accepted')
        self.assertEqual(receipt['revision_ids'], [src['revision']])
        self.assertEqual(self.store.commit('capture', [src], expected_head=old), receipt)
        self.assertEqual(self.store.commit('capture', [], expected_head=old)['status'], 'rejected')
        self.assertEqual(ResearchStore(self.tmp.name).get(src['id']), src)
        event = History(Path(self.tmp.name) / 'history.sqlite3').events[0]
        self.assertEqual(event['kind'], 'record')
        self.assertEqual(event['payload']['assertions'], [])
        self.assertEqual(event['payload']['research_payload']['record'], src)

    def test_stale_head_and_stale_parent_preserve_proposal(self):
        src = self.source()
        old = self.store.head
        self.commit('capture', [src])
        changed = record('source', src['id'], src['data'], parents=[src['revision']])
        conflict = self.store.commit('stale', [changed], expected_head=old)
        self.assertEqual(conflict['status'], 'conflict')
        self.assertEqual(self.store.receipt('stale')['proposal'], [changed])
        self.commit('edit', [changed])
        stale = record('source', src['id'], src['data'], parents=[src['revision']])
        self.assertEqual(self.commit('stale-parent', [stale])['status'], 'conflict')
        self.assertEqual(self.store.get(src['id']), changed)

    def test_authorization_closure_and_revocation_apply_to_history(self):
        src = self.source(access=('owner', 'reader'))
        derived = record('assertion', 'a', dict(text='summary', role='quotation', status='candidate', source_id=src['id'], anchor={}), refs=[src['revision']], access=['*'])
        self.commit('seed', [src, derived])
        self.assertEqual(self.store.get('a', principal='reader'), derived)
        self.assertEqual(self.store.list_records(principal='stranger'), [])
        policy = record('policy', 'revoke', dict(target=src['id'], denied=['reader']))
        self.commit('revoke', [policy])
        with self.assertRaises(KeyError):
            self.store.get('a', principal='reader', revision=derived['revision'])
        self.assertEqual(self.store.list_records(principal='reader'), [])

    def test_invalid_references_and_protected_promotions_rejected(self):
        src = self.source(access=('owner', 'agent'))
        self.commit('capture', [src])
        a = record('assertion', 'a', dict(text='definition', role='definition', status='approved_definition', source_id=src['id'], anchor={}), refs=[src['revision']], actor='agent')
        self.assertEqual(self.commit('promote', [a], actor='agent')['status'], 'rejected')
        bad = record('concept', 'c', dict(label='C', question='What?', members=[]), refs=['missing'])
        self.assertEqual(self.commit('bad-ref', [bad])['status'], 'rejected')

    def test_corrupt_blob_and_missing_seal_fail_reopen(self):
        src = self.source()
        self.commit('capture', [src])
        blob = Path(self.tmp.name) / 'blobs' / src['data']['blob']
        blob.write_bytes(b'corrupt')
        with self.assertRaises(ValueError):
            ResearchStore(self.tmp.name)
        blob.write_bytes(b'exact source')
        with closing(sqlite3.connect(Path(self.tmp.name) / 'history.sqlite3')) as db:
            with db:
                db.execute('DROP TRIGGER immutable_world_audit_DELETE')
                db.execute('DELETE FROM world_audit')
        with self.assertRaises(ValueError):
            ResearchStore(self.tmp.name)

    def test_failure_during_sealing_rolls_back_native_events(self):
        src = self.source()
        before = self.store.head
        with patch.object(self.store.session, '_audit_insert', side_effect=RuntimeError('fault')):
            with self.assertRaises(RuntimeError):
                self.commit('fault', [src])
        self.assertEqual(ResearchStore(self.tmp.name).head, before)
        self.assertEqual(self.store.all_records(), [])

    def test_two_sessions_same_parent_accept_exactly_one(self):
        other = ResearchStore(self.tmp.name)
        before = other.head
        first, second = self.source('first'), self.source('second')
        self.assertEqual(self.commit('first', [first])['status'], 'accepted')
        conflict = other.commit('second', [second], expected_head=before)
        self.assertEqual(conflict['status'], 'conflict')
        self.assertEqual(other.receipt('second')['proposal'], [second])
        self.assertEqual([r['id'] for r in other.all_records()], ['first'])

    def test_missing_derived_permission_binding_rejected(self):
        src = self.source()
        self.commit('capture', [src])
        unbound = record('assertion', 'a', dict(text='hidden summary', role='summary', status='candidate', source_id=src['id'], anchor={}), access=['*'])
        self.assertEqual(self.commit('unbound', [unbound])['status'], 'rejected')
        self.assertEqual(self.store.list_records(principal='reader'), [])

    def test_agent_cannot_relabel_owner_definition_or_expand_access(self):
        src = self.source(access=['owner', 'agent'])
        data = dict(text='meaning', role='definition', status='approved_definition', source_id=src['id'], anchor={})
        decision = record('decision', 'decision', dict(target='a', before_revision=None, diff=semantic_diff(None,data,refs=[src['revision']],access=['owner','agent'])), access=['owner', 'agent'])
        approved = record('assertion', 'a', data, refs=[src['revision'], decision['revision']], access=['owner', 'agent'])
        self.assertEqual(self.commit('seed', [src, decision, approved])['status'], 'accepted')
        data = dict(approved['data'], status='candidate', text='replaced')
        attack = record('assertion', 'a', data, parents=[approved['revision']], refs=[src['revision']], access=approved['access'], actor='agent')
        self.assertEqual(self.commit('attack', [attack], actor='agent')['status'], 'rejected')
        widened = record('source', src['id'], src['data'], parents=[src['revision']], access=['*'], actor='agent')
        self.assertEqual(self.commit('widen', [widened], actor='agent')['status'], 'rejected')
        self.assertEqual(self.store.get('a'), approved)

    def test_bad_blob_cannot_commit_and_original_bytes_survive(self):
        src = self.source()
        invalid = dict(src, data=dict(src['data'], blob='f' * 64))
        self.assertEqual(self.commit('missing-blob', [invalid])['status'], 'rejected')
        self.assertEqual(self.store.read_blob(src['data']['blob']), b'exact source')
        self.assertEqual(self.store.all_records(), [])

    def test_revocation_restoration_is_append_only(self):
        src = self.source(access=['owner', 'reader'])
        denied = record('policy', 'policy', dict(target=src['id'], denied=['reader']))
        self.commit('seed', [src, denied])
        self.assertEqual(self.store.list_records(principal='reader'), [])
        restored = record('policy', 'policy', dict(target=src['id'], denied=[]), parents=[denied['revision']])
        self.commit('restore', [restored])
        self.assertEqual(self.store.get(src['id'], principal='reader'), src)
        self.assertEqual(len(self.store.list_records('policy', latest=False)), 2)

    def test_direct_model_and_equivalence_approval_bypass_rejected(self):
        src = self.source(access=['owner', 'agent'])
        self.commit('capture', [src])
        bridge = record('bridge', 'bridge', dict(source=src['id'], target=src['id'], status='approved_equivalence'), refs=[src['revision']], access=['owner', 'agent'], actor='agent')
        self.assertEqual(self.commit('bridge-attack', [bridge], actor='agent')['status'], 'rejected')
        model = record('model', 'model', dict(title='Approved', question='Why?', members=[], spans=[dict(id='s', text='Definition', bindings=[], status='approved_definition')], bridges=[], distinctions=[], next_actions=[]), access=['owner', 'agent'], actor='agent')
        self.assertEqual(self.commit('span-attack', [model], actor='agent')['status'], 'rejected')

    def test_owner_semantic_approval_requires_specific_decision(self):
        src = self.source()
        self.commit('capture', [src])
        approved = record('assertion', 'a', dict(text='meaning', role='definition', status='approved_definition', source_id=src['id'], anchor={}), refs=[src['revision']])
        self.assertEqual(self.commit('unreceipted-approval', [approved])['status'], 'rejected')

    def test_owner_model_bridge_and_scope_approval_need_full_revision_decision(self):
        src = self.source()
        candidate = record('assertion', 'a', dict(text='definition', role='definition', status='candidate', source_id=src['id'], anchor={}), refs=[src['revision']])
        self.commit('seed', [src, candidate])
        model = record('model', 'm', dict(title='M', question='Why?', members=['a'], spans=[dict(id='span', text='Approved', bindings=[candidate['revision']], status='approved_definition')], bridges=[], distinctions=[], next_actions=[]), refs=[candidate['revision']])
        bridge = record('bridge', 'b', dict(source='a', target='a', status='approved_equivalence', relation='equivalent'), refs=[candidate['revision']])
        for index, item in enumerate([model, bridge]):
            with self.subTest(kind=item['type']):
                self.assertEqual(self.commit('unapproved-'+str(index), [item])['status'], 'rejected')
        decision = record('decision', 'd', dict(target='a', before_revision=candidate['revision'], diff={'text':['definition','definition']}))
        widened = record('assertion', 'a', dict(candidate['data'], status='approved_definition', scope='entire universe', native={'subject':'x','predicate':'p','value':True,'valid_time':[0,None]}), parents=[candidate['revision']], refs=[src['revision'], decision['revision']])
        self.assertEqual(self.commit('wording-only', [decision,widened])['status'], 'rejected')

    def test_author_artifact_agent_cannot_change_text_order_or_attribution(self):
        artifact = record('author_artifact', 'paragraph', dict(text='MY EXACT WORDS', order=1, author='owner'), access=['owner','agent'])
        self.commit('author', [artifact])
        for index, delta in enumerate([{'text':'AGENT REWRITE'}, {'order':0}, {'author':'agent'}]):
            changed = record('author_artifact', 'paragraph', dict(artifact['data'], **delta), parents=[artifact['revision']], access=artifact['access'], actor='agent')
            with self.subTest(delta=delta):
                self.assertEqual(self.commit('agent-author-'+str(index), [changed], actor='agent')['status'], 'rejected')
        forged = record('author_artifact', 'paragraph', dict(artifact['data'], text='forged owner'), parents=[artifact['revision']], access=artifact['access'])
        self.assertEqual(self.commit('forged-actor', [forged], actor='agent')['status'], 'rejected')
        self.assertEqual(self.store.get('paragraph'), artifact)

    def test_source_revision_and_snapshot_are_exact_typed_bindings(self):
        src = self.source()
        repo = record('repository', 'repo', dict(root='fixture', manifest=[]))
        a = record('assertion', 'a', dict(text='statement', role='citation', status='candidate', source_id=src['id'], anchor={}), refs=[src['revision']])
        self.commit('seed', [src,repo,a])
        wrong = record('assertion', 'wrong', dict(a['data'], source_revision='nonexistent'), refs=[src['revision']])
        self.assertEqual(self.commit('wrong-source-revision', [wrong])['status'], 'rejected')
        valid = dict(source_id=src['id'], source_revision=src['revision'], repository_id='repo', snapshot=repo['revision'], path='x', anchor={}, lineage={})
        variants = [dict(valid,source_revision=a['revision']), dict(valid,source_id='nonexistent'), dict(valid,repository_id='other'), dict(valid,snapshot='missing')]
        for index,data in enumerate(variants):
            item = record('occurrence','occ-'+str(index),data,refs=[src['revision'],repo['revision'],a['revision']])
            with self.subTest(data=data):
                self.assertEqual(self.commit('bad-occ-'+str(index),[item])['status'],'rejected')
        good=record('occurrence','good',valid,refs=[src['revision'],repo['revision']])
        self.assertEqual(self.commit('good-occ',[good])['status'],'accepted')

    def test_multiple_source_revisions_require_explicit_disambiguation(self):
        src=self.source()
        self.commit('first',[src])
        newer=record('source',src['id'],src['data'],parents=[src['revision']])
        self.commit('second',[newer])
        data=dict(text='reading',role='citation',status='candidate',source_id=src['id'],anchor={})
        ambiguous=record('assertion','ambiguous',data,refs=[src['revision'],newer['revision']])
        self.assertEqual(self.commit('ambiguous',[ambiguous])['status'],'rejected')
        exact=record('assertion','exact',dict(data,source_revision=newer['revision']),refs=[src['revision'],newer['revision']])
        self.assertEqual(self.commit('exact',[exact])['status'],'accepted')

    def test_complete_decision_accepts_exact_change_and_cannot_replay(self):
        src=self.source()
        candidate=record('assertion','a',dict(text='definition',role='definition',status='candidate',source_id=src['id'],anchor={}),refs=[src['revision']])
        self.commit('seed',[src,candidate])
        approved_data=dict(candidate['data'],status='approved_definition',scope='bounded')
        diff=semantic_diff(candidate,approved_data,refs=candidate['refs'],access=['owner'])
        decision=record('decision','approval',dict(target='a',before_revision=candidate['revision'],diff=diff))
        approved=record('assertion','a',approved_data,parents=[candidate['revision']],refs=[src['revision'],decision['revision']])
        self.assertEqual(self.commit('approve',[decision,approved])['status'],'accepted')
        # Unchanged words do not authorize widened scope, and a matching old
        # approval cannot be applied to a different immutable before revision.
        widened=record('assertion','a',dict(approved_data,scope='universal'),parents=[approved['revision']],refs=approved['refs'])
        self.assertEqual(self.commit('widen-scope',[widened])['status'],'rejected')
        replay=record('assertion','a',approved_data,parents=[approved['revision']],refs=approved['refs'])
        self.assertEqual(self.commit('replay',[replay])['status'],'rejected')
        self.assertEqual(ResearchStore(self.tmp.name).get('a'),approved)

    def test_exact_model_approval_decision_is_supported(self):
        data=dict(title='M',question='Why?',members=[],spans=[dict(id='s',text='Author definition',bindings=[],status='approved_definition')],bridges=[],distinctions=[],next_actions=[])
        decision=record('decision','model-decision',dict(target='m',before_revision=None,diff=semantic_diff(None,data,refs=[],access=['owner'])))
        model=record('model','m',data,refs=[decision['revision']])
        self.assertEqual(self.commit('model-approval',[decision,model])['status'],'accepted')

    def test_catalog_blob_custody_is_validated_on_commit_and_reopen(self):
        missing=record('corpus','missing',dict(members=[],coverage={},catalog_blob='f'*64))
        self.assertEqual(self.commit('missing-catalog',[missing])['status'],'rejected')
        blob=self.store.put_blob(b'{"catalog":[]}')
        corpus=record('corpus','catalog',dict(members=[],coverage={},catalog_blob=blob))
        self.assertEqual(self.commit('catalog',[corpus])['status'],'accepted')
        (Path(self.tmp.name)/'blobs'/blob).write_bytes(b'corrupted')
        with self.assertRaises(ValueError):
            ResearchStore(self.tmp.name)

    def test_verification_uses_one_snapshot_during_competing_commit(self):
        src = self.source()
        self.assertEqual(self.commit('first', [src])['status'], 'accepted')
        # WAL permits the writer to finish while verification holds its read
        # snapshot, making the old events/new audit race deterministic.
        with closing(sqlite3.connect(self.store.session.path)) as db:
            db.execute('PRAGMA journal_mode=WAL')
        writer = ResearchStore(self.tmp.name)
        added = self.source('second')
        original_db = self.store.session._db
        committed = False
        with ThreadPoolExecutor(max_workers=1) as pool:
            class Proxy:
                def __init__(self, db):
                    self.db = db
                def execute(proxy, sql, *args):
                    nonlocal committed
                    if sql == 'SELECT payload FROM world_audit ORDER BY seq' and not committed:
                        committed = True
                        future = pool.submit(writer.commit, 'second', [added], expected_head=writer.head)
                        self.assertEqual(future.result(timeout=10)['status'], 'accepted')
                    return proxy.db.execute(sql, *args)
                def __getattr__(proxy, name):
                    return getattr(proxy.db, name)
            @contextmanager
            def concurrent_db():
                with original_db() as db:
                    yield Proxy(db)
            with patch.object(self.store.session, '_db', concurrent_db):
                verified = self.store.verify()
        self.assertTrue(committed)
        self.assertEqual(verified['verification_history_events'], 1)
        self.assertEqual(self.store.verify()['verification_history_events'], 2)
        self.assertEqual(self.store.get('second'), added)


if __name__ == '__main__':
    unittest.main()
