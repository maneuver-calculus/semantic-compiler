"""Direct ordinary admission assertions for MC-SPEC 3.1 order-kind grammar."""
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_world.tests.test_ontology_integration import SATISFACTION_DATA


class RequirementSchemaBoundaryTests(unittest.TestCase):
    def test_variable_requires_exactly_one_order_kind_and_rejection_is_atomic(self):
        with tempfile.TemporaryDirectory() as directory:
            session = WorldSession(directory, ScriptedExtractor({}))
            first = session.admit_ontology(SATISFACTION_DATA, source_id='single-order',
                context='urn:integration:context', evaluation_time=1)
            before = History(session.path).events
            cases = [
                SATISFACTION_DATA.replace('mc:valueOrderKind mc:dominatesOrder ;', ''),
                SATISFACTION_DATA.replace('mc:dominatesOrder ;',
                                         'mc:dominatesOrder, mc:subsumesOrder ;'),
            ]
            for number, data in enumerate(cases):
                # Separate frame prevents the admitted control supplying the
                # missing order-kind field of the invalid candidate.
                with self.subTest(case=number), self.assertRaisesRegex(ValueError, 'validation|conform'):
                    session.admit_ontology(data, source_id='invalid-order-' + str(number),
                        context='urn:invalid-order:' + str(number), evaluation_time=1)
                self.assertEqual(History(session.path).events, before)
                self.assertEqual(session.current(), first)
            self.assertEqual(History(session.path).replay(first['snapshot_id'])['ontology'],
                             first['world']['ontology'])


if __name__ == '__main__':
    unittest.main()
