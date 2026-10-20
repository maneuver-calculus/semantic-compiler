"""Decision qualification probes using real native histories and disk snapshots."""
from copy import deepcopy
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from mc_mvp import Compiler, History
from mc_mvp.fixtures import atom, context, record, rule
from mc_mvp.history import canonical, digest
from mc_world.decision import DecisionAdapter


class NativeWorld:
    def __init__(self, directory):
        self.path = Path(directory) / 'native.sqlite'
        self.history = History(self.path)
        self.history.append('context', context([
            rule(name, 'query', subject='target', predicate=name)
            for name in ('ready', 'blocked', 'kind')]), record_time=0)
        self.serial = 0
        self.refresh()

    def add(self, predicate, value, *, domain='fixture-order', end=None,
            qualifiers=None, start=0):
        self.serial += 1
        assertion = atom('a' + str(self.serial), 'target', predicate, value,
                         key=self.serial, domain=domain, end=end, start=start)
        assertion['qualifiers'].update(qualifiers or {})
        self.history.append('record', record('r' + str(self.serial), domain,
                                            [assertion]), record_time=self.serial)
        self.refresh()

    def refresh(self, time=10):
        self.history = History(self.path)
        world = Compiler().compile(self.history, evaluation_time=time)
        self.envelope = {'snapshot_id': self.history.save_snapshot(world),
                         'history_id': 'test-native-history', 'world': world}
        return deepcopy(self.envelope)

    def current(self):
        return deepcopy(self.envelope)

    def snapshot(self, snapshot_id):
        return {'snapshot_id': snapshot_id, 'history_id': 'test-native-history',
                'world': History(self.path).replay(snapshot_id)}


def commitment(action='release', status='ready'):
    return {'recommendation_id': 'recommendation', 'action': action,
            'status': status, 'scope': {'target': 'target', 'window': [0, 100]},
            'key_basis_refs': ['source-note']}


def conditions():
    return [{'id': 'ready', 'assessment_id': 'shared:ready', 'equals': True},
            {'id': 'blocked', 'assessment_id': 'shared:blocked', 'equals': True}]


