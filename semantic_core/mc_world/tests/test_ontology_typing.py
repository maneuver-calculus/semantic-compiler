"""Scoped precondition attribution from normal immutable source inputs."""
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from test_ontology_core_producers import DATA, PREFIX as E, measured, computation
F='https://maneuvercalculus.org/ontology/defense/'
STATE='''ex:entity a <https://maneuvercalculus.org/ontology/world/Entity> .
ex:key a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
ex:fact a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:access ; mc:atValue ex:guest ; mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .'''
def request():return {'kind':'typing_evaluation','id':E+'typing','library_scope':E+'library','target_scope':E+'population',
                      'state_facts':[E+'fact'],'coverage_evaluations':[],'role_bindings':{E+'actor':E+'entity'}}
class MaintainedTypingTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.session=WorldSession(d.name,ScriptedExtractor({}))
    def admit(self,data,items,source='typing-source'):
        return self.session.admit_ontology(data,source_id=source,context=E+'context',evaluation_time=1,
            inputs={'schema_version':'mc-ontology-inputs/1','items':items})
    def result(self):return [r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='typing_evaluation'][0]
    def test_ambient_exclusion_and_monotone_library_extension_replay(self):
        before=self.admit(DATA+STATE,[request()]);row=self.result()
        self.assertEqual([E+'a'],row['excluded_records'])
        self.assertEqual('ambient',row['clauses'][0]['reading']);self.assertIsNone(row['clauses'][0]['disposition'])
        later=self.admit('@prefix mc: <https://maneuvercalculus.org/ontology/core#> . @prefix ex: <'+E+'> . ex:target mc:hasPostconditionClause ex:a_clause .',[],'new-library-effect')
        row=self.result();self.assertEqual([],row['excluded_records']);self.assertEqual('precondition-unmet',row['clauses'][0]['disposition'])
        self.assertEqual('composable',row['clauses'][0]['reading'])
        for snap in (before,later):self.assertEqual(snap['world']['ontology'],History(self.session.path).replay(snap['snapshot_id'])['ontology'])
    def test_unmodeled_state_is_unknown_not_an_ambient_exclusion(self):
        r=request();r['state_facts']=[]
        self.admit(DATA,[r]);row=self.result();self.assertEqual([],row['excluded_records'])
        self.assertEqual('undetermined',row['clauses'][0]['disposition']);self.assertIsNone(row['clauses'][0]['satisfied'])
    def test_unreachable_hardening_never_reports_defended(self):
        data=(DATA+STATE).replace('mc:originNeither','mc:originDefender')+'ex:access mc:reachableValue ex:user .'
        self.admit(data,[request()]);row=self.result()['clauses'][0]
        self.assertEqual('hardening-absence',row['reading']);self.assertEqual('unreachable-by-defender',row['disposition'])
    def test_defended_needs_actual_placement_and_carries_reach_assumption(self):
        data=(DATA+STATE).replace('mc:originNeither','mc:originDefender')+'''
        @prefix f: <https://maneuvercalculus.org/ontology/defense/> .
        ex:action a f:Maneuver ; f:maneuver.invalidates_condition ex:a_p .
        ex:posture a f:DeploymentPosture ; f:posture.deploys ex:action .'''
        coverage={'kind':'coverage_evaluation','id':E+'coverage','maneuver':E+'a','posture':E+'posture','at_time':'2026-10-12T12:00:00Z',
                  'modeled_cells':[F+'cell.'+fn+'.'+loc for fn in ('prevent','detect','respond') for loc in ('precondition','mechanism','postcondition')],
                  'core_computation':E+'computation'}
        r=request();r['coverage_evaluations']=[E+'coverage'];r['at_time']=coverage['at_time']
        self.admit(data,[measured(),measured(primitive=True),computation(),coverage,r]);row=self.result()
        self.assertEqual('defended',row['clauses'][0]['disposition'])
        self.assertTrue(any(q['code']=='default-open-reachable-range' for q in row['qualifications']))

    def test_contested_trace_distinguishes_no_attempt_from_failed_attempt_and_missing_evidence(self):
        data=(DATA+STATE).replace('mc:originNeither','mc:originDefender')+'''
        @prefix f: <https://maneuvercalculus.org/ontology/defense/> .
        ex:target mc:hasPostconditionClause ex:a_clause .
        ex:action a f:Maneuver ; f:maneuver.invalidates_condition ex:a_p .
        ex:posture a f:DeploymentPosture ; f:posture.deploys ex:action .'''
        coverage={'kind':'coverage_evaluation','id':E+'coverage','maneuver':E+'a','posture':E+'posture',
            'at_time':'2026-10-12T12:00:00Z','modeled_cells':[
                F+'cell.'+fn+'.'+loc for fn in ('prevent','detect','respond')
                for loc in ('precondition','mechanism','postcondition')],'core_computation':E+'computation'}
        rows=[]
        for name,status,expected in [('unknown',None,'undetermined'),('idle','not-attempted','precondition-unmet'),
                ('failed','attempted-not-established','defended'),('claimed-success','attempted-established','undetermined')]:
            r=request();r.update(id=E+'typing-'+name,coverage_evaluations=[E+'coverage'],at_time=coverage['at_time'])
            if status:r['attempts']=[{'clause':E+'a_clause','status':status,'evidence':[E+'trace-'+name]}]
            rows.append((r,expected))
        snapshot=self.admit(data,[measured(),measured(primitive=True),computation(),coverage]+[r for r,_ in rows])
        results={r['input_id']:r for r in self.session.query_ontology()['contexts'][0]['computations']
                 if r['kind']=='typing_evaluation'}
        for request_row,expected in rows:
            row=results[request_row['id']]['clauses'][0]
            self.assertEqual('contested',row['reading'])
            self.assertEqual(expected,row['disposition'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

if __name__=='__main__':unittest.main()
