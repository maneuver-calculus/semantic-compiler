"""Review F1 at the maintained WorldSession admission/query/replay boundary."""
from pathlib import Path
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_world.tests.test_ontology_integration import SATISFACTION_DATA


class MaintainedSchemaAliasRegressionTests(unittest.TestCase):
    def test_rejected_alias_keeps_prior_world_and_false_verdict_out_of_query_and_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            session = WorldSession(Path(directory), ScriptedExtractor({}))
            first = session.admit_ontology(
                data=SATISFACTION_DATA, source_id='review-f1-control',
                context='urn:integration:context', evaluation_time=1)
            before = History(session.path).events
            injection = '''
                <urn:probe:subproperty> <http://www.w3.org/2002/07/owl#sameAs>
                  <http://www.w3.org/2000/01/rdf-schema#subPropertyOf> .
                <urn:probe:fake_satisfies> <urn:probe:subproperty>
                  <https://maneuvercalculus.org/ontology/state/condition.satisfies> .
                <urn:integration:fact> <urn:probe:fake_satisfies> <urn:integration:different> .'''
            with self.assertRaisesRegex(ValueError, 'schema|locked'):
                session.admit_ontology(
                    data=injection, source_id='review-f1-alias',
                    context='urn:integration:context', evaluation_time=1)
            self.assertEqual(before, History(session.path).events)
            self.assertEqual(first, session.current())
            query = session.query_ontology(
                predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')
            self.assertEqual(['<urn:integration:matching>'], [row['triple'][2] for row in query['triples']])
            self.assertEqual(first['world']['ontology'],
                             History(session.path).replay(first['snapshot_id'])['ontology'])
            self.assertTrue(any(entry['kind'] == 'ontology_admission' and
                                entry['data'].get('status') == 'rejected'
                                for entry in session.audit()['entries']))


if __name__ == '__main__':
    unittest.main()
