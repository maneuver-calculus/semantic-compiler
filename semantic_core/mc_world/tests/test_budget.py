"""Aggregate accounting regressions, including continuation and failed attempts."""
from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile
import unittest

from mc_world.budget import ProductBudget, BudgetExceeded, BudgetIntegrityError
from mc_world.broker import WorldBroker
from mc_world.qualification import FixtureExtractor, development_sources


def usage(thread, incoming, outgoing, cached=0):
    return {'threadId': thread, 'tokenUsage': {'total': {
        'inputTokens': incoming, 'outputTokens': outgoing,
        'totalTokens': incoming + outgoing, 'cachedInputTokens': cached,
        'reasoningOutputTokens': 0, 'cacheWriteInputTokens': 0}}}


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def budget(self, **kwargs):
        return ProductBudget(self.root / 'budget', history_root=self.root, **kwargs)

    def test_root_helpers_duplicates_and_continuation_use_cumulative_deltas(self):
        budget = self.budget()
        budget.begin_product('C0')
        budget.before_model_request('root', 'turn0')
        budget.record_usage('root', usage('thread', 100, 10, 50))
        budget.record_usage('root', usage('thread', 100, 10, 50))
        budget.before_model_request('helper-1', 'extract0')
        budget.record_usage('helper-1', usage('helper-thread', 40, 5, 30))
        first = budget.finish_product('completed')
        self.assertEqual(first['metered_tokens'], 155)
        self.assertEqual(first['cached_input_tokens'], 80)
        budget = self.budget()
        budget.begin_product('C1')
        budget.before_model_request('root', 'turn1')
        budget.record_usage('root', usage('thread', 160, 20, 90))
        self.assertEqual(budget.finish_product('completed')['metered_tokens'], 70)
        self.assertEqual(budget.audit()['history_metered_tokens'], 225)

    def test_attempts_count_before_failure_and_limit_resets_only_for_new_product(self):
        budget = self.budget()
        budget.begin_product('C0', call_limit=2)
        budget.attempt_call('bad-arguments', channel='broker')
        budget.attempt_call('helper-submit', channel='helper')
        with self.assertRaises(BudgetExceeded):
            budget.attempt_call('third', channel='broker')
        result = budget.finish_product('incomplete')
        self.assertEqual(result['attempted_calls'], 3)
        self.assertEqual(result['admitted_calls'], 2)
        self.assertEqual(result['resource_status'], 'RESOURCE_EXHAUSTED')
        with self.assertRaises(BudgetIntegrityError):
            budget.begin_product('C0')
        budget.begin_product('C1', call_limit=2)
        budget.attempt_call('fourth', channel='broker')
        self.assertEqual(budget.finish_product('completed')['admitted_calls'], 1)

    def test_counter_regression_and_missing_usage_fail_closed_and_are_retained(self):
        budget = self.budget()
        budget.begin_product('C0')
        budget.before_model_request('root', 'turn0')
        budget.record_usage('root', usage('thread', 100, 10))
        with self.assertRaises(BudgetIntegrityError):
            budget.record_usage('root', usage('thread', 99, 11))
        with self.assertRaises(BudgetIntegrityError):
            budget.before_model_request('root', 'turn1')
        result = budget.finish_product('failed')
        self.assertEqual(result['metering_status'], 'INVALID')
        self.assertEqual(len(result['metering_errors']), 1)
        budget.begin_product('C1')
        budget.before_model_request('new-root', 'turn2')
        result = budget.finish_product('interrupted')
        self.assertEqual(result['metering_status'], 'MISSING')

    def test_observed_token_overrun_retained_and_further_work_denied(self):
        budget = self.budget()
        budget.begin_product('C0', token_limit=100)
        budget.before_model_request('root', 'turn0')
        budget.record_usage('root', usage('thread', 98, 10))
        with self.assertRaises(BudgetExceeded):
            budget.before_model_request('root', 'turn1')
        result = budget.finish_product('interrupted')
        self.assertEqual(result['metered_tokens'], 108)
        self.assertEqual(result['token_overrun'], 8)
        self.assertEqual(result['token_enforcement'], 'PROVIDER_EVENT_BOUNDARY')

    def test_interrupted_turn_is_partial_even_after_some_valid_usage(self):
        budget = self.budget()
        budget.begin_product('C0')
        budget.before_model_request('root', 'turn0')
        budget.record_usage('root', usage('thread', 100, 10))
        self.assertEqual(budget.finish_product('interrupted')['metering_status'], 'PARTIAL')
        budget.begin_product('C1')
        budget.before_model_request('root', 'turn1')
        budget.record_usage('root', usage('thread', 160, 20))
        budget.complete_model_request('turn1')
        self.assertEqual(budget.finish_product('completed')['metering_status'], 'COMPLETE')

    def test_observed_call_limit_denial_stops_further_generation(self):
        budget = self.budget()
        budget.begin_product('C0', call_limit=1)
        budget.attempt_call('first', channel='broker')
        with self.assertRaises(BudgetExceeded):
            budget.attempt_call('denied', channel='broker')
        with self.assertRaises(BudgetExceeded):
            budget.check()

    def test_malformed_totals_fail_closed_and_late_usage_has_no_new_product(self):
        budget = self.budget()
        budget.begin_product('C0')
        event = usage('thread', 100, 10)
        event['tokenUsage']['total']['totalTokens'] = 150
        with self.assertRaises(BudgetIntegrityError):
            budget.record_usage('root', event)
        self.assertEqual(budget.finish_product('failed')['metering_status'], 'INVALID')
        with self.assertRaises(BudgetIntegrityError):
            budget.record_usage('root', usage('thread', 200, 20))

    def test_ledger_truncation_and_changed_limits_cannot_reset_accounting(self):
        budget = self.budget()
        budget.begin_product('C0')
        budget.attempt_call('one', channel='broker')
        with self.assertRaises(BudgetIntegrityError):
            self.budget(storage_limit=2000000)
        with closing(sqlite3.connect(budget.path)) as db, db:
            db.execute('DROP TRIGGER immutable_events_DELETE')
            db.execute('DELETE FROM events WHERE seq=(SELECT MAX(seq) FROM events)')
        with self.assertRaises(BudgetIntegrityError):
            self.budget()

    def test_duplicate_call_id_and_unfinished_product_cannot_get_extra_work(self):
        budget = self.budget()
        budget.begin_product('C0')
        budget.attempt_call('one', channel='broker')
        with self.assertRaises(BudgetIntegrityError):
            budget.attempt_call('one', channel='broker')
        with self.assertRaises(BudgetIntegrityError):
            budget.begin_product('C1')
        self.assertEqual(budget.finish_product('failed')['admitted_calls'], 1)

    def test_history_storage_exhaustion_persists_across_products(self):
        budget = self.budget(storage_limit=100000)
        budget.begin_product('C0')
        (self.root / 'large-capture.bin').write_bytes(b'x' * 100001)
        with self.assertRaises(BudgetExceeded):
            budget.observe_storage()
        result = budget.finish_product('incomplete')
        self.assertGreater(result['history_storage_bytes'], 100000)
        budget.begin_product('C1')
        with self.assertRaises(BudgetExceeded):
            budget.attempt_call('one', channel='broker')

    def test_broker_per_product_budget_replaces_history_cap_and_retains_failed_calls(self):
        budget = self.budget()
        broker = WorldBroker(self.root / 'control', development_sources(), arm='control', max_calls=2, budget=budget)
        for checkpoint in (0, 1):
            budget.begin_product('C' + str(checkpoint), call_limit=2)
            self.assertTrue(broker.release(checkpoint)['ok'])
            self.assertFalse(broker.dispatch('unknown', {})['ok'])
            self.assertTrue(broker.dispatch('read', {'source_id': 'development-initial'})['ok'])
            self.assertFalse(broker.dispatch('list_sources', {})['ok'])
            self.assertEqual(budget.finish_product('completed')['attempted_calls'], 3)
        self.assertEqual(broker.audit()['attempted_calls'], 6)

    def test_broker_alignment_failure_is_still_a_charged_attempt(self):
        budget = self.budget()
        broker = WorldBroker(self.root / 'control', development_sources(), arm='control', budget=budget)
        budget.begin_product('C0')
        broker.release(0)
        original = broker._evidence.audit
        broker._evidence.audit = lambda: dict(original(), checkpoint=99)
        self.assertFalse(broker.dispatch('list_sources', {})['ok'])
        self.assertEqual(budget.finish_product('failed')['attempted_calls'], 1)

    def test_both_arms_preserve_script_and_csv_bytes_across_reopen(self):
        payloads = {'script.js': 'const rows = [{id:"café", active:false}];\nrows.filter(x => !x.active);\n',
                    'table.csv': 'id,active\n"café",false\n'}
        for arm in ('control', 'mc'):
            broker = WorldBroker(self.root / arm, development_sources(), arm=arm,
                extractor=FixtureExtractor() if arm == 'mc' else None)
            broker.release(0)
            for note_id, content in payloads.items():
                self.assertTrue(broker.dispatch('write_note', {'note_id': note_id, 'content': content})['ok'])
            broker = WorldBroker(self.root / arm, development_sources(), arm=arm,
                extractor=FixtureExtractor() if arm == 'mc' else None)
            for note_id, content in payloads.items():
                self.assertEqual(broker.dispatch('read_note', {'note_id': note_id})['result']['content'], content)


if __name__ == '__main__':
    unittest.main()
