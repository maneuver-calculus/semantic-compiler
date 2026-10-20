"""Declared ordering/use history changes supported state, never source evidence."""
import copy
import importlib
import unittest
from rdflib import Literal, RDF, OWL
import test_ontology_temporal as temporal_fixture
EX, S, M = temporal_fixture.EX, temporal_fixture.S, temporal_fixture.M

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.helper = temporal_fixture.TemporalQualificationTests()
        self.g = self.helper.graph()
        self.item = {'kind':'state_lifecycle', 'id':str(EX.lifecycle), 'orders':[],
                     'clock':[], 'threadings':[], 'uses':[], 'withdrawals':[],
                     'consumption_history_complete':True}
    def qualify(self, at=10):
        try:
            module = importlib.import_module('mc_ontology.lifecycle')
        except ModuleNotFoundError:
            self.fail('lifecycle carrier is not implemented')
        return module.qualify(self.g, [{'input':self.item,'source_event':'test-event'}],
                              context=str(EX.context), evaluation_time=at)
    def test_declared_order_supersedes_even_equal_value(self):
        self.helper.add_fact(self.g,EX.second)
        self.item['orders']=[{'ordering':str(EX.order),'source':str(EX.source),
                              'before':[[str(EX.fact)+':key',str(EX.second)+':key']]}]
        before=set(self.g)
        view,qs,result=self.qualify()
        self.assertEqual(before,set(self.g))
        self.assertFalse(list(view.objects(EX.fact,S['condition.variable'])))
        self.assertTrue(list(view.objects(EX.second,S['condition.variable'])))
        self.assertEqual([str(EX.fact)],[q['fact'] for q in qs])
        self.assertEqual('superseded-write',qs[0]['reason'])
    def test_unordered_and_cycle_never_choose_arrival(self):
        self.helper.add_fact(self.g,EX.second)
        view,qs,result=self.qualify()
        self.assertEqual(2,len(qs))
        self.item['orders']=[{'ordering':str(EX.order),'source':str(EX.source),
            'before':[[str(EX.fact)+':key',str(EX.second)+':key'],[str(EX.second)+':key',str(EX.fact)+':key']]}]
        with self.assertRaises(ValueError): self.qualify()
    def test_clock_binding_is_explicit_and_time_specific(self):
        from rdflib import XSD
        self.g.add((EX.fact,S['condition.valid_until'],Literal('2026-10-12T12:00:00Z',datatype=XSD.dateTime)))
        self.item['clock']=[{'native_time':10,'at_time':'2026-10-11T12:00:00Z'}]
        self.assertEqual([],self.qualify()[1])
        self.assertEqual('evaluation-context-unresolved',self.qualify(11)[1][0]['reason'])
    def test_consumption_spends_first_qualifying_use_only(self):
        self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['uses']=[{'id':str(EX.use), 'at':5,'record':str(EX.record),'fact':str(EX.fact),
                           'pattern':str(EX.pattern),'role_bindings':{}}]
        self.assertEqual([],self.qualify(4)[1])
        self.assertEqual('consumed-fact',self.qualify(6)[1][0]['reason'])
        self.assertEqual(str(EX.use),self.qualify(6)[2][0]['uses'][0]['id'])
        self.item['uses'][0]['pattern']=str(EX.noPattern)
        with self.assertRaises(ValueError): self.qualify(6)
    def test_unreported_use_history_does_not_assume_unused(self):
        self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['consumption_history_complete']=False
        self.assertEqual('consumption-history-unresolved',self.qualify()[1][0]['reason'])

    def use(self, name, at, fact=EX.fact):
        return {'id':str(EX[name]), 'at':at, 'record':str(EX.record),
                'fact':str(fact), 'pattern':str(EX.pattern), 'role_bindings':{}}

    def thread(self, at=5):
        self.g.add((EX.producer,RDF.type,M.Record))
        self.g.add((EX.producer,M['record.postcondition_clause'],EX.output))
        self.g.add((EX.output,S['clause.pattern'],EX.pattern))
        self.item['threadings']=[{'id':str(EX.thread), 'record':str(EX.producer),
            'at':at, 'effects':[{'pattern':str(EX.pattern),'fact':str(EX.fact)}],
            'role_bindings':{}}]

    def alias(self):
        self.g.add((EX.fact,OWL.sameAs,EX.alias))
        for predicate,obj in list(self.g.predicate_objects(EX.fact)):
            if predicate != OWL.sameAs:self.g.add((EX.alias,predicate,obj))

    def test_persistent_fact_can_satisfy_repeated_uses(self):
        self.item['uses']=[self.use('first',5),self.use('second',6)]
        view,qs,results=self.qualify()
        self.assertEqual(['qualifying','qualifying'],[u['status'] for u in results[0]['uses']])
        self.assertEqual({},results[0]['consumed'])
        self.assertTrue(list(view.objects(EX.fact,S['condition.variable'])))

    def test_same_time_use_cannot_read_threaded_output_without_order(self):
        self.thread()
        self.item['uses']=[self.use('same_time',5),self.use('later',6)]
        _,_,results=self.qualify()
        self.assertEqual(['not-qualifying','qualifying'],[u['status'] for u in results[0]['uses']])

    def test_consumption_applies_to_all_names_of_shared_fact(self):
        self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.alias()
        self.item['uses']=[self.use('first',5),self.use('second',6,EX.alias)]
        view,_,results=self.qualify()
        self.assertEqual(['qualifying','rejected-already-consumed'],[u['status'] for u in results[0]['uses']])
        self.assertFalse(list(view.objects(EX.alias,S['condition.variable'])))

    def test_thread_time_applies_to_all_names_of_shared_fact(self):
        self.alias(); self.thread()
        view,_,_=self.qualify(4)
        self.assertFalse(list(view.objects(EX.alias,S['condition.variable'])))

    def test_reported_use_does_not_prove_missing_prior_consumption_history(self):
        self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['consumption_history_complete']=False
        self.item['uses']=[self.use('attempt',5)]
        _,_,results=self.qualify()
        self.assertEqual('qualification-unresolved',results[0]['uses'][0]['status'])
        self.assertEqual({},results[0]['consumed'])

    def test_simultaneous_consumption_does_not_identify_two_first_uses(self):
        self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['uses']=[self.use('one',5),self.use('two',5)]
        view,_,results=self.qualify()
        self.assertEqual(['simultaneous-consumption-unresolved']*2,
                         [u['status'] for u in results[0]['uses']])
        self.assertFalse(results[0]['consumed'][str(EX.fact)]['first_use_unique'])
        self.assertFalse(list(view.objects(EX.fact,S['condition.variable'])))

    def test_equivalent_pattern_names_are_one_record_precondition(self):
        self.g.add((EX.pattern,OWL.sameAs,EX.patternAlias))
        for predicate,obj in list(self.g.predicate_objects(EX.pattern)):
            if predicate != OWL.sameAs:self.g.add((EX.patternAlias,predicate,obj))
        self.g.add((EX.clause,S['clause.pattern'],EX.patternAlias))
        self.item['uses']=[self.use('use',5)]
        self.assertEqual('qualifying',self.qualify()[2][0]['uses'][0]['status'])

    def test_conflicting_role_alias_bindings_are_rejected(self):
        self.g.add((EX.role,OWL.sameAs,EX.roleAlias))
        use=self.use('use',5)
        for pairs in (((EX.role,EX.entity),(EX.roleAlias,EX.other_entity)),
                      ((EX.roleAlias,EX.other_entity),(EX.role,EX.entity))):
            use['role_bindings']={str(r):str(e) for r,e in pairs}
            self.item['uses']=[use]
            with self.assertRaisesRegex(ValueError,'role.*conflict'):self.qualify()

    def executing_thread(self):
        self.helper.add_fact(self.g,EX.outputFact,entity=EX.other_entity,value=EX.outputValue)
        for predicate,obj in ((RDF.type,S.ConditionPattern),(S['pattern.variable'],EX.variable),
                              (S['pattern.operator'],S['operator.equals']),
                              (S['pattern.required_value'],EX.outputValue)):
            self.g.add((EX.outputPattern,predicate,obj))
        self.g.add((EX.record,M['record.postcondition_clause'],EX.outputClause))
        self.g.add((EX.outputClause,S['clause.pattern'],EX.outputPattern))
        self.item['threadings']=[{'id':str(EX.execution),'record':str(EX.record),'at':5,
            'role_bindings':{},'effects':[{'pattern':str(EX.outputPattern),'fact':str(EX.outputFact)}]}]

    def test_threading_must_account_for_every_postcondition_clause(self):
        self.executing_thread();self.item['threadings'][0]['effects']=[]
        with self.assertRaisesRegex(ValueError,'every.*postcondition'):self.qualify()

    def test_one_disjunctive_effect_value_can_satisfy_the_yielded_pattern(self):
        self.executing_thread()
        self.g.add((EX.outputPattern,S['pattern.required_value'],EX.alternativeOutputValue))
        self.assertEqual('threaded',self.qualify()[2][0]['threadings'][0]['status'])

    def test_threading_itself_spends_unique_consumable_precondition(self):
        self.executing_thread();self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        view,_,results=self.qualify()
        self.assertFalse(list(view.objects(EX.fact,S['condition.variable'])))
        self.assertEqual([str(EX.execution)],results[0]['consumed'][str(EX.fact)]['uses'])

    def test_explicit_use_and_threading_are_one_consumption_occurrence(self):
        self.executing_thread();self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['uses']=[self.use('explicitSelection',5)]
        consumed=self.qualify()[2][0]['consumed'][str(EX.fact)]
        self.assertTrue(consumed['first_use_unique'])
        self.assertEqual([str(EX.explicitSelection)],consumed['uses'])

    def test_ambiguous_consumable_preconditions_need_explicit_selection(self):
        self.executing_thread();self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.helper.add_fact(self.g,EX.second,entity=EX.another_entity)
        self.g.add((EX.second,S['condition.consumable'],Literal(True)))
        with self.assertRaisesRegex(ValueError,'consumable.*selection'):self.qualify()
        self.item['uses']=[self.use('selected',5)]
        view,_,results=self.qualify()
        self.assertEqual('threaded',results[0]['threadings'][0]['status'])
        self.assertFalse(list(view.objects(EX.fact,S['condition.variable'])))
        self.assertTrue(list(view.objects(EX.second,S['condition.variable'])))

    def test_pre_event_view_preserves_input_and_withholds_current_output(self):
        self.executing_thread();self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        from mc_ontology.lifecycle import qualify
        before,_,results=qualify(self.g,[{'input':self.item,'source_event':'test-event'}],
            context=str(EX.context),evaluation_time=5,before_events=True)
        self.assertTrue(list(before.objects(EX.fact,S['condition.variable'])))
        self.assertFalse(list(before.objects(EX.outputFact,S['condition.variable'])))
        self.assertEqual('before-events',results[0]['phase'])
        self.assertEqual({},results[0]['consumed'])
        after,_,_=self.qualify(5)
        self.assertFalse(list(after.objects(EX.fact,S['condition.variable'])))
        self.assertTrue(list(after.objects(EX.outputFact,S['condition.variable'])))

    def test_simultaneous_threadings_cannot_both_spend_one_fact(self):
        self.executing_thread();self.g.add((EX.fact,S['condition.consumable'],Literal(True)))
        self.item['threadings'].append(dict(self.item['threadings'][0],id=str(EX.parallelExecution)))
        with self.assertRaisesRegex(ValueError,'simultaneous threading consumption'):self.qualify()

if __name__=='__main__': unittest.main()
