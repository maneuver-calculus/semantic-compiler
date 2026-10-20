"""Independent regressions for delivery order and evidence-only review release."""
import json
from copy import deepcopy
import hashlib
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from mc_world.budget import BudgetExceeded
from mc_world.review_runtime import run_review
from mc_world.scored_runtime import ScoredTransport, invocation_digest, run_scored_history


class _ReviewServer:
    def __init__(self, args, env, cwd, root, broker, monitor, *, exposed=False, rejected=False):
        self.broker, self.monitor = broker, monitor
        self.exposed, self.rejected, self.turn_called = exposed, rejected, False

    def rpc(self, method, args):
        if method == 'thread/start':
            return {'thread': {'id': 'review-thread'}, 'model': 'test-model', 'reasoningEffort': 'high'}
        if method == 'experimentalFeature/list':
            return {'data': [{'name': 'shell_tool', 'enabled': self.exposed}]}
        if method == 'mcpServerStatus/list':
            return {'data': []}
        return {}

    def send(self, message):
        pass

    def turn(self, prompt, config, timeout):
        self.turn_called = True
        if self.rejected:
            self.broker.dispatch('review-thread', 'unregistered-tool', {})
        self.broker.dispatch('review-thread', 'submit_review', {'review': {}})
        self.monitor.require_visible_tool_pairs = lambda turn: {'paired': True}
        return 'review-turn', {}

    def close(self):
        return {'basis': 'TEST_DOUBLE', 'tree_termination_confirmed': True}


class ScoredIndependentReviewTests(unittest.TestCase):
    def test_mutated_invocation_is_rejected_before_capture_or_model_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root / 'gate.json'
            evidence.write_text('verified test fixture', encoding='utf-8')
            config = {'model': 'model', 'effort': 'high', 'call_limit': 150, 'token_limit': 1000000}
            sources = [{'id': 'a', 'content': 'Original evidence.', 'available_at': 0}]
            schedule = [{'checkpoint': 0, 'clock': 'time zero', 'task': 'Original task.'}]
            receipt = {'schema_version': 'mc-world.scored-release/1', 'status': 'RELEASED', 'family': 'E1',
                'oracle_status': 'FROZEN_AFTER_ABC', 'candidate': 'test-only',
                'gates': {gate: {'status': 'PASS', 'evidence': [str(evidence)]}
                          for gate in ('G01', 'G02', 'G03', 'G04', 'G11', 'G14')},
                'files': {str(evidence): hashlib.sha256(evidence.read_bytes()).hexdigest()},
                'invocations': [invocation_digest(config, sources, schedule, 'control', 'E1')]}
            changes = [({'call_limit': 151}, None, None, 'control'),
                       ({'model': 'other-model'}, None, None, 'control'),
                       (None, 'Changed evidence.', None, 'control'),
                       (None, None, 'Changed task.', 'control'), (None, None, None, 'mc')]
            for number, (config_change, content_change, task_change, arm) in enumerate(changes):
                actual_config, actual_sources, actual_schedule = deepcopy(config), deepcopy(sources), deepcopy(schedule)
                actual_config.update(config_change or {})
                if content_change:
                    actual_sources[0]['content'] = content_change
                if task_change:
                    actual_schedule[0]['task'] = task_change
                output = root / str(number)
                with self.assertRaisesRegex(ValueError, 'sealed scored allocation'):
                    run_scored_history(config=actual_config, sources=actual_sources, schedule=actual_schedule,
                        arm=arm, release=receipt, output=output)
                self.assertFalse(output.exists())

    def test_successful_broker_response_is_delivered_before_resource_stop(self):
        response = {'ok': True, 'result': {'commitment_id': 'committed-and-captured'}}
        class Budget:
            def check(self):
                raise BudgetExceeded('storage crossed by already committed operation')
        transport = ScoredTransport(SimpleNamespace(dispatch=lambda *args: response), Budget())
        transport.root_thread_id = 'root'
        ok, delivered = transport.dispatch('root', 'commit', {'commitment': {}})
        self.assertTrue(ok)
        self.assertEqual(delivered['result']['commitment_id'], 'committed-and-captured')
        self.assertEqual(transport.calls[0]['response'], delivered)

    def _review(self, *, exposed=False, rejected=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'config.toml').write_text('', encoding='utf-8')
            servers = []
            def factory(*args):
                server = _ReviewServer(*args, exposed=exposed, rejected=rejected)
                servers.append(server)
                return server
            config = {'codex_home': str(root), 'codex': __file__, 'model': 'test-model', 'effort': 'high'}
            error = None
            try:
                run_review(config=config, packet={'sources': []}, output=root / 'capture', server_factory=factory)
            except ValueError as exc:
                error = exc
            result = json.loads((root / 'capture/result.json').read_text(encoding='utf-8'))
            calls = json.loads((root / 'capture/calls.json').read_text(encoding='utf-8'))
            return error, servers[0].turn_called, result, calls

    def test_evidence_only_reviewer_rejects_exposed_feature_before_model_turn(self):
        error, turn_called, result, calls = self._review(exposed=True)
        self.assertIsNotNone(error)
        self.assertFalse(turn_called)
        self.assertEqual(result['status'], 'FAILED_REVIEW_RETAINED')
        self.assertEqual(calls, [])

    def test_rejected_review_tool_call_invalidates_later_success_and_is_retained(self):
        error, turn_called, result, calls = self._review(rejected=True)
        self.assertIsNotNone(error)
        self.assertTrue(turn_called)
        self.assertEqual(result['status'], 'FAILED_REVIEW_RETAINED')
        self.assertEqual([row['ok'] for row in calls], [False, True])


if __name__ == '__main__':
    unittest.main()
