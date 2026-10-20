"""§6.4 concrete occurrence composition at the ordinary admission boundary."""
import copy
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession

X='urn:occurrence:test:'
O='https://maneuvercalculus.org/ontology/runtime/'
DATA='''@prefix x: <urn:occurrence:test:> .
@prefix o: <https://maneuvercalculus.org/ontology/runtime/> .
@prefix s: <https://maneuvercalculus.org/ontology/state/> .
@prefix m: <https://maneuvercalculus.org/ontology/maneuver/> .
@prefix w: <https://maneuvercalculus.org/ontology/world/> .
@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
@prefix p: <https://maneuvercalculus.org/ontology/provenance/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
x:entity a w:Entity . x:role a s:Role . x:value a s:Value .
x:variable a s:Variable ; s:variable.order_kind s:order.kind.dominates ; s:variable.origin s:origin.neither ; s:variable.admits_value x:value .
x:pattern a s:ConditionPattern ; s:pattern.role x:role ; s:pattern.variable x:variable ; s:pattern.operator s:operator.equals ; s:pattern.required_value x:value .
x:clause a s:clause.Clause ; s:clause.pattern x:pattern ; p:kind p:kind.asserted .
x:supplier a m:Record ; m:record.postcondition_clause x:clause ; p:kind p:kind.asserted .
x:consumer a m:Record ; m:record.precondition_clause x:clause ; p:kind p:kind.asserted .
x:variant a m:ImplementationVariant ; p:kind p:kind.asserted .
x:fact a s:ConditionState ; s:condition.entity x:entity ; s:condition.variable x:variable ; s:condition.value x:value ; s:condition.order_key x:key ; p:kind p:kind.asserted .
x:key a s:OrderKey ; s:order_key.value 1 ; s:order_key.ordering x:ordering ; s:order_key.source x:source ; p:kind p:kind.asserted .
x:binding a s:RoleBinding ; s:role_binding.role x:role ; s:role_binding.entity x:entity .
x:a a o:ManeuverOccurrence ; o:occurrence.instantiates x:supplier ; o:occurrence.uses_variant x:variant ;
 o:occurrence.role_binding x:binding ; o:occurrence.yields_state x:fact ;
 o:occurrence.executed_at "2026-10-12T10:00:00Z"^^xsd:dateTime ; p:kind p:kind.asserted .
x:b a o:ManeuverOccurrence ; o:occurrence.instantiates x:consumer ; o:occurrence.uses_variant x:variant ;
 o:occurrence.role_binding x:binding ; o:occurrence.requires_state x:fact ;
 o:occurrence.executed_at "2026-10-12T11:00:00Z"^^xsd:dateTime ; p:kind p:kind.asserted .
x:evidence a e:Item ; e:item.locator "Trace correlates the supplier write with the required state read" .
'''


def carrier(causal=False):
    item={'kind':'occurrence_chain','id':X+'chain','at_time':'2026-10-12T12:00:00Z',
          'occurrences':[
              {'occurrence':X+'a','context':X+'context','required':[],
               'yielded':[{'fact':X+'fact','pattern':X+'pattern'}]},
              {'occurrence':X+'b','context':X+'context','required':[{'fact':X+'fact','pattern':X+'pattern'}],
               'yielded':[]}], 'causal_evidence':[]}
    if causal:
        item['causal_evidence']=[{'earlier':X+'a','later':X+'b','yielded_fact':X+'fact',
                                 'required_fact':X+'fact','evidence':[X+'evidence']}]
    return item


def lifecycle_inputs(consumed_at=20):
    """Two source carriers form one shared state history, with exact clocks."""
    supplier={'kind':'state_lifecycle','id':X+'lifecycle-supplier','orders':[],
        'clock':[{'native_time':10,'at_time':'2026-10-12T10:00:00Z'},
                 {'native_time':15,'at_time':'2026-10-12T10:30:00Z'},
                 {'native_time':20,'at_time':'2026-10-12T11:00:00Z'}],
        'threadings':[{'id':X+'thread','record':X+'supplier','at':10,
            'effects':[{'pattern':X+'pattern','fact':X+'fact'}],
            'role_bindings':{X+'role':X+'entity'}}],
        'uses':[],'withdrawals':[],'consumption_history_complete':True}
    consumer={'kind':'state_lifecycle','id':X+'lifecycle-consumer','orders':[],'clock':[],
        'threadings':[], 'uses':[{'id':X+'use','at':consumed_at,'record':X+'consumer',
            'fact':X+'fact','pattern':X+'pattern','role_bindings':{X+'role':X+'entity'}}],
        'withdrawals':[],'consumption_history_complete':True}
    return [supplier,consumer]


class MaintainedOccurrenceTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.session=WorldSession(temporary.name,ScriptedExtractor({}))

    def admit(self,data=DATA,item=None):
        return self.session.admit_ontology(data,source_id='occurrence-source',context=X+'context',evaluation_time=20,
            inputs={'schema_version':'mc-ontology-inputs/1','items':[carrier() if item is None else item]})

    def result(self):
        return next(r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='occurrence_chain')

    def test_ordinary_compatibility_does_not_assert_coincidence_as_causal_enablement(self):
        snapshot=self.admit();result=self.result()
        self.assertEqual(1,len(result['compatibilities']));self.assertEqual([],result['enabling'])
        self.assertEqual([],self.session.query_ontology(predicate='<'+O+'occurrence.enables>')['triples'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_explicit_supplier_evidence_derives_enablement_and_replays(self):
        snapshot=self.admit(item=carrier(True));result=self.result()
        self.assertEqual([X+'evidence'],result['enabling'][0]['evidence'])
        rows=self.session.query_ontology(predicate='<'+O+'occurrence.enables>')['triples']
        self.assertEqual([['<'+X+'a>','<'+O+'occurrence.enables>','<'+X+'b>']],[r['triple'] for r in rows])
        self.assertTrue(all(r['kind']=='derived' for r in rows))
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_expired_grounding_never_derives_enablement_even_with_supplier_attestation(self):
        data=DATA+'x:fact s:condition.valid_until "2026-10-12T10:30:00Z"^^xsd:dateTime .'
        self.admit(data,carrier(True));result=self.result()
        self.assertEqual([],result['compatibilities']);self.assertEqual([],result['enabling'])
        self.assertTrue(result['qualifications'])

    def test_occurrence_cardinality_and_authored_enablement_are_rejected(self):
        snapshot=self.admit();before=History(self.session.path).events
        for extra in ('x:a o:occurrence.instantiates x:consumer .',
                      'x:variant2 a m:ImplementationVariant . x:a o:occurrence.uses_variant x:variant2 .',
                      'x:a o:occurrence.enables x:b .'):
            with self.subTest(extra=extra),self.assertRaises(ValueError):
                self.session.admit_ontology(DATA+extra,source_id='invalid-occurrence',context=X+'context',evaluation_time=20)
        self.assertEqual(before,History(self.session.path).events);self.assertEqual(snapshot,self.session.current())

    def test_historical_chain_uses_pre_event_state_and_composes_all_lifecycle_carriers(self):
        for consumed_at in (20,15):
            with self.subTest(consumed_at=consumed_at):
                item=carrier(True);item['lifecycle_computation']=X+'lifecycle-supplier'
                data=DATA+'x:fact s:condition.consumable true .'
                snapshot=self.session.admit_ontology(data,source_id='occurrence-history-'+str(consumed_at),
                    context=X+'history-'+str(consumed_at),evaluation_time=20,
                    inputs={'schema_version':'mc-ontology-inputs/1','items':[
                        *lifecycle_inputs(consumed_at),dict(item,occurrences=[dict(row,context=X+'history-'+str(consumed_at))
                            for row in item['occurrences']])]})
                contexts=self.session.query_ontology()['contexts']
                result=next(r for c in contexts if c['context']==X+'history-'+str(consumed_at)
                            for r in c['computations'] if r['kind']=='occurrence_chain')
                self.assertEqual(1 if consumed_at==20 else 0,len(result['enabling']))
                self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_omitted_lifecycle_reference_cannot_hide_future_threading(self):
        history=lifecycle_inputs()[0];history['threadings'][0]['at']=25
        snapshot=self.session.admit_ontology(DATA,source_id='future-thread-history',context=X+'context',evaluation_time=20,
            inputs={'schema_version':'mc-ontology-inputs/1','items':[history,carrier(True)]})
        result=self.result()
        self.assertEqual([],result['compatibilities']);self.assertEqual([],result['enabling'])
        self.assertTrue(any(q.get('reason')=='not-yet-threaded' for q in result['qualifications']))
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_inconsistent_native_and_datetime_order_cannot_hide_consumption(self):
        history=lifecycle_inputs(25);history[0]['clock'][1]['native_time']=25
        data=DATA+'x:fact s:condition.consumable true .'
        snapshot=self.session.admit_ontology(data,source_id='clock-conflict',context=X+'context',evaluation_time=30,
            inputs={'schema_version':'mc-ontology-inputs/1','items':[*history,carrier(True)]})
        result=self.result()
        self.assertEqual([],result['compatibilities']);self.assertEqual([],result['enabling'])
        self.assertTrue(any(q.get('code')=='occurrence-lifecycle-clock-order-conflict' for q in result['qualifications']))
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])


if __name__=='__main__':unittest.main()
