"""Independent worker review regressions; all providers are offline test doubles."""
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from research_swss.integration import ScriptedProvider
from research_swss.policy import RunAuthorization
from research_swss.store import ResearchStore
from research_swss.worker import ResearchWorker
from test_journey import seed


class IndependentWorkerReviewTests(unittest.TestCase):
    def test_same_operation_losing_reservation_must_not_redispatch_after_winner_finishes(self):
        with tempfile.TemporaryDirectory() as directory:
            seed(ResearchStore(directory))
            ready = threading.Barrier(2)
            first_finished = threading.Event()
            calls = []
            lock = threading.Lock()
            authorization = RunAuthorization('same-operation-review', ['a'], max_calls=2)

            class Counting(ScriptedProvider):
                def generate(self, payload):
                    with lock:
                        calls.append(payload)
                    return super().generate(payload)

            def run(index):
                store = ResearchStore(directory)
                original = store.commit
                first_reservation = True
                def gated(*args, **kwargs):
                    nonlocal first_reservation
                    if kwargs.get('metadata', {}).get('kind') == 'budget_reservation' and first_reservation:
                        first_reservation = False
                        ready.wait(timeout=10)
                        if index == 2:
                            self.assertTrue(first_finished.wait(timeout=10))
                    return original(*args, **kwargs)
                try:
                    with patch.object(store, 'commit', side_effect=gated):
                        return ResearchWorker(store, authorization, Counting()).run(
                            'm', ['a'], operation_id='same', question='Identity?')
                finally:
                    if index == 1:
                        first_finished.set()

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(run, (1, 2)))
            self.assertEqual(results[0]['status'], 'accepted')
            self.assertEqual(len(calls), 1, results)
            self.assertEqual(results[1], results[0])
            ledger = ResearchStore(directory).get('budget:same-operation-review:same')
            self.assertEqual(ledger['data']['state'], 'accepted')

    def test_failed_attempt_still_has_bounded_explicit_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            seed(store)
            class FailedOnce(ScriptedProvider):
                calls = 0
                usage = {'total_tokens': 10, 'telemetry_available': True}
                def generate(self, payload):
                    self.calls += 1
                    if self.calls == 1:
                        raise RuntimeError('known-cost offline failure')
                    return super().generate(payload)
            provider = FailedOnce()
            worker = ResearchWorker(store, RunAuthorization('retry-review', ['a'], max_calls=2), provider)
            self.assertEqual(worker.run('m', ['a'], operation_id='retry', question='Identity?')['status'], 'failed')
            self.assertEqual(worker.run('m', ['a'], operation_id='retry', question='Identity?')['status'], 'accepted')
            self.assertEqual(provider.calls, 2)
            attempts = {r['data']['attempt_id']: r for r in store.all_records()
                        if r['type'] == 'job' and r['data'].get('ledger') == 'research-swss-budget/1'}
            self.assertEqual(len(attempts), 2)
            self.assertEqual(sum(r['data']['usage']['total_tokens'] for r in attempts.values()), 20)

    def test_pending_loser_does_not_replace_dispatch_job_or_paid_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            store=ResearchStore(directory); seed(store)
            entered=threading.Event(); release=threading.Event()
            class Paused(ScriptedProvider):
                usage={'total_tokens':73,'telemetry_available':True}
                def generate(self,payload):
                    entered.set()
                    if not release.wait(timeout=10):
                        raise TimeoutError('test callback not released')
                    return super().generate(payload)
            auth=RunAuthorization('active-review',['a'],max_calls=2)
            with ThreadPoolExecutor(max_workers=1) as pool:
                winner=pool.submit(ResearchWorker(store,auth,Paused()).run,'m',['a'],operation_id='same',question='Identity?')
                self.assertTrue(entered.wait(timeout=10))
                before=store.get('job:same')
                try:
                    loser=ResearchWorker(ResearchStore(directory),auth,ScriptedProvider()).run('m',['a'],operation_id='same',question='Identity?')
                    self.assertEqual(loser['status'],'pending')
                    self.assertEqual(store.get('job:same'),before)
                finally:
                    release.set()
                result=winner.result(timeout=10)
            accepted=store.get('job:same')
            self.assertEqual(accepted['data']['usage']['total_tokens'],73)
            self.assertEqual(ResearchWorker(store,auth,ScriptedProvider()).run('m',['a'],operation_id='same',question='Identity?'),result)
            self.assertEqual(store.get('job:same'),accepted)

    def test_visible_accepted_artifact_does_not_overwrite_unfinished_winner_job(self):
        with tempfile.TemporaryDirectory() as directory:
            store=ResearchStore(directory); seed(store)
            entered=threading.Event(); release=threading.Event()
            auth=RunAuthorization('artifact-review',['a'],max_calls=2)
            class Paid(ScriptedProvider):
                usage={'total_tokens':73,'telemetry_available':True}
            worker=ResearchWorker(store,auth,Paid())
            original=worker._update_ledger
            def delayed(claim,state,**kwargs):
                if state=='accepted':
                    entered.set()
                    if not release.wait(timeout=10):
                        raise TimeoutError('test finalization not released')
                return original(claim,state,**kwargs)
            with patch.object(worker,'_update_ledger',side_effect=delayed), ThreadPoolExecutor(max_workers=1) as pool:
                winner=pool.submit(worker.run,'m',['a'],operation_id='same',question='Identity?')
                self.assertTrue(entered.wait(timeout=10))
                before=store.get('job:same')
                try:
                    loser=ResearchWorker(ResearchStore(directory),auth,ScriptedProvider()).run('m',['a'],operation_id='same',question='Identity?')
                    self.assertEqual(loser['status'],'accepted')
                    self.assertEqual(store.get('job:same'),before)
                finally:
                    release.set()
                result=winner.result(timeout=10)
            self.assertEqual(loser,result)
            self.assertEqual(store.get('job:same')['data']['usage']['total_tokens'],73)


if __name__ == '__main__':
    unittest.main()
