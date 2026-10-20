"""Ordinary source/history boundaries for state lifecycle and withdrawal."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor
from mc_world.tests.test_ontology_integration import SATISFACTION_DATA

E='urn:integration:'
S='https://maneuvercalculus.org/ontology/state/'
BASE=SATISFACTION_DATA+'''
ex:key mc:drawnFromOrdering ex:ordering ; mc:writeSource ex:source ; mc:keyValue 1 .
ex:clause a mc:Clause ; mc:clausePattern ex:matching ; mc:hasProvenanceKind mc:Asserted .
ex:record a mc:ManeuverRecord ; mc:hasPreconditionClause ex:clause ; mc:hasProvenanceKind mc:Asserted .
'''
SECOND='''ex:key2 a mc:OrderKey ; mc:drawnFromOrdering ex:ordering ; mc:writeSource ex:source ; mc:keyValue 2 ; mc:hasProvenanceKind mc:Asserted .
ex:fact2 a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:variable ; mc:atValue ex:other ; mc:orderKey ex:key2 ; mc:hasProvenanceKind mc:Asserted .'''

def lifecycle(**changes):
    item={'kind':'state_lifecycle','id':E+'history','orders':[],'clock':[],'uses':[],
          'threadings':[],'withdrawals':[],'consumption_history_complete':True}
    item.update(changes)
    return {'schema_version':'mc-ontology-inputs/1','items':[item]}

class MaintainedLifecycleTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.session=WorldSession(d.name,ScriptedExtractor({}))
    def admit(self,data,source='states',at=10,inputs=None):
        return self.session.admit_ontology(data,source_id=source,context=E+'context',evaluation_time=at,inputs=inputs)
    def satisfied(self):
        return self.session.query_ontology(predicate='<'+S+'condition.satisfies>')['triples']
    def replay(self,snapshot):
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])
    def test_order_chooses_declared_successor_not_arrival_and_replays(self):
        out=self.admit(BASE+SECOND,inputs=lifecycle(orders=[{'ordering':E+'ordering','source':E+'source',
                       'before':[[E+'key2',E+'key']]}]))
        self.assertEqual(['<'+E+'fact>'],[r['triple'][0] for r in self.satisfied()])
        self.assertEqual('superseded-write',self.session.query_ontology()['contexts'][0]['qualifications'][0]['reason'])
        self.replay(out)
    def test_consumable_first_use_and_second_use_outcome(self):
        data=BASE+'ex:fact mc:consumable true .'
        use={'id':E+'firstUse','at':11,'record':E+'record','fact':E+'fact','pattern':E+'matching',
             'role_bindings':{E+'role':E+'entity'}}
        self.admit(data,inputs=lifecycle(uses=[use,dict(use,id=E+'secondUse',at=12)]))
        self.assertEqual(1,len(self.satisfied()))
        out=self.session.advance([],evaluation_time=12,checkpoint='spent')
        self.assertEqual([],self.satisfied())
        uses=self.session.query_ontology()['contexts'][0]['computations'][0]['uses']
        self.assertEqual(['qualifying','rejected-already-consumed'],[u['status'] for u in uses])
        self.replay(out)
    def test_threading_uses_same_fact_and_waits_for_occurrence(self):
        data=BASE+SECOND+'''ex:outClause a mc:Clause ; mc:clausePattern ex:different ; mc:hasProvenanceKind mc:Asserted .
        ex:record mc:hasPostconditionClause ex:outClause .'''
        inputs=lifecycle(orders=[{'ordering':E+'ordering','source':E+'source','before':[[E+'key',E+'key2']]}],
            threadings=[{'id':E+'occurrence','record':E+'record','at':11,
                         'role_bindings':{E+'role':E+'entity'},'effects':[{'pattern':E+'different','fact':E+'fact2'}]}])
        self.admit(data,inputs=inputs)
        self.assertEqual(['<'+E+'fact>'],[r['triple'][0] for r in self.satisfied()])
        out=self.session.advance([],evaluation_time=12,checkpoint='threaded')
        self.assertEqual(['<'+E+'fact2>'],[r['triple'][0] for r in self.satisfied()])
        self.replay(out)
    def test_threading_spends_its_consumable_input_without_separate_use(self):
        data=BASE+SECOND+'''ex:fact mc:consumable true .
        ex:outClause a mc:Clause ; mc:clausePattern ex:different ; mc:hasProvenanceKind mc:Asserted .
        ex:record mc:hasPostconditionClause ex:outClause .'''
        inputs=lifecycle(orders=[{'ordering':E+'ordering','source':E+'source','before':[[E+'key',E+'key2']]}],
            threadings=[{'id':E+'execution','record':E+'record','at':11,
                         'role_bindings':{E+'role':E+'entity'},'effects':[{'pattern':E+'different','fact':E+'fact2'}]}])
        initial=self.admit(data,inputs=inputs)
        out=self.session.advance([],evaluation_time=11,checkpoint='executed-and-spent')
        result=self.session.query_ontology()['contexts'][0]['computations'][0]
        self.assertEqual([E+'execution'],result['consumed'][E+'fact']['uses'])
        self.assertEqual(['<'+E+'fact2>'],[r['triple'][0] for r in self.satisfied()])
        self.replay(initial);self.replay(out)
    def test_withdrawal_retracts_only_named_source_support(self):
        old=self.admit(SATISFACTION_DATA,'first')
        self.admit(SATISFACTION_DATA,'independent')
        self.admit('', 'withdraw-first',inputs=lifecycle(withdrawals=[{'source_id':'first','at':10,'reason':'source retracted'}]))
        self.assertEqual(1,len(self.satisfied()))
        out=self.admit('', 'withdraw-second',inputs=lifecycle(id=E+'history2',withdrawals=[{'source_id':'independent','at':10,'reason':'second source retracted'}]))
        self.assertEqual([],self.satisfied())
        self.assertEqual(2,len(self.session.query_ontology()['contexts'][0]['withdrawals']))
        self.replay(out);self.replay(old)
        self.assertTrue(any(e['kind']=='record' and e['payload']['source']=='first' for e in History(self.session.path).events))
    def test_interval_clock_binding_advances_without_implicit_conversion(self):
        data=BASE+'ex:fact mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .'
        self.admit(data,inputs=lifecycle(clock=[{'native_time':10,'at_time':'2026-10-11T12:00:00Z'},
                                               {'native_time':11,'at_time':'2026-10-13T12:00:00Z'}]))
        self.assertEqual(1,len(self.satisfied()))
        out=self.session.advance([],evaluation_time=11,checkpoint='expired')
        self.assertEqual([],self.satisfied());self.replay(out)

if __name__=='__main__':unittest.main()

class WithdrawnProducerSupportTests(unittest.TestCase):
    def test_withdrawn_record_suspends_dependent_carriers_without_rewriting_them(self):
        from test_ontology_core_producers import DATA, measured, computation
        with tempfile.TemporaryDirectory() as d:
            s=WorldSession(d,ScriptedExtractor({}))
            s.admit_ontology(DATA,source_id='record-source',context=E+'context',evaluation_time=10)
            original=s.admit_ontology('',source_id='computation-source',context=E+'context',evaluation_time=10,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[measured(),measured(primitive=True),computation()]})
            self.assertTrue(any(r.get('core') for r in s.query_ontology()['contexts'][0]['computations']))
            out=s.admit_ontology('',source_id='withdraw',context=E+'context',evaluation_time=10,
                inputs=lifecycle(withdrawals=[{'source_id':'record-source','at':10,'reason':'withdrawn evidence'}]))
            computations=s.query_ontology()['contexts'][0]['computations']
            self.assertFalse(any(r.get('core') for r in computations))
            self.assertEqual(3,sum(r['kind']=='withdrawn_input' for r in computations))
            self.assertEqual(original['world']['ontology'],History(s.path).replay(original['snapshot_id'])['ontology'])
            self.assertEqual(out['world']['ontology'],History(s.path).replay(out['snapshot_id'])['ontology'])

class WithdrawnCarrierSupportTests(unittest.TestCase):
    def test_input_only_core_withdrawal_suspends_grounding(self):
        from test_ontology_defense_producers import DATA, inputs, PREFIX
        carrier=inputs();core_items=carrier['items'][:3];ground=carrier['items'][3]
        with tempfile.TemporaryDirectory() as d:
            s=WorldSession(d,ScriptedExtractor({}))
            for source,data,items in [('rdf',DATA,[]),('core-inputs','',core_items),('grounding-input','',[ground])]:
                s.admit_ontology(data,source_id=source,context=E+'context',evaluation_time=10,
                    inputs={'schema_version':'mc-ontology-inputs/1','items':items})
            self.assertEqual('spanning',next(r for r in s.query_ontology()['contexts'][0]['computations'] if r['kind']=='grounding_evidence')['role'])
            out=s.admit_ontology('',source_id='withdraw-core-input',context=E+'context',evaluation_time=10,
                inputs=lifecycle(withdrawals=[{'source_id':'core-inputs','at':10,'reason':'measurement withdrawn'}]))
            result=s.query_ontology()['contexts'][0]['computations']
            self.assertFalse(any(r['kind']=='grounding_evidence' for r in result))
            withheld=next(r for r in result if r['kind']=='withdrawn_input')
            self.assertEqual([PREFIX+'computation'],withheld['withdrawn_input_dependencies'])
            self.assertEqual(out['world']['ontology'],History(s.path).replay(out['snapshot_id'])['ontology'])
