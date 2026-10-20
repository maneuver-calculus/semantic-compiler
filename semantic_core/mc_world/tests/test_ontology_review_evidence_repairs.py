"""Exact review premises cross ordinary admission, queries and persisted replay."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor
from test_ontology_core_producers import measured, computation, second_record

CASES=json.loads((Path(__file__).parent/'fixtures/review_evidence_repair_cases.json').read_text())
PREFIX='urn:required-set:test:'


def event(name):return copy.deepcopy(CASES[name]['payload']['ontology'])


class MaintainedEvidenceRepairTests(unittest.TestCase):
    def admit(self,source):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        session=WorldSession(directory.name,ScriptedExtractor({}))
        snapshot=session.admit_ontology(source['data'],source_id='evidence-review',context=source['context'],evaluation_time=12,inputs=source['inputs'])
        results=session.query_ontology()['contexts'][0]['computations']
        self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session,results

    def test_conflicting_condition_permutations_stay_unresolved_with_retained_observations(self):
        readings=[]
        for name in ('condition_false_then_true','condition_true_then_false'):
            _,rows=self.admit(event(name));face=next(r for r in rows if r['kind']=='health_evaluation')['faces'][0]
            self.assertIsNone(face['condition_results'][0]['satisfied']);self.assertFalse(face['absence_evidence_eligible'])
            self.assertIsNone(face['health']);self.assertEqual(2,len(face['condition_results'][0]['observations']))
            readings.append(face['condition_results'])
        self.assertEqual(*readings)

    def test_future_past_and_missing_firing_times(self):
        for fired,eligible in [('2026-10-13T11:00:00Z',False),('2026-10-12T11:00:00Z',True),(None,False)]:
            source=event('future_condition_firing');item=next(i for i in source['inputs']['items'] if i['kind']=='health_evaluation')
            if fired:item['condition_observations'][0]['fired_at']=fired
            else:item['condition_observations'][0].pop('fired_at')
            with self.subTest(fired=fired):
                _,rows=self.admit(source);face=next(r for r in rows if r['kind']=='health_evaluation')['faces'][0]
                self.assertEqual(eligible,face['absence_evidence_eligible'])
                self.assertEqual(True if eligible else None,face['condition_results'][0]['satisfied'])

    def test_constructed_support_one_and_two_reach_grounding_without_global_scalar(self):
        for name,value in [('control',1),('variation_support',2)]:
            with self.subTest(case=name):
                session,rows=self.admit(event(name));core=next(r for r in rows if r['kind']=='core_computation')
                groundings=[r for r in rows if r['kind']=='grounding_evidence']
                for row in groundings:
                    self.assertEqual(value,row['core_support']);basis=row['core_support_basis']
                    self.assertEqual(core['input_id'],basis['computation']);self.assertEqual(core['population'],basis['population'])
                    self.assertEqual(core['library_revision'],basis['library_revision']);self.assertTrue(basis['required_sets_complete'])
                    self.assertEqual(core['input']['population_scope'],basis['completeness_basis']['population_claim'])
                self.assertEqual([],session.query_ontology(predicate='<https://maneuvercalculus.org/ontology/maneuver/core.support>')['triples'])

    def test_each_equivalent_singleton_population_retains_its_nonempty_subset(self):
        _,rows=self.admit(event('canonical_outside_population'));cores=[r for r in rows if r['kind']=='core_computation']
        self.assertEqual(2,len(cores));self.assertEqual(cores[0]['core'],cores[1]['core'])
        for core in cores:
            self.assertEqual(1,core['support']);self.assertEqual({'numerator':1,'denominator':1},core['nonempty_subset_stability'])

    def test_same_core_keeps_distinct_selected_population_supports(self):
        source=event('variation_support');items=source['inputs']['items']
        source['data']+=second_record().replace('ex:b','ex:c')+'''
        ex:populationBC a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:b,ex:c .
        '''
        items.extend([measured('c'),measured('c',primitive=True),computation(name='computationBC',population='populationBC')])
        ground=copy.deepcopy(next(i for i in items if i['kind']=='grounding_evidence' and i['component']==PREFIX+'privatePrimitive'))
        ground.update(id=PREFIX+'private-ground-BC',core_computation=PREFIX+'computationBC');items.append(ground)
        _,rows=self.admit(source);cores=[r for r in rows if r['kind']=='core_computation']
        self.assertEqual(cores[0]['core'],cores[1]['core']);self.assertEqual({1,2},{r['support'] for r in cores})
        grounds={r['input_id']:r for r in rows if r['kind']=='grounding_evidence'}
        selected=grounds[PREFIX+'private-ground-BC']
        self.assertEqual('discriminating',selected['role']);self.assertEqual(1,selected['core_support'])
        self.assertTrue(selected['no_transfer_demonstrated'])
        self.assertEqual(PREFIX+'populationBC',selected['core_support_basis']['population_scope'])
        self.assertEqual(2,grounds[PREFIX+'private-ground-input']['core_support'])

    def test_untrusted_available_source_retains_live_qualified_reference_control(self):
        source=event('control');item=next(i for i in source['inputs']['items'] if i['kind']=='health_evaluation')
        item['source_statuses'][0]['trust']='untrusted'
        _,rows=self.admit(source);face=next(r for r in rows if r['kind']=='health_evaluation')['faces'][0]
        coverage=next(r for r in rows if r['kind']=='coverage_evaluation')
        self.assertEqual('live',face['health']);self.assertFalse(face['absence_evidence_eligible'])
        self.assertIn('untrusted-trigger-used',{q['code'] for q in face['qualifications']})
        self.assertEqual('covered',coverage['verdict']['value'])


if __name__=='__main__':unittest.main()
