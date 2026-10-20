"""§5.3: an explicit smaller population recomputes; lost premises suspend."""
import unittest
from rdflib import Graph, Namespace, RDF
from mc_ontology.runtime import _withdrawn_inputs

C=Namespace('https://maneuvercalculus.org/ontology/context/')
M=Namespace('https://maneuvercalculus.org/ontology/maneuver/')
E=Namespace('urn:population-withdrawal:')


class PopulationWithdrawalTests(unittest.TestCase):
    def graphs(self,scope='population'):
        active=Graph();removed=Graph();node=E[scope]
        for s in (E.population,E.library):
            active.add((s,RDF.type,C.Scope));active.add((s,C['scope.kind'],C['scope.kind.completeness_claim']))
            active.add((s,C['scope.member'],E.a))
        active.add((E.a,RDF.type,M.Record));active.add((E.b,RDF.type,M.Record))
        removed.add((node,C['scope.member'],E.b))
        request={'kind':'core_computation','id':str(E.request),'mode':'estimated',
            'population_scope':str(E.population),'library_scope':str(E.library),'library_revision':'test/1'}
        return active,removed,[{'input':request,'source_event':'event:request'}]

    def test_selected_nonempty_population_and_library_membership_recompute(self):
        for scope in ('population','library'):
            with self.subTest(scope=scope):
                active,removed,bindings=self.graphs(scope)
                kept,suspended=_withdrawn_inputs(active,removed,bindings)
                self.assertEqual(bindings,kept);self.assertEqual([],suspended)

    def test_lost_record_structure_still_suspends(self):
        active,removed,bindings=self.graphs()
        removed.add((E.a,M['record.precondition_clause'],E.clause))
        kept,suspended=_withdrawn_inputs(active,removed,bindings)
        self.assertEqual([],kept)
        self.assertEqual([[E.a.n3(),M['record.precondition_clause'].n3(),E.clause.n3()]],suspended[0]['withdrawn_support'])

    def test_missing_empty_or_non_enumerable_selected_scope_still_suspends(self):
        for change in ('missing-kind','empty-population','empty-library','comprehension'):
            with self.subTest(change=change):
                scope='library' if change=='empty-library' else 'population'
                active,removed,bindings=self.graphs(scope);node=E[scope]
                if change=='missing-kind':active.remove((node,C['scope.kind'],None))
                elif change=='comprehension':active.add((node,C['scope.membership_comprehension'],E.expression))
                else:active.remove((node,C['scope.member'],None))
                kept,suspended=_withdrawn_inputs(active,removed,bindings)
                self.assertEqual([],kept);self.assertEqual(1,len(suspended))

    def test_other_reachable_scope_edges_and_removed_input_dependencies_still_suspend(self):
        active,removed,bindings=self.graphs()
        active.add((E.a,M['record.precondition_clause'],E.other_scope))
        removed.add((E.other_scope,C['scope.member'],E.b))
        kept,suspended=_withdrawn_inputs(active,removed,bindings)
        self.assertEqual([],kept)
        self.assertEqual([[E.other_scope.n3(),C['scope.member'].n3(),E.b.n3()]],suspended[0]['withdrawn_support'])
        downstream={'input':{'kind':'grounding_evidence','id':str(E.downstream),'core_computation':str(E.request)},'source_event':'event:downstream'}
        kept,suspended=_withdrawn_inputs(Graph(),Graph(),[downstream],{str(E.request)})
        self.assertEqual([],kept);self.assertEqual([str(E.request)],suspended[0]['withdrawn_input_dependencies'])


if __name__=='__main__':unittest.main()
