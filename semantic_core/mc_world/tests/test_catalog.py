"""Selector discovery binds arbitrary admitted names to actual native state."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from mc_world.broker import WorldBroker, _public_error
from mc_world.decision import DecisionError
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession


def source(identifier, available=0):
    return {'id': identifier, 'content': 'Inspection supports the recorded scoped condition.',
            'available_at': available, 'source_system': 'issuer-73'}


def claim(identifier='c1', value=None, revision=1, start=0, end=30, **extra):
    return {'id': identifier, 'subject': 'entity-92', 'predicate': 'arbitrary_operational_property',
            'scope': 'issuer-specific/work-scope', 'value': {'delivery': {'accepted': True}} if value is None else value,
            'revision': revision, 'valid_time': [start, end],
            'quote': source('unused')['content'], **extra}


def extraction(identifier, claims):
    return {'schema_version': 'mc-extraction/1', 'source_id': identifier,
            'claims': claims, 'aliases': []}


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def session(self, outputs):
        return WorldSession(self.root / 'world', ScriptedExtractor(outputs))

    def call(self, broker, name, args=None):
        response = broker.dispatch(name, args or {})
        self.assertTrue(response['ok'], response)
        return response['result']

    def test_discovered_arbitrary_selector_populates_actual_native_evidence(self):
        world = self.session({'s1': extraction('s1', [claim()])})
        world.advance([source('s1')], evaluation_time=0, checkpoint='C0')
        entry = world.catalog()['entries'][0]
        self.assertEqual(entry['selector']['value_path'], 'delivery.accepted')
        self.assertIs(entry['value'], True)
        self.assertEqual(entry['source_id'], 's1')
        queried = world.ensure_queries([dict(entry['selector'], id='discovered')], evaluation_time=0)
        row = queried['world']['assessments']['shared:discovered']
        self.assertEqual(row['value'], [True])
        self.assertTrue(row['support_environments'])
        self.assertIn(entry['assertion_id'], row['receipt']['atomic_assertion_ids'])
        self.assertEqual(row['dimensions']['validation'], 'provisional')

    def test_corrections_and_expiry_remain_native_qualifications(self):
        first = claim(value=True)
        second = claim(value=False, revision=2, start=5, end=10,
                       correction_of={'source_id': 's1', 'claim_id': 'c1'})
        world = self.session({'s1': extraction('s1', [first]), 's2': extraction('s2', [second])})
        world.advance([source('s1')], evaluation_time=0, checkpoint='C0')
        selector = world.catalog()['entries'][0]['selector']
        self.assertNotIn('value_path', selector)
        world.ensure_queries([dict(selector, id='discovered')], evaluation_time=0)
        corrected = world.advance([source('s2', 5)], evaluation_time=5, checkpoint='C5')
        self.assertEqual(corrected['world']['assessments']['shared:discovered']['value'], [False])
        self.assertEqual(world.catalog(source_id='s2')['entries'][0]['correction_of']['source_id'], 's1')
        expired = world.advance([], evaluation_time=10, checkpoint='C10')
        self.assertEqual(expired['world']['assessments']['shared:discovered']['dimensions']['freshness'], 'stale')
        self.assertEqual(world.catalog(source_id='s2')['entries'][0]['interval_status'], 'expired')
        self.assertEqual(world.catalog()['total'], 2)  # older admission is not silently erased

    def test_all_scalar_paths_paginate_without_mutating_world(self):
        world = self.session({'s1': extraction('s1', [claim(value={f'field-{i:03}': i for i in range(61)})])})
        before = world.advance([source('s1')], evaluation_time=0, checkpoint='C0')
        audit_before = world.audit()
        offset, entries = 0, []
        while offset is not None:
            page = world.catalog(offset=offset, limit=25)
            entries.extend(page['entries'])
            offset = page['next_offset']
        self.assertEqual(len(entries), 61)
        self.assertEqual(len({entry['entry_id'] for entry in entries}), 61)
        self.assertEqual([entry['value'] for entry in entries], list(range(61)))
        self.assertEqual(world.current(), before)
        self.assertEqual(world.audit(), audit_before)
        self.assertEqual(world.catalog(predicate='not-present')['entries'], [])

    def test_catalog_excludes_failed_uningested_and_future_sources_and_control(self):
        bad = claim(quote='This quote is absent.')
        outputs = {sid: extraction(sid, [bad if sid == 'bad' else claim()])
                   for sid in ('accepted', 'bad', 'unread', 'future')}
        sources = [source(sid, 10 if sid == 'future' else 0) for sid in outputs]
        broker = WorldBroker(self.root / 'mc', sources, arm='mc', extractor=ScriptedExtractor(outputs))
        broker.release(0)
        self.assertEqual(self.call(broker, 'catalog')['entries'], [])
        self.call(broker, 'ingest', {'source_ids': ['accepted']})
        self.assertFalse(broker.dispatch('ingest', {'source_ids': ['bad']})['ok'])
        self.assertFalse(broker.dispatch('ingest', {'source_ids': ['future']})['ok'])
        entries = self.call(broker, 'catalog')['entries']
        self.assertEqual({entry['source_id'] for entry in entries}, {'accepted'})
        for sid in ('bad', 'future', 'unread', 'missing'):
            self.assertEqual(self.call(broker, 'catalog', {'source_id': sid})['entries'], [])
        control = WorldBroker(self.root / 'control', sources, arm='control')
        control.release(0)
        self.assertFalse(control.dispatch('catalog', {})['ok'])
        self.assertFalse(control.dispatch('inspect', {'assessment_id': 'shared:discovered'})['ok'])
        self.assertNotIn('catalog', {tool['name'] for tool in control.tool_definitions()})

    def test_unsupported_shapes_are_not_advertised_as_scalar_paths(self):
        world = self.session({'s1': extraction('s1', [claim(value={'literal.dot': False, 'list': [True],
                                                                  'usable': {'leaf': 0}})])})
        world.advance([source('s1')], evaluation_time=0, checkpoint='C0')
        entries = world.catalog()['entries']
        self.assertEqual(len(entries), 3)
        queryable = [entry for entry in entries if entry['queryable_scalar']]
        self.assertEqual([entry['selector']['value_path'] for entry in queryable], ['usable.leaf'])
        self.assertTrue(all('limitation' in entry for entry in entries if not entry['queryable_scalar']))

    def test_long_values_and_pages_have_explicit_bounded_previews(self):
        claims = [claim(identifier=str(i), value='x' * 5000) for i in range(25)]
        world = self.session({'s1': extraction('s1', claims)})
        world.advance([source('s1')], evaluation_time=0, checkpoint='C0')
        page = world.catalog(limit=25)
        self.assertLess(len(json.dumps(page).encode('utf-8')), 64 * 1024)
        self.assertIsNotNone(page['next_offset'])
        for entry in page['entries']:
            self.assertTrue(entry['value_truncated'])
            self.assertNotIn('value', entry)
            self.assertEqual(entry['value_characters'], 5000)

    def test_catalog_schema_and_invalid_arguments_fail_without_host_details(self):
        broker = WorldBroker(self.root / 'mc', [], arm='mc', extractor=ScriptedExtractor({}))
        broker.release(0)
        schema = next(tool['inputSchema'] for tool in broker.tool_definitions() if tool['name'] == 'catalog')
        self.assertEqual(schema['required'], [])
        for args in ({'offset': -1}, {'offset': True}, {'limit': 26}, {'limit': 0},
                     {'source_id': None}, {'scope': ''}, {'evaluation_time': 100}):
            self.assertFalse(broker.dispatch('catalog', args)['ok'], args)

    def test_inspect_returns_exact_one_assessment_and_receipt_without_compiling(self):
        broker = WorldBroker(self.root / 'mc', [source('s1')], arm='mc',
                             extractor=ScriptedExtractor({'s1': extraction('s1', [claim()])}))
        broker.release(0)
        self.call(broker, 'ingest', {'source_ids': ['s1']})
        entry = self.call(broker, 'catalog')['entries'][0]
        current = self.call(broker, 'query', {'queries': [dict(entry['selector'], id='actual'),
                                                          dict(entry['selector'], id='another')]})
        before = deepcopy(broker.audit()['world'])
        inspected = self.call(broker, 'inspect', {'assessment_id': 'shared:actual'})
        self.assertEqual(inspected['snapshot_id'], current['snapshot_id'])
        self.assertEqual(inspected['assessment'], current['world']['assessments']['shared:actual'])
        self.assertEqual(inspected['query'], dict(entry['selector'], id='actual'))
        self.assertNotIn('shared:another', json.dumps(inspected))
        self.assertEqual(broker.audit()['world'], before)
        self.assertFalse(broker.dispatch('inspect', {'assessment_id': 'shared:missing'})['ok'])

    def test_only_whitelisted_workflow_errors_are_actionable(self):
        error = DecisionError('reassess inherited rule against current state before replacement')
        self.assertIn('after your final ingest/query', _public_error(error))
        self.assertNotIn('secret', _public_error(DecisionError('secret host path')))
        self.assertNotIn('secret', _public_error(OSError('secret host path')))

    def test_current_before_ingestion_explains_next_step_without_creating_state(self):
        broker = WorldBroker(self.root / 'mc', [], arm='mc', extractor=ScriptedExtractor({}))
        broker.release(0)
        response = broker.dispatch('current', {})
        self.assertFalse(response['ok'])
        self.assertIn('ingest released sources or register a query first', response['error']['message'])
        self.assertEqual(self.call(broker, 'catalog')['entries'], [])
        self.assertEqual(broker.audit()['world']['executions'], [])

    def test_rule_branch_wording_hint_keeps_exact_commitment_gate(self):
        broker = WorldBroker(self.root / 'mc', [source('s1')], arm='mc',
                             extractor=ScriptedExtractor({'s1': extraction('s1', [claim(value=True)])}))
        broker.release(0)
        self.call(broker, 'ingest', {'source_ids': ['s1']})
        selector = self.call(broker, 'catalog')['entries'][0]['selector']
        self.call(broker, 'query', {'queries': [dict(selector, id='ready')]})
        value = {'commitment': {'recommendation_id': 'r1', 'action': 'prepare', 'status': 'ready',
                 'scope': {'target': 'entity-92'}, 'key_basis_refs': ['s1']},
                 'decisive_conditions': [{'id': 'ready', 'assessment_id': 'shared:ready', 'equals': True}],
                 'decision_rule': {'version': 'mc-decision-rule/1', 'when': {'condition': 'ready', 'requires': 'true'},
                                   'then': {'action': 'prepare', 'status': 'ready'},
                                   'otherwise': {'action': 'wait', 'status': 'unknown'}}}
        for key in ('action', 'status'):
            wrong = deepcopy(value)
            wrong['commitment'][key] += ' with equivalent wording'
            response = broker.dispatch('commit', wrong)
            self.assertFalse(response['ok'])
            self.assertIn('Copy that branch\'s action and status verbatim', response['error']['message'])
        self.assertIn('commitment_id', self.call(broker, 'commit', value))


if __name__ == '__main__':
    unittest.main()
