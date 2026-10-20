import tempfile
import threading
import unittest
from time import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from research_swss.policy import RunAuthorization, BudgetExceeded
from research_swss.worker import ResearchWorker
from research_swss.store import ResearchStore
from research_swss.integration import ScriptedProvider
from research_swss.integration import integrate
from research_swss.contracts import record
from test_journey import seed


class WorkerTests(unittest.TestCase):
    def test_new_dispatch_unknown_usage_is_preserved_and_blocks_next_call(self):
        for usage in ({}, {'total_tokens': 0, 'telemetry_available': False}, {'total_tokens': None}):
            with self.subTest(usage=usage), tempfile.TemporaryDirectory() as directory:
                store = ResearchStore(directory); seed(store)
                class Unknown(ScriptedProvider):
                    info = {'kind': 'model', 'provider': 'offline_unknown_usage_fixture'}
                    calls = 0
                    def generate(self, payload):
                        self.calls += 1
                        return super().generate(payload)
                provider = Unknown(); provider.usage = usage
                worker = ResearchWorker(store, RunAuthorization('unknown-new', ['a']), provider)
                self.assertEqual(worker.run('m', ['a'], operation_id='first', question='Identity?')['status'], 'accepted')
                self.assertEqual(worker.run('m2', ['a'], operation_id='second', question='Identity?')['status'], 'limited')
                self.assertEqual(provider.calls, 1)
                self.assertEqual(store.get('budget:unknown-new:first')['data']['usage'], usage)

    def test_legacy_paid_job_cost_is_not_reset_by_ledger_upgrade(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            dispatch = record('job', 'job:legacy', {'operation_id': 'legacy', 'state': 'dispatching',
                'authorization_id': 'upgrade', 'started_at': time(),
                'usage': {}, 'provider': {'kind': 'model'}})
            done = record('job', 'job:legacy', dict(dispatch['data'], state='recovered',
                usage={'total_tokens': 150, 'telemetry_available': True}), parents=[dispatch['revision']])
            self.assertEqual(store.commit('legacy', [dispatch, done], expected_head=store.head)['status'], 'accepted')
            result = ResearchWorker(store, RunAuthorization('upgrade', ['a'], max_calls=3, max_tokens=150),
                                    ScriptedProvider()).run('m', ['a'], operation_id='new', question='Identity?')
            self.assertEqual(result['status'], 'limited')
            self.assertEqual(store.list_records('generation'), [])

    def test_unknown_prior_usage_stops_further_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            dispatch = record('job', 'job:legacy', {'operation_id': 'legacy', 'state': 'dispatching',
                'authorization_id': 'unknown', 'started_at': time(),
                'usage': {}, 'provider': {'kind': 'model'}})
            failed = record('job', 'job:legacy', dict(dispatch['data'], state='failed',
                usage={'total_tokens': 0, 'telemetry_available': False}), parents=[dispatch['revision']])
            store.commit('legacy', [dispatch, failed], expected_head=store.head)
            result = ResearchWorker(store, RunAuthorization('unknown', ['a']), ScriptedProvider()).run(
                'm', ['a'], operation_id='new', question='Identity?')
            self.assertEqual(result['status'], 'limited')
            self.assertEqual(store.list_records('generation'), [])

    def test_guard_reauthorizes_after_provider_preflight_before_disclosure(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            class Guarded(ScriptedProvider):
                before_disclosure = None
                disclosed = False
                def generate(self, payload):
                    store.commit('revoke', [record('policy', 'revoke', {'target': 'source:a', 'denied': ['owner']})], expected_head=store.head)
                    payload = self.before_disclosure(payload)
                    self.disclosed = True
                    return super().generate(payload)
            provider = Guarded()
            result = ResearchWorker(store, RunAuthorization('preflight', ['a']), provider).run(
                'm', ['a'], operation_id='one', question='Identity?')
            self.assertEqual(result['status'], 'failed')
            self.assertFalse(provider.disclosed)
            self.assertIsNone(provider.before_disclosure)

    def test_prior_model_reference_closure_cannot_bypass_assertion_run_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); a, b = seed(store)
            old = record('model', 'm', {'title': 'M', 'question': 'Identity?', 'members': ['a'],
                'spans': [{'id': 'hidden-scope', 'text': b['data']['text'], 'bindings': [b['revision']], 'status': 'candidate'}],
                'bridges': [], 'distinctions': [], 'next_actions': []}, refs=[a['revision'], b['revision']])
            self.assertEqual(store.commit('old', [old], expected_head=store.head)['status'], 'accepted')
            class Counting(ScriptedProvider):
                calls = 0
                def generate(self, payload):
                    self.calls += 1; return super().generate(payload)
            provider = Counting()
            result = ResearchWorker(store, RunAuthorization('only-a', ['a']), provider).run(
                'm', ['a'], operation_id='new', question='Identity?')
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(provider.calls, 0)

    def test_preference_dependency_is_reauthorized_after_dispatch_transaction(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); a, b = seed(store)
            preference = record('preference', 'pref', {'model_id': 'm', 'question': 'Identity?',
                'members': ['b'], 'reason': 'Private correction', 'active': True}, refs=[b['revision']])
            store.commit('pref', [preference], expected_head=store.head)
            class Counting(ScriptedProvider):
                calls = 0
                def generate(self, payload):
                    self.calls += 1; return super().generate(payload)
            provider = Counting(); original = store.commit; revoked = False
            def revoke_after_dispatch(*args, **kwargs):
                nonlocal revoked
                result = original(*args, **kwargs)
                if not revoked and kwargs.get('metadata', {}).get('kind') == 'budget_checkpoint' and result['status'] == 'accepted':
                    revoked = True
                    original('revoke', [record('policy', 'revoke', {'target': 'source:b', 'denied': ['owner']})], expected_head=store.head)
                return result
            with patch.object(store, 'commit', side_effect=revoke_after_dispatch):
                result = ResearchWorker(store, RunAuthorization('prefs', ['a', 'b']), provider).run(
                    'm', ['a'], operation_id='new', question='Identity?')
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(provider.calls, 0)

    def test_rejected_atomic_reservation_never_calls_provider(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            class Counting(ScriptedProvider):
                calls = 0
                def generate(self, payload):
                    self.calls += 1; return super().generate(payload)
            provider = Counting()
            original = store.commit
            def reject_reservation(*args, **kwargs):
                if kwargs.get('metadata', {}).get('kind') == 'budget_reservation':
                    return {'status': 'conflict'}
                return original(*args, **kwargs)
            with patch.object(store, 'commit', side_effect=reject_reservation):
                result = ResearchWorker(store, RunAuthorization('atomic', ['a']), provider).run(
                    'm', ['a'], operation_id='one', question='Identity?')
            self.assertEqual(provider.calls, 0)
            self.assertEqual(result['status'], 'conflict')

    def test_full_previous_model_closure_is_reauthorized_after_reservation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            integrate(store, 'm', ['a', 'b'], provider=ScriptedProvider(), operation_id='old', question='Identity?')
            class Counting(ScriptedProvider):
                calls = 0
                def generate(self, payload):
                    self.calls += 1; return super().generate(payload)
            provider = Counting(); original = store.commit; revoked = False
            def revoke_after_reservation(*args, **kwargs):
                nonlocal revoked
                result = original(*args, **kwargs)
                if not revoked and kwargs.get('metadata', {}).get('kind') == 'budget_reservation' and result['status'] == 'accepted':
                    revoked = True
                    original('revoke', [record('policy', 'revoke', {'target': 'source:b', 'denied': ['owner']})], expected_head=store.head)
                return result
            with patch.object(store, 'commit', side_effect=revoke_after_reservation):
                result = ResearchWorker(store, RunAuthorization('scope', ['a', 'b']), provider).run(
                    'm', ['a'], operation_id='new', question='Identity?')
            self.assertTrue(revoked)
            self.assertEqual(provider.calls, 0)
            self.assertEqual(result['status'], 'failed')

    def test_successful_retry_does_not_erase_incurred_token_cost(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory); seed(store)
            class Counting(ScriptedProvider):
                calls = 0
                usage = {'total_tokens': 100}
                def generate(self, payload):
                    self.calls += 1; return super().generate(payload)
            provider = Counting(); authorization = RunAuthorization('cost', ['a'], max_calls=2, max_tokens=100)
            worker = ResearchWorker(store, authorization, provider)
            self.assertEqual(worker.run('m', ['a'], operation_id='first', question='Identity?')['status'], 'accepted')
            self.assertEqual(worker.run('m', ['a'], operation_id='first', question='Identity?')['status'], 'accepted')
            self.assertEqual(worker.run('m', ['a'], operation_id='second', question='Identity?')['status'], 'limited')
            self.assertEqual(provider.calls, 1)

    def test_two_workers_share_one_atomic_call_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            initial = ResearchStore(directory); seed(initial)
            barrier = threading.Barrier(2); released = threading.Event(); local = threading.local()
            class Counting(ScriptedProvider):
                calls = 0
                lock = threading.Lock()
                def generate(self, payload):
                    with self.lock: self.calls += 1
                    released.wait(timeout=5)
                    return super().generate(payload)
            provider = Counting(); authorization = RunAuthorization('concurrent', ['a'], max_calls=1)
            def run(index):
                store = ResearchStore(directory); original = store.commit
                def gated_commit(*args, **kwargs):
                    if kwargs.get('metadata', {}).get('kind') == 'budget_reservation' and not getattr(local, 'gated', False):
                        local.gated = True; barrier.wait(timeout=5)
                    return original(*args, **kwargs)
                try:
                    with patch.object(store, 'commit', side_effect=gated_commit):
                        return ResearchWorker(store, authorization, provider).run(
                            'm' + str(index), ['a'], operation_id='op' + str(index), question='Identity?')
                finally:
                    released.set()
            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(run, (1, 2)))
            self.assertEqual(provider.calls, 1)
            self.assertTrue(any(r['status'] == 'accepted' for r in results))

    def test_budget_stops_before_another_generation_and_preserves_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            seed(store)
            authorization = RunAuthorization('synthetic-test-authorization', ['a', 'b'], max_calls=1)
            worker = ResearchWorker(store, authorization, ScriptedProvider())
            first = worker.run('identity', ['a', 'b'], operation_id='one', question='Identity?')
            self.assertEqual(first['status'], 'accepted')
            second = worker.run('identity', ['a', 'b'], operation_id='two', question='Identity?')
            self.assertEqual(second['status'], 'limited')
            self.assertEqual(len(store.list_records('generation')), 1)
            self.assertEqual(store.get('job:two')['data']['state'], 'limited')

    def test_retry_after_provider_failure_is_durable_and_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            seed(store)
            class Failed(ScriptedProvider):
                def generate(self, payload):
                    raise RuntimeError('provider failed')
            authorization = RunAuthorization('synthetic-test-authorization', ['a', 'b'], max_calls=1)
            result = ResearchWorker(store, authorization, Failed()).run('identity', ['a'], operation_id='fail', question='Identity?')
            self.assertEqual(result['status'], 'failed')
            reopened = ResearchStore(directory)
            self.assertEqual(reopened.get('job:fail')['data']['state'], 'failed')
            result = ResearchWorker(reopened, authorization, ScriptedProvider()).run('identity', ['a'], operation_id='again', question='Identity?')
            self.assertEqual(result['status'], 'limited')

    def test_out_of_scope_source_refused_before_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            seed(store)
            worker = ResearchWorker(store, RunAuthorization('scope', ['a']), ScriptedProvider())
            with self.assertRaises(PermissionError):
                worker.run('identity', ['b'], operation_id='out', question='Identity?')
            self.assertEqual(store.list_records('generation'), [])

    def test_provider_sees_no_unauthorized_existing_model(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            seed(store)
            # Only explicitly listed inputs may enter this run; old model omitted if it adds others.
            worker = ResearchWorker(store, RunAuthorization('scope', ['a']), ScriptedProvider())
            result = worker.run('identity', ['a'], operation_id='allowed', question='Identity?')
            self.assertEqual(result['status'], 'accepted')
            bundle = store.list_records('generation')[0]['data']['input_bundle']
            self.assertEqual([r['id'] for r in bundle['assertions']], ['a'])


if __name__ == '__main__':
    unittest.main()
