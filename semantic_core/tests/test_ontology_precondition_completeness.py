"""SPEC4.3: explicitly incomplete declared P is not complete applicability."""
import unittest
from rdflib import Graph, Namespace, OWL, RDF
from mc_ontology import scopes

M=Namespace('https://maneuvercalculus.org/ontology/maneuver/')
C=Namespace('https://maneuvercalculus.org/ontology/context/')
E=Namespace('urn:incomplete:test:')


class PreconditionCompletenessTests(unittest.TestCase):
    def graph(self):
        g=Graph()
        for t in [(E.record,RDF.type,M.Record),(E.claim,RDF.type,C.Scope),
                (E.claim,C['scope.kind'],C['scope.kind.completeness_claim']),
                (E.claim,C['scope.member'],E.record)]:g.add(t)
        return g

    def item(self):
        return {'kind':'precondition_completeness','id':str(E.marker),'record':str(E.record),
                'claim':str(E.claim),'status':'possibly-incomplete'}

    def test_marker_retains_claim_source_and_qualifies_only_record_availability(self):
        g=self.graph();before=set(g)
        out=scopes.precondition_completeness(g,[{'input':self.item(),'source_event':'event:marker'}],
            context='urn:test:context',evaluation_time=10)
        row=out['results'][0]
        self.assertEqual('undetermined',row['availability']);self.assertEqual(str(E.claim),row['claim'])
        self.assertEqual(['event:marker'],row['source_events']);self.assertTrue(row['proof_triples'])
        self.assertEqual(before,set(g));self.assertEqual(0,len(out['derived']))
        g._precondition_completeness=out['markers']
        view=scopes.qualified_availability_view(g)
        self.assertNotIn((E.record,RDF.type,M.Record),view)
        self.assertIn((E.record,RDF.type,M.Record),g)

    def test_invalid_or_unrelated_claim_and_invented_status_are_rejected(self):
        item=self.item();item['status']='complete'
        with self.assertRaises(ValueError):scopes.validate_precondition_input(item)
        g=self.graph();g.remove((E.claim,C['scope.member'],E.record));g.add((E.claim,C['scope.member'],E.other))
        with self.assertRaises(ValueError):scopes.precondition_completeness(g,[{'input':self.item(),'source_event':'s'}],context='urn:c',evaluation_time=1)

    def test_record_aliases_share_the_marker_but_other_records_do_not(self):
        g=self.graph();g.add((E.record,OWL.sameAs,E.recordAlias));g.add((E.recordAlias,RDF.type,M.Record));g.add((E.other,RDF.type,M.Record))
        out=scopes.precondition_completeness(g,[{'input':self.item(),'source_event':'s'}],context='urn:c',evaluation_time=1)
        g._precondition_completeness=out['markers']
        self.assertEqual(1,len(scopes.incomplete_preconditions(g,E.recordAlias)))
        self.assertEqual([],scopes.incomplete_preconditions(g,E.other))
        view=scopes.qualified_availability_view(g)
        self.assertNotIn((E.recordAlias,RDF.type,M.Record),view)
        self.assertIn((E.other,RDF.type,M.Record),view)


if __name__=='__main__':unittest.main()
