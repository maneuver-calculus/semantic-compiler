import json
import tempfile
import unittest
from copy import deepcopy
from unittest.mock import patch

from research_swss.contracts import record
from research_swss.store import ResearchStore
from research_swss.tasks import evaluate_task
from test_checked import evidence, task


class PersistedTaskBehavior(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ResearchStore(self.tmp.name)

    def seed(self, *, secret=False, conflict='P43'):
        records = []
        for identifier, pred, proc in [('read', 'Read', 'P42'), ('connect', 'Connect', 'P42')] + ([('hidden-canary', 'Read', conflict)] if secret else []):
            access = ['owner'] if identifier == 'hidden-canary' else ['owner', 'reader']
            src_id = identifier + '-source'
            source = record('source', src_id, {'text': identifier, 'blob': self.store.put_blob(identifier.encode()),
                            'origin': 'fixture', 'inspected_extent': 'whole fixture'}, access=access, revision=src_id + '-v1')
            assertion = evidence(identifier, pred, proc)
            assertion = record('assertion', identifier, assertion['data'], refs=[source['revision']], access=access, revision=identifier + '-v1')
            records += [source, assertion]
        receipt = self.store.commit('seed', records, expected_head=self.store.head)
        self.assertEqual(receipt['status'], 'accepted')

    def test_use_receipt_persists_reopens_and_deduplicates(self):
        self.seed()
        request = task(selected=['read', 'connect'])
        receipt = evaluate_task(self.store, request)
        self.assertEqual(receipt['answer'], 'supported')
        self.assertEqual(receipt['qualification'], 'exact')
        self.assertIn('limitations', receipt['coverage'])
        saved = ResearchStore(self.tmp.name).get('use:witness-op')
        self.assertEqual(saved['data'], receipt)
        self.assertEqual(evaluate_task(self.store, request), receipt)
        self.assertEqual(len(self.store.list_records('use')), 1)
        changed = deepcopy(request); changed['query']['answer'] = 'transfer'
        self.assertEqual(evaluate_task(self.store, changed)['qualification'], 'unsupported')

    def test_hidden_conflicting_canary_cannot_change_permitted_result_or_receipt(self):
        self.seed(secret=True)
        request = task(selected=['read', 'connect'])
        actual = evaluate_task(self.store, request, principal='reader')
        with tempfile.TemporaryDirectory() as other:
            previous = self.store
            self.store = ResearchStore(other)
            self.seed(secret=True, conflict='HIDDEN_CHANGED_SECRET')
            expected = evaluate_task(self.store, request, principal='reader')
            self.store = previous
        self.assertEqual(actual, expected)
        serialized = json.dumps(actual)
        for canary in ('hidden-canary', 'HIDDEN_CHANGED_SECRET', 'hidden-canary-source'):
            self.assertNotIn(canary, serialized)
        self.assertNotIn(self.store.head, serialized)

    def test_missing_and_restricted_inputs_same_boundary_before_inference(self):
        self.seed(secret=True)
        with patch('research_swss.tasks.evaluate') as native:
            hidden = evaluate_task(self.store, task(operation_id='hidden', selected=['hidden-canary']), principal='reader')
            missing = evaluate_task(self.store, task(operation_id='missing', selected=['never-existed']), principal='reader')
            native.assert_not_called()
        self.assertEqual(hidden['reason'], missing['reason'])
        self.assertNotIn('hidden-canary', json.dumps(hidden))
        self.assertNotIn('never-existed', json.dumps(missing))

    def test_hypothetical_withdrawal_preserves_base_records_and_results(self):
        self.seed()
        base = evaluate_task(self.store, task(selected=['read', 'connect']))
        before = deepcopy(self.store.get('read'))
        request = task(mode='hypothetical', operation_id='branch-eval', selected=['read', 'connect'],
                       branch={'id': 'withdraw-read', 'base_head': self.store.head, 'withdraw': ['read'], 'assume': []})
        result = evaluate_task(self.store, request)
        self.assertEqual(result['answer'], 'no-witness')
        self.assertTrue(result['hypothetical'])
        self.assertEqual(self.store.get('read'), before)
        self.assertEqual(self.store.get('use:witness-op')['data'], base)
        branch = self.store.get('branch:withdraw-read')
        self.assertEqual(branch['data']['delta'], [{'op': 'withdraw', 'id': 'read', 'revision': 'read-v1'}])

    def test_hypothetical_assumption_is_declared_not_promoted(self):
        self.seed()
        src = self.store.get('read-source')
        original = evidence('candidate', 'Read', 'P42', source='read-source', status='candidate')
        original = record('assertion', 'candidate', original['data'], refs=[src['revision']], revision='candidate-v1')
        self.store.commit('candidate', [original], expected_head=self.store.head)
        request = task(mode='hypothetical', operation_id='assume', selected=['connect'],
                       branch={'id': 'assume-read', 'base_head': self.store.head, 'withdraw': [], 'assume': ['candidate']})
        result = evaluate_task(self.store, request)
        self.assertEqual(result['answer'], 'supported')
        self.assertEqual(result['assumptions'], ['candidate-v1'])
        self.assertEqual(self.store.get('candidate'), original)

    def test_revocation_hides_prior_use_and_recomputation_cannot_use_it(self):
        self.seed()
        evaluate_task(self.store, task(selected=['read', 'connect']), principal='reader')
        policy = record('policy', 'revoke-read', {'target': 'read-source', 'denied': ['reader']})
        self.store.commit('revoke', [policy], expected_head=self.store.head)
        with self.assertRaises(KeyError): self.store.get('use:witness-op', principal='reader')
        result = evaluate_task(self.store, task(operation_id='after-revoke', selected=['read', 'connect']), principal='reader')
        self.assertEqual(result['qualification'], 'unsupported')

    def test_assertion_explicit_source_revision_wins_over_reference_order(self):
        self.seed()
        src = self.store.get('read-source')
        changed = record('source', src['id'], dict(src['data'], lineage='second-origin'),
                         parents=[src['revision']], access=src['access'], revision='source-second')
        old = self.store.get('read')
        pinned = record('assertion', old['id'], dict(old['data'], source_revision=changed['revision']),
                        parents=[old['revision']], refs=[src['revision'], changed['revision']],
                        access=old['access'], revision='read-v2')
        receipt = self.store.commit('new-source', [changed, pinned], expected_head=self.store.head)
        self.assertEqual(receipt['status'], 'accepted')
        result = evaluate_task(self.store, task(operation_id='pinned', selected=['read', 'connect']))
        self.assertEqual(result['origin_map']['read-v2'], 'second-origin')


if __name__ == '__main__': unittest.main()
