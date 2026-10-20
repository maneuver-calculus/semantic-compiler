"""Source §4.4 requiredness comes from explicit evidence, never seeded cores."""
import copy
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from rdflib import Graph, Namespace, RDF, URIRef

C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
E = Namespace('urn:required-set:test:')


def pattern(g, name, value='admin', operator='equals', role='actor'):
    p = E[name]
    for t in [(p, RDF.type, S.ConditionPattern), (p, S['pattern.variable'], E.access),
              (p, S['pattern.role'], E[role]), (p, S['pattern.operator'], S['operator.' + operator]),
              (p, S['pattern.required_value'], E[value])]:
        g.add(t)
    return p


def fixture(records=('a',)):
    g = Graph()
    for scope, members in [(E.population, [E[x] for x in records]), (E.library, [E.target])]:
        g.add((scope, RDF.type, C.Scope))
        g.add((scope, C['scope.kind'], C['scope.kind.completeness_claim']))
        for record in members:
            g.add((scope, C['scope.member'], record))
            g.add((record, RDF.type, M.Record))
    g.add((E.access, RDF.type, S.Variable))
    g.add((E.access, S['variable.order_kind'], S['order.kind.dominates']))
    for value in [E.admin, E.user, E.guest]:
        g.add((E.access, S['variable.admits_value'], value))
    g.add((E.admin, S['order.dominates'], E.user))
    g.add((E.user, S['order.dominates'], E.guest))
    for name in records:
        p = pattern(g, name + '_p')
        g.add((E[name], M['record.precondition_clause'], E[name + '_clause']))
        g.add((E[name + '_clause'], S['clause.pattern'], p))
        g.add((E[name], M['record.composes_primitive'], E.primitive))
    g.add((E.primitive, RDF.type, M.Primitive))
    return g


def test_input(record='a', element_kind='precondition', reached=False, suffix=''):
    return {'kind': 'perturbation_test', 'id': str(E['test_' + record + '_' + element_kind + suffix]),
            'record': str(E[record]), 'element_kind': element_kind,
            'element': str(E[record + '_clause'] if element_kind == 'precondition' else E.primitive),
            'alteration': {'mode': 'removed', 'replacement': None},
            'observation': {'postcondition_reached': reached, 'criterion': 'Declared postcondition observed'},
            'population_scope': str(E.population)}


def computation(mode='measured', suffix=''):
    return {'kind': 'core_computation', 'id': str(E['computation' + suffix]), 'mode': mode,
            'population_scope': str(E.population), 'library_scope': str(E.library),
            'library_revision': 'test-library/1'}


def bindings(*items):
    return [{'input': item, 'source_event': 'event:' + str(i)} for i, item in enumerate(items)]


class RequiredSetTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('mc_ontology.required_sets')
        except ModuleNotFoundError:
            self.fail('Required-set producer is missing')

    def produce(self, graph, *items):
        return self.module().produce(graph, bindings(*items), context='urn:test:context', evaluation_time=1)

    def test_measured_removal_produces_required_and_incidental_verdicts(self):
        g = fixture()
        before = set(g)
        out = self.produce(g, computation(), test_input(), test_input(element_kind='primitive', reached=True))
        row = out['results'][0]['required_sets'][0]
        self.assertTrue(row['complete'])
        self.assertEqual('measured', row['provenance'])
        self.assertEqual([], row['m'])
        verdicts = {v['element']: v for v in row['element_verdicts']}
        self.assertTrue(verdicts[str(E.a_clause)]['required'])
        self.assertFalse(verdicts[str(E.primitive)]['required'])
        self.assertEqual('measured', verdicts[str(E.primitive)]['path'])
        self.assertEqual(before, set(g))

    def test_missing_test_does_not_turn_carried_primitive_into_necessity(self):
        out = self.produce(fixture(), computation(), test_input())
        row = out['results'][0]['required_sets'][0]
        self.assertFalse(row['complete'])
        self.assertEqual([], row['m'])
        self.assertIn('required-test-missing', {q['code'] for q in out['qualifications']})

    def test_incomplete_receipt_is_rejected_before_measured_label(self):
        item = test_input()
        del item['observation']['criterion']
        with self.assertRaises(ValueError):
            self.module().validate_input(item)

    def test_measurement_population_must_include_tested_record(self):
        g = fixture()
        g.remove((E.population, C['scope.member'], E.a))
        g.add((E.population, C['scope.member'], E.target))
        with self.assertRaisesRegex(ValueError, 'population'):
            self.produce(g, computation(), test_input())

    def test_conflicting_measured_tests_are_unresolved_not_averaged(self):
        out = self.produce(fixture(), computation(), test_input(),
                           test_input(reached=True, suffix='conflict'), test_input(element_kind='primitive'))
        self.assertFalse(out['results'][0]['required_sets'][0]['complete'])
        self.assertIn('measured-verdict-conflict', {q['code'] for q in out['qualifications']})

    def test_measured_negative_recomputes_shared_estimate(self):
        g = fixture(('a', 'b', 'c'))
        out = self.produce(g, computation('estimated'), test_input(element_kind='primitive', reached=True))
        rows = out['results'][0]['required_sets']
        self.assertTrue(all(r['m'] == [] for r in rows))
        self.assertIn('measured-precedence-recomputed', {q['code'] for q in out['qualifications']})

    def test_semantically_equivalent_patterns_normalize_without_merging_roles(self):
        g = fixture(('a', 'b'))
        g.set((E.a_p, S['pattern.operator'], S['operator.dominates']))
        g.set((E.b_p, S['pattern.operator'], S['operator.dominates']))
        g.add((E.admin, S['order.dominates'], E.alias))
        g.add((E.alias, S['order.dominates'], E.admin))
        g.set((E.b_p, S['pattern.required_value'], E.alias))
        out = self.produce(g, computation('estimated'))
        sets = out['results'][0]['required_sets']
        self.assertEqual(sets[0]['P'], sets[1]['P'])
        g.set((E.b_p, S['pattern.role'], E.different_actor))
        out = self.produce(g, computation('estimated'))
        self.assertTrue(all(r['P'] == [] for r in out['results'][0]['required_sets']))

    def test_unique_order_bound_is_derived_as_weaker_common_requirement(self):
        g = fixture(('a', 'b'))
        g.set((E.b_p, S['pattern.required_value'], E.user))
        out = self.produce(g, computation('estimated'))
        p = out['results'][0]['required_sets'][0]['P']
        self.assertEqual(1, len(p))
        self.assertEqual(str(S['operator.dominates']), p[0]['operator'])
        self.assertEqual([str(E.user)], p[0]['values'])

    def test_required_effect_deletion_is_library_relative(self):
        g = fixture()
        y, r = pattern(g, 'yield'), pattern(g, 'required')
        g.add((E.a, M['record.postcondition_clause'], E.post))
        g.add((E.post, S['clause.pattern'], y))
        g.add((E.target, M['record.precondition_clause'], E.pre))
        g.add((E.pre, S['clause.pattern'], r))
        g.add((y, S['pattern.establishes'], r))
        out = self.produce(g, computation(), test_input(), test_input(element_kind='primitive'))
        self.assertEqual(1, len(out['results'][0]['required_sets'][0]['Q']))
        g.remove((y, S['pattern.establishes'], r))
        out = self.produce(g, computation(), test_input(), test_input(element_kind='primitive'))
        self.assertEqual([], out['results'][0]['required_sets'][0]['Q'])

    def test_estimation_candidate_receipts_are_stable_across_process_hash_seeds(self):
        # Closure graphs can arrive in any triple order. Candidate receipt order
        # must not change a persisted derivation when replay runs in a new process.
        program = '''
import json
from rdflib import Graph
from test_ontology_required_sets import fixture, pattern, E, M, S, computation, bindings
from mc_ontology.required_sets import produce
original = fixture()
other = pattern(original, 'feature_pattern')
original.set((other, S['pattern.variable'], E.feature))
original.add((E.a, M['record.precondition_clause'], E.feature_clause))
original.add((E.feature_clause, S['clause.pattern'], other))
graph = Graph()
for triple in set(original):
    graph.add(triple)
result = produce(graph, bindings(computation('estimated')),
                 context='urn:test:context', evaluation_time=1)['results']
print(json.dumps(result, sort_keys=True))
'''
        root = Path(__file__).resolve().parents[1]
        outputs = []
        seeds = ('1', '5', '13', '19')
        for seed in seeds:
            environment = dict(os.environ, PYTHONHASHSEED=seed,
                               PYTHONPATH=os.pathsep.join((str(root), str(root / 'tests'))),
                               PYTHONDONTWRITEBYTECODE='1')
            completed = subprocess.run([sys.executable, '-B', '-c', program],
                                       env=environment, capture_output=True, text=True, check=True)
            outputs.append(json.loads(completed.stdout))
        candidates = outputs[0][0]['required_sets'][0]['estimation_candidates']['P']
        self.assertEqual({str(E.access), str(E.feature)}, {p['variable'] for p in candidates})
        for seed, output in zip(seeds[1:], outputs[1:]):
            self.assertEqual(outputs[0], output, 'required-set receipt changed under hash seed ' + seed)


if __name__ == '__main__':
    unittest.main()
