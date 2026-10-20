"""Behavioral contract for the bounded checked-use adapter (no model calls)."""
import json
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research_swss.kernel_adapter import Boundary, evaluate
from research_swss.dependencies import impact


def evidence(identifier, predicate, process, *, source=None, status='source_statement', qualifiers=None):
    return {'type': 'assertion', 'id': identifier, 'revision': identifier + '-v1',
            'refs': [], 'access': ['owner'], 'data': {'text': identifier, 'role': 'fixture',
            'status': status, 'source_id': source or identifier + '-source', 'anchor': 'fixture',
            'native': {'subject': 'fixture', 'predicate': predicate,
                       'value': {'process': process}, 'valid_time': [0, 200],
                       **({'qualifiers': qualifiers} if qualifiers else {})}}}


def task(answer='same', **changes):
    return {'id': 'witness', 'operation_id': 'witness-op', 'mode': 'checked',
            'profile': 'research-swss-app/0.1-m1', 'evaluation_time': 100,
            'query': {'op': 'shared_witness', 'answer': answer, 'predicates': ['Read', 'Connect'],
                      'witness_key': 'process', 'transmission_predicate': 'ContentObservedAt'}, **changes}


class KernelBehavior(unittest.TestCase):
    def test_independent_ancestry_oracle(self):
        fixture = json.loads((Path(__file__).parents[1] / 'fixtures/witness/oracle.json').read_text())
        for case in fixture['cases']:
            facts = [evidence('read', 'Read', 'P42'),
                     evidence('connect', 'Connect', 'P42' if case['input']['sameProcess'] else 'P43')]
            if case['input']['transfer']:
                facts.append(evidence('transfer', 'ContentObservedAt', 'P42'))
            if not case['input']['trusted']:
                for fact in facts:
                    fact['data']['native']['qualifiers'] = {'trust': 'untrusted'}
            result = evaluate(task(case['input']['query']), facts)
            self.assertEqual(result['answer'], case['reference'], case['input'])
            self.assertEqual(result['qualification'], 'exact')

    def test_bad_identity_keys_rejected_before_native_call(self):
        for value in ({}, {'process': None}, {'process': True}, {'process': 42},
                      {'process': []}, {'process': ''}):
            fact = evidence('read', 'Read', 'P42')
            fact['data']['native']['value'] = value
            with patch('research_swss.kernel_adapter.Compiler.compile') as compile:
                with self.assertRaises(Boundary):
                    evaluate(task(), [fact, evidence('connect', 'Connect', 'P42')])
                compile.assert_not_called()

    def test_unsupported_operations_mappings_absence_and_substitution(self):
        for query in ({'op': 'absence'}, {'op': 'substitution'},
                      {'op': 'shared_witness', 'mapping': 'equivalence'},
                      {'op': 'rules', 'rules': [{'id': 'a', 'op': 'python'}], 'outputs': ['a']}):
            with patch('research_swss.kernel_adapter.Compiler.compile') as compile:
                with self.assertRaises(Boundary): evaluate(task(query=query), [])
                compile.assert_not_called()

    def test_cycles_refused(self):
        query = {'op': 'rules', 'rules': [{'id': 'a', 'op': 'copy', 'inputs': ['b']},
                                       {'id': 'b', 'op': 'copy', 'inputs': ['a']}], 'outputs': ['b']}
        with self.assertRaises(Boundary): evaluate(task(query=query), [])

    def test_candidate_stays_candidate_and_cannot_supply_checked_warrant(self):
        facts = [evidence('read', 'Read', 'P42', status='candidate'), evidence('connect', 'Connect', 'P42')]
        saved = deepcopy(facts)
        result = evaluate(task(), facts)
        self.assertEqual(result['answer'], 'unknown')
        self.assertEqual(result['qualification'], 'incomplete')
        self.assertEqual(facts, saved)

    def test_all_of_alternatives_survive_independent_withdrawal(self):
        facts = [evidence('read1', 'Read', 'P42'), evidence('read2', 'Read', 'P42'),
                 evidence('connect', 'Connect', 'P42')]
        result = evaluate(task(), facts)
        envs = result['results']['same']['support_environments']
        self.assertEqual({frozenset(e['assertions']) for e in envs},
                         {frozenset(['read1-v1', 'connect-v1']), frozenset(['read2-v1', 'connect-v1'])})
        self.assertEqual(evaluate(task(), facts[1:])['answer'], 'supported')
        self.assertEqual(evaluate(task(), facts[:2])['answer'], 'no-witness')

    def test_common_origin_is_retained_and_not_counted_as_corroboration(self):
        facts = [evidence('read1', 'Read', 'P42', source='origin'),
                 evidence('read2', 'Read', 'P42', source='mirror'), evidence('connect', 'Connect', 'P42', source='origin')]
        result = evaluate(task(), facts, origins={'origin': 'origin', 'mirror': 'origin'})
        self.assertEqual(result['independent_origin_count'], 1)
        self.assertEqual(result['origin_map']['read2-v1'], 'origin')

    def test_dimension_best_does_not_invent_complete_support_environment(self):
        facts = [evidence('a', 'Read', 'P42', qualifiers={'observability': 'not-observable'}),
                 evidence('b', 'Read', 'P42', qualifiers={'conflict': 'contested'}),
                 evidence('c', 'Connect', 'P42')]
        result = evaluate(task(), facts)
        self.assertEqual(result['answer'], 'unknown')
        row = result['results']['same']
        self.assertEqual(row['dimensions']['observability'], 'observable')
        self.assertEqual(row['dimensions']['conflict'], 'clear')
        self.assertFalse(row['established'])

    def test_clean_incremental_agreement(self):
        facts = [evidence('read', 'Read', 'P42'), evidence('connect', 'Connect', 'P42')]
        result = evaluate(task(), facts)
        self.assertTrue(result['native_clean_incremental_agreement'])

    def test_native_join_preflight_and_valid_conjunction(self):
        query = {'op': 'rules', 'rules': [
            {'id': 'r', 'op': 'query', 'subject': 'fixture', 'predicate': 'Read'},
            {'id': 'c', 'op': 'query', 'subject': 'fixture', 'predicate': 'Connect'},
            {'id': 'same', 'op': 'all', 'inputs': ['r', 'c'],
             'joins': [{'left': 0, 'left_field': 'process', 'right': 1, 'right_field': 'process'}]}],
            'outputs': ['same']}
        self.assertEqual(evaluate(task(query=query), [evidence('read', 'Read', 'P42'), evidence('connect', 'Connect', 'P42')])['answer'], 'supported')
        self.assertEqual(evaluate(task(query=query), [evidence('read', 'Read', 'P42'), evidence('connect', 'Connect', 'P43')])['answer'], 'unknown')
        for value in ({}, {'process': None}, {'process': True}, {'process': 1}):
            malformed = evidence('read', 'Read', 'P42'); malformed['data']['native']['value'] = value
            with patch('research_swss.kernel_adapter.Compiler.compile') as compile:
                with self.assertRaises(Boundary): evaluate(task(query=query), [malformed, evidence('connect', 'Connect', 'P42')])
                compile.assert_not_called()
        with self.assertRaises(Boundary):
            evaluate(task(query=query), [evidence('r1', 'Read', 'P42'), evidence('r2', 'Read', 'P43'), evidence('c', 'Connect', 'P42')])

    def test_bindings_exclude_other_witness_with_unusable_support(self):
        facts = [evidence('r1', 'Read', 'P42'), evidence('c1', 'Connect', 'P42'),
                 evidence('r2', 'Read', 'P43', qualifiers={'trust': 'untrusted'}),
                 evidence('c2', 'Connect', 'P43')]
        self.assertEqual(evaluate(task(), facts)['bindings'], ['P42'])

    def test_support_time_is_explicit_and_expiry_cannot_establish_result(self):
        facts = [evidence('r', 'Read', 'P42'), evidence('c', 'Connect', 'P42')]
        self.assertEqual(evaluate(task(evaluation_time=200), facts)['answer'], 'unknown')
        for time in (None, True, '100'):
            with self.assertRaises(Boundary): evaluate(task(evaluation_time=time), facts)

    def test_direct_transmission_has_its_own_binding_not_a_process_join(self):
        transfer = evidence('transmission', 'ContentObservedAt', 'P42')
        transfer['data']['native']['value'] = {'content': 'F7', 'endpoint': 'E9'}
        result = evaluate(task('transfer'), [transfer])
        self.assertEqual(result['answer'], 'supported')
        self.assertEqual(result['bindings'], [])
        bad_query = {'op': 'shared_witness', 'transmission_predicate': 'Read'}
        with self.assertRaises(Boundary): evaluate(task(query=bad_query), [evidence('read', 'Read', 'P42')])


class ImpactBehavior(unittest.TestCase):
    def test_new_match_condition_and_unchanged_neighbor(self):
        uses = {'negative': [{'type': 'query_condition', 'subject': 'fixture', 'predicate': 'Read',
                              'scope': 'authorized-selected-inputs'}],
                'neighbor': [{'type': 'uses_assertion_version', 'revision': 'unrelated-v1'}]}
        result = impact(uses, [{'type': 'new_assertion', 'subject': 'fixture', 'predicate': 'Read'}])
        self.assertEqual(result['negative']['status'], 'recompute')
        self.assertEqual(result['neighbor']['status'], 'retain')

    def test_unknown_change_stale_and_member_is_not_support(self):
        uses = {'x': [{'type': 'member_of', 'id': 'concept'}]}
        self.assertEqual(impact(uses, [{'type': 'withdraw', 'revision': 'concept'}])['x']['status'], 'retain')
        self.assertEqual(impact(uses, [{'type': 'unknown'}])['x']['status'], 'stale')
        self.assertEqual(impact(uses, [{'type': 'new_assertion'}])['x']['status'], 'stale')


if __name__ == '__main__': unittest.main()
