"""Engineering contract/continuity checks; scripted outputs are not model results."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import mc_world.pipeline as pipeline
from mc_world.runtime import extraction_prompt


TEST_FILE = Path(__file__).resolve()
REPO = next(parent for parent in TEST_FILE.parents if (parent / 'docs/yardstick/v024/probe_identity.py').is_file())
PROBE_ROOT = REPO / 'docs/yardstick/v024'
EXTRACTION_FILE = TEST_FILE.with_name('extraction.py')
if not EXTRACTION_FILE.is_file():
    EXTRACTION_FILE = TEST_FILE.parent.parent / 'extraction.py'
spec = importlib.util.spec_from_file_location('candidate_identity_extraction', EXTRACTION_FILE)
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)
probe_spec = importlib.util.spec_from_file_location('candidate_identity_probe', PROBE_ROOT / 'probe_identity.py')
probe = importlib.util.module_from_spec(probe_spec)
probe_spec.loader.exec_module(probe)


def raw(sid, text, revision_time=0, system='role-issuer'):
    return {'id': sid, 'content': text, 'available_at': revision_time, 'source_system': system}


def claim(sid, value, revision, text, *, subject='subject-7', scope='resource-Q/read-role', start=0, correction=None):
    c = {'id': sid, 'subject': subject, 'predicate': 'role_grant', 'scope': scope, 'value': value,
         'revision': revision, 'valid_time': [start, 30], 'quote': text}
    if correction:
        c['correction_of'] = correction
    return c


class RecordingExtractor:
    provider_info = {'kind': 'scripted_test_double', 'name': 'identity-contract-test', 'version': '1'}

    def __init__(self, claims):
        self.claims, self.requests = claims, []

    def extract(self, source, *, contract):
        self.requests.append((deepcopy(source), deepcopy(contract)))
        return {'schema_version': 'mc-extraction/1', 'source_id': source['id'],
                'claims': deepcopy(self.claims[source['id']]), 'aliases': []}


class IdentityContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        patcher = patch.object(pipeline, 'EXTRACTION_CONTRACT', candidate.EXTRACTION_CONTRACT)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.original = raw('record-1', 'Subject 7 has active read permission on Q.')
        self.renewal = raw('record-2', 'The same active read permission on Q is recertified unchanged.', 5)
        self.value = {'active': True, 'permission': 'read-preview'}

    def provider(self, second=None):
        return RecordingExtractor({'record-1': [claim('grant', self.value, 1, self.original['content'])],
            'record-2': [second or claim('renewal', self.value, 2, self.renewal['content'], start=5,
                correction={'source_id': 'record-1', 'claim_id': 'grant'})]})

    def world(self, provider):
        world = pipeline.WorldSession(self.directory, provider)
        world.advance([self.original], evaluation_time=0, checkpoint='initial')
        return world

    def test_candidate_contract_and_prior_registry_reach_actual_extractor_prompt(self):
        provider = self.provider()
        world = self.world(provider)
        world.advance([self.renewal], evaluation_time=5, checkpoint='renewed')
        source, contract = provider.requests[1]
        self.assertEqual(contract['schema_version'], 'mc-extraction/1')
        self.assertEqual(contract['prior_admissions'][0]['claims'][0]['value'], self.value)
        self.assertEqual(contract['prior_admissions'][0]['claims'][0]['scope'], 'resource-Q/read-role')
        prompt = extraction_prompt(source, contract)
        self.assertIn('naming and representation registry, not independent evidence', prompt)
        self.assertIn('Never copy an old truth', prompt)
        self.assertIn('Do not create a new selector', prompt)
        self.assertIn(self.renewal['content'], prompt)
        self.assertEqual(candidate.validate_extraction(provider.extract(self.renewal, contract=contract), self.renewal)['schema_version'], 'mc-extraction/1')

    def test_original_queries_move_to_new_receipt_without_manual_replacement(self):
        world = self.world(self.provider())
        queries = [dict(subject='subject-7', predicate='role_grant', scope='resource-Q/read-role',
                        value_path=field, id=field) for field in ('active', 'permission')]
        before = world.ensure_queries(queries, evaluation_time=0)
        after = world.advance([self.renewal], evaluation_time=5, checkpoint='renewed')
        self.assertEqual(before['queries'], after['queries'])
        for name in ('active', 'permission'):
            a, b = (env['world']['assessments']['shared:' + name] for env in (before, after))
            self.assertEqual(a['value'], b['value'])
            self.assertTrue(b['receipt']['atomic_assertion_ids'])
            self.assertTrue(set(a['receipt']['atomic_assertion_ids']).isdisjoint(b['receipt']['atomic_assertion_ids']))

    def test_new_source_does_not_inherit_unsupported_old_value_fields(self):
        provider = self.provider(claim('renewal', {'active': True}, 2, self.renewal['content'], start=5,
            correction={'source_id': 'record-1', 'claim_id': 'grant'}))
        world = self.world(provider)
        world.ensure_queries([dict(id='permission', subject='subject-7', predicate='role_grant',
                                   scope='resource-Q/read-role', value_path='permission')], evaluation_time=0)
        after = world.advance([self.renewal], evaluation_time=5, checkpoint='partial-current-source')
        self.assertEqual(after['world']['assessments']['shared:permission']['value'], [])

    def test_correction_cannot_merge_different_resource_scope(self):
        provider = self.provider(claim('renewal', self.value, 2, self.renewal['content'], scope='resource-Z/read-role', start=5,
            correction={'source_id': 'record-1', 'claim_id': 'grant'}))
        world = self.world(provider)
        before = world.current()
        with self.assertRaisesRegex(ValueError, 'same entity/property/scope'):
            world.advance([self.renewal], evaluation_time=5, checkpoint='wrong-scope')
        self.assertEqual(world.current(), before)

    def test_correction_cannot_merge_independent_issuer_stream(self):
        provider = self.provider()
        world = self.world(provider)
        other = dict(self.renewal, source_system='independent-issuer')
        with self.assertRaisesRegex(ValueError, 'another source stream'):
            world.advance([other], evaluation_time=5, checkpoint='wrong-issuer')

    def test_prior_admission_does_not_satisfy_current_quote_requirement(self):
        provider = self.provider(claim('renewal', self.value, 2, self.original['content'], start=5))
        world = self.world(provider)
        with self.assertRaisesRegex(ValueError, 'quote does not occur'):
            world.advance([self.renewal], evaluation_time=5, checkpoint='unsupported-inheritance')

    def test_probe_selects_actual_permission_with_separate_method_field(self):
        import json
        saved = PROBE_ROOT / 'runs/identity-probe-01/initial-catalog.json'
        entries = json.loads(saved.read_text(encoding='utf-8'))
        active, permission = probe.select_primary_fields(entries)
        self.assertIs(active['value'], True)
        self.assertEqual(permission['value'], 'read-only entitlement-preview')
        self.assertNotIn('EV-12', permission['value'])
        self.assertEqual(active['assertion_id'], permission['assertion_id'])

    def test_probe_rejects_cross_assertion_and_other_source_pairing(self):
        entries = [{'queryable_scalar': True, 'selector': {'subject': 'P-204'},
                    'source_id': 'CV-ROLE-301', 'assertion_id': 'one',
                    'value_location': ['active'], 'value': True},
                   {'queryable_scalar': True, 'selector': {'subject': 'P-204'},
                    'source_id': 'CV-ROLE-301', 'assertion_id': 'two',
                    'value_location': ['permission'], 'value': 'read-only preview'}]
        with self.assertRaisesRegex(ValueError, 'PROBE_SELECTION_UNRESOLVED'):
            probe.select_primary_fields(entries)
        entries[1]['assertion_id'] = 'one'
        entries[1]['source_id'] = 'some-other-source'
        with self.assertRaisesRegex(ValueError, 'PROBE_SELECTION_UNRESOLVED'):
            probe.select_primary_fields(entries)

    def test_probe_accepts_permission_with_separate_access_and_method_fields(self):
        import json
        saved = PROBE_ROOT / 'runs/identity-probe-02/initial-catalog.json'
        entries = json.loads(saved.read_text(encoding='utf-8'))
        active, permission = probe.select_primary_fields(entries)
        self.assertIs(active['value'], True)
        self.assertEqual(permission['value'], 'entitlement-preview')
        self.assertEqual(active['assertion_id'], permission['assertion_id'])

    def test_replayed_first_model_capture_is_not_called_or_rebilled(self):
        class Delegate:
            provider_info = {'kind': 'scripted_test_double', 'name': 'recording-delegate', 'version': '1'}
            last_call = None
            calls = []

            def extract(self, source, *, contract):
                self.calls.append((deepcopy(source), deepcopy(contract)))
                self.last_call = {'status': 'FRESH_CAPTURE'}
                return {'source_id': source['id']}

        delegate = Delegate()
        first = {'schema_version': 'mc-extraction/1', 'source_id': self.original['id'], 'claims': [], 'aliases': []}
        wrapper = probe.ReplayFirstExtractor(delegate, self.original, first, {'original_tokens': 13382})
        self.assertEqual(wrapper.extract(self.original, contract={}), first)
        self.assertEqual(delegate.calls, [])
        self.assertEqual(wrapper.last_call['status'], 'REUSED_ACTUAL_MODEL_EXTRACTION')
        self.assertEqual(wrapper.last_call['usage_events'], [])
        self.assertEqual(wrapper.extract(self.renewal, contract={'marker': True}), {'source_id': self.renewal['id']})
        self.assertEqual(len(delegate.calls), 1)
        self.assertEqual(delegate.calls[0][1], {'marker': True})
        self.assertEqual(wrapper.last_call['status'], 'FRESH_CAPTURE')
        with self.assertRaisesRegex(ValueError, 'requested twice'):
            wrapper.extract(self.original, contract={})


if __name__ == '__main__':
    unittest.main()
