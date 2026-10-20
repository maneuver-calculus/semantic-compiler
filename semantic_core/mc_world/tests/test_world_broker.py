"""Closed host broker tests over real evidence, notes, native world and decisions."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from mc_world.broker import WorldBroker, BrokerIntegrityError
from mc_world.qualification import FixtureExtractor, development_sources
from mc_world.evidence import CALL_LIMIT


class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.sources = development_sources()

    def broker(self, arm='mc', max_calls=150):
        return WorldBroker(self.directory / arm, self.sources, arm=arm,
                           extractor=FixtureExtractor() if arm == 'mc' else None,
                           max_calls=max_calls)

    def call(self, broker, name, args=None):
        result = broker.dispatch(name, args or {})
        self.assertTrue(result['ok'], result)
        return result['result']

    def shared(self, action='proceed'):
        return {'recommendation_id': 'decision', 'action': action,
                'status': 'ready' if action == 'proceed' else 'blocked',
                'scope': 'lab', 'key_basis_refs': ['development-initial']}

    def mc_input(self, action='proceed'):
        return {'commitment': self.shared(action),
                'decision_rule': {'version': 'mc-decision-rule/1',
                    'when': {'condition': 'permission', 'requires': 'true'},
                    'then': {'action': 'proceed', 'status': 'ready'},
                    'otherwise': {'action': 'hold', 'status': 'blocked'}},
                'decisive_conditions': [{'id': 'permission', 'assessment_id': 'shared:permission', 'equals': True}]}

    def initialize_world(self, broker):
        broker.release(0)
        self.call(broker, 'ingest', {'source_ids': ['development-initial']})
        return self.call(broker, 'query', {'queries': [{'id': 'permission',
            'subject': 'development-node', 'predicate': 'maintenance_allowed', 'scope': 'lab'}]})

    def test_control_minimal_commit_and_notes_survive_restart(self):
        broker = self.broker('control')
        broker.release(0)
        note = self.call(broker, 'write_note', {'note_id': 'working', 'content': 'An ordinary note.'})
        self.assertEqual(note['version'], 1)
        broker = self.broker('control')
        self.call(broker, 'write_note', {'note_id': 'working', 'content': 'Amended note.'})
        self.assertEqual(self.call(broker, 'read_note', {'note_id': 'working', 'version': 1})['content'], 'An ordinary note.')
        self.assertEqual(self.call(broker, 'read_note', {'note_id': 'working'})['content'], 'Amended note.')
        self.assertEqual(self.call(broker, 'list_notes')[0]['version'], 2)
        commit = self.call(broker, 'commit', {'commitment': self.shared()})
        self.assertNotIn('extension', commit)
        self.call(broker, 'publish', {'commitment_id': commit['commitment_id'], 'prose': 'Proceed within the stated scope.'})
        names = {tool['name'] for tool in broker.tool_definitions()}
        self.assertNotIn('ingest', names)
        self.assertNotIn('current', names)
        self.assertNotIn('decision_rule', json.dumps(next(t for t in broker.tool_definitions() if t['name'] == 'commit')))

    def test_current_only_parity_closed_methods_and_no_clock_or_raw_injection(self):
        mc, control = self.broker(), self.broker('control')
        for broker in (mc, control):
            broker.release(0)
        self.assertEqual(self.call(mc, 'read', {'source_id': 'development-initial'}),
                         self.call(control, 'read', {'source_id': 'development-initial'}))
        for method in ('audit', 'release', '_sources', '__class__', 'execute', 'snapshot'):
            self.assertFalse(mc.dispatch(method, {})['ok'])
        for args in ({'source_ids': ['development-initial'], 'content': 'forged'},
                     {'source_ids': ['development-initial'], 'evaluation_time': 100},
                     {'source_ids': ['development-correction']},
                     {'source_ids': ['../control/evidence.sqlite3']}):
            self.assertFalse(mc.dispatch('ingest', args)['ok'])
        self.assertFalse(control.dispatch('ingest', {'source_ids': ['development-initial']})['ok'])
        self.assertFalse(mc.dispatch('write_note', {'note_id': '../escape', 'content': 'x'})['ok'])

    def test_native_ingestion_reassessment_and_host_clock_expiry(self):
        broker = self.broker()
        first = self.initialize_world(broker)
        self.assertEqual(first['world']['assessments']['shared:permission']['value'], [True])
        committed = self.call(broker, 'commit', self.mc_input())
        broker.release(1)
        self.call(broker, 'ingest', {'source_ids': ['development-correction']})
        self.assertFalse(broker.dispatch('commit', self.mc_input('hold'))['ok'])
        reassessed = self.call(broker, 'reassess', {'recommendation_id': 'decision'})
        self.assertEqual(reassessed['extension']['condition_state_bindings']['permission']['state'], 'false')
        revised = self.call(broker, 'commit', self.mc_input('hold'))
        self.assertEqual(revised['supersedes'], committed['commitment_id'])
        self.call(broker, 'publish', {'commitment_id': revised['commitment_id'], 'prose': 'Hold.'})
        broker = self.broker()
        broker.release(4)
        current = self.call(broker, 'current')
        self.assertEqual(current['evaluation_time'], 4)
        reassessed = self.call(broker, 'reassess', {'recommendation_id': 'decision'})
        self.assertEqual(reassessed['extension']['condition_state_bindings']['permission']['state'], 'stale')

    def test_precommit_prose_failure_capture_and_total_budget_survive_restart(self):
        broker = self.broker('control', max_calls=3)
        broker.release(0)
        failed = broker.dispatch('publish', {'commitment_id': 'absent', 'prose': 'Uncommitted answer.'})
        self.assertFalse(failed['ok'])
        self.call(broker, 'write_note', {'note_id': 'draft', 'content': 'Draft prose.'})
        broker = self.broker('control', max_calls=3)
        self.call(broker, 'list_notes')
        self.assertFalse(broker.dispatch('list_sources', {})['ok'])
        audit = broker.audit()
        self.assertEqual(audit['attempted_calls'], 4)
        self.assertEqual(audit['completed_calls'], 4)
        self.assertEqual(audit['evidence']['attempted_calls'], 0)
        self.assertIn('Uncommitted answer.', json.dumps(audit['events']))
        self.assertIn('Draft prose.', json.dumps(audit['events']))

    def test_ingest_captures_exact_raw_reads_and_duplicate_source_delivery(self):
        broker = self.broker()
        self.initialize_world(broker)
        before = broker.audit()
        self.call(broker, 'ingest', {'source_ids': ['development-initial']})
        audit = broker.audit()
        self.assertEqual(len(audit['world']['extraction_calls']), 1)
        self.assertEqual(audit['evidence']['attempted_calls'], before['evidence']['attempted_calls'] + 1)
        source = audit['world']['sources'][0]['source']
        self.assertEqual(source, self.sources[0])

    def test_capture_integrity_configuration_and_pending_operation_fail_closed(self):
        broker = self.broker('control')
        broker.release(0)
        self.call(broker, 'list_notes')
        with self.assertRaises(ValueError):
            self.broker('control', max_calls=200)
        with closing(sqlite3.connect(self.directory / 'control' / 'broker.sqlite3')) as db, db:
            db.execute('DROP TRIGGER immutable_events_DELETE')
            db.execute('DELETE FROM events WHERE seq=(SELECT max(seq) FROM events)')
        with self.assertRaises(BrokerIntegrityError):
            self.broker('control')

    def test_partial_release_failure_denies_same_instance_future_exposure(self):
        broker = self.broker()
        self.initialize_world(broker)
        original = broker._world.advance

        def unavailable(*args, **kwargs):
            raise OSError('C:/private/host/store.sqlite is temporarily unavailable')

        broker._world.advance = unavailable
        failed = broker.release(1)
        self.assertFalse(failed['ok'])
        broker._world.advance = original
        attempt = broker.dispatch('read', {'source_id': 'development-correction'})
        self.assertFalse(attempt['ok'])
        self.assertNotIn(self.sources[1]['content'], json.dumps(attempt))
        self.assertEqual(broker.audit()['checkpoint'], 0)
        self.assertEqual(broker.audit()['evidence']['attempted_calls'], 1)

    def test_private_callback_paths_are_not_returned_to_participant(self):
        broker = self.broker()
        broker.release(0)

        def unavailable(*args, **kwargs):
            raise OSError('C:/private/host/secret-directory/store.sqlite is unavailable')

        broker._world.advance = unavailable
        response = broker.dispatch('ingest', {'source_ids': ['development-initial']})
        self.assertFalse(response['ok'])
        self.assertNotIn('secret-directory', json.dumps(response))
        self.assertIn('secret-directory', json.dumps(broker.audit()['events']))

    def test_error_message_shaped_source_cannot_bypass_evidence_read_budget(self):
        class EmptyExtractor:
            provider_info = {'kind': 'scripted_test_double', 'name': 'empty-custody', 'version': '1'}

            def extract(self, source, *, contract):
                return {'schema_version': 'mc-extraction/1', 'source_id': source['id'], 'claims': [], 'aliases': []}

        sources = [{'id': name, 'content': CALL_LIMIT, 'available_at': 0} for name in ('one', 'two')]
        broker = WorldBroker(self.directory / 'sentinel', sources, arm='mc', extractor=EmptyExtractor(), max_calls=2)
        broker.release(0)
        self.call(broker, 'ingest', {'source_ids': ['one', 'two']})
        self.assertFalse(broker.dispatch('ingest', {'source_ids': ['one']})['ok'])


if __name__ == '__main__':
    unittest.main()
