"""Mixed current/future observations through normal admission, query and replay."""
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
import test_ontology_defense_producers as fixture


class MaintainedMixedConditionTimeTests(unittest.TestCase):
    def check_case(self,rows,expected):
        carrier=fixture.inputs();carrier['items'][-1]['projection']='reference'
        health=next(item for item in carrier['items'] if item['kind']=='health_evaluation')
        health['condition_observations']=rows
        with tempfile.TemporaryDirectory() as directory:
            session=WorldSession(directory,ScriptedExtractor({}))
            snapshot=session.admit_ontology(fixture.DATA,source_id='mixed-observation-times',
                context='urn:review:mixed-times',evaluation_time=12,inputs=carrier)
            computations=session.query_ontology()['contexts'][0]['computations']
            face=next(r for r in computations if r['kind']=='health_evaluation')['faces'][0]
            coverage=next(r for r in computations if r['kind']=='coverage_evaluation')
            condition=face['condition_results'][0]
            self.assertEqual(expected,condition['satisfied'])
            self.assertEqual(expected is True,face['absence_evidence_eligible'])
            self.assertFalse(condition['conflict']);self.assertEqual(len(rows),len(condition['observations']))
            self.assertIn('condition-observation-in-future',{q['code'] for q in face['qualifications']})
            if expected is not None:
                self.assertEqual('live' if expected else 'blind',face['health'])
                self.assertEqual('covered' if expected else 'not-covered',coverage['verdict']['value'])
            self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])
            return condition

    def test_current_and_future_opposites_preserve_eligible_result_and_replay(self):
        for current in (False,True):
            present={'condition':fixture.PREFIX+'condition','satisfied':current}
            future={'condition':fixture.PREFIX+'condition','satisfied':not current,
                    'fired_at':'2026-10-13T12:00:00Z'}
            results=[]
            for rows in ([present,future],[future,present]):
                with self.subTest(current=current,rows=rows):
                    results.append(self.check_case(rows,current))
            if len(results)==2:self.assertEqual(results[0],results[1])

    def test_future_only_has_no_current_result_and_replays(self):
        for value in (False,True):
            with self.subTest(value=value):
                self.check_case([{'condition':fixture.PREFIX+'condition','satisfied':value,
                                 'fired_at':'2026-10-13T12:00:00Z'}],None)


if __name__=='__main__':unittest.main()
