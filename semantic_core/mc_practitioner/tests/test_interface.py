from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from mc_adapter.release import canonical, digest, sha
from mc_adapter.adapter import verify_core
from mc_practitioner.assist import compile_assistance, save_assistance
from mc_practitioner.packet import prepare_packet, load_packet, write_new
from mc_practitioner.runtime import export_runtime, verify_runtime
from mc_practitioner.capture import capture_trial
from mc_practitioner.staging import stage_c1
from mc_practitioner.supervisor import reasoning_argv, FEATURES, inline_toml, invoke, restore_argv, select_prior_roots, make_profile

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
PV = WORKSPACE / 'excluded-research-fixtures/evidence/practitioner-value'
OUT = WORKSPACE / 'excluded-research-fixtures/agent-output/ws5/practitioner-value'


def unit_inputs():
    packet = {'manifest': {'packet_digest': 'UNIT_TEST_ONLY'}, 'runtime_config': {'model': 'unit-test-model', 'effort': 'high'},
              'sources': {'unit': {'id': 'unit', 'content': 'The harmless unit lamp is blue.'}}}
    proposal = {'schema_version': 'mc-practitioner.proposal.v1',
        'producer': {'model': 'unit-test-model', 'effort': 'high', 'model_version': 'UNIT_TEST_ONLY', 'prompt': 'UNIT_TEST_ONLY'},
        'extractions': [{'id': 'x', 'source_id': 'unit', 'quote': 'lamp is blue', 'subject': 'lamp', 'predicate': 'color', 'value': 'blue'}],
        'queries': [{'id': 'q', 'subject': 'lamp', 'predicate': 'color', 'expected': 'blue'}],
        'assessments': [{'id': 'a', 'premises': ['q']}]}
    return packet, proposal


