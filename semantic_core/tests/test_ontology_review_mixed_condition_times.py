"""R2/R3 composition: a future observation cannot arbitrate current evidence."""
import unittest
from rdflib import Literal, XSD
import test_ontology_health_producer as fixture


class MixedConditionTimeTests(unittest.TestCase):
    def evaluate(self, observations):
        f=fixture.HealthProducerTests();graph=f.graph();item=f.item()
        for predicate,value in ((fixture.D['face.validation_status'],fixture.D['validation.status.validated']),
                (fixture.D['face.validation_test'],Literal('observed-test')),
                (fixture.D['face.validation_date'],Literal('2026-10-11',datatype=XSD.date)),
                (fixture.D['face.requires_condition'],fixture.EX.condition)):
            graph.add((fixture.EX.face,predicate,value))
        item['condition_observations']=observations
        return f.result(item,graph)

    def test_future_opposite_observation_preserves_current_result_in_each_order(self):
        for current in (False,True):
            present={'condition':str(fixture.EX.condition),'satisfied':current}
            future={'condition':str(fixture.EX.condition),'satisfied':not current,
                    'fired_at':'2026-10-13T12:00:00Z'}
            control=self.evaluate([present]);conditions=[]
            for rows in ([present,future],[future,present]):
                with self.subTest(current=current,rows=rows):
                    result=self.evaluate(rows);condition=result['condition_results'][0]
                    conditions.append(condition)
                    self.assertEqual(current,condition['satisfied'])
                    self.assertEqual(control['health'],result['health'])
                    self.assertEqual(control['absence_evidence_eligible'],result['absence_evidence_eligible'])
                    self.assertFalse(condition['conflict']);self.assertEqual(2,len(condition['observations']))
                    self.assertIn('condition-observation-in-future',{q['code'] for q in result['qualifications']})
            self.assertEqual(conditions[0],conditions[1])

    def test_future_only_observation_remains_unresolved_for_both_polarities(self):
        for value in (False,True):
            with self.subTest(value=value):
                row={'condition':str(fixture.EX.condition),'satisfied':value,
                     'fired_at':'2026-10-13T12:00:00Z'}
                result=self.evaluate([row]);condition=result['condition_results'][0]
                self.assertIsNone(condition['satisfied']);self.assertFalse(result['absence_evidence_eligible'])
                self.assertEqual([row],condition['observations'])
                self.assertIn('condition-observation-in-future',{q['code'] for q in result['qualifications']})


if __name__=='__main__':unittest.main()
