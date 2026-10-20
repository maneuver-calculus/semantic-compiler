"""Alpha representation contracts at admission, query, projection and replay.

SD-002–008 define these distinctions; they do not define a generalized
satisfaction algorithm, a domain warrant, or an operational workflow runner.
"""
import unittest
from pathlib import Path
import tempfile

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession


class AlphaRequirementBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Import the authored acceptance input, never a source fixture repair.
        import sys
        tests = str(Path(__file__).resolve().parents[2] / 'tests')
        if tests not in sys.path:
            sys.path.insert(0, tests)
        from test_ontology_admission import ALPHA_DATA
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.session = WorldSession(cls.directory.name, ScriptedExtractor({}))
        cls.snapshot = cls.session.admit_ontology(
            ALPHA_DATA, source_id='alpha-contracts-public',
            context='urn:alpha-contract:ctx', evaluation_time=1)
        cls.query = cls.session.query_ontology(context='urn:alpha-contract:ctx')
        cls.frame = cls.snapshot['world']['ontology']['contexts'][0]
        cls.asserted = {tuple(row) for row in cls.frame['asserted']}
        cls.derived = {tuple(row) for row in cls.frame['derived']}
        cls.rows = cls.asserted | cls.derived

    def edge(self, subject, predicate, value):
        return ('<urn:alpha-contract:' + subject + '>',
                '<https://maneuvercalculus.org/ontology/' + predicate + '>',
                '<' + value + '>')

    def test_named_slots_keep_identity_and_do_not_reverse_promote_unary(self):
        for binding, argument in [('fb1', 'a'), ('fb2', 'b')]:
            self.assertIn(self.edge(binding, 'state/binding.argument',
                                    'urn:alpha-contract:' + argument), self.asserted)
        for node, kind in [('fact', 'ConditionState'), ('pattern', 'ConditionPattern')]:
            self.assertNotIn(('<urn:alpha-contract:' + node + '>',
                '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',
                '<https://maneuvercalculus.org/ontology/state/' + kind + '>'), self.rows)
        self.assertFalse(any(row[1].endswith('/condition.satisfies>') for row in self.derived))

    def test_support_refutation_and_warrant_do_not_collapse_into_proposition(self):
        for field, target in [('proposition', 'fact'), ('supported_by', 'evidence'),
                              ('refuted_by', 'refuter'), ('warrant', 'warrant')]:
            self.assertIn(self.edge('claim', 'evidence/claim.' + field,
                                    'urn:alpha-contract:' + target), self.asserted)
        self.assertNotIn(('<urn:alpha-contract:claim>',
            '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',
            '<https://maneuvercalculus.org/ontology/state/CoordinateFact>'), self.rows)

    def test_all_window_statuses_preserve_observation_without_inventing_absence(self):
        for status in ['complete', 'partial', 'failed', 'not_collected', 'pending']:
            self.assertIn(self.edge('window_' + status, 'evidence/window.status',
                'https://maneuvercalculus.org/ontology/evidence/window.status.' + status), self.asserted)
        self.assertFalse(any(row[2].endswith('/ForcedFact>') for row in self.derived))
        self.assertFalse(any(row[1].endswith('/claim.refuted_by>') for row in self.derived))

    def test_time_roles_and_generic_verdict_and_runtime_status_remain_distinct(self):
        for node, predicate, time in [
            ('clock', 'context/evaluation.time', '08:00:00'),
            ('evidence', 'evidence/item.observed_at', '07:59:00'),
            ('ctx', 'context/state.knowledge_cutoff', '09:00:00')]:
            found = [r[2] for r in self.asserted if r[:2] == self.edge(node, predicate, '')[:2]]
            self.assertEqual(len(found), 1)
            self.assertIn(time, found[0])
        self.assertIn(self.edge('result', 'evaluation/result.status',
            'https://maneuvercalculus.org/ontology/evaluation/status.conflicting'), self.asserted)
        self.assertIn(self.edge('result', 'evaluation/result.verdict',
            'urn:alpha-contract:effect_not_observed'), self.asserted)
        self.assertTrue(any(r[0] == '<urn:alpha-contract:mission>' and
            r[1].endswith('/mission.status>') and 'completed' in r[2] for r in self.asserted))

    def test_view_plan_contract_mapping_and_deployment_keep_distinct_meanings(self):
        rdf_type = '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>'
        root = 'https://maneuvercalculus.org/ontology/'
        self.assertIn(('<urn:alpha-contract:view>', rdf_type,
            '<' + root + 'projection/NamedProjection>'), self.derived)
        self.assertNotIn(('<urn:alpha-contract:plan>', rdf_type,
            '<' + root + 'runtime/ManeuverOccurrence>'), self.rows)
        for kind in ['maneuver/Record', 'extension/operation.Deployment']:
            self.assertNotIn(('<urn:alpha-contract:scenario>', rdf_type,
                '<' + root + kind + '>'), self.rows)
        self.assertFalse(any(r[0] == '<urn:alpha-contract:view>' and
            r[1].endswith('/fact.value>') for r in self.rows))
        self.assertNotIn(('<urn:alpha-contract:source>',
            '<http://www.w3.org/2002/07/owl#sameAs>', '<urn:alpha-contract:scenario>'), self.rows)
        self.assertIn(self.edge('mapping', 'extension/mapping.kind',
            root + 'extension/integration.mapping_kind.partial'), self.asserted)

    def test_all_declared_contract_evidence_is_projected_and_replayed_exactly(self):
        self.assertEqual({tuple(row['triple']) for row in self.query['triples']}, self.rows)
        projected = self.session.project_ontology({'lens': 'incident', 'context': 'urn:alpha-contract:ctx'})
        self.assertEqual(projected['evidence'], self.frame)
        self.assertEqual(History(self.session.path).replay(self.snapshot['snapshot_id'])['ontology'],
                         self.snapshot['world']['ontology'])


if __name__ == '__main__':
    unittest.main()
