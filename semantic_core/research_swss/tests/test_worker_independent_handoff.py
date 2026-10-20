"""Reviewer-owned same-operation checkpoint tests; providers are offline fixtures."""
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


class WorkerHandoffReviewTests(unittest.TestCase):
    def test_refreshed_authorization_does_not_redispatch_same_operation(self):
        with tempfile.TemporaryDirectory() as directory:
            seed(ResearchStore(directory))
            ready, finished = threading.Barrier(2), threading.Event()
            calls = []
            class Paid(ScriptedProvider):
                usage = {'total_tokens': 73, 'telemetry_available': True}
                def generate(self, payload):
                    calls.append(payload)
                    return super().generate(payload)
            def run(index):
                store = ResearchStore(directory)
                original, first = store.commit, True
                def gate(*args, **kwargs):
                    nonlocal first
                    if kwargs.get('metadata', {}).get('kind') == 'budget_reservation' and first:
                        first = False
                        ready.wait(timeout=10)
                        if index == 2:
                            self.assertTrue(finished.wait(timeout=10))
                    return original(*args, **kwargs)
                try:
                    with patch.object(store, 'commit', side_effect=gate):
                        return ResearchWorker(store, RunAuthorization('grant' + str(index), ['a']), Paid()).run(
                            'm', ['a'], operation_id='same', question='Identity?')
                finally:
                    if index == 1:
                        finished.set()
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(run, (1, 2)))
            self.assertEqual(len(calls), 1, results)
            self.assertEqual(results[1], results[0])
            job = ResearchStore(directory).get('job:same')
            self.assertEqual(job['data']['state'], 'accepted')
            self.assertEqual(job['data']['usage'], Paid.usage)

    def check_window(self, window):
        with tempfile.TemporaryDirectory() as directory:
            seed(ResearchStore(directory))
            reached, resume = threading.Event(), threading.Event()
            authorization = RunAuthorization('handoff-' + window, ['a'], max_calls=2)
            calls = []
            class Paid(ScriptedProvider):
                usage = {'total_tokens': 73, 'telemetry_available': True}
                def generate(self, payload):
                    calls.append(payload)
                    if window == 'provider-active':
                        reached.set()
                        if not resume.wait(timeout=10):
                            raise RuntimeError('review fixture checkpoint timed out')
                    return super().generate(payload)
            store = ResearchStore(directory)
            original = store.commit
            def checkpoint(*args, **kwargs):
                receipt = original(*args, **kwargs)
                if (window == 'artifact-complete' and receipt['status'] == 'accepted'
                        and kwargs.get('metadata', {}).get('kind') == 'budget_checkpoint'
                        and args[1][0]['data']['state'] == 'accepted'):
                    reached.set()
                    if not resume.wait(timeout=10):
                        raise RuntimeError('review fixture checkpoint timed out')
                return receipt
            def winner():
                with patch.object(store, 'commit', side_effect=checkpoint):
                    return ResearchWorker(store, authorization, Paid()).run(
                        'm', ['a'], operation_id='same', question='Identity?')
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(winner)
                try:
                    self.assertTrue(reached.wait(timeout=10))
                    other = ResearchStore(directory)
                    before = other.get('job:same')
                    worker = ResearchWorker(other, authorization, Paid())
                    loser = worker.run('m', ['a'], operation_id='same', question='Identity?')
                    self.assertEqual(loser['status'], 'pending' if window == 'provider-active' else 'accepted')
                    self.assertEqual(other.get('job:same'), before)
                finally:
                    resume.set()
                accepted = future.result(timeout=10)
            self.assertEqual(accepted['status'], 'accepted')
            if window == 'artifact-complete':
                self.assertEqual(loser, accepted)
            after = ResearchStore(directory)
            paid_job = after.get('job:same')
            self.assertEqual(paid_job['data']['usage'], Paid.usage)
            retry = ResearchWorker(after, authorization, Paid()).run(
                'm', ['a'], operation_id='same', question='Identity?')
            self.assertEqual(retry, accepted)
            self.assertEqual(after.get('job:same'), paid_job)
            ledger = after.get('budget:' + authorization.authorization_id + ':same')
            self.assertEqual(ledger['data']['usage'], Paid.usage)
            self.assertEqual(len(calls), 1)

    def test_active_loser_does_not_overwrite_dispatching_job(self):
        self.check_window('provider-active')

    def test_persisted_output_loser_does_not_finalize_winner_job(self):
        self.check_window('artifact-complete')


if __name__ == '__main__':
    unittest.main()
