"""MC-SPEC §7.2.1 findings; no robustness ladder is supplied by this fixture."""
import copy
import importlib
import unittest

from rdflib import Graph, Literal, Namespace, RDF, XSD


E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
EX = Namespace('urn:grounding-assessment:test:')

# Direct helper fixture only: missing component positions are representable in
# an engine-produced Grounding, but an evidence envelope cannot author this
# derived node. The package supplies no producer of Grounding instances.
GROUNDING_DATA = '''@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
@prefix p: <https://maneuvercalculus.org/ontology/provenance/> .
@prefix ex: <urn:grounding-assessment:test:> .
ex:grounding a e:Grounding ; p:kind p:kind.derived ; p:derived_in_run ex:run .
ex:run a p:DerivationRun ; p:run.library_revision "grounding-assessment-fixture" .
'''
GROUNDING_REQUEST = {'operation': 'grounding_assessment', 'groundings': [str(EX.grounding)]}


class GroundingAssessmentTests(unittest.TestCase):
    def assess(self, graph, request=None):
        try:
            module = importlib.import_module('mc_ontology.assessment')
        except ModuleNotFoundError:
            self.fail('Grounding assessment is not implemented')
        return module.assess_groundings(graph, request or GROUNDING_REQUEST)

    def graph(self, position=False):
        graph = Graph().parse(data=GROUNDING_DATA, format='turtle')
        if position:
            graph.add((EX.grounding, E['grounding.component_position'],
                       M['core.component_position.invariant_mechanism']))
        return graph

    def test_missing_component_is_unknown_and_escalated_without_default_grade(self):
        graph = self.graph()
        before = set(graph)
        request = copy.deepcopy(GROUNDING_REQUEST)
        output = self.assess(graph, request)
        result = output['result']
        item = result['groundings'][0]
        self.assertEqual('unknown', item['grounding_reading'])
        self.assertTrue(item['escalation_required'])
        self.assertEqual('missing-component-position', item['reason'])
        self.assertEqual('unassessed', item['grade_comparison'])
        self.assertEqual(0, len(output['derived']))
        self.assertEqual(before, set(graph))
        self.assertEqual(request, result['request'])
        self.assertIn('10.4', output['source_clauses'])
        self.assertEqual(64, len(result['input_graph_digest']))
        self.assertEqual(5, len(result['coverage_dimension_limitations']))

    def test_named_position_does_not_trigger_missing_component_escalation(self):
        output = self.assess(self.graph(position=True))
        item = output['result']['groundings'][0]
        self.assertEqual('component-named', item['grounding_reading'])
        self.assertFalse(item['escalation_required'])
        self.assertIsNone(item['reason'])
        self.assertIsNone(item['role'])
        self.assertEqual(0, len(output['derived']))

    def test_grade_disagreement_helper_keeps_both_values_and_flags_finding(self):
        # This exercises the comparison in isolation. Ordinary admission rejects
        # authored derived grades and the pinned rules have no grade producer.
        graph = self.graph(position=True)
        graph.add((EX.grounding, E['grounding.derived_robustness_grade'], EX.grade_a))
        graph.add((EX.grounding, E['grounding.attested_robustness_grade'], EX.grade_b))
        for grade in [EX.grade_a, EX.grade_b]:
            graph.add((grade, RDF.type, E.RobustnessLevel))
        before = set(graph)
        output = self.assess(graph)
        item = output['result']['groundings'][0]
        self.assertEqual('disagreement', item['grade_comparison'])
        self.assertEqual(str(EX.grade_a), item['derived_grade'])
        self.assertEqual(str(EX.grade_b), item['attested_grade'])
        self.assertIn((EX.grounding, E['grounding.grade_disagreement'],
                       Literal(True, datatype=XSD.boolean)), output['derived'])
        self.assertFalse(item['defect'])
        self.assertEqual(before, set(graph))
        self.assertTrue(any(q['code'] == 'derived-grade-producer-unavailable'
                            for q in output['result']['qualifications']))

    def test_equal_or_missing_grade_never_asserts_disagreement(self):
        for include_derived in [False, True]:
            with self.subTest(include_derived=include_derived):
                graph = self.graph(position=True)
                graph.add((EX.grounding, E['grounding.attested_robustness_grade'], EX.grade_a))
                if include_derived:
                    graph.add((EX.grounding, E['grounding.derived_robustness_grade'], EX.grade_a))
                output = self.assess(graph)
                self.assertEqual('agreement' if include_derived else 'unassessed',
                                 output['result']['groundings'][0]['grade_comparison'])
                self.assertEqual(0, len(output['derived']))

    def test_malformed_request_or_untyped_subject_is_rejected(self):
        cases = [
            {'operation': 'grounding_assessment', 'groundings': []},
            {'operation': 'grounding_assessment', 'groundings': 'urn:test'},
            {'operation': 'grounding_assessment', 'groundings': ['relative']},
            {'operation': 'grounding_assessment', 'groundings': [str(EX.missing)]},
            dict(GROUNDING_REQUEST, assume_mechanism=True),
        ]
        for request in cases:
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.assess(self.graph(), request)

    def test_source_forbids_a_role_or_derived_grade_without_component(self):
        for predicate in [E['grounding.role'], E['grounding.derived_robustness_grade']]:
            graph = self.graph()
            graph.add((EX.grounding, predicate, EX.value))
            with self.subTest(predicate=predicate), self.assertRaises(ValueError):
                self.assess(graph)

    def test_grounding_fixture_cannot_be_fabricated_through_ordinary_admission(self):
        from mc_ontology import compile_records, locked_profile
        event = {
            'id': 'grounding-native', 'kind': 'record', 'record_time': 1,
            'payload': {'id': 'grounding-source', 'source': 'test', 'ontology': {
                'format': 'turtle', 'data': GROUNDING_DATA,
                'context': 'urn:grounding-assessment:context',
                'requests': [GROUNDING_REQUEST],
            }},
        }
        with self.assertRaisesRegex(ValueError, 'derived.*cannot be authored'):
            compile_records([event], evaluation_time=1, profile=locked_profile())

    def test_positive_grade_comparison_cannot_be_reached_by_authoring_its_premise(self):
        from mc_ontology import compile_records, locked_profile
        graph = self.graph(position=True)
        graph.add((EX.grounding, E['grounding.derived_robustness_grade'], EX.grade_a))
        event = {
            'id': 'authored-grade', 'kind': 'record', 'record_time': 1,
            'payload': {'id': 'grade-source', 'source': 'test', 'ontology': {
                'format': 'turtle', 'data': graph.serialize(format='turtle'),
                'context': 'urn:grounding-assessment:context',
                'requests': [GROUNDING_REQUEST],
            }},
        }
        with self.assertRaisesRegex(ValueError, 'derived.*cannot be authored'):
            compile_records([event], evaluation_time=1, profile=locked_profile())


if __name__ == '__main__':
    unittest.main()
