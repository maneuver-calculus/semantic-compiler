"""Default-open reachable ranges preserve their governing §3.1.2 assumption."""
import importlib
import unittest

from rdflib import Graph, Namespace, RDF

S = Namespace('https://maneuvercalculus.org/ontology/state/')
EX = Namespace('urn:reachability:')


class ReachabilityTests(unittest.TestCase):
    def analyze(self, graph, value=EX.v):
        try:
            module = importlib.import_module('mc_ontology.reachability')
        except ModuleNotFoundError:
            self.fail('Source-defined default-open reachability is not implemented')
        return module.assess_reachability(graph, {'operation': 'defender_reachability',
            'variable': str(EX.variable), 'value': str(value)})

    def graph(self):
        graph = Graph()
        graph.add((EX.variable, RDF.type, S.Variable))
        graph.add((EX.variable, S['variable.origin'], S['origin.defender']))
        graph.add((EX.variable, S['variable.admits_value'], EX.v))
        graph.add((EX.variable, S['variable.admits_value'], EX.other))
        return graph

    def test_missing_range_is_open_and_assumption_travels(self):
        graph = self.graph()
        before = set(graph)
        output = self.analyze(graph)
        self.assertEqual(output['result']['reachable'], True)
        self.assertEqual(output['result']['basis'], 'default-open-assumption')
        self.assertEqual(output['result']['qualifications'][0]['source_clause'], '3.1.2')
        self.assertEqual(set(graph), before)
        self.assertEqual(len(output['derived']), 0)

    def test_declared_range_does_not_expand_to_admitted_values(self):
        graph = self.graph()
        graph.add((EX.variable, S['variable.reachable_value'], EX.v))
        self.assertTrue(self.analyze(graph)['result']['reachable'])
        result = self.analyze(graph, EX.other)['result']
        self.assertFalse(result['reachable'])
        self.assertEqual(result['basis'], 'declared-range')
        self.assertEqual(result['qualifications'], [])

    def test_missing_defender_agency_or_domain_does_not_create_default(self):
        graph = self.graph()
        graph.remove((EX.variable, S['variable.origin'], None))
        self.assertIsNone(self.analyze(graph)['result']['reachable'])
        graph = self.graph()
        self.assertIsNone(self.analyze(graph, EX.unmodeled)['result']['reachable'])

    def test_qualified_result_preserves_request_and_graph_identity(self):
        graph = self.graph()
        output = self.analyze(graph)
        self.assertEqual(output['result']['request']['value'], str(EX.v))
        self.assertTrue(output['result']['proof_triples'])
        self.assertEqual(len(output['result']['input_graph_digest']), 64)


if __name__ == '__main__':
    unittest.main()
