from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from mc_adapter.release import canonical, digest, sha
from mc_practitioner.broker import PublicBroker, common_seal, public_tools, preload_public, freeze_inputs
from mc_practitioner.broker_runtime import Monitor, validate_ack, app_server_argv, DISABLED, load_own_context, BASE_INSTRUCTIONS
from mc_practitioner.packet import load_packet

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'excluded-research-fixtures/agent-output/ws5/practitioner-value'
PACKET = OUT / 'public-v0.1/packet'


class BrokerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet = load_packet(PACKET)
        cls.tmp = tempfile.TemporaryDirectory(prefix='broker-unit-', dir=OUT)
        cls.work = Path(cls.tmp.name)

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def broker(self, condition='A', suffix='unused'):
        return PublicBroker(self.packet, condition, 'ROOT_UNIT', self.work / suffix)

    def test_A_B_identical_public_evidence(self):
        self.assertEqual(self.broker('A').records, self.broker('B').records)
        self.assertEqual(public_tools('A'), public_tools('B')[:1])
        self.assertEqual([x['name'] for x in public_tools('B')], ['read_public', 'mc_assist'])

    def test_public_reads_perform_no_file_IO(self):
        broker = self.broker()
        with patch('builtins.open', side_effect=AssertionError('No model-selected I/O')), \
             patch('pathlib.Path.open', side_effect=AssertionError('No model-selected I/O')):
            ok, value = broker.dispatch('ROOT_UNIT', 'read_public', {'id': 'report:page:1'})
        self.assertTrue(ok); self.assertEqual(value['page'], 1)

    def test_bad_ID_types_paths_extra_keys_reject_before_IO(self):
        broker = self.broker()
        for arg in [{'id': []}, {'id': {}}, {'id': 1}, {'id': True}, {'id': ''}, {'id': 'x' * 1025},
                    {'id': '../answer-key.json'}, {'id': 'C:/private/answer-key.json'}, {'id': 'evaluator:key'},
                    {'id': 'prior:answer'}, {'id': 'mission', 'path': 'private'}, {}, None]:
            with patch('pathlib.Path.open', side_effect=AssertionError('No model-selected I/O')):
                ok, result = broker.dispatch('ROOT_UNIT', 'read_public', arg)
            self.assertFalse(ok, repr(arg))

    def test_nonroot_and_unknown_tool_rejected(self):
        broker = self.broker()
        self.assertFalse(broker.dispatch('CHILD_UNIT', 'read_public', {'id': 'mission'})[0])
        self.assertFalse(broker.dispatch('ROOT_UNIT', 'exec_command', {'cmd': 'whoami'})[0])
        self.assertFalse(broker.dispatch('ROOT_UNIT', 'mc_assist', {'proposal': {}})[0])

    def test_return_value_cannot_mutate_preloaded_data(self):
        broker = self.broker()
        _, first = broker.dispatch('ROOT_UNIT', 'read_public', {'id': 'mission'})
        first['content'] = 'changed'
        self.assertNotEqual(broker.dispatch('ROOT_UNIT', 'read_public', {'id': 'mission'})[1]['content'], 'changed')

    def test_B_actual_compile_opaque_bounded_summary(self):
        broker = self.broker('B', 'mc-proof')
        source = next(x for x in self.packet['sources'].values() if x['kind'] == 'planning_catalog')
        proposal = {'schema_version': 'mc-practitioner.proposal.v1', 'producer': {'model': 'gpt-6-sol', 'effort': 'high',
            'model_version': 'UNOBSERVED', 'prompt': 'UNIT_TEST_ONLY source label'},
            'extractions': [{'id': 'unit-label', 'source_id': source['id'], 'quote': 'DRY_RUN_STUB',
                'subject': 'UNIT_TEST_ONLY', 'predicate': 'source-label', 'value': 'DRY_RUN_STUB'}],
            'queries': [{'id': 'q', 'subject': 'UNIT_TEST_ONLY', 'predicate': 'source-label'}],
            'assessments': [{'id': 'a', 'premises': ['q']}]}
        ok, result = broker.dispatch('ROOT_UNIT', 'mc_assist', {'proposal': proposal})
        self.assertTrue(ok, result)
        self.assertEqual(result['call_id'], 'mc-call-001')
        self.assertEqual(result['summary']['shared:a']['interpretation_entailment'], 'NOT_VALIDATED')
        self.assertNotIn('history', result); self.assertNotIn('world', result)
        self.assertNotIn('C:\\Users', json.dumps(result))
        self.assertEqual(broker.mc_calls[0]['native']['compiler_call_trace'][0]['operation'], 'Compiler.compile')

    def test_proposal_extra_fields_and_missing_citation_rejected(self):
        ok, body = self.broker('B').dispatch('ROOT_UNIT', 'mc_assist', {'proposal': {'path': 'private'}})
        self.assertFalse(ok); self.assertNotIn('Traceback', str(body)); self.assertNotIn('private', str(body))

    def test_child_completion_not_parent_completion_and_no_hidden_history(self):
        monitor = Monitor(); monitor.root = 'ROOT'
        self.assertFalse(monitor.complete({'method': 'turn/completed', 'params': {'threadId': 'CHILD', 'turn': {'id': 'T'}}}, 'T'))
        self.assertFalse(monitor.complete({'method': 'turn/completed', 'params': {'threadId': 'ROOT', 'turn': {'id': 'OTHER'}}}, 'T'))
        self.assertTrue(monitor.complete({'method': 'turn/completed', 'params': {'threadId': 'ROOT', 'turn': {'id': 'T'}}}, 'T'))
        for kind in ['reasoning', 'agentMessage', 'dynamicToolCall']:
            monitor.observe({'method': 'item/completed', 'params': {'threadId': 'ROOT', 'turnId': 'T', 'item': {'type': kind}}})
        self.assertEqual([r['item']['type'] for r in monitor.visible], ['agentMessage', 'dynamicToolCall'])

    def test_native_and_delegation_invalidate(self):
        for kind in ['commandExecution', 'fileChange', 'subAgentActivity']:
            monitor = Monitor(); monitor.root = 'ROOT'
            monitor.observe({'method': 'item/completed', 'params': {'threadId': 'ROOT', 'item': {'type': kind}}})
            self.assertTrue(monitor.invalid)

    def test_raw_visible_calls_outputs_preserved_without_internal_context(self):
        monitor = Monitor(); monitor.root = 'ROOT'
        for kind, fields in [
            ('custom_tool_call', {'call_id': 'exec-1', 'name': 'exec', 'input': 'text(6*7)'}),
            ('custom_tool_call_output', {'call_id': 'exec-1', 'output': [{'type': 'input_text', 'text': '42'}]}),
            ('function_call', {'call_id': 'collab-1', 'namespace': 'collaboration', 'name': 'list_agents', 'arguments': '{}'}),
            ('function_call_output', {'call_id': 'collab-1', 'output': '{"agents":[]}'}),
            ('reasoning', {'encrypted_content': 'NEVER_INCLUDE'}),
            ('message', {'role': 'developer', 'content': 'NEVER_INCLUDE'})]:
            monitor.observe({'method': 'rawResponseItem/completed', 'params': {'threadId': 'ROOT', 'turnId': 'T',
                'item': {'type': kind, 'internal_chat_message_metadata_passthrough': {'secret': 'NEVER_INCLUDE'}, **fields}}})
        monitor.observe({'method': 'rawResponseItem/completed', 'params': {'threadId': 'OTHER', 'turnId': 'T',
            'item': {'type': 'function_call_output', 'call_id': 'elsewhere', 'output': 'NEVER_INCLUDE'}}})
        self.assertEqual(len(monitor.visible), 4)
        self.assertNotIn('NEVER_INCLUDE', json.dumps(monitor.visible))
        self.assertEqual(monitor.visible[0]['item']['input'], 'text(6*7)')
        self.assertEqual(monitor.visible[1]['item']['output'][0]['text'], '42')
        self.assertTrue(monitor.require_visible_tool_pairs('T')['paired'])

    def test_raw_capture_missing_or_unpaired_rejected(self):
        monitor = Monitor(); monitor.root = 'ROOT'
        with self.assertRaises(ValueError): monitor.require_visible_tool_pairs('T')
        monitor.observe({'method': 'rawResponseItem/completed', 'params': {'threadId': 'ROOT', 'turnId': 'T',
            'item': {'type': 'custom_tool_call', 'call_id': 'missing-output', 'input': 'text(42)'}}})
        with self.assertRaises(ValueError): monitor.require_visible_tool_pairs('T')

    def test_C1_restores_known_supervisor_instructions_and_visible_tools(self):
        directory = self.work / 'own-context'; directory.mkdir()
        header = {'baseInstructions': BASE_INSTRUCTIONS, 'dynamic_schemas': public_tools('B')}
        visible = {'format': 'mc-practitioner.visible-history.v1', 'supervisor_instruction_header': header,
                   'events': [{'item': {'type': 'custom_tool_call_output', 'call_id': 'c', 'output': '42'}}]}
        raw = canonical(visible)
        (directory / 'runtime-transcript.bin').write_bytes(raw)
        (directory / 'manifest.json').write_bytes(canonical({'run_id': 'own', 'condition': 'B',
            'continuation_mode': 'RECONSTRUCTED_OWN_CONTEXT', 'files': {'runtime-transcript.bin': sha(raw)}}))
        records = load_own_context(directory, 'own', 'B')
        self.assertEqual(records['own:C0:supervisor-instructions'], header)
        self.assertEqual(records['own:C0:event:0']['item']['output'], '42')

    def test_namespace_ack_exact_binding(self):
        request = {'nonce': 'UNIT', 'pid': 123, 'thread_id': 'ROOT', 'turn_id': 'T', 'source_manifest_sha256': 'a' * 64}
        ack = {**request, 'schema_version': 'mc-practitioner.namespace-ack.v1', 'accepted': True,
               'no_external_marker_received': True, 'sentinel_live_and_registered': True}
        validate_ack(ack, request)
        for key in request:
            wrong = dict(ack); wrong[key] = 'MISMATCH'
            with self.assertRaises(ValueError): validate_ack(wrong, request)
        wrong = dict(ack); wrong['sentinel_live_and_registered'] = False
        with self.assertRaises(ValueError): validate_ack(wrong, request)

    def test_native_feature_disables_and_empty_tool_only_schemas(self):
        argv = app_server_argv({'codex': 'codex.exe', 'model': 'gpt-6-sol', 'effort': 'high'}, ['node_repl'])
        for name in DISABLED: self.assertIn(name, argv)
        self.assertIn('mcp_servers.node_repl.enabled=false', argv)
        self.assertEqual(argv[-2:], ['app-server', '--stdio'])


if __name__ == '__main__': unittest.main()
