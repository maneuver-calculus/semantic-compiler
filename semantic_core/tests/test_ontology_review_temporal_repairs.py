"""R1/R8/R10 source controls; these helper checks supplement ordinary admission."""
import copy
import unittest

from rdflib import Graph, Literal, Namespace, OWL, RDF
from mc_ontology.lifecycle import qualify
from mc_ontology.package import package
from mc_ontology.typing import produce
from mc_world.tests.test_ontology_lifecycle import BASE, SECOND, E, lifecycle
from mc_world.tests.test_ontology_core_producers import DATA, PREFIX

S=Namespace('https://maneuvercalculus.org/ontology/state/')
M=Namespace('https://maneuvercalculus.org/ontology/maneuver/')
X=Namespace(E)
INTERVAL='''ex:fact mc:consumable true ;
 mc:validFrom "2026-10-12T09:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> ;
 mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .'''
CURRENT={'native_time':10,'at_time':'2026-10-12T11:30:00Z'}
USE={'id':E+'first-use','at':5,'record':E+'record','fact':E+'fact',
     'pattern':E+'matching','role_bindings':{E+'role':E+'entity'}}
STATE='''ex:entity a <https://maneuvercalculus.org/ontology/world/Entity> .
ex:key a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
ex:fact a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:access ;
 mc:atValue ex:user ; mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .'''


def graph(data):
    return package().migrate(Graph().parse(data=data,format='turtle'))


