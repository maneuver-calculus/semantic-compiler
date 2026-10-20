"""Review F2: a redundant frame label cannot resolve unordered state writes."""
from pathlib import Path
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_world.tests.test_ontology_integration import SATISFACTION_DATA

CONCURRENT_DATA = SATISFACTION_DATA + '''
@prefix s: <https://maneuvercalculus.org/ontology/state/> .
@prefix c: <https://maneuvercalculus.org/ontology/context/> .
ex:key2 a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
ex:fact2 a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:variable ;
  mc:atValue ex:other ; mc:orderKey ex:key2 ; mc:hasProvenanceKind mc:Asserted .
<urn:integration:context> a c:StateContext ; c:state.world ex:world .
ex:world a c:World ; c:world.kind c:world.kind.actual .
'''


class EffectiveFrameRegressionTests(unittest.TestCase):
    def session(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return WorldSession(Path(directory.name), ScriptedExtractor({}))

    def test_same_frame_annotation_preserves_contention_and_replay(self):
        for explicit in [(), ('fact2',), ('fact',), ('fact', 'fact2')]:
            with self.subTest(explicit=explicit):
                session = self.session()
                data = CONCURRENT_DATA + ''.join(
                    f'ex:{fact} s:fact.context <urn:integration:context> .\n' for fact in explicit)
                snapshot = session.admit_ontology(data, source_id='same-frame',
                    context='urn:integration:context', evaluation_time=1)
                query = session.query_ontology(predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')
                self.assertEqual(query['triples'], [])
                self.assertEqual(len(query['contexts'][0]['qualifications']), 2)
                self.assertEqual(History(session.path).replay(snapshot['snapshot_id'])['ontology'],
                                 snapshot['world']['ontology'])

    def test_actual_distinct_frames_keep_independent_state(self):
        session = self.session()
        session.admit_ontology(SATISFACTION_DATA, source_id='frame-a', context='urn:frame:a', evaluation_time=1)
        session.admit_ontology(SATISFACTION_DATA.replace('mc:atValue ex:held', 'mc:atValue ex:other'),
                               source_id='frame-b', context='urn:frame:b', evaluation_time=1)
        query = session.query_ontology(predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')
        self.assertEqual({(row['context'], row['triple'][2]) for row in query['triples']},
                         {('urn:frame:a','<urn:integration:matching>'),
                          ('urn:frame:b','<urn:integration:different>')})
        self.assertTrue(all(not frame['qualifications'] for frame in query['contexts']))


if __name__ == '__main__':
    unittest.main()