class SemanticBoundaryTests(unittest.TestCase):
    def test_profile_direct_denies_without_removing_broad_denies(self):
        home = Path('C:/research-example/.codex')
        research = home.parent / 'research'
        workspace = research / 'MC_Semantic_Compiler_MVP'
        external = research / 'external-research/analysis/canary.json'
        canaries = {'evaluator_canary': str(workspace / 'private/key.json'), 'workspace_canary': str(workspace / 'source.pdf'),
            'external_analysis_canary': str(external), 'history_canary': str(home / 'history.sqlite'),
            'auth_canary': str(home / 'auth.json'), 'previous_trial_canary': 'C:/Temp/mc-pv-old/answer.txt'}
        config = {'codex_home': str(home), 'python': 'C:/runtime/python.exe', 'workspace': str(workspace),
            'denied_roots': [str(research), str(home.parent / 'mc_work'), str(home.parent / 'Downloads')],
            'negative_canaries': canaries}
        prior = Path('C:/Temp/mc-pv-old').resolve()
        with patch('mc_practitioner.supervisor.Path.iterdir', return_value=[home / 'auth.json', home / '.sandbox-bin']), \
             patch('mc_practitioner.supervisor.select_prior_roots', return_value=[prior]):
            profile = make_profile(config, Path('C:/Temp/mc-pv-trial-current'))
        required = [*config['denied_roots'], *canaries.values(), str(workspace), str(research / 'external-research'),
                    str(external.parent), str(prior)]
        for path in required: self.assertEqual(profile[Path(path).resolve().as_posix()], 'deny')
        self.assertEqual(profile[(home / '.sandbox-bin').as_posix()], 'read')
        self.assertEqual(profile['C:/Temp/mc-pv-trial-current/scratch'], 'write')

    def test_restore_uses_verified_python_noop(self):
        config = {'codex': 'codex.exe', 'workspace': 'C:/unit/workspace', 'python': 'C:/unit/python.exe'}
        argv = restore_argv(config)
        self.assertEqual(argv[-4:], ['C:/unit/python.exe', '-B', '-c', 'pass'])
        self.assertNotIn('cmd.exe', ' '.join(argv))
        self.assertIn('permissions.pv_probe_restore.network.enabled=false', argv)
        self.assertIn('permissions.pv_probe_restore.filesystem={":root"="read",":workspace_roots"="read"}', argv)

    def test_timeout_targets_only_spawned_pid_tree(self):
        process = Mock(pid=7654321, returncode=1)
        process.communicate.side_effect = [subprocess.TimeoutExpired(['UNIT_TEST_ONLY'], 1, output=b'partial'), ('partial', '')]
        with patch('mc_practitioner.supervisor.subprocess.Popen', return_value=process), \
             patch('mc_practitioner.supervisor.subprocess.run', return_value=Mock(returncode=0, stdout='UNIT_TEST_ONLY', stderr='')) as kill:
            result = invoke(['UNIT_TEST_ONLY'], env={}, timeout=1)
        self.assertEqual(kill.call_args.args[0], ['C:/Windows/System32/taskkill.exe', '/PID', '7654321', '/T', '/F'])
        self.assertTrue(result['timeout'])
        self.assertTrue(result['tree_termination_confirmed'])

    def test_failed_tree_kill_prevents_restore_authorization(self):
        process = Mock(pid=7654321, returncode=None)
        process.communicate.side_effect = subprocess.TimeoutExpired(['UNIT_TEST_ONLY'], 1)
        with patch('mc_practitioner.supervisor.subprocess.Popen', return_value=process), \
             patch('mc_practitioner.supervisor.subprocess.run', return_value=Mock(returncode=1, stdout='', stderr='UNIT_TEST_ONLY')):
            result = invoke(['UNIT_TEST_ONLY'], env={}, timeout=1)
        self.assertFalse(result['tree_termination_confirmed'])

    def test_provenance_and_provisional_cap(self):
        packet, proposal = unit_inputs()
        result = compile_assistance(packet, proposal)
        row = result['summary']['shared:a']
        self.assertEqual(row['status'], 'PROVISIONALLY_SUPPORTED')
        self.assertEqual(row['dimensions']['validation'], 'provisional')
        self.assertTrue(row['support_environments'])
        self.assertEqual(row['receipt']['atomic_assertion_ids'], ['proposal-atom:x'])
        self.assertEqual(result['action'], 'NOT_INVOKED')

    def test_cited_but_unsupported_interpretation_is_unvalidated(self):
        packet, proposal = unit_inputs()
        proposal['extractions'][0].update(subject='host', predicate='authorized', value=True)
        proposal['queries'][0].update(subject='host', predicate='authorized', expected=True)
        result = compile_assistance(packet, proposal)
        row = result['summary']['shared:a']
        self.assertEqual(row['interpretation_entailment'], 'NOT_VALIDATED')
        self.assertEqual(row['dimensions']['validation'], 'provisional')
        self.assertFalse(row['applicability_certified'])
        self.assertFalse(row['readiness_certified'])
        self.assertIn('not entailment', result['qualification'])

    def test_conflicting_interpretations_are_retained(self):
        packet, proposal = unit_inputs()
        other = deepcopy(proposal['extractions'][0]); other.update(id='y', value='red')
        proposal['extractions'].append(other)
        row = compile_assistance(packet, proposal)['summary']['shared:a']
        self.assertEqual(row['status'], 'CONFLICTING_PROPOSALS')

    def test_missing_prerequisite_is_unresolved(self):
        packet, proposal = unit_inputs()
        proposal['queries'][0]['predicate'] = 'power'
        self.assertEqual(compile_assistance(packet, proposal)['summary']['shared:a']['status'], 'UNRESOLVED')

    def test_mismatched_expected_value_is_not_supported(self):
        packet, proposal = unit_inputs()
        proposal['queries'][0]['expected'] = 'red'
        self.assertNotEqual(compile_assistance(packet, proposal)['summary']['shared:a']['status'], 'PROVISIONALLY_SUPPORTED')

    def test_nonexistent_citation_and_quote_rejected(self):
        for mutation in ({'source_id': 'private:answer-key'}, {'quote': 'This phrase is absent'}):
            packet, proposal = unit_inputs(); proposal['extractions'][0].update(mutation)
            with self.assertRaises(ValueError): compile_assistance(packet, proposal)

    def test_wrong_producer_rejected(self):
        packet, proposal = unit_inputs(); proposal['producer']['model'] = 'other-model'
        with self.assertRaises(ValueError): compile_assistance(packet, proposal)


class PacketRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(prefix='interface-test-', dir=OUT)
        cls.root = Path(cls.temp.name)
        cls.packet = prepare_packet(sources=PV / 'sources', mission=PV / 'public/case-001-gunra-mission.json',
            catalog=PV / 'public/case-001-scenario-catalog.json',
            orion=WORKSPACE / 'excluded-research-fixtures/cloud-import/ws3/derived/orion.zip',
            runtime_config={'model': 'unit-test-model', 'effort': 'high', 'purpose': 'UNIT_TEST_ONLY'}, output=cls.root / 'packet',
            effective_snapshot=json.loads((PV / 'public/case-001-c0-effective-snapshot.json').read_text()))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_public_index_and_scrubbed_source(self):
        self.assertEqual(len([s for s in self.packet['sources'].values() if s['kind'] == 'report_page']), 21)
        raw = self.packet['payloads']['source-manifest.json']
        self.assertNotIn(b'source_original', raw)
        self.assertNotIn(b'C:/', raw)
        self.assertEqual(self.packet['manifest']['checkpoint'], 'C0')
        self.assertNotIn(b'PV-C1-LAB-SMB', b''.join(self.packet['payloads'].values()))

    def test_export_import_closure_and_actual_subprocess(self):
        runtime = self.root / 'runtime'
        export = export_runtime(runtime)
        self.assertEqual(verify_runtime(runtime)['files'], verify_runtime()['files'])
        self.assertFalse(any('/tests/' in name or 'fixtures.py' in name or '/scripts/' in name for name in export['files']))
        # A mechanical catalog label is sufficient to exercise the tool; this is not a report answer.
        source = next(s for s in self.packet['sources'].values() if s['kind'] == 'planning_catalog')
        _, proposal = unit_inputs()
        proposal['extractions'][0].update(source_id=source['id'], quote='DRY_RUN_STUB')
        proposal_path = self.root / 'unit-proposal.json'
        write_new(proposal_path, canonical(proposal))
        env = dict(os.environ, PYTHONPATH=str(runtime), PYTHONDONTWRITEBYTECODE='1')
        run = subprocess.run([sys.executable, '-B', '-m', 'mc_practitioner', 'assist', '--packet', str(self.root / 'packet'),
            '--proposal', str(proposal_path), '--output', str(self.root / 'unit-mc-call')],
            cwd=self.root, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)['summary']['shared:a']['interpretation_entailment'], 'NOT_VALIDATED')

    def test_no_fake_runtime_capture(self):
        with self.assertRaises((ValueError, KeyError)):
            capture_trial(packet=self.packet, condition='A', run_id='UNIT_TEST_ONLY', answer='absent', transcript='absent',
                          interaction_prompt='absent', runtime_receipt={'kind': 'DETERMINISTIC_STUB'}, gates={}, output=self.root / 'bad')
        self.assertFalse((self.root / 'bad').exists())

    def test_c1_requires_own_c0_capture(self):
        with self.assertRaises((FileNotFoundError, ValueError)):
            stage_c1(c0_packet=self.packet, own_capture=self.root / 'absent', all_c0_commit={},
                overlay=PV / 'public/case-001-c1-lab-overlay.json', effective_snapshot=PV / 'public/case-001-c1-effective-snapshot.json',
                output=self.root / 'forbidden-c1')
        self.assertFalse((self.root / 'forbidden-c1').exists())

    def test_owner_full_frozen_core_manifest(self):
        verify_core()

    def test_temp_selection_denies_every_prior_and_diagnostic_sibling(self):
        base = self.root / 'unit-temp'; base.mkdir()
        names = ['mc-pv-trial-current', 'mc-pv-trial-prior', 'mc-pv-isolation-public-old', 'mc-pv-isolation-prior-old', 'unrelated']
        for name in names: (base / name).mkdir()
        paths = select_prior_roots(base, base / 'mc-pv-trial-current')
        self.assertEqual({p.name for p in paths}, {'mc-pv-trial-prior', 'mc-pv-isolation-public-old', 'mc-pv-isolation-prior-old'})
        with self.assertRaises(ValueError): select_prior_roots(base, base / 'nested/mc-pv-trial-current')

    def test_temp_selection_does_not_swallow_inaccessible_metadata(self):
        base = self.root / 'unit-inaccessible'; base.mkdir()
        candidate = Mock()
        candidate.is_symlink.return_value = False
        candidate.lstat.side_effect = PermissionError('UNIT_TEST_ONLY')
        with patch('mc_practitioner.supervisor.Path.glob', return_value=[candidate]):
            with self.assertRaises(PermissionError): select_prior_roots(base, base / 'mc-pv-trial-current')

    def test_staged_c1_preserves_only_own_context_and_same_base(self):
        # Fabricated UNIT_TEST_ONLY serialization fixture, never a runtime receipt or trial.
        own = self.root / 'unit-own'; own.mkdir()
        payloads = {'capture.json': canonical({'status': 'CAPTURED_UNGRADED', 'checkpoint': 'C0',
            'packet_digest': self.packet['manifest']['packet_digest'], 'run_id': 'UNIT_TEST_ONLY-A1', 'condition': 'A'}),
            'answer.md': b'UNIT_TEST_ONLY', 'runtime-transcript.bin': b'UNIT_TEST_ONLY', 'interaction-prompt.txt': b'UNIT_TEST_ONLY'}
        for name, raw in payloads.items(): write_new(own / name, raw)
        manifest_raw = canonical({'files': {name: sha(raw) for name, raw in payloads.items()}})
        write_new(own / 'manifest.json', manifest_raw)
        rows = [{'run_id': 'UNIT_TEST_ONLY-' + cond + str(n), 'condition': cond,
                 'manifest_sha256': sha(manifest_raw) if cond == 'A' and n == 1 else '0' * 64}
                for cond in ('A', 'B') for n in range(1, 4)]
        commit = {'schema_version': 'mc-practitioner.c0-batch-commit.v1', 'all_six_c0_completed_and_scored': True, 'captures': rows}
        staged = stage_c1(c0_packet=self.packet, own_capture=own, all_c0_commit=commit,
            overlay=PV / 'public/case-001-c1-lab-overlay.json', effective_snapshot=PV / 'public/case-001-c1-effective-snapshot.json',
            output=self.root / 'unit-c1')
        self.assertEqual(staged['packet']['manifest']['checkpoint'], 'C1')
        for name in ('report.pdf', 'orion.zip', 'catalog.json', 'mission.json', 'runtime-config.json'):
            self.assertEqual(staged['packet']['payloads'][name], self.packet['payloads'][name])
        self.assertEqual(staged['own_context']['continuation_mode'], 'RECONSTRUCTED_OWN_CONTEXT')
        self.assertNotIn('capture.json', staged['own_context']['files'])
        self.assertFalse(staged['own_context']['grading_feedback_included'])
        commit['all_six_c0_completed_and_scored'] = False
        with self.assertRaises(ValueError):
            stage_c1(c0_packet=self.packet, own_capture=own, all_c0_commit=commit,
                overlay=PV / 'public/case-001-c1-lab-overlay.json', effective_snapshot=PV / 'public/case-001-c1-effective-snapshot.json',
                output=self.root / 'premature-c1')

    def test_cli_configuration_is_explicit_and_no_shell_string(self):
        config = {'codex': 'codex.exe', 'runtime_config': {'model': 'gpt-6-sol', 'effort': 'high'}}
        argv = reasoning_argv(config, {':root': 'read'}, self.root, self.root / 'answer')
        self.assertIsInstance(argv, list)
        self.assertIn('--ephemeral', argv)
        self.assertIn('approval_policy="never"', argv)
        for feature in FEATURES: self.assertIn(feature, argv)
        self.assertIn('view_image', argv)
        self.assertIn('shell_snapshot', argv)
        self.assertIn('permissions.pv_trial.network.enabled=false', argv)


if __name__ == '__main__': unittest.main()
