"""Behavioral guards from MC-SPEC 3.4.1.1/3.4.2, not a clock adapter."""
import importlib
import unittest
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD


S = Namespace('https://maneuvercalculus.org/ontology/state/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
EX = Namespace('urn:temporal:test:')
RULES = Path(__file__).resolve().parents[1] / 'mc_ontology/sources/alpha2/registry/rules'


class TemporalQualificationTests(unittest.TestCase):
    def qualify(self, graph, evaluation_time=42, **kwargs):
        try:
            module = importlib.import_module('mc_ontology.temporal')
        except ModuleNotFoundError:
            self.fail('The temporal rule-input qualifier is not implemented')
        return module.qualify_state(graph, evaluation_time, **kwargs)

    def graph(self):
        g = Graph()
        self.add_fact(g, EX.fact)
        g.add((EX.pattern, RDF.type, S.ConditionPattern))
        g.add((EX.pattern, S['pattern.variable'], EX.variable))
        g.add((EX.pattern, S['pattern.operator'], S['operator.equals']))
        g.add((EX.pattern, S['pattern.required_value'], EX.allowed))
        g.add((EX.record, RDF.type, M.Record))
        g.add((EX.record, M['record.precondition_clause'], EX.clause))
        g.add((EX.clause, S['clause.pattern'], EX.pattern))
        g.add((EX.world_state, RDFS.seeAlso, EX.fact))
        return g

    def add_fact(self, graph, fact, *, entity=EX.entity, value=EX.allowed, order=EX.order):
        key = URIRef(str(fact) + ':key')
        for p, o in [(RDF.type, S.ConditionState), (S['condition.entity'], entity),
                     (S['condition.variable'], EX.variable), (S['condition.value'], value),
                     (S['condition.order_key'], key)]:
            graph.add((fact, p, o))
        graph.add((key, RDF.type, S.OrderKey))
        graph.add((key, S['order_key.value'], Literal(1)))
        graph.add((key, S['order_key.ordering'], order))
        graph.add((key, S['order_key.source'], EX.source))

    def time(self, graph, value='2026-10-11T12:00:00Z', context=EX.evaluation):
        graph.add((context, RDF.type, C.EvaluationContext))
        graph.add((context, C['evaluation.time'], Literal(value, datatype=XSD.dateTime)))

    def satisfaction(self, graph):
        return graph.query((RULES / 'r-c3-1-satisfies.rq').read_text()).graph

    def assert_withheld(self, graph, *, reason=None, **kwargs):
        before = set(graph)
        view, qualifications = self.qualify(graph, **kwargs)
        self.assertEqual(before, set(graph), 'Qualification must preserve all original source triples')
        self.assertNotIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))
        self.assertTrue(any(q['fact'] == str(EX.fact) and q['status'] == 'withheld'
                            for q in qualifications))
        if reason:
            self.assertTrue(any(q['reason'] == reason for q in qualifications), qualifications)
        return view, qualifications

    def test_static_fact_without_datetime_remains_available(self):
        g = self.graph()
        view, qualifications = self.qualify(g)
        self.assertEqual([], qualifications)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))

    def test_expired_fact_cannot_satisfy_or_make_maneuver_available(self):
        g = self.graph()
        self.time(g)
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-10T12:00:00Z', datatype=XSD.dateTime)))
        view, _ = self.assert_withheld(g, reason='outside-validity-interval')
        for triple in self.satisfaction(view):
            view.add(triple)
        availability = view.query((RULES / 'r-c3-2-availability.rq').read_text()).graph
        self.assertNotIn((EX.record, M['record.available_in'], EX.world_state), availability)

    def test_future_interval_withholds_and_current_interval_permits(self):
        g = self.graph()
        self.time(g)
        g.add((EX.fact, S['condition.valid_from'], Literal('2026-10-12T12:00:00Z', datatype=XSD.dateTime)))
        self.assert_withheld(g, reason='outside-validity-interval')
        g.set((EX.fact, S['condition.valid_from'], Literal('2026-10-10T12:00:00Z', datatype=XSD.dateTime)))
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-12T12:00:00Z', datatype=XSD.dateTime)))
        view, qualifications = self.qualify(g)
        self.assertEqual([], qualifications)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))

    def test_native_integer_does_not_supply_rdf_datetime(self):
        g = self.graph()
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-12T12:00:00Z', datatype=XSD.dateTime)))
        self.assert_withheld(g, evaluation_time=1791720000, reason='evaluation-context-unresolved')

    def test_ambiguous_evaluation_context_requires_explicit_selection(self):
        g = self.graph()
        self.time(g, '2026-10-11T12:00:00Z', EX.early)
        self.time(g, '2026-10-13T12:00:00Z', EX.late)
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-12T12:00:00Z', datatype=XSD.dateTime)))
        self.assert_withheld(g, reason='evaluation-context-unresolved')
        view, qualifications = self.qualify(g, evaluation_context=EX.early)
        self.assertEqual([], qualifications)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))
        self.assert_withheld(g, evaluation_context=EX.late, reason='outside-validity-interval')

    def test_naive_time_is_not_assigned_a_timezone(self):
        g = self.graph()
        self.time(g, '2026-10-11T12:00:00')
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-12T12:00:00Z', datatype=XSD.dateTime)))
        self.assert_withheld(g, reason='evaluation-context-unresolved')

    def test_interval_boundary_is_qualified_without_inventing_endpoint_convention(self):
        g = self.graph()
        self.time(g)
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-11T12:00:00Z', datatype=XSD.dateTime)))
        self.assert_withheld(g, reason='interval-endpoint-policy-unresolved')

    def test_conflicting_writes_withhold_both_instead_of_using_arrival(self):
        g = self.graph()
        self.add_fact(g, EX.second, value=EX.denied, order=EX.other_order)
        view, qualifications = self.assert_withheld(g, reason='write-order-policy-unresolved')
        self.assertEqual({str(EX.fact), str(EX.second)}, {q['fact'] for q in qualifications})
        self.assertFalse(list(view.triples((EX.second, S['condition.variable'], None))))

    def test_concurrent_equal_values_are_not_silently_coalesced(self):
        g = self.graph()
        self.add_fact(g, EX.second)
        _, qualifications = self.assert_withheld(g, reason='write-order-policy-unresolved')
        self.assertEqual(2, len(qualifications))

    def test_different_entities_do_not_contest_one_another(self):
        g = self.graph()
        self.add_fact(g, EX.second, entity=EX.other_entity, value=EX.denied)
        view, qualifications = self.qualify(g)
        self.assertEqual([], qualifications)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))

    def test_expired_historical_write_does_not_contest_current_interval(self):
        g = self.graph()
        self.time(g)
        self.add_fact(g, EX.old, value=EX.denied)
        g.add((EX.old, S['condition.valid_until'], Literal('2026-10-10T12:00:00Z', datatype=XSD.dateTime)))
        view, qualifications = self.qualify(g)
        self.assertEqual([str(EX.old)], [q['fact'] for q in qualifications])
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))

    def test_consumable_requires_a_history_contract_and_false_does_not(self):
        g = self.graph()
        g.add((EX.fact, S['condition.consumable'], Literal(True)))
        self.assert_withheld(g, reason='consumption-history-unresolved')
        g.set((EX.fact, S['condition.consumable'], Literal(False)))
        view, qualifications = self.qualify(g)
        self.assertEqual([], qualifications)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), self.satisfaction(view))

    def test_stale_satisfaction_is_removed_from_only_the_inference_view(self):
        g = self.graph()
        self.time(g)
        g.add((EX.fact, S['condition.valid_until'], Literal('2026-10-10T12:00:00Z', datatype=XSD.dateTime)))
        g.add((EX.fact, S['condition.satisfies'], EX.pattern))
        view, _ = self.assert_withheld(g)
        self.assertNotIn((EX.fact, S['condition.satisfies'], EX.pattern), view)
        self.assertIn((EX.fact, S['condition.satisfies'], EX.pattern), g)


if __name__ == '__main__':
    unittest.main()
