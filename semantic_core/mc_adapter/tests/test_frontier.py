import copy
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from mc_mvp import Compiler
from mc_adapter.adapter import semantic_body, compile_world
from mc_adapter.frontier import (REGISTRY, begin_orion_frontier, advance_orion, load_orion_frontier,
    validate_frontier, documents, select_reports, save_frontier_session, load_frontier_session,
    explain_frontier_result)
from mc_adapter.release import check_orion, canonical, load_release
from mc_adapter.runner import read_bundle

ROOT = Path(__file__).resolve().parents[3]
RELEASES = ROOT / 'excluded-research-fixtures/agent-output/ws7/formal-v1/orion/releases'
EVALUATION_TIME = 1792512000


class FrontierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frontiers = {stage: load_orion_frontier(RELEASES / stage, expected_stage=stage) for stage in REGISTRY}
        cls.sessions = {}
        session = None
        for stage, frontier in cls.frontiers.items():
            session = begin_orion_frontier(frontier, evaluation_time=EVALUATION_TIME) if session is None else advance_orion(session, frontier)
            cls.sessions[stage] = session

    def test_registered_stages_and_frozen_C0_C1_gate(self):
        for stage, frontier in self.frontiers.items():
            validate_frontier(frontier, expected_stage=stage)
            if stage != 'T0':
                with self.assertRaises(ValueError):
                    check_orion(frontier.zip_bytes)

    def test_future_skip_repeat_regression_and_native_tampering_rejected(self):
        with self.assertRaises(ValueError):
            validate_frontier(self.frontiers['T7'], expected_stage='T2')
        for old, new in [('T0', 'T3'), ('T2', 'T2'), ('T3', 'T0')]:
            with self.assertRaises(ValueError):
                advance_orion(self.sessions[old], self.frontiers[new])
        session = copy.deepcopy(self.sessions['T0'])
        session.native['frontier'] = self.frontiers['T3'].manifest
        with self.assertRaises(ValueError):
            advance_orion(session, self.frontiers['T4'])

    def test_current_only_reads_and_unregistered_private_bytes(self):
        allowed = {(RELEASES / 'T2' / name).absolute() for name in ('orion.zip', 'manifest.json')}
        reads = []
        original = Path.read_bytes
        def guarded(path):
            self.assertIn(path.absolute(), allowed)
            reads.append(path.absolute())
            return original(path)
        with patch.object(Path, 'read_bytes', guarded):
            load_orion_frontier(RELEASES / 'T2', expected_stage='T2')
        self.assertEqual(set(reads), allowed)
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / 'frontier'
            shutil.copytree(RELEASES / 'T2', directory)
            (directory / 'orion.zip').write_bytes(b'private or unregistered package')
            with self.assertRaises(ValueError):
                load_orion_frontier(directory, expected_stage='T2')
            (directory / 'evaluator_only.json').write_text('{}')
            with self.assertRaises(ValueError):
                load_orion_frontier(directory, expected_stage='T2')

    def test_actual_qualified_retrieval_revision_and_unaffected_authentication(self):
        for stage in ('T0', 'T2'):
            self.assertEqual(self.sessions[stage].native['qualified_conclusions']['retrieval']['status'], 'UNKNOWN')
        result = self.sessions['T3'].native['qualified_conclusions']['retrieval']
        self.assertEqual(result['status'], 'SOURCE_REPORT_SUPPORTED')
        self.assertEqual(result['records'][0]['predicate'], 'retrieved')
        self.assertIn('not ultimate human controller', result['records'][0]['notes'])
        self.assertTrue(result['support_environments'])
        initial = self.sessions['T0'].native['world']['assessments']['shared:frontier.authenticated_session']
        for session in self.sessions.values():
            current = session.native['world']['assessments']['shared:frontier.authenticated_session']
            for field in ('value', 'dimensions', 'support_environments', 'established'):
                self.assertEqual(initial[field], current[field])
        self.assertEqual(self.sessions['T1'].native['world']['assessments']['shared:frontier.authenticated_session'],
                         self.sessions['T2'].native['world']['assessments']['shared:frontier.authenticated_session'])

    def test_T1_provisional_source_claim_T2_superseded_with_history_retained(self):
        early = self.sessions['T1'].native['source_claim_revisions']
        later = self.sessions['T2'].native['source_claim_revisions']
        self.assertEqual(len(early), 1)
        for identity, item in early.items():
            self.assertEqual(item['currentness']['value'], ['PROVISIONAL_SOURCE_CLAIM_CURRENT'])
            self.assertTrue(item['currentness']['established'])
            self.assertEqual(later[identity]['currentness']['value'], ['SOURCE_SUPERSEDED'])
            self.assertEqual(item['original_source_claim'], later[identity]['original_source_claim'])
            self.assertEqual(later[identity]['source_supersession']['value'], ['present'])
            self.assertGreaterEqual(len(later[identity]['currentness']['receipt']['atomic_assertion_ids']), 2)
        prefix = self.sessions['T1'].history.events
        self.assertEqual(prefix, self.sessions['T2'].history.events[:len(prefix)])

    def test_T2_supersession_is_source_relation_not_fabricated_old_inference(self):
        early = self.sessions['T0'].native['qualified_conclusions']
        later = self.sessions['T2'].native['qualified_conclusions']
        self.assertEqual(early['source_interpretations']['status'], 'UNKNOWN')
        self.assertEqual(later['source_supersessions']['status'], 'SOURCE_REPORT_SUPPORTED')
        reports = later['source_interpretations']['records']
        self.assertEqual({r['status'] for r in reports}, {'initial_interpretation', 'superseding_interpretation'})
        old_id = next(r['id'] for r in reports if r['status'] == 'initial_interpretation')
        self.assertIn(old_id, later['source_supersessions']['records'][0]['supersedes'])
        self.assertIn('not source truth', next(r['provenance'] for r in reports if r['id'] == old_id))
        self.assertTrue(later['source_conflicts']['records'][0]['contradicts'])

    def test_four_dimensions_withheld_fields_control_change_and_revalidation(self):
        t4, t5, t6, t7 = (self.sessions[stage].native for stage in ('T4', 'T5', 'T6', 'T7'))
        self.assertEqual(t4['outcomes']['execution']['records'][0]['value'], True)
        self.assertEqual(t4['outcomes']['effect']['records'][0]['value'], True)
        self.assertEqual(t4['outcomes']['visibility']['status'], 'UNKNOWN')
        self.assertEqual(t4['outcomes']['detection']['status'], 'UNKNOWN')
        self.assertTrue(all(r['value'] for r in t5['outcomes']['visibility']['records']))
        self.assertTrue(all(r['value'] is False for r in t5['outcomes']['detection']['records']))
        self.assertEqual(t6['changed_groups'], ['control_change'])
        self.assertEqual(t5['outcomes'], t6['outcomes'])
        trial = t7['outcomes']['execution']['records'][-1]['id']
        expected = {'execution': True, 'effect': False, 'visibility': True, 'detection': True}
        for dimension, value in expected.items():
            self.assertEqual(next(row['value'] for row in t7['outcomes'][dimension]['records'] if row['id'] == trial), value)
            self.assertEqual(t7['outcomes'][dimension]['records'][:-1], t6['outcomes'][dimension]['records'])
        self.assertTrue(t7['qualified_conclusions']['validation']['records'][-1]['value'])
        self.assertTrue(all(a['provenance'] == 'asserted' and 'test' not in a for e in self.sessions['T7'].history.events
                            for a in e['payload'].get('assertions', [])))

    def test_generic_selectors_new_ids_and_values(self):
        docs = documents(self.frontiers['T7'])
        rows = docs['public/execution_provider/execution_records.jsonl']
        rows[-1]['id'] = 'different-execution'
        rows[-1]['scenario_id'] = 'different-scenario'
        rows[-1]['behavioral_effect_occurred'] = True
        groups = select_reports(docs)
        self.assertEqual(groups['effect']['records'][-1]['id'], 'different-execution')
        self.assertTrue(groups['effect']['records'][-1]['value'])
        rows[-1].pop('detector_matched')
        self.assertFalse(any(r['id'] == 'different-execution' for r in select_reports(docs)['detection']['records']))

    def test_incremental_clean_and_all_prefixes_full_object_equality(self):
        final = self.sessions['T7'].history
        for stage, session in self.sessions.items():
            snapshot = semantic_body(session.native['world'])
            self.assertEqual(snapshot, semantic_body(Compiler().compile(session.history, evaluation_time=EVALUATION_TIME)))
            self.assertEqual(snapshot, semantic_body(Compiler().compile(final, evaluation_time=EVALUATION_TIME,
                prefix=session.native['world']['history_prefix'])))
            if stage != 'T0':
                self.assertTrue(session.native['unchanged_conclusion_content'])
                self.assertTrue(session.native['changed_assessments'])
                if stage != 'T1':
                    self.assertTrue(session.native['world']['execution_stats']['reused'])
        prefix = self.sessions['T0'].history.events
        self.assertEqual(prefix, final.events[:len(prefix)])

    def test_saved_reload_explanation_and_journal(self):
        with tempfile.TemporaryDirectory() as temp:
            journal = None
            for stage, session in self.sessions.items():
                directory = Path(temp) / stage
                journal = save_frontier_session(session, directory, previous_journal=journal)
                restored = load_frontier_session(directory)
                self.assertEqual(restored.native, session.native)
                self.assertEqual(read_bundle(directory)['world'], semantic_body(session.native['world']))
            explanation = explain_frontier_result(restored, 'shared:frontier.effect')
            self.assertTrue(explanation['raw_member_envelopes'])
            self.assertTrue(explanation['source_envelopes'])
            self.assertEqual(explanation['result'], restored.native['world']['assessments']['shared:frontier.effect'])
            with self.assertRaises(FileExistsError):
                save_frontier_session(self.sessions['T0'], Path(temp) / 'T0')
            changed = copy.deepcopy(journal)
            changed['events'][0]['execution_action'] = 'EXECUTED'
            with self.assertRaises(ValueError):
                save_frontier_session(self.sessions['T7'], Path(temp) / 'tampered', previous_journal=changed)

    def test_optional_base_session_preserved_in_same_history_authority(self):
        release = load_release(ROOT / 'excluded-research-fixtures/agent-output/ws6/validation/contract-self-test-v1/DRY-RUN-MISSION-001/public/C0')
        base = compile_world(release, evaluation_time=1790686800)
        old = canonical(base.history.events)
        extended = begin_orion_frontier(self.frontiers['T0'], evaluation_time=EVALUATION_TIME, base_session=base)
        updated = advance_orion(extended, self.frontiers['T1'])
        self.assertEqual(canonical(base.history.events), old)
        replay = Compiler().compile(updated.history, evaluation_time=1790686800, prefix=base.native['world']['history_prefix'])
        self.assertEqual(semantic_body(replay), semantic_body(base.native['world']))


if __name__ == '__main__':
    unittest.main()
