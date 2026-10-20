"""Grounding and declared-order aggregation from relation evidence, §§7.2/8.6."""
import importlib
import unittest
from rdflib import Graph, Literal, Namespace, RDF

E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
D = Namespace('https://maneuvercalculus.org/ontology/detection/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
EX = Namespace('urn:grounding:test:')


class GroundingProducerTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('mc_ontology.grounding')
        except ModuleNotFoundError:
            self.fail('The source-evidence grounding producer is missing')

    def graph(self):
        graph = Graph()
        graph.add((EX.core, RDF.type, M.Core))
        graph.add((EX.core, M['core.composes'], EX.primitive))
        graph.add((EX.core, M['core.support'], Literal(1)))
        graph.add((EX.record, RDF.type, M.Record))
        graph.add((EX.record, M['record.aligns_to_core'], EX.core))
        graph.add((EX.variation, RDF.type, M.Variation))
        graph.add((EX.variation, M['variation.core'], EX.core))
        graph.add((EX.variation, M['variation.record'], EX.record))
        graph.add((EX.variation, M['variation.element'], EX.varied))
        for observable in (EX.a, EX.b):
            graph.add((observable, RDF.type, E.Observable))
        return graph

    def item(self, component='primitive', name='input'):
        return {'kind': 'grounding_evidence', 'id': str(EX[name]), 'observables': [str(EX.a)],
                'component': str(EX[component]), 'component_position': 'mechanism',
                'core_computation': str(EX.computation), 'record': str(EX.record),
                'evidence': [str(EX.observation)]}

    def produce(self, items, graph=None):
        return self.module().produce(self.graph() if graph is None else graph,
            [{'input': item, 'source_event': 'event-' + str(i)} for i, item in enumerate(items)],
            context='urn:grounding:context', evaluation_time=3,
            prior_results=[{'input_id': str(EX.computation), 'core': str(EX.core)}])

    def test_derived_grounding_role_comes_from_computed_component_membership(self):
        output = self.produce([self.item()])
        result = output['results'][0]
        self.assertEqual('spanning', result['role'])
        self.assertEqual(str(EX.core), result['core'])
        self.assertEqual('mechanism', result['component_position'])
        self.assertEqual(['event-0'], result['source_events'])
        self.assertTrue(list(output['derived'].subjects(RDF.type, E.Grounding)))

    def test_missing_component_position_has_no_default_role_or_grade(self):
        item = self.item(); del item['component_position']
        result = self.produce([item])['results'][0]
        self.assertIsNone(result['role'])
        self.assertIsNone(result['derived_grade'])
        self.assertTrue(result['escalation_required'])

    def test_support_one_discriminating_preserves_no_transfer_qualification(self):
        result = self.produce([self.item('varied')])['results'][0]
        self.assertEqual('discriminating', result['role'])
        self.assertEqual(1, result['core_support'])
        self.assertTrue(result['no_transfer_demonstrated'])

    def test_strongest_alternative_role_wins_without_assumed_grade_crosswalk(self):
        output = self.produce([self.item('varied', 'variation-input'), self.item()])
        aggregate = output['results'][0]['observable_aggregates'][0]
        self.assertEqual('spanning', aggregate['role'])
        self.assertIsNone(aggregate['derived_grade'])
        self.assertIn('robustness-crosswalk-unavailable', [q['code'] for q in output['qualifications']])

    def grades(self, item):
        item['observables'] = [str(EX.a), str(EX.b)]
        item['constitution'] = 'conjunctive'
        item['grade_order'] = [str(EX.low), str(EX.mid), str(EX.high)]
        item['observable_grades'] = [
            {'observable': str(EX.a), 'grade': str(EX.high), 'provenance': 'measured',
             'evidence': [str(EX.evidenceA)], 'test': str(EX.testA)},
            {'observable': str(EX.b), 'grade': str(EX.low), 'provenance': 'measured',
             'evidence': [str(EX.evidenceB)], 'test': str(EX.testB)}]
        return item

    def test_conjunctive_grade_takes_worst_and_attestation_never_overwrites(self):
        item = self.grades(self.item())
        item['attested_grade'] = {'grade': str(EX.high), 'provenance': 'measured',
                                 'test': str(EX.testC), 'evidence': [str(EX.evidenceC)]}
        output = self.produce([item]); result = output['results'][0]
        self.assertEqual(str(EX.low), result['derived_grade'])
        self.assertEqual(str(EX.high), result['attested_grade'])
        self.assertTrue(result['grade_disagreement'])
        self.assertEqual(item['observable_grades'], result['grade_premises'])

    def test_absent_conjunct_grade_stays_unknown_instead_of_taking_best(self):
        item = self.grades(self.item()); item['observable_grades'].pop()
        self.assertIsNone(self.produce([item])['results'][0]['derived_grade'])

    def test_missing_order_does_not_invent_l1_to_l5_ladder(self):
        item = self.grades(self.item()); del item['grade_order']
        self.assertIsNone(self.produce([item])['results'][0]['derived_grade'])

    def test_unknown_component_does_not_become_variation(self):
        result = self.produce([self.item('unmodeled')])['results'][0]
        self.assertIsNone(result['role'])
        self.assertTrue(result['escalation_required'])

    def test_authored_pattern_identity_resolves_to_equivalent_computed_core_component(self):
        from mc_ontology.cores import identifier
        graph = self.graph()
        spec = {'variable':str(EX.variable),'roles':[str(EX.actor)],
                'operator':str(S['operator.equals']),'values':[str(EX.value)]}
        canonical = identifier('pattern',spec)
        for pattern in (EX.authored_pattern,canonical):
            graph.add((pattern,RDF.type,S.ConditionPattern))
            graph.add((pattern,S['pattern.variable'],EX.variable))
            graph.add((pattern,S['pattern.role'],EX.actor))
            graph.add((pattern,S['pattern.operator'],S['operator.equals']))
            graph.add((pattern,S['pattern.required_value'],EX.value))
        graph.add((EX.core,M['core.requires_state'],canonical))
        graph.add((EX.clause,S['clause.pattern'],EX.authored_pattern))
        item = self.item(); item['component']=str(EX.clause); item['component_position']='precondition'
        result = self.produce([item],graph)['results'][0]
        self.assertEqual('spanning',result['role'])
        self.assertEqual(str(canonical),result['resolved_component'])
        self.assertEqual(str(EX.clause),result['component'])

    def test_face_floor_uses_weakest_condition_and_missing_tether_stays_unknown(self):
        graph = self.graph()
        for condition, observable in ((EX.condA, EX.a), (EX.condB, EX.b)):
            graph.add((EX.face, D['face.requires_condition'], condition))
            graph.add((condition, D['condition.keyed_on'], observable))
        a = self.grades(self.item()); a['observables'] = [str(EX.a)]
        a['observable_grades'] = a['observable_grades'][:1]
        b = self.grades(self.item(name='second')); b['observables'] = [str(EX.b)]
        b['observable_grades'] = b['observable_grades'][1:]
        output = self.produce([a, b], graph)
        floors = output['results'][0]['face_aggregates']
        self.assertEqual(str(EX.low), floors[0]['derived_grade'])
        graph.add((EX.face, D['face.requires_condition'], EX.unknown))
        self.assertIsNone(self.produce([a, b], graph)['results'][0]['face_aggregates'][0]['derived_grade'])

    def test_caller_cannot_supply_derived_role_or_unproven_measured_grade(self):
        item = self.item(); item['role'] = 'spanning'
        with self.assertRaises(ValueError):
            self.module().validate_input(item)
        item = self.grades(self.item()); del item['observable_grades'][0]['test']
        with self.assertRaises(ValueError):
            self.module().validate_input(item)


if __name__ == '__main__':
    unittest.main()