class PastUseUncertaintyTests(unittest.TestCase):
    def evaluate(self,clock=(),data=BASE+INTERVAL,use=None):
        g=graph(data)
        item=lifecycle(uses=[copy.deepcopy(USE if use is None else use)],clock=list(clock)+[CURRENT])['items'][0]
        return qualify(g,[{'input':item,'source_event':'review-R1'}],context=E+'context',evaluation_time=10)

    def test_unmapped_past_use_withholds_current_consumable_and_names_dependency(self):
        view,qs,rows=self.evaluate()
        self.assertFalse(list(view.objects(X.fact,S['condition.variable'])))
        self.assertEqual('qualification-unresolved',rows[0]['uses'][0]['status'])
        q=next(q for q in qs if q['reason']=='consumption-qualification-unresolved')
        self.assertEqual(E+'fact',q['fact'])
        self.assertEqual(E+'first-use',q['uses'][0]['id'])
        self.assertEqual(5,q['uses'][0]['at'])
        self.assertIn('evaluation-context-unresolved',{d['reason'] for d in q['uses'][0]['qualifications']})
        self.assertEqual({},rows[0]['consumed'])

    def test_known_valid_and_known_invalid_event_times_remain_distinct(self):
        for time,active,status in [('10:00:00',False,'qualifying'),('08:00:00',True,'not-qualifying')]:
            with self.subTest(time=time):
                view,qs,rows=self.evaluate([{'native_time':5,'at_time':'2026-10-12T'+time+'Z'}])
                self.assertEqual(active,bool(list(view.objects(X.fact,S['condition.variable']))))
                self.assertEqual(status,rows[0]['uses'][0]['status'])
                self.assertNotIn('consumption-qualification-unresolved',{q['reason'] for q in qs})

    def test_missing_clock_does_not_override_wrong_value_or_entity(self):
        cases=[(BASE.replace('mc:atValue ex:held','mc:atValue ex:other')+INTERVAL,USE),
               (BASE+INTERVAL,dict(USE,role_bindings={E+'role':E+'another-entity'}))]
        for data,use in cases:
            with self.subTest(use=use,data=data):
                view,qs,rows=self.evaluate(data=data,use=use)
                self.assertTrue(list(view.objects(X.fact,S['condition.variable'])))
                self.assertEqual('not-qualifying',rows[0]['uses'][0]['status'])
                self.assertEqual([],qs)

    def test_known_unmet_other_precondition_dominates_uncertain_fact_validity(self):
        data=BASE+INTERVAL+'''ex:record mc:hasPreconditionClause ex:missingClause .
ex:missingClause a mc:Clause ; mc:clausePattern ex:different ; mc:hasProvenanceKind mc:Asserted .'''
        view,qs,rows=self.evaluate(data=data)
        self.assertTrue(list(view.objects(X.fact,S['condition.variable'])))
        self.assertEqual('not-qualifying',rows[0]['uses'][0]['status'])
        self.assertEqual([],qs)

    def test_unrelated_uncertain_state_does_not_withhold_a_known_use(self):
        data=BASE+'ex:fact mc:consumable true .'+SECOND.replace('ex:variable','ex:unrelatedVariable')+'''
ex:fact2 mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .'''
        _,qs,rows=self.evaluate(data=data)
        self.assertEqual('qualifying',rows[0]['uses'][0]['status'])
        self.assertEqual([E+'fact'],sorted(rows[0]['consumed']))
        self.assertNotIn('consumption-qualification-unresolved',{q['reason'] for q in qs})

    def test_possible_prior_use_is_shared_across_fact_aliases(self):
        g=graph(BASE+INTERVAL)
        g.add((X.fact,OWL.sameAs,X.factAlias))
        for p,o in list(g.predicate_objects(X.fact)):
            if p!=OWL.sameAs:g.add((X.factAlias,p,o))
        item=lifecycle(uses=[dict(USE,fact=E+'factAlias')],clock=[CURRENT])['items'][0]
        view,qs,_=qualify(g,[{'input':item,'source_event':'review-fixture'}],context=E+'context',evaluation_time=10)
        self.assertFalse(list(view.objects(X.fact,S['condition.variable'])))
        self.assertFalse(list(view.objects(X.factAlias,S['condition.variable'])))
        self.assertEqual({E+'fact',E+'factAlias'},{q['fact'] for q in qs})

    def test_known_earlier_consumption_dominates_unmapped_later_use(self):
        g=graph(BASE+INTERVAL)
        item=lifecycle(uses=[USE,dict(USE,id=E+'second-use',at=6)],clock=[
            {'native_time':5,'at_time':'2026-10-12T10:00:00Z'},CURRENT])['items'][0]
        view,qs,rows=qualify(g,[{'input':item,'source_event':'known-consumption'}],
                            context=E+'context',evaluation_time=10)
        self.assertFalse(list(view.objects(X.fact,S['condition.variable'])))
        self.assertEqual(['qualifying','rejected-already-consumed'],[r['status'] for r in rows[0]['uses']])
        self.assertEqual(['consumed-fact'],[q['reason'] for q in qs])

    def test_consumed_second_premise_dominates_its_missing_interval_clock(self):
        from rdflib import XSD
        g=graph(BASE+'ex:fact mc:consumable true .')
        for triple in [(X.otherFact,RDF.type,S.ConditionState),
                (X.otherFact,S['condition.variable'],X.otherVariable),
                (X.otherFact,S['condition.entity'],X.entity),(X.otherFact,S['condition.value'],X.held),
                (X.otherFact,S['condition.consumable'],Literal(True)),
                (X.otherFact,S['condition.valid_until'],Literal('2026-10-12T12:00:00Z',datatype=XSD.dateTime)),
                (X.otherPattern,RDF.type,S.ConditionPattern),(X.otherPattern,S['pattern.variable'],X.otherVariable),
                (X.otherPattern,S['pattern.operator'],S['operator.equals']),
                (X.otherPattern,S['pattern.required_value'],X.held),
                (X.otherClause,S['clause.pattern'],X.otherPattern),
                (X.otherRecord,RDF.type,M.Record),(X.otherRecord,M['record.precondition_clause'],X.otherClause),
                (X.record,M['record.precondition_clause'],X.otherClause)]:g.add(triple)
        first=dict(USE,id=E+'known-use',at=4,record=E+'otherRecord',fact=E+'otherFact',pattern=E+'otherPattern')
        item=lifecycle(uses=[first,USE],clock=[
            {'native_time':4,'at_time':'2026-10-12T10:00:00Z'},CURRENT])['items'][0]
        view,qs,rows=qualify(g,[{'input':item,'source_event':'consumed-other-premise'}],
                            context=E+'context',evaluation_time=10)
        self.assertTrue(list(view.objects(X.fact,S['condition.variable'])))
        self.assertEqual(['qualifying','not-qualifying'],[r['status'] for r in rows[0]['uses']])
        self.assertNotIn('consumption-qualification-unresolved',{q['reason'] for q in qs})

    def test_incomplete_history_remains_withheld_and_is_not_a_known_negative_use(self):
        g=graph(BASE+'ex:fact mc:consumable true .')
        item=lifecycle(uses=[USE],consumption_history_complete=False)['items'][0]
        view,qs,rows=qualify(g,[{'input':item,'source_event':'incomplete-history'}],
                            context=E+'context',evaluation_time=10)
        self.assertFalse(list(view.objects(X.fact,S['condition.variable'])))
        self.assertEqual({},rows[0]['consumed'])
        self.assertEqual('qualification-unresolved',rows[0]['uses'][0]['status'])
        self.assertIn('consumption-history-unresolved',{q['reason'] for q in qs})