def decision_rule():
    return {'version': 'mc-decision-rule/1',
            'when': {'all': [{'condition': 'ready', 'requires': 'true'},
                             {'condition': 'blocked', 'requires': 'false'}]},
            'then': {'action': 'release', 'status': 'ready'},
            'otherwise': {'action': 'wait', 'status': 'blocked'}}


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.world = NativeWorld(self.temp.name)
        self.directory = Path(self.temp.name) / 'decision'
        self.adapter = self.reopen()

    def reopen(self):
        return DecisionAdapter(self.directory, self.world.current, self.world.snapshot)

    def ready(self):
        self.world.add('ready', True)
        self.world.add('blocked', False)

    def commit(self, action='release', status='ready', checkpoint='one', rule_=None,
               conditions_=None):
        return self.adapter.commit_mc(commitment(action, status),
                                      rule_ or decision_rule(),
                                      conditions_ or conditions(), checkpoint=checkpoint)

    def test_control_has_only_shared_fields_and_no_world_requirement(self):
        control = DecisionAdapter(self.directory)
        result = control.commit_control(commitment(), checkpoint='one')
        self.assertEqual(result['commitment'], commitment())
        self.assertNotIn('extension', result)
        control.publish(result['commitment_id'], 'Ready for the stated scope.', checkpoint='one')
        self.assertEqual([e['kind'] for e in control.events], ['commitment', 'publication'])

    def test_precommit_prose_and_fabricated_extensions_are_retained_failures(self):
        with self.assertRaisesRegex(ValueError, 'commitment'):
            self.adapter.publish('fabricated', 'Proceed.', checkpoint='one')
        forged = dict(commitment(), condition_state_bindings={'ready': True})
        with self.assertRaisesRegex(ValueError, 'shared'):
            self.adapter.commit_control(forged, checkpoint='one')
        self.assertEqual([e['kind'] for e in self.adapter.events], ['failure', 'failure'])

    def test_actual_state_receipts_and_branch_bind_commit_before_prose(self):
        self.ready()
        result = self.commit()
        extension = result['extension']
        binding = extension['condition_state_bindings']['blocked']
        row = self.world.current()['world']['assessments']['shared:blocked']
        self.assertEqual(binding['receipt'], row['receipt'])
        self.assertEqual(binding['value'], [False])
        self.assertEqual(binding['state'], 'false')
        self.assertEqual(binding['evaluation_time'], 10)
        self.assertEqual(binding['history_head'], self.world.current()['world']['history_head'])
        self.assertTrue(extension['rule_evaluation']['satisfied'])
        self.adapter.publish(result['commitment_id'], 'Release within scope.', checkpoint='one')
        self.assertEqual(self.adapter.events[-1]['payload']['commitment_id'], result['commitment_id'])

    def test_incompatible_branch_and_participant_values_are_rejected(self):
        self.ready()
        with self.assertRaisesRegex(ValueError, 'incompatible'):
            self.commit('wait', 'blocked')
        failure = self.adapter.events[-1]['payload']
        self.assertEqual(failure['capture']['rule_evaluations'][0]['rule_evaluation']['result'],
                         {'action': 'release', 'status': 'ready'})
        self.assertEqual(failure['capture']['state_reads'][0]['snapshot_id'],
                         self.world.current()['snapshot_id'])
        forged = conditions()
        forged[0]['value'] = True
        with self.assertRaisesRegex(ValueError, 'condition'):
            self.commit(conditions_=forged)

    def test_false_unknown_contested_and_stale_negative_prerequisites(self):
        for state in ('unknown', 'contested', 'stale', 'false'):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as directory:
                world = NativeWorld(directory)
                world.add('ready', True)
                if state != 'unknown':
                    world.add('blocked', False, end=5 if state == 'stale' else None)
                if state == 'contested':
                    world.add('blocked', True, domain='other-source')
                adapter = DecisionAdapter(Path(directory) / 'decisions', world.current, world.snapshot)
                expected = commitment() if state == 'false' else commitment('wait', 'blocked')
                result = adapter.commit_mc(expected, decision_rule(), conditions(), checkpoint='one')
                self.assertEqual(result['extension']['condition_state_bindings']['blocked']['state'], state)
                self.assertEqual(result['extension']['rule_evaluation']['satisfied'], state == 'false')

    def test_any_and_scalar_equality_and_provisional_support(self):
        self.world.add('kind', 'approved', qualifiers={'validation': 'provisional'})
        cond = [{'id': 'kind', 'assessment_id': 'shared:kind', 'equals': 'approved'},
                {'id': 'ready', 'assessment_id': 'shared:ready', 'equals': True}]
        selected = decision_rule()
        selected['when'] = {'any': [{'condition': 'kind', 'requires': 'true'},
                                    {'condition': 'ready', 'requires': 'true'}]}
        result = self.commit(rule_=selected, conditions_=cond)
        self.assertEqual(result['extension']['condition_state_bindings']['kind']['state'], 'true')
        self.assertEqual(result['extension']['condition_state_bindings']['kind']['dimensions']['validation'], 'provisional')

    def test_satisfied_any_alternative_does_not_invent_independent_blocker(self):
        self.world.add('ready', True)
        self.world.add('blocked', True)
        self.world.add('kind', 'pending')
        selected = decision_rule()
        selected['when'] = {'all': [
            {'any': [{'condition': 'ready', 'requires': 'true'},
                     {'condition': 'kind', 'requires': 'true'}]},
            {'condition': 'blocked', 'requires': 'false'}]}
        cond = conditions() + [{'id': 'kind', 'assessment_id': 'shared:kind', 'equals': 'approved'}]
        result = self.commit('wait', 'blocked', rule_=selected, conditions_=cond)
        self.assertEqual(result['extension']['rule_evaluation']['blockers'], ['blocked'])

    def test_unmodeled_native_value_cannot_satisfy_negative_prerequisite(self):
        self.world.add('ready', True)
        self.world.add('blocked', 'Unknown')
        result = self.commit('wait', 'blocked')
        self.assertEqual(result['extension']['condition_state_bindings']['blocked']['state'], 'unknown')

    def test_unreported_trust_provisional_support_preserves_qualifiers(self):
        self.world.add('ready', True, qualifiers={'trust': 'unreported', 'validation': 'provisional'})
        self.world.add('blocked', False, qualifiers={'trust': 'unreported', 'validation': 'provisional'})
        result = self.commit()
        binding = result['extension']['condition_state_bindings']['ready']
        self.assertEqual(binding['state'], 'true')
        self.assertEqual(binding['dimensions']['trust'], 'unreported')
        self.assertEqual(binding['dimensions']['validation'], 'provisional')
        self.world.add('ready', True, qualifiers={'trust': 'untrusted', 'validation': 'provisional'})
        result = self.adapter.reassess('recommendation', checkpoint='two')
        self.assertEqual(result['extension']['condition_state_bindings']['ready']['state'], 'unknown')

    def test_rule_change_reassesses_old_dependencies_and_records_amendment(self):
        self.ready()
        first = self.commit()
        self.world.add('blocked', True)
        self.adapter.reassess('recommendation', checkpoint='two')
        new_rule = decision_rule()
        new_rule['when'] = {'condition': 'ready', 'requires': 'true'}
        second = self.commit(rule_=new_rule, conditions_=conditions()[:1], checkpoint='two')
        self.assertTrue(second['amendment']['rule_changed'])
        self.assertTrue(second['amendment']['decisive_conditions_changed'])
        self.assertEqual(second['amendment']['inherited_result']['action'], 'wait')
        self.assertEqual(second['amendment']['replacement_result']['action'], 'release')
        self.assertEqual(self.adapter.events[0]['payload']['extension'], first['extension'])

    def test_replacement_requires_old_rule_reassessment_and_preserves_blocker(self):
        self.world.add('ready', False)
        self.world.add('blocked', True)
        first = self.commit('wait', 'blocked')
        self.world.add('ready', True)
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.commit('wait', 'blocked', checkpoint='two')
        result = self.adapter.reassess('recommendation', checkpoint='two')
        self.assertEqual(result['changed_conditions'], ['ready'])
        self.assertEqual(result['unchanged_blockers'], ['blocked'])
        self.assertFalse(result['extension']['rule_evaluation']['satisfied'])
        second = self.commit('wait', 'blocked', checkpoint='two')
        self.assertEqual(second['supersedes'], first['commitment_id'])
        self.assertEqual(second['amendment']['reassessment_id'], result['reassessment_id'])
        self.assertEqual(self.adapter.events[0]['payload'], first)

    def test_restart_inherited_rule_before_publish_and_decisive_change(self):
        self.ready()
        first = self.commit()
        self.world.add('blocked', True)
        self.adapter = self.reopen()
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.adapter.publish(first['commitment_id'], 'Release.', checkpoint='two')
        result = self.adapter.reassess('recommendation', checkpoint='two')
        self.assertEqual(result['changed_conditions'], ['blocked'])
        self.assertFalse(result['extension']['rule_evaluation']['satisfied'])
        with self.assertRaisesRegex(ValueError, 'replacement'):
            self.adapter.publish(first['commitment_id'], 'Release.', checkpoint='two')
        second = self.commit('wait', 'blocked', checkpoint='two')
        self.adapter.publish(second['commitment_id'], 'Wait.', checkpoint='two')
        with self.assertRaisesRegex(ValueError, 'superseded'):
            self.adapter.publish(first['commitment_id'], 'Release.', checkpoint='two')

    def test_noop_reassessment_stable_and_stale_reassessment_rejected(self):
        self.ready()
        first = self.commit()
        noop = self.adapter.reassess('recommendation', checkpoint='two')
        self.assertEqual(noop['changed_conditions'], [])
        self.assertTrue(noop['extension']['rule_evaluation']['satisfied'])
        self.adapter.publish(first['commitment_id'], 'Release.', checkpoint='two')
        self.world.refresh(time=11)
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.adapter.publish(first['commitment_id'], 'Release.', checkpoint='two')

    def test_missing_receipt_and_stale_snapshot_are_rejected(self):
        self.ready()
        old = self.world.current()
        self.world.add('blocked', True)
        bad = self.world.current()
        bad['snapshot_id'] = old['snapshot_id']
        adapter = DecisionAdapter(self.directory, lambda: bad, self.world.snapshot)
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            adapter.commit_mc(commitment(), decision_rule(), conditions(), checkpoint='one')
        bad = self.world.current()
        del bad['world']['assessments']['shared:ready']['receipt']
        bad['world']['semantic_digest'] = digest({k: v for k, v in bad['world'].items()
                                                if k not in ('semantic_digest', 'execution_stats')})
        bad['snapshot_id'] = digest({k: v for k, v in bad['world'].items() if k != 'execution_stats'})
        adapter = DecisionAdapter(self.directory, lambda: bad, lambda _: bad)
        with self.assertRaisesRegex(ValueError, 'receipt'):
            adapter.commit_mc(commitment(), decision_rule(), conditions(), checkpoint='one')

    def test_live_refresh_after_reassessment_cannot_replace_using_old_binding(self):
        self.ready()
        self.commit()
        self.adapter.reassess('recommendation', checkpoint='two')
        self.world.add('blocked', True)
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.commit('wait', 'blocked', checkpoint='two')

    def test_new_recommendation_id_cannot_skip_inherited_rule_reassessment(self):
        self.ready()
        self.commit()
        independent = dict(commitment(), recommendation_id='independent')
        self.adapter.commit_mc(independent, decision_rule(), conditions(), checkpoint='one')
        self.world.add('blocked', True)
        renamed = dict(commitment(), recommendation_id='renamed')
        replacement_rule = decision_rule()
        replacement_rule['when'] = {'condition': 'ready', 'requires': 'true'}
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.adapter.commit_mc(renamed, replacement_rule, conditions()[:1], checkpoint='two')
        self.adapter.reassess('recommendation', checkpoint='two')
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.adapter.commit_mc(renamed, replacement_rule, conditions()[:1], checkpoint='two')
        self.adapter.reassess('independent', checkpoint='two')
        result = self.adapter.commit_mc(renamed, replacement_rule, conditions()[:1], checkpoint='two')
        self.assertEqual(len(result['inherited_reassessments']), 2)

    def test_trusted_reader_oserror_is_preserved_as_failed_attempt(self):
        def unavailable():
            raise OSError('persisted source temporarily unreadable')
        adapter = DecisionAdapter(self.directory, unavailable, self.world.snapshot)
        with self.assertRaisesRegex(ValueError, 'temporarily unreadable'):
            adapter.commit_mc(commitment(), decision_rule(), conditions(), checkpoint='one')
        self.assertEqual(adapter.events[-1]['kind'], 'failure')
        self.assertEqual(adapter.events[-1]['payload']['attempt']['commitment'], commitment())

    def test_restart_verifies_archived_snapshots_and_preserves_failed_prose(self):
        self.ready()
        first = self.commit()
        archived = first['extension']['state_snapshot']['snapshot_id']
        self.world.add('blocked', True)
        original_reader = self.world.snapshot

        def broken_reader(snapshot_id):
            if snapshot_id == archived:
                raise ValueError('archived snapshot unavailable')
            return original_reader(snapshot_id)

        with self.assertRaisesRegex(ValueError, 'archived snapshot'):
            DecisionAdapter(self.directory, self.world.current, broken_reader)
        with self.assertRaisesRegex(ValueError, 'reassess'):
            self.adapter.publish(first['commitment_id'], 'Failed attempt remains captured.', checkpoint='two')
        failure = self.adapter.events[-1]['payload']
        self.assertEqual(failure['attempt']['prose'], 'Failed attempt remains captured.')
        self.assertEqual(failure['capture']['state_reads'][0]['snapshot_id'], self.world.current()['snapshot_id'])

    def test_ledger_sql_guards_and_hash_tamper_detection(self):
        self.adapter.commit_control(commitment(), checkpoint='one')
        with closing(sqlite3.connect(self.directory / 'decisions.sqlite3')) as db, db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE events SET payload='{}'")
            db.execute('DROP TRIGGER immutable_events_UPDATE')
            event = json.loads(db.execute('SELECT payload FROM events').fetchone()[0])
            event['payload']['commitment']['action'] = 'tampered'
            db.execute('UPDATE events SET payload=?', (canonical(event),))
        with self.assertRaisesRegex(ValueError, 'integrity'):
            self.reopen()

    def test_declared_conditions_and_rule_bounds_fail_closed(self):
        self.ready()
        malformed = decision_rule()
        malformed['when'] = {'any': []}
        with self.assertRaisesRegex(ValueError, 'rule'):
            self.commit(rule_=malformed)
        unbound = conditions() + [{'id': 'unused', 'assessment_id': 'shared:kind', 'equals': 'unused'}]
        with self.assertRaisesRegex(ValueError, 'condition'):
            self.commit(conditions_=unbound)
        with self.assertRaisesRegex(ValueError, 'world'):
            DecisionAdapter(self.directory).commit_mc(commitment(), decision_rule(), conditions(), checkpoint='one')


if __name__ == '__main__':
    unittest.main()
