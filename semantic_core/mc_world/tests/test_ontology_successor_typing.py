"""Ordinary successor typing, retained historical uncertainty, and exact replay."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor

FIXTURE=json.loads((Path(__file__).parent/'fixtures/successor_typing_review.json').read_text())
E='urn:integration:'
S='https://maneuvercalculus.org/ontology/state/'
M='https://maneuvercalculus.org/ontology/maneuver/'


class MaintainedSuccessorTypingTests(unittest.TestCase):
    def run_case(self,name='uncertain_prior_use',*,data=None,inputs=None):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        session=WorldSession(directory.name,ScriptedExtractor({}))
        snapshot=session.admit_ontology(FIXTURE['turtle'] if data is None else data,
            source_id=name,context=E+'context',evaluation_time=10,
            inputs=copy.deepcopy(FIXTURE['inputs'][name]) if inputs is None else inputs)
        query=session.query_ontology();self.assertTrue(query['validation']['conforms'])
        frame=query['contexts'][0]
        life=next(r for r in frame['computations'] if r['kind']=='state_lifecycle')
        typed=next(r for r in frame['computations'] if r['kind']=='typing_evaluation')
        projected=session.project_ontology({'lens':'incident','context':E+'context'})['evidence']
        self.assertEqual(frame['computations'],projected['computations'])
        self.assertEqual(frame['qualifications'],projected['qualifications'])
        self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session,frame,life,typed

    def test_exact_uncertain_old_use_does_not_weaken_independent_successor(self):
        session,frame,life,typed=self.run_case()
        self.assertEqual([E+'fact2'],life['active_facts'])
        triple=['<'+E+'fact2>','<'+S+'condition.satisfies>','<'+E+'different>']
        self.assertIn(triple,[r['triple'] for r in session.query_ontology(predicate=triple[1])['triples']])
        self.assertIs(True,typed['clauses'][0]['satisfied'])
        self.assertIsNone(typed['clauses'][0]['disposition'])
        self.assertEqual('qualification-unresolved',life['uses'][0]['status'])
        self.assertIn('evaluation-context-unresolved',str(life['uses'][0]['qualifications']))
        self.assertEqual({'superseded-write','consumption-qualification-unresolved'},
            {q.get('reason') for q in frame['qualifications'] if q.get('fact')==E+'fact'})
        self.assertEqual([q for q in life['qualifications'] if q.get('fact') is not None],
            typed['state_qualifications'])

    def test_no_use_and_known_use_controls_preserve_the_successor(self):
        for name in ('no_prior_use','known_prior_use'):
            with self.subTest(case=name):
                _,_,life,typed=self.run_case(name)
                self.assertEqual([E+'fact2'],life['active_facts'])
                self.assertIs(True,typed['clauses'][0]['satisfied'])
                if name=='known_prior_use':self.assertEqual('qualifying',life['uses'][0]['status'])

    def test_unordered_competing_values_stay_unknown(self):
        session,frame,life,typed=self.run_case('unordered_current_write')
        self.assertEqual([],life['active_facts']);self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertEqual([],session.query_ontology(predicate='<'+S+'condition.satisfies>')['triples'])
        self.assertIn('write-order-policy-unresolved',{q.get('reason') for q in frame['qualifications']})

    def test_original_r1_without_successor_still_withholds_availability(self):
        data='\n'.join(line for line in FIXTURE['turtle'].splitlines() if not line.startswith('ex:fact2 a '))
        data=data.replace('mc:clausePattern ex:different ; mc:hasProvenanceKind mc:Asserted .\nex:libraryMember',
                          'mc:clausePattern ex:matching ; mc:hasProvenanceKind mc:Asserted .\nex:libraryMember')
        data=data.replace('ex:fact, ex:fact2 .','ex:fact .')
        inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
        inputs['items'][0].update(orders=[],threadings=[]);inputs['items'][1]['state_facts']=[E+'fact']
        session,frame,life,typed=self.run_case(data=data,inputs=inputs)
        self.assertEqual([],life['active_facts']);self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertEqual([],session.query_ontology(predicate='<'+S+'condition.satisfies>')['triples'])
        self.assertEqual([],session.query_ontology(subject='<'+E+'currentTarget>',predicate='<'+M+'record.available_in>')['triples'])
        self.assertIn('consumption-qualification-unresolved',{q.get('reason') for q in frame['qualifications']})

    def test_aliases_preserve_successor_typing_and_history(self):
        data=FIXTURE['turtle']+'''ex:fact <http://www.w3.org/2002/07/owl#sameAs> ex:aOldAlias .
ex:fact2 <http://www.w3.org/2002/07/owl#sameAs> ex:aNewAlias .'''
        inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
        inputs['items'][1]['state_facts']=[E+'aOldAlias',E+'aNewAlias']
        _,frame,_,typed=self.run_case(data=data,inputs=inputs)
        self.assertIs(True,typed['clauses'][0]['satisfied'])
        reasons={q.get('reason') for q in frame['qualifications'] if q.get('fact')==E+'aOldAlias'}
        self.assertEqual({'superseded-write','consumption-qualification-unresolved'},reasons)

    def test_relevant_successor_uncertainty_is_not_globally_suppressed(self):
        data=FIXTURE['turtle']+'''ex:fact2 mc:consumable true ;
mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .'''
        inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
        inputs['items'][0]['uses'].append(dict(inputs['items'][0]['uses'][0],id=E+'newUse',
            at=9,record=E+'currentTarget',fact=E+'fact2',pattern=E+'different'))
        session,frame,_,typed=self.run_case(data=data,inputs=inputs)
        self.assertIsNone(typed['clauses'][0]['satisfied'])
        self.assertEqual([],session.query_ontology(predicate='<'+S+'condition.satisfies>')['triples'])
        self.assertIn(E+'fact2',{q.get('fact') for q in frame['qualifications'] if q.get('reason')=='consumption-qualification-unresolved'})


if __name__=='__main__':unittest.main()
