"""Source §6.4 occurrence compatibility and explicit causal evidence gate."""
import copy
import importlib
import unittest
from rdflib import Graph, Literal, Namespace, OWL, RDF, XSD
from mc_world.tests.test_ontology_occurrences import DATA, X, carrier, lifecycle_inputs

O=Namespace('https://maneuvercalculus.org/ontology/runtime/')
S=Namespace('https://maneuvercalculus.org/ontology/state/')
W=Namespace('https://maneuvercalculus.org/ontology/world/')
EX=Namespace(X)


class OccurrenceTests(unittest.TestCase):
    def produce(self,source=None,item=None,prior=(),evaluation_time=20):
        try:module=importlib.import_module('mc_ontology.occurrences')
        except ModuleNotFoundError:self.fail('source-defined occurrence producer is missing')
        return module.produce(Graph().parse(data=DATA,format='turtle') if source is None else source,
            [{'input':carrier() if item is None else item,'source_event':'source-event'}],
            context=X+'context',evaluation_time=evaluation_time,prior_results=prior)

    def test_compatible_shared_state_preserves_compatibility_without_causal_claim(self):
        source=Graph().parse(data=DATA,format='turtle');before=set(source)
        out=self.produce(source);r=out['results'][0]
        self.assertEqual(before,set(source));self.assertEqual(1,len(r['compatibilities']))
        self.assertEqual([],r['enabling']);self.assertEqual(0,len(out['derived']))

    def test_explicit_evidence_identifies_supplier_and_required_fact(self):
        out=self.produce(item=carrier(True));r=out['results'][0]
        self.assertIn((EX.a,O['occurrence.enables'],EX.b),out['derived'])
        self.assertEqual(str(EX.fact),r['enabling'][0]['matches'][0]['required_fact'])

    def test_equal_or_reversed_time_does_not_use_step_index_to_invent_earlier(self):
        for time in ('2026-10-12T10:00:00Z','2026-10-12T09:00:00Z'):
            source=Graph().parse(data=DATA,format='turtle')
            source.set((EX.b,O['occurrence.executed_at'],Literal(time,datatype=XSD.dateTime)))
            source.add((EX.a,O['occurrence.step_index'],Literal(0)));source.add((EX.b,O['occurrence.step_index'],Literal(1)))
            r=self.produce(source,carrier(True))['results'][0]
            self.assertEqual([],r['compatibilities']);self.assertEqual([],r['enabling'])

    def test_future_occurrence_is_not_an_actual_chain_at_requested_time(self):
        item=carrier(True);item['at_time']='2026-10-12T10:30:00Z'
        r=self.produce(item=item)['results'][0]
        self.assertEqual([],r['compatibilities']);self.assertEqual([],r['enabling'])

    def test_wrong_concrete_entity_is_not_pattern_level_compatibility(self):
        source=Graph().parse(data=DATA,format='turtle')
        source.add((EX.other,RDF.type,W.Entity));source.add((EX.binding2,RDF.type,S.RoleBinding))
        source.add((EX.binding2,S['role_binding.role'],EX.role));source.add((EX.binding2,S['role_binding.entity'],EX.other))
        source.set((EX.b,O['occurrence.role_binding'],EX.binding2));source.set((EX.b,O['occurrence.requires_state'],EX.fact2))
        for pred,obj in list(source.predicate_objects(EX.fact)):
            source.add((EX.fact2,pred,EX.other if pred==S['condition.entity'] else obj))
        item=carrier(True);item['occurrences'][1]['required'][0]['fact']=str(EX.fact2)
        item['causal_evidence'][0]['required_fact']=str(EX.fact2)
        r=self.produce(source,item)['results'][0]
        self.assertEqual([],r['compatibilities']);self.assertEqual([],r['enabling'])

    def test_expiry_and_unreported_consumption_withhold_state_support(self):
        for predicate,value in ((S['condition.valid_until'],Literal('2026-10-12T10:30:00Z',datatype=XSD.dateTime)),
                                (S['condition.consumable'],Literal(True))):
            source=Graph().parse(data=DATA,format='turtle');source.add((EX.fact,predicate,value))
            r=self.produce(source,carrier(True))['results'][0]
            self.assertEqual([],r['compatibilities']);self.assertEqual([],r['enabling'])
            self.assertTrue(r['qualifications'])

    def test_legacy_bind_summary_cannot_replace_explicit_alpha_role_binding(self):
        source=Graph().parse(data=DATA,format='turtle');source.remove((EX.b,O['occurrence.role_binding'],None))
        source.add((EX.b,O['occurrence.binds_role'],EX.role))
        with self.assertRaisesRegex(ValueError,'role'):self.produce(source)

    def test_carrier_cannot_omit_grounding_or_attach_untyped_causal_evidence(self):
        item=carrier();item['occurrences'][1]['required']=[]
        with self.assertRaises(ValueError):self.produce(item=item)
        item=carrier(True);item['causal_evidence'][0]['evidence']=[X+'unknown']
        with self.assertRaises(ValueError):self.produce(item=item)

    def test_cross_context_occurrence_is_rejected(self):
        item=carrier();item['occurrences'][1]['context']=X+'other-context'
        with self.assertRaisesRegex(ValueError,'context'):self.produce(item=item)

    def test_historical_qualifying_use_is_available_before_consumption_at_same_time(self):
        from mc_ontology.lifecycle import qualify
        source=Graph().parse(data=DATA+'x:fact s:condition.consumable true .',format='turtle')
        bindings=[{'input':item,'source_event':'history-'+str(index)} for index,item in enumerate(lifecycle_inputs())]
        _,_,prior=qualify(source,bindings,context=X+'context',evaluation_time=20)
        item=carrier(True);item['lifecycle_computation']=X+'lifecycle-supplier'
        result=self.produce(source,item,prior)['results'][0]
        self.assertEqual(1,len(result['enabling']))

    def test_clock_reference_cannot_hide_another_lifecycle_consumption(self):
        from mc_ontology.lifecycle import qualify
        source=Graph().parse(data=DATA+'x:fact s:condition.consumable true .',format='turtle')
        bindings=[{'input':item,'source_event':'history-'+str(index)} for index,item in enumerate(lifecycle_inputs(15))]
        _,_,prior=qualify(source,bindings,context=X+'context',evaluation_time=20)
        for reference in (None,X+'lifecycle-supplier'):
            item=carrier(True)
            if reference:item['lifecycle_computation']=reference
            with self.subTest(reference=reference):
                result=self.produce(source,item,prior)['results'][0]
                self.assertEqual([],result['compatibilities']);self.assertEqual([],result['enabling'])
                self.assertTrue(any(q.get('reason')=='consumed-fact' for q in result['qualifications']))

    def test_omitting_reference_cannot_hide_future_threading_and_missing_clock_is_unknown(self):
        from mc_ontology.lifecycle import qualify
        source=Graph().parse(data=DATA,format='turtle')
        history=lifecycle_inputs()[0];history['threadings'][0]['at']=25
        _,_,prior=qualify(source,[{'input':history,'source_event':'future-history'}],
                          context=X+'context',evaluation_time=20)
        result=self.produce(source,carrier(True),prior)['results'][0]
        self.assertEqual([],result['compatibilities']);self.assertEqual([],result['enabling'])
        self.assertTrue(any(q.get('reason')=='not-yet-threaded' for q in result['qualifications']))
        prior[0]['input']['clock']=[]
        result=self.produce(source,carrier(True),prior)['results'][0]
        self.assertEqual([],result['enabling'])
        self.assertTrue(any(q.get('code')=='occurrence-lifecycle-clock-unresolved' for q in result['qualifications']))

    def test_clock_order_conflict_never_reorders_known_consumption(self):
        from mc_ontology.lifecycle import qualify
        source=Graph().parse(data=DATA+'x:fact s:condition.consumable true .',format='turtle')
        history=lifecycle_inputs(25)
        history[0]['clock'][1]['native_time']=25
        bindings=[{'input':item,'source_event':'history-'+str(index)} for index,item in enumerate(history)]
        _,_,prior=qualify(source,bindings,context=X+'context',evaluation_time=30)
        result=self.produce(source,carrier(True),prior,evaluation_time=30)['results'][0]
        self.assertEqual([],result['enabling']);self.assertEqual([],result['compatibilities'])
        self.assertTrue(any(q.get('code')=='occurrence-lifecycle-clock-order-conflict' for q in result['qualifications']))


if __name__=='__main__':unittest.main()
