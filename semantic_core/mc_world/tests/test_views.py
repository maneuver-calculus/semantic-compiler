"""Focused v023 semantic fidelity tests, without any model calls."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / 'semantic_core/mc_world').is_dir())
from mc_world import views
from mc_world.tests.test_decision import NativeWorld, commitment, conditions, decision_rule
from mc_world.decision import DecisionAdapter


def dimensions(row, defaults):
    return dict(defaults, **row.get('dimensions', {}))


def support(row, defaults, assertion_table):
    qualifiers = dimensions(row, defaults)
    atom_ids = [assertion_table[ref] for ref in row['assertion_refs']]
    if 'support' not in row:
        return [{'dimensions': qualifiers, 'assertions': atom_ids, 'valid_time': row['valid_intervals'][0]}]
    restored = []
    for item in row['support']:
        dims = dict(qualifiers, **item.get('dimension_overrides', {}))
        for key in item.get('dimension_absences', []):
            dims.pop(key, None)
        restored.append({'dimensions': dims, 'assertions': [assertion_table[ref] for ref in item.get('assertion_refs', row['assertion_refs'])],
                         'valid_time': item['valid_time']})
    return restored


class CompactViewTests(unittest.TestCase):
    def assert_row(self, before, after, defaults, assertions):
        for key in ('value', 'established', 'valid_intervals'):
            self.assertEqual(before[key], after[key])
        self.assertEqual(before['dimensions'], dimensions(after, defaults))
        self.assertEqual(before['receipt']['atomic_assertion_ids'], [assertions[ref] for ref in after['assertion_refs']])
        self.assertEqual([{key: row[key] for key in ('dimensions', 'assertions', 'valid_time')}
                          for row in before['support_environments']], support(after, defaults, assertions))
        for key in ('negative_selectors', 'premise_receipts'):
            self.assertEqual(before['receipt'].get(key, []), after.get(key, []))

    def test_native_true_false_unknown_stale_contested_qualifications_round_trip(self):
        for state in ('true', 'false', 'unknown', 'stale', 'contested'):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as directory:
                world = NativeWorld(directory)
                if state != 'unknown':
                    world.add('blocked', state == 'true', end=5 if state == 'stale' else None,
                              qualifiers={'validation': 'provisional', 'trust': 'unreported'})
                if state == 'contested':
                    world.add('blocked', True, domain='other-source', qualifiers={'trust': 'trusted'})
                raw = {'ok': True, 'result': world.current()}
                original = deepcopy(raw)
                result = views.participant_view('current', raw)['result']
                self.assertEqual(original, raw)
                for identity, row in raw['result']['world']['assessments'].items():
                    self.assert_row(row, result['world']['assessments'][identity],
                                    result['world']['qualification_defaults'], result['world']['assertions'])
                self.assertEqual(raw['result']['snapshot_id'], result['snapshot_id'])
                self.assertEqual(raw['result']['world']['completeness'], result['world']['completeness'])

    def test_alias_ambiguity_findings_and_negative_selectors_remain_visible(self):
        with tempfile.TemporaryDirectory() as directory:
            world = NativeWorld(directory)
            raw = {'ok': True, 'result': world.current()}
            raw['result']['queries'] = [{'id': 'blocked', 'subject': 'ambiguous', 'predicate': 'blocked', 'scope': 'scope'}]
            raw['result']['query_resolution'] = {'blocked': {'status': 'ambiguous', 'targets': ['one', 'two'], 'alias_assertion_ids': ['alias-1', 'alias-2']}}
            row = raw['result']['world']['assessments']['shared:blocked']
            row['findings'] = [{'kind': 'unresolved_identity', 'text': 'two targets'}]
            row['annotations'] = {'material': True}
            row['receipt']['negative_selectors'] = [{'subject': 'ambiguous', 'predicate': 'blocked'}]
            after = views.participant_view('query', raw)['result']
            self.assertEqual(raw['result']['query_resolution'], after['query_resolution'])
            self.assertEqual(['blocked'], after['query_ids'])
            summary = after['world']['assessments']['shared:blocked']
            for key in ('findings', 'annotations'):
                self.assertEqual(row[key], summary[key])
            self.assertEqual(row['receipt']['negative_selectors'], summary['negative_selectors'])

    def test_decision_recovers_declared_conditions_and_actual_binding_semantics(self):
        with tempfile.TemporaryDirectory() as directory:
            world = NativeWorld(directory)
            world.add('ready', True)
            world.add('blocked', False)
            adapter = DecisionAdapter(Path(directory) / 'decision', world.current, world.snapshot)
            adapter.commit_mc(commitment(), decision_rule(), conditions(), checkpoint='before')
            world.add('blocked', True)
            raw = {'ok': True, 'result': adapter.reassess('recommendation', checkpoint='after')}
            original = deepcopy(raw)
            result = views.participant_view('reassess', raw)['result']
            self.assertEqual(original, raw)
            before, after = raw['result']['extension'], result['extension']
            recovered = [{'id': key, 'assessment_id': row['assessment_id'], 'equals': row['equals']}
                         for key, row in after['condition_state_bindings'].items()]
            self.assertEqual(before['decisive_conditions'], recovered)
            self.assertEqual(before['decision_rule'], after['decision_rule'])
            self.assertEqual(before['state_snapshot'], after['state_snapshot'])
            for key, row in before['condition_state_bindings'].items():
                projected = after['condition_state_bindings'][key]
                self.assertEqual(row['state'], projected['state'])
                self.assert_row(row['assessment'], projected, after['qualification_defaults'], after['assertions'])
            for key, value in result['rule_evaluation'].items():
                self.assertEqual(before['rule_evaluation'][key], value)
            for key in ('changed_conditions', 'unchanged_blockers', 'result_changed', 'commitment_id', 'reassessment_id'):
                self.assertEqual(raw['result'][key], result[key])

    def test_catalog_grouping_recovers_exact_scalar_selectors_and_unsupported_shapes(self):
        base = {'source_id': 's', 'claim_id': 'c', 'assertion_id': 'native-atom', 'revision': 1,
                'valid_time': [0, 10], 'qualification': {'validation': 'provisional', 'trust': 'unreported'},
                'quote': 'Exact raw source quotation.', 'quote_truncated': False, 'source_digest': 'largehash',
                'selector': {'subject': 'arbitrary', 'predicate': 'generated', 'scope': 'specific'}}
        entries = [dict(base, selector=dict(base['selector'], value_path='nested.allowed'), value=False, queryable_scalar=True),
                   dict(base, selector=dict(base['selector'], value_path='nested.level'), value=0, queryable_scalar=True),
                   dict(base, value_kind='list', value_location=['array'], queryable_scalar=False, limitation='unsupported')]
        raw = {'ok': True, 'result': {'entries': entries, 'offset': 0, 'next_offset': 3, 'total': 5}}
        result = views.participant_view('catalog', raw)['result']
        self.assertEqual(1, len(result['claims']))
        self.assertEqual((0, 3, 5), (result['offset'], result['next_offset'], result['total_scalar_entries']))
        claim = result['claims'][0]
        for original, field in zip(entries, claim['fields']):
            selector = dict(claim['selector'])
            if 'value_path' in field:
                selector['value_path'] = field['value_path']
            self.assertEqual(original['selector'], selector)
            self.assertEqual(original['queryable_scalar'], field.get('queryable_scalar', result['queryable_scalar_default']))
            if 'value' in original:
                self.assertEqual(original['value'], field['value'])
        self.assertTrue(result['quote_available_via_read'])
        self.assertEqual('s', claim['source_id'])

    def test_inspect_shared_calls_and_failures_remain_exact(self):
        for name in ('inspect', 'read', 'write_note', 'search'):
            value = {'ok': True, 'result': {'assessment': {'receipt': {'id': 'full'}, 'dimensions': {'freshness': 'stale'}}}}
            self.assertEqual(value, views.participant_view(name, value))
        error = {'ok': False, 'error': {'message': 'retained error'}}
        self.assertEqual(error, views.participant_view('current', error))

    def test_actual_full01_reduction_and_every_native_assessment_round_trip(self):
        root = ROOT / 'docs/yardstick/v022/runs/full-01/e1-a/mc'
        if not (root / 'broker-audit.json').exists():
            self.skipTest('engineering capture not installed')
        audit = json.loads((root / 'broker-audit.json').read_text(encoding='utf-8'))
        calls = json.loads((root / 'calls.json').read_text(encoding='utf-8'))
        by_id = {event['data']['response']['call_id']: event['data']['response']
                 for event in audit['events'] if event['kind'] == 'completed'}
        old = new = 0
        for call in calls:
            if call['tool'] not in {'query', 'current', 'catalog', 'ingest', 'commit', 'reassess'} or not call['response']['ok']:
                continue
            raw = by_id[call['response']['call_id']]
            projected = views.participant_view(call['tool'], raw)
            old += call['response_utf8_bytes']
            new += len(json.dumps(projected, ensure_ascii=False).encode('utf-8'))
            if call['tool'] in {'query', 'current', 'ingest'}:
                world = projected['result']['world']
                for key, row in raw['result']['world']['assessments'].items():
                    self.assert_row(row, world['assessments'][key], world['qualification_defaults'], world['assertions'])
        self.assertLess(new, old * 0.26)


if __name__ == '__main__':
    unittest.main()
