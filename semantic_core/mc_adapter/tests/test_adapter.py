import copy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from mc_mvp import Compiler, History
from mc_adapter import load_release, compile_world, ingest_observation, explain_result, make_capture, evaluate_mission
from mc_adapter.adapter import semantic_body, verify_core
from mc_adapter.mapping import observation_record, utc_seconds
from mc_adapter.release import canonical, digest, sha, PublicRelease, validate_release, check_orion
from mc_adapter.runner import capture_run, verify_bundle, read_bundle

ROOT = Path(__file__).resolve().parents[3]
RELEASES = ROOT / 'excluded-research-fixtures/agent-output/ws6/validation/contract-self-test-v1'
OBS_TIME = 1790683200
TIME = OBS_TIME + 3600


def path(mission=1, checkpoint='C0'):
    return RELEASES / ('DRY-RUN-MISSION-00' + str(mission)) / 'public' / checkpoint


def modified(release, change):
    data = release.data
    change(data)
    raw = canonical(data) + b'\n'
    manifest = release.manifest
    manifest['files']['input.json'] = sha(raw)
    manifest['input_digest'] = digest(data)
    return PublicRelease(raw, release.orion_bytes, canonical(manifest))


class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = {i: compile_world(load_release(path(i)), evaluation_time=TIME) for i in (1, 2)}

    def test_current_releases_and_detached_data(self):
        for mission in (1, 2):
            for checkpoint in ('C0', 'C1'):
                release = load_release(path(mission, checkpoint))
                detached = release.data
                detached['mission_id'] = 'changed'
                self.assertNotEqual(detached, release.data)
                self.assertEqual(release.input_digest, release.manifest['input_digest'])

    def test_release_rejects_future_payload_private_and_bad_shape(self):
        initial, later = load_release(path()), load_release(path(checkpoint='C1'))
        alterations = [lambda d: d['synthetic'].update(observations=later.data['synthetic']['observations']),
                       lambda d: d['synthetic']['mission'].update(grading_key={}),
                       lambda d: d['orion'].update(frontier='T1'),
                       lambda d: d['synthetic']['catalog'][0].update(prerequisites='bad'),
                       lambda d: d.update(mission_id='different')]
        for change in alterations:
            with self.assertRaises(ValueError):
                validate_release(modified(initial, change))

    def test_release_files_links_hashes_and_duplicate_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / 'release'
            shutil.copytree(path(), destination)
            (destination / 'future.json').write_text('{}')
            with self.assertRaises(ValueError):
                load_release(destination)
            (destination / 'future.json').unlink()
            (destination / 'input.json').write_text('{}')
            with self.assertRaises(ValueError):
                load_release(destination)
        release = load_release(path())
        with self.assertRaises(ValueError):
            validate_release(PublicRelease(b'{"a":1,"a":2}', release.orion_bytes, release.manifest_bytes))
        with patch('pathlib.Path.is_symlink', return_value=True):
            with self.assertRaises(ValueError):
                load_release(path())

    def test_orion_bad_member_and_unknown_archive(self):
        original = load_release(path()).orion_bytes
        for unsafe in (True, False):
            stream = io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(original)) as source, zipfile.ZipFile(stream, 'w') as target:
                for index, name in enumerate(source.namelist()):
                    target.writestr('../escape' if unsafe and index == 0 else name, source.read(name))
            with self.assertRaises(ValueError):
                check_orion(stream.getvalue())

    def test_catalog_conditional_and_no_occurrence_claims(self):
        for mission, initial in self.initial.items():
            release = load_release(path(mission, 'C1'))
            later = ingest_observation(initial, release.data['synthetic']['observations'][0], release)
            for session in (initial, later):
                result = session.native['qualified_mission_result']['results']
                self.assertEqual(result['policy_expectation']['status'], 'CONDITIONAL')
                self.assertEqual(result['policy_expectation']['occurrence_outcome'], 'UNKNOWN')
                self.assertEqual(result['applicability'], {'status': 'UNKNOWN', 'host_mapping': None})
                self.assertEqual(len(result['unknowns']), 4)
                self.assertFalse(result['qualification']['orion_macro_link_established'])
                self.assertTrue(all(p['status'] == 'UNKNOWN' for p in result['prerequisites']))
                self.assertEqual(result['conflicts'], [])

    def test_observation_dimensions_and_no_measurement_fabrication(self):
        for mission, initial in self.initial.items():
            release = load_release(path(mission, 'C1'))
            observation = release.data['synthetic']['observations'][0]
            later = ingest_observation(initial, observation, release)
            result = later.native['qualified_mission_result']['results']['outcomes']
            self.assertEqual(result['execution']['status'], observation['execution']['status'])
            self.assertEqual(result['effect']['outcome'], observation['behavioral_effect']['outcome'])
            self.assertEqual(result['visibility']['status'], observation['telemetry']['status'])
            self.assertEqual(result['detection']['query_status'], observation['detector']['query_status'])
            self.assertEqual(result['detection']['outcome'], observation['detector']['outcome'])
            for event in later.history.events:
                for atom in event['payload'].get('assertions', []):
                    self.assertEqual(atom['provenance'], 'asserted')
                    self.assertNotIn('test', atom)
            if mission == 2:
                self.assertEqual(result['detection']['query_status'], 'NOT_PERFORMED')
                self.assertEqual(result['detection']['outcome'], 'UNKNOWN')

    def test_observation_admission_and_time_convention(self):
        later = load_release(path(checkpoint='C1'))
        observation = later.data['synthetic']['observations'][0]
        record = observation_record(observation)
        self.assertEqual(record['source_record_time'], '2026-09-29T12:00:05Z')
        self.assertEqual(record['source_record_time_utc_seconds'], OBS_TIME + 5)
        self.assertTrue(all(a['valid_time'] == [OBS_TIME, None] for a in record['assertions']))
        self.assertEqual(utc_seconds('2026-09-29T08:00:00-04:00'), OBS_TIME)
        with self.assertRaises(ValueError):
            utc_seconds('2026-09-29T12:00:00')
        with self.assertRaises(ValueError):
            ingest_observation(self.initial[1], observation, load_release(path()))
        early = compile_world(later, evaluation_time=OBS_TIME - 1)
        self.assertEqual(early.native['qualified_mission_result']['results']['outcomes']['effect']['outcome'], 'UNKNOWN')

    def test_incremental_clean_replay_and_unchanged_capture_areas(self):
        for mission, initial in self.initial.items():
            before_events = canonical(initial.history.events)
            before_world = canonical(initial.native['world'])
            release = load_release(path(mission, 'C1'))
            later = ingest_observation(initial, release.data['synthetic']['observations'][0], release)
            clean = compile_world(release, evaluation_time=TIME)
            self.assertEqual(semantic_body(later.native['world']), semantic_body(clean.native['world']))
            replay = Compiler().compile(later.history, evaluation_time=TIME, prefix=len(initial.history.events))
            self.assertEqual(semantic_body(replay), semantic_body(initial.native['world']))
            self.assertEqual(semantic_body(initial.history.replay(initial.native['snapshot_id'])), semantic_body(replay))
            self.assertEqual(before_events, canonical(initial.history.events))
            self.assertEqual(before_world, canonical(initial.native['world']))
            self.assertTrue(later.native['world']['execution_stats']['reused'])
            self.assertTrue(later.native['world']['execution_stats']['recomputed'])
            c0 = make_capture(initial, 'test')
            c1 = make_capture(later, 'test', c0)
            self.assertEqual(c1['revision']['previous_capture_sha256'], digest(c0))
            for field in c0['results']:
                if field not in ('outcomes', 'provenance'):
                    self.assertEqual(c0['results'][field], c1['results'][field], field)

    def test_changed_ids_and_declarations_not_answer_lookup(self):
        def change(data):
            mission = data['synthetic']['mission']
            mission['mission_request']['scenario_id'] = 'NEW-CANDIDATE'
            catalog = data['synthetic']['catalog'][0]
            catalog['scenario_id'] = 'NEW-CANDIDATE'
            catalog['expected_effect'] = 'ALLOW under a newly supplied conditional declaration'
            catalog['behavior_description'] = 'Entirely changed supplied behavior'
            catalog['prerequisites'] = ['new prerequisite']
        session = compile_world(modified(load_release(path()), change), evaluation_time=TIME)
        result = session.native['qualified_mission_result']['results']
        self.assertEqual(result['policy_expectation']['declared_value'], 'ALLOW')
        self.assertEqual(result['scenario_comparisons'][0]['scenario_id'], 'NEW-CANDIDATE')
        self.assertEqual(result['prerequisites'], [{'name': 'new prerequisite', 'status': 'UNKNOWN'}])
        changed = modified(load_release(path()), lambda d: d['synthetic']['catalog'][0].update(expected_effect='UNRECOGNIZED declaration'))
        session = compile_world(changed, evaluation_time=TIME)
        self.assertEqual(session.native['qualified_mission_result']['results']['policy_expectation']['status'], 'UNKNOWN')

    def test_conflicting_atomic_inputs_survive_and_projection_refuses(self):
        initial = self.initial[1]
        history = History()
        for event in initial.history.events:
            history.append(event['kind'], event['payload'], record_time=event['record_time'])
        record = copy.deepcopy(history.events[2]['payload'])
        record['id'] += '-conflict'
        record['assertions'] = [a for a in record['assertions'] if a['predicate'] == 'declared_effect_token']
        atom = record['assertions'][0]
        atom['id'] += '-conflict'
        atom['value'] = 'ALLOW'
        history.append('record', record, record_time=len(history.events))
        native = copy.deepcopy(initial.native)
        native['world'] = Compiler().compile(history, evaluation_time=TIME)
        result = evaluate_mission(native)
        self.assertTrue(result['results']['conflicts'])
        self.assertEqual(result['results']['policy_expectation']['occurrence_outcome'], 'UNKNOWN')
        self.assertEqual(result['results']['policy_expectation']['declared_value'], 'UNKNOWN')
        row = native['world']['assessments']['shared:catalog.0.declared_effect_token']
        self.assertEqual(set(row['value']), {'BLOCK', 'ALLOW'})
        self.assertEqual(len(row['support_environments']), 2)

    def test_explanation_complete_supports_and_receipts(self):
        session = self.initial[1]
        explanation = explain_result(session, 'shared:candidate.0')
        self.assertEqual(explanation['result'], session.native['world']['assessments']['shared:candidate.0'])
        supported = set(explanation['result']['receipt']['atomic_assertion_ids'])
        atoms = {a['id'] for e in explanation['source_envelopes'] for a in e['payload']['assertions']}
        self.assertTrue(supported <= atoms)
        self.assertTrue(all(a in session.native['atomic_public_lineage'] for a in supported))
        self.assertGreater(len(explanation['derivation_receipts']), 1)
        self.assertTrue(session.native['qualified_mission_result']['refusals'])

    def test_baseline_no_core_call_and_actual_B_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(Compiler, 'compile', side_effect=AssertionError('baseline called compiler')):
                baseline = capture_run(condition='A', release_directory=path(), output_directory=Path(tmp)/'A', run_id='test', evaluation_time=TIME)
            original = Compiler.compile
            calls = []
            def spy(instance, *args, **kwargs):
                calls.append(kwargs)
                return original(instance, *args, **kwargs)
            with patch.object(Compiler, 'compile', spy):
                assisted = capture_run(condition='B', release_directory=path(), output_directory=Path(tmp)/'B', run_id='test', evaluation_time=TIME)
            self.assertTrue(calls)
            self.assertFalse(baseline['producer']['mc_used'])
            self.assertTrue(assisted['producer']['mc_used'])
            self.assertEqual(baseline['input_digest'], assisted['input_digest'])
            self.assertEqual(baseline['results'], assisted['results'])

    def test_bundle_reload_journal_tampering_duplicate_and_cross_condition(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            capture_run(condition='B', release_directory=path(), output_directory=root/'B0', run_id='test', evaluation_time=TIME)
            capture_run(condition='B', release_directory=path(checkpoint='C1'), output_directory=root/'B1', previous_output=root/'B0', run_id='test', evaluation_time=TIME)
            bundle = read_bundle(root/'B1')
            reloaded = History.read(root/'B1/history.json')
            self.assertEqual(semantic_body(Compiler().compile(reloaded, evaluation_time=TIME)), bundle['world'])
            self.assertEqual(len(bundle['journal']['events']), 2)
            with self.assertRaises(FileExistsError):
                capture_run(condition='B', release_directory=path(), output_directory=root/'B0', run_id='test', evaluation_time=TIME)
            with self.assertRaises(ValueError):
                capture_run(condition='A', release_directory=path(checkpoint='C1'), output_directory=root/'A1', previous_output=root/'B0', run_id='test', evaluation_time=TIME)
            (root/'B1/native.json').write_text('{}')
            with self.assertRaises(ValueError):
                verify_bundle(root/'B1')
            journal = json.loads((root/'B0/journal.json').read_text())
            journal['events'][0]['execution_action'] = 'EXECUTED'
            (root/'B0/journal.json').write_text(json.dumps(journal))
            with self.assertRaises(ValueError):
                verify_bundle(root/'B0')

    def test_changed_C1_catalog_refused_and_core_untouched(self):
        changed = modified(load_release(path(checkpoint='C1')), lambda d: d['synthetic']['catalog'][0].update(expected_effect='ALLOW changed'))
        with self.assertRaises(ValueError):
            ingest_observation(self.initial[1], changed.data['synthetic']['observations'][0], changed)
        verify_core()


if __name__ == '__main__':
    unittest.main()
