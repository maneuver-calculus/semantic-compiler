"""§§3.3/3.4: uncertainty about an excluded old fact does not taint its successor."""
import copy
import json
from pathlib import Path
import unittest

from rdflib import Graph, Literal, Namespace, OWL, RDF, RDFS, XSD
from owlrl import DeductiveClosure, OWLRL_Semantics
from mc_ontology.lifecycle import qualify, satisfies
from mc_ontology.package import package
from mc_ontology.typing import produce

FIXTURE=json.loads((Path(__file__).parents[1]/'mc_world/tests/fixtures/successor_typing_review.json').read_text())
E=Namespace('urn:integration:')
S=Namespace('https://maneuvercalculus.org/ontology/state/')


class SuccessorTypingTests(unittest.TestCase):
    def inputs(self,name='uncertain_prior_use'):
        return copy.deepcopy(FIXTURE['inputs'][name])

    def graph(self,extra=''):
        return package().migrate(Graph().parse(data=FIXTURE['turtle']+extra,format='turtle'))

    def evaluate(self,graph,inputs):
        view,qs,life=qualify(graph,[{'input':inputs['items'][0],'source_event':'source-lifecycle'}],
                            context=str(E.context),evaluation_time=10)
        typed=produce(graph,[{'input':inputs['items'][1],'source_event':'source-typing'}],
            context=str(E.context),evaluation_time=10,prior_results=life,state_qualifications=qs)['results'][0]
        return view,qs,life[0],typed

    def test_exact_uncertain_use_preserves_successor_and_history(self):
        view,qs,life,typed=self.evaluate(self.graph(),self.inputs())
        self.assertEqual([str(E.fact2)],life['active_facts'])
        self.assertTrue(satisfies(view,E.fact2,E.different))
        self.assertIs(True,typed['clauses'][0]['satisfied'])
        self.assertIsNone(typed['clauses'][0]['disposition'])
        reasons={q['reason'] for q in qs if q['fact']==str(E.fact)}
        self.assertEqual({'superseded-write','consumption-qualification-unresolved'},reasons)
        self.assertEqual('qualification-unresolved',life['uses'][0]['status'])
        self.assertIn('evaluation-context-unresolved',str(life['uses'][0]['qualifications']))
        self.assertEqual(qs,typed['state_qualifications'])

    def test_no_use_and_known_qualifying_use_have_the_same_successor(self):
        for name in ('no_prior_use','known_prior_use'):
            with self.subTest(case=name):
                view,_,life,typed=self.evaluate(self.graph(),self.inputs(name))
                self.assertEqual([str(E.fact2)],life['active_facts'])
                self.assertTrue(satisfies(view,E.fact2,E.different))
                self.assertIs(True,typed['clauses'][0]['satisfied'])
                if name=='known_prior_use':self.assertEqual('qualifying',life['uses'][0]['status'])

    def test_unordered_competing_writes_remain_undetermined(self):
        view,qs,life,typed=self.evaluate(self.graph(),self.inputs('unordered_current_write'))
        self.assertEqual([],life['active_facts'])
        self.assertFalse(satisfies(view,E.fact2,E.different))
        self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertIn('write-order-policy-unresolved',{q['reason'] for q in qs})

    def test_original_uncertain_use_without_successor_remains_unavailable(self):
        g=self.graph();g.remove((E.fact2,None,None));g.remove((None,RDFS.seeAlso,E.fact2))
        g.set((E.targetClause,S['clause.pattern'],E.matching))
        inputs=self.inputs();inputs['items'][0].update(orders=[],threadings=[])
        inputs['items'][1]['state_facts']=[str(E.fact)]
        view,qs,life,typed=self.evaluate(g,inputs)
        self.assertEqual([],life['active_facts']);self.assertFalse(satisfies(view,E.fact,E.matching))
        self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertIn('consumption-qualification-unresolved',{q['reason'] for q in qs})

    def test_uncertainty_on_the_successor_itself_still_propagates(self):
        g=self.graph('''ex:fact2 mc:consumable true ;
            mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .''')
        inputs=self.inputs()
        inputs['items'][0]['uses'].append(dict(inputs['items'][0]['uses'][0],id=str(E.newUse),
            at=9,record=str(E.currentTarget),fact=str(E.fact2),pattern=str(E.different)))
        view,qs,life,typed=self.evaluate(g,inputs)
        self.assertFalse(satisfies(view,E.fact2,E.different))
        self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertIn(str(E.fact2),{q['fact'] for q in qs if q['reason']=='consumption-qualification-unresolved'})

    def test_aliases_share_fact_exclusion_without_erasing_its_qualifications(self):
        g=self.graph('''ex:fact <http://www.w3.org/2002/07/owl#sameAs> ex:aOldAlias .
            ex:fact2 <http://www.w3.org/2002/07/owl#sameAs> ex:aNewAlias .''')
        DeductiveClosure(OWLRL_Semantics).expand(g)
        inputs=self.inputs();inputs['items'][1]['state_facts']=[str(E.aOldAlias),str(E.aNewAlias)]
        _,qs,_,typed=self.evaluate(g,inputs)
        self.assertIs(True,typed['clauses'][0]['satisfied'])
        self.assertIn(str(E.aOldAlias),{q['fact'] for q in typed['state_qualifications']})
        # Qualifications may use different names for the same fact. Their
        # semantic grouping must not depend on an OWL-expanded duplicate row.
        filtered=[q for q in qs if (q['reason']=='superseded-write' and q['fact']==str(E.fact))
            or (q['reason']=='consumption-qualification-unresolved' and q['fact']==str(E.aOldAlias))]
        result=produce(g,[{'input':inputs['items'][1],'source_event':'alias-qualifications'}],
            context=str(E.context),evaluation_time=10,state_qualifications=filtered)['results'][0]
        self.assertIs(True,result['clauses'][0]['satisfied'])
        self.assertEqual(filtered,result['state_qualifications'])


if __name__=='__main__':unittest.main()
