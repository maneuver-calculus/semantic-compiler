"""An explicit empty enumeration is not an unstated RDF completeness claim."""
import unittest

from rdflib import Graph, Namespace, RDF

from mc_ontology.analysis_requests import _scope

C = Namespace('https://maneuvercalculus.org/ontology/context/')
E = Namespace('urn:scope-test:')


class ExplicitScopeTests(unittest.TestCase):
    def graph(self):
        graph = Graph()
        graph.add((E.library, RDF.type, C.Scope))
        graph.add((E.library, C['scope.kind'], C['scope.kind.completeness_claim']))
        return graph

    def binding(self):
        return {'input': {'kind': 'scope_enumeration', 'id': str(E.declaration),
                          'scope': str(E.library), 'members': []}, 'source_event': 'event-1'}

    def test_explicit_empty_claim_is_validated_without_fabricating_members(self):
        from mc_ontology.scopes import validate_declared_scopes
        graph = self.graph(); before = set(graph)
        graph._explicit_empty_scopes = validate_declared_scopes(graph, [self.binding()])
        self.assertEqual({E.library}, graph._explicit_empty_scopes)
        self.assertEqual(set(), _scope(graph, E.library, Graph(), allow_empty=True))
        self.assertEqual(before, set(graph))
        with self.assertRaisesRegex(ValueError, 'nonempty population'):
            _scope(graph, E.library, Graph())

    def test_unstated_empty_scope_is_not_an_explicit_empty_claim(self):
        with self.assertRaisesRegex(ValueError, 'explicit empty enumeration'):
            _scope(self.graph(), E.library, Graph(), allow_empty=True)

    def test_carrier_cannot_override_nonempty_rdf_or_comprehension(self):
        from mc_ontology.scopes import validate_declared_scopes
        for predicate in (C['scope.member'], C['scope.membership_comprehension']):
            graph = self.graph(); graph.add((E.library, predicate, E.member))
            with self.assertRaises(ValueError):
                validate_declared_scopes(graph, [self.binding()])

    def test_missing_type_kind_or_unknown_carrier_fields_are_rejected(self):
        from mc_ontology.scopes import validate_declared_scopes, validate_input
        for triple in list(self.graph()):
            graph = self.graph(); graph.remove(triple)
            with self.assertRaises(ValueError):
                validate_declared_scopes(graph, [self.binding()])
        item = self.binding()['input']; item['meaning'] = 'invented'
        with self.assertRaises(ValueError): validate_input(item)

    def test_nonempty_carrier_cannot_supply_unauthored_rdf_membership(self):
        from mc_ontology.scopes import validate_input
        item = self.binding()['input']; item['members'] = [str(E.member)]
        with self.assertRaises(ValueError): validate_input(item)
