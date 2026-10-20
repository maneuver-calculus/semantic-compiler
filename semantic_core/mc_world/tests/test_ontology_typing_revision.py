"""§2.5 clause typing carries its declared maneuver-library revision or its gap."""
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


class MaintainedTypingRevisionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.session=WorldSession(temp.name,ScriptedExtractor({}))

    def admit(self,inputs):
        snapshot=self.session.admit_ontology(FIXTURE['turtle'],source_id='typing-library-source',
            context=E+'context',evaluation_time=10,inputs=inputs)
        query=self.session.query_ontology();frame=query['contexts'][0]
        result=next(r for r in frame['computations'] if r['kind']=='typing_evaluation')
        self.assertEqual(snapshot['world']['ontology']['contexts'][0],
            self.session.project_ontology({'lens':'incident','context':E+'context'})['evidence'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])
        return snapshot,frame,result

    def test_explicit_library_revision_is_preserved_with_exact_input_and_source(self):
        inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
        supplied=inputs['items'][1];supplied['library_revision']='typed-library/17'
        snapshot,frame,result=self.admit(inputs)
        self.assertEqual('typed-library/17',result['library_revision'])
        self.assertEqual(supplied,result['input']);self.assertTrue(result['source_events'])
        self.assertIs(True,result['clauses'][0]['satisfied'])
        self.assertNotIn('typing-library-revision-unreported',{q['code'] for q in result['qualifications']})
        receipt=next(r for r in frame['receipts'] if r['rule']=='compiler-producer:typing')
        self.assertEqual(supplied,receipt['inputs'][0]['input'])
        self.assertEqual(result['source_events'],[receipt['inputs'][0]['source_event']])
        self.assertEqual('typed-library/17',receipt['results'][0]['library_revision'])
        self.assertIn('2.5',receipt['source_clauses'])

    def test_absent_revision_stays_qualified_without_weakening_known_successor(self):
        inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
        _,frame,result=self.admit(inputs)
        self.assertIsNone(result['library_revision'])
        self.assertNotIn('library_revision',result['input'])
        self.assertEqual(inputs['items'][1],result['input'])
        self.assertIs(True,result['clauses'][0]['satisfied'])
        issue=next(q for q in result['qualifications'] if q['code']=='typing-library-revision-unreported')
        self.assertEqual('2.5',issue['source_clause'])
        self.assertIn(issue,frame['qualifications'])
        self.assertEqual({'superseded-write','consumption-qualification-unresolved'},
            {q.get('reason') for q in result['state_qualifications'] if q.get('fact')==E+'fact'})

    def test_invalid_revision_rejects_without_appending_history(self):
        for value in (None,'','   ',17):
            inputs=copy.deepcopy(FIXTURE['inputs']['uncertain_prior_use'])
            inputs['items'][1]['library_revision']=value
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.session.admit_ontology(FIXTURE['turtle'],source_id='bad-library-revision',
                    context=E+'context',evaluation_time=10,inputs=inputs)
            self.assertEqual([],History(self.session.path).events)


if __name__=='__main__':unittest.main()