class LifecycleIdentityRepairTests(unittest.TestCase):
    def evaluate(self,g,order):
        return qualify(g,[{'input':lifecycle(orders=[order])['items'][0],'source_event':'review-R8'}],context=E+'context',evaluation_time=10)

    def test_expanded_ordering_source_and_key_aliases_preserve_successor(self):
        g=graph(BASE+SECOND)
        for name in ('ordering','source','key'):
            g.add((X[name],OWL.sameAs,X[name+'Alias']))
            for s,p in list(g.subject_predicates(X[name])):
                if p!=OWL.sameAs:g.add((s,p,X[name+'Alias']))
            for p,o in list(g.predicate_objects(X[name])):
                if p!=OWL.sameAs:g.add((X[name+'Alias'],p,o))
        order={'ordering':E+'orderingAlias','source':E+'sourceAlias','before':[[E+'key2',E+'keyAlias']]}
        view,qs,_=self.evaluate(g,order)
        self.assertTrue(list(view.objects(X.fact,S['condition.variable'])))
        self.assertFalse(list(view.objects(X.fact2,S['condition.variable'])))
        self.assertEqual('superseded-write',qs[0]['reason'])

    def test_incompatible_identity_and_alias_hidden_cycles_still_reject(self):
        g=graph(BASE+SECOND)
        order={'ordering':E+'other-order','source':E+'source','before':[[E+'key2',E+'key']]}
        with self.assertRaisesRegex(ValueError,'ordering and source'):self.evaluate(g,order)
        g.add((X.key,OWL.sameAs,X.keyAlias))
        for p,o in list(g.predicate_objects(X.key)):
            if p!=OWL.sameAs:g.add((X.keyAlias,p,o))
        order.update(ordering=E+'ordering',before=[[E+'key',E+'keyAlias']])
        with self.assertRaisesRegex(ValueError,'cycle'):self.evaluate(g,order)


class HardeningExclusionRepairTests(unittest.TestCase):
    def test_unreachable_hardening_retains_diagnostic_and_completeness_exclusion(self):
        g=graph((DATA+STATE).replace('mc:originNeither','mc:originDefender')+'ex:access mc:reachableValue ex:user .')
        item={'kind':'typing_evaluation','id':PREFIX+'typing','library_scope':PREFIX+'library',
              'target_scope':PREFIX+'population','state_facts':[PREFIX+'fact'],'coverage_evaluations':[],
              'role_bindings':{PREFIX+'actor':PREFIX+'entity'}}
        row=produce(g,[{'input':item,'source_event':'review-fixture'}],context=PREFIX+'context',evaluation_time=1)['results'][0]
        self.assertEqual([PREFIX+'a'],row['excluded_records'])
        self.assertEqual('unreachable-by-defender',row['clauses'][0]['disposition'])
        self.assertEqual('excluded-before-attribution',row['clauses'][0]['attribution'])
        self.assertEqual(PREFIX+'a',row['completeness']['exclusions'][0]['record'])
        self.assertIn('unreachable',row['completeness']['exclusions'][0]['reason'])


if __name__=='__main__':unittest.main()
