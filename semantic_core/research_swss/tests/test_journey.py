"""Behavioral acceptance tests for the connected research journey."""
import tempfile
import unittest
from copy import deepcopy
from unittest.mock import patch

from research_swss.contracts import record
from research_swss.store import ResearchStore
from research_swss.integration import integrate, ScriptedProvider
from research_swss.split import split_model, undo_split, save_author_text
from research_swss.scenes import save_scene, project_scene


def seed(store):
    records = []
    for key, text in [('a', 'A shared identity requires the same process.'),
                      ('b', 'Two similar labels need not denote the same process.')]:
        source = record('source', 'source:' + key, {'text': text,
                        'blob': store.put_blob(text.encode()), 'origin': 'synthetic:' + key,
                        'inspected_extent': 'complete synthetic fixture'})
        assertion = record('assertion', key, {'text': text, 'role': 'source_statement',
                           'status': 'candidate', 'source_id': source['id'],
                           'anchor': {'start': 0, 'end': len(text)}}, refs=[source['revision']])
        records.extend([source, assertion])
    store.commit('seed', records, expected_head=store.head)
    return records[1], records[3]


class JourneyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ResearchStore(self.tmp.name)
        self.a, self.b = seed(self.store)

    def integrated(self):
        return integrate(self.store, 'identity', ['a', 'b'], provider=ScriptedProvider(),
                         operation_id='integrate', question='When is a witness shared?')

    def test_stored_generation_replays_exactly_without_provider(self):
        result = self.integrated()
        self.assertEqual(result['status'], 'accepted')
        model = self.store.get('identity')
        self.assertTrue(model['data']['spans'])
        reopened = ResearchStore(self.tmp.name)
        self.assertEqual(reopened.get('identity'), model)
        self.assertEqual(self.store.get('a'), self.a)
        self.assertTrue(all(s['status'] == 'candidate' for s in model['data']['spans']))

    def test_generated_protected_status_cannot_be_accepted(self):
        class BadProvider(ScriptedProvider):
            def generate(self, payload):
                output = super().generate(payload)
                output['spans'][0]['status'] = 'approved_definition'
                return output
        result = integrate(self.store, 'identity', ['a'], provider=BadProvider(),
                           operation_id='bad', question='What is identity?')
        self.assertEqual(result['status'], 'rejected')
        with self.assertRaises(KeyError):
            self.store.get('identity')
        self.assertTrue(self.store.list_records('generation'))

    def test_generation_retry_uses_saved_output(self):
        self.integrated()
        class NoCall(ScriptedProvider):
            def generate(self, payload):
                raise AssertionError('must replay the persisted artifact')
        retry = integrate(self.store, 'identity', ['a', 'b'], provider=NoCall(),
                          operation_id='integrate', question='When is a witness shared?')
        self.assertEqual(retry['status'], 'accepted')
        self.assertEqual(len(self.store.list_records('model', latest=False)), 1)

    def test_interrupted_generation_reuses_original_evidence_after_source_meaning_changes(self):
        with patch('research_swss.integration._validate_output', side_effect=RuntimeError('interrupted after generated checkpoint')):
            with self.assertRaises(RuntimeError): self.integrated()
        changed = record('assertion', 'a', dict(self.a['data'], text='Later meaning'),
                         parents=[self.a['revision']], refs=self.a['refs'])
        self.store.commit('later-meaning', [changed], expected_head=self.store.head)
        class NoCall(ScriptedProvider):
            def generate(self, payload): raise AssertionError('must recover original generated output')
        result = integrate(self.store, 'identity', ['a', 'b'], provider=NoCall(), operation_id='integrate',
                           question='When is a witness shared?')
        self.assertEqual(result['status'], 'accepted')
        self.assertIn(self.a['revision'], self.store.get('identity')['refs'])
        self.assertNotIn(changed['revision'], self.store.get('identity')['refs'])

    def test_split_preserves_parent_attachments_and_later_author_text(self):
        self.integrated()
        before = self.store.get('identity')
        notes = [record('attachment', 'note:' + kind, {'target_kind': kind,
                        'target': target, 'text': kind + ' note'}, refs=[before['revision'], self.a['revision']])
                 for kind, target in [('member', 'a'), ('composite', before['revision']),
                                      ('unresolved', before['revision'])]]
        self.store.commit('notes', notes, expected_head=self.store.head)
        save_author_text(self.store, 'paragraph', 'My exact paragraph.\nSecond line.', operation_id='author')
        result = split_model(self.store, 'identity', ['a'], reason='Keep these meanings separate',
                             operation_id='split', expected_revision=before['revision'])
        self.assertEqual(result['status'], 'accepted')
        self.assertEqual(self.store.get('a'), self.a)
        self.assertEqual(self.store.get('paragraph')['data']['text'], 'My exact paragraph.\nSecond line.')
        self.assertEqual(len(self.store.list_records('attachment')), 3)
        self.assertTrue(self.store.get('identity')['data']['spans'])
        self.assertEqual(len(self.store.list_records('preference')), 1)
        self.assertEqual(self.store.get('identity', revision=before['revision']), before)

    def test_undo_is_operation_specific_and_keeps_later_work(self):
        self.integrated()
        before = self.store.get('identity')
        split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split',
                    expected_revision=before['revision'])
        save_author_text(self.store, 'later', 'Written after split', operation_id='later')
        result = undo_split(self.store, 'split', operation_id='undo')
        self.assertEqual(result['status'], 'accepted')
        self.assertEqual(self.store.get('later')['data']['text'], 'Written after split')
        self.assertEqual(self.store.get('identity')['data']['members'], before['data']['members'])

    def test_correction_prevents_silent_regrouping(self):
        self.integrated()
        split_model(self.store, 'identity', ['a'], reason='Different witness scope',
                    operation_id='split', expected_revision=self.store.get('identity')['revision'])
        integrate(self.store, 'identity', ['a', 'b'], provider=ScriptedProvider(),
                  operation_id='again', question='When is a witness shared?')
        model = self.store.get('identity')
        self.assertTrue(model['data']['groups'])
        self.assertTrue(any('Different witness scope' in x['text'] for x in model['data']['distinctions']))

    def test_pinned_scene_survives_new_revision_and_restart(self):
        self.integrated()
        old = self.store.get('identity')
        save_scene(self.store, 'identity', operation_id='scene', selected='a', next_start='Inspect scope')
        integrate(self.store, 'identity', ['a', 'b'], provider=ScriptedProvider(),
                  operation_id='update', question='Which scope matters?')
        view = project_scene(ResearchStore(self.tmp.name))
        self.assertEqual(view['model']['revision'], old['revision'])
        self.assertTrue(view['freshness']['changed'])
        self.assertEqual(view['scene']['data']['next_start'], 'Inspect scope')

    def test_split_does_not_adopt_newer_member_revision(self):
        self.integrated()
        original = self.store.get('identity')
        data = deepcopy(self.a['data'])
        data['text'] = 'LATEST DIFFERENT SOURCE MEANING'
        newer = record('assertion', 'a', data, parents=[self.a['revision']], refs=self.a['refs'])
        self.assertEqual(self.store.commit('amend', [newer], expected_head=self.store.head)['status'], 'accepted')
        result = split_model(self.store, 'identity', ['a'], reason='Separate', operation_id='split',
                             expected_revision=original['revision'])
        self.assertEqual(result['status'], 'accepted')
        branch = self.store.get(result['metadata']['branch_id'])
        self.assertIn(self.a['revision'], branch['refs'])
        self.assertNotIn(newer['revision'], branch['refs'])
        self.assertNotIn('LATEST DIFFERENT', str(branch))

    def test_semantic_retries_reuse_exact_receipts_and_reject_changed_requests(self):
        self.integrated()
        expected = self.store.get('identity')['revision']
        original = split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split', expected_revision=expected)
        save_author_text(self.store, 'later', 'Later work', operation_id='later')
        self.assertEqual(split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split',
                                    expected_revision=expected), original)
        with self.assertRaises(ValueError):
            split_model(self.store, 'identity', ['b'], reason='Scope', operation_id='split', expected_revision=expected)
        authored = save_author_text(self.store, 'paragraph', 'Exact paragraph', operation_id='author')
        self.assertEqual(save_author_text(self.store, 'paragraph', 'Exact paragraph', operation_id='author'), authored)
        undone = undo_split(self.store, 'split', operation_id='undo')
        self.assertEqual(undo_split(self.store, 'split', operation_id='undo'), undone)
        self.assertEqual(self.store.get('later')['data']['text'], 'Later work')

    def test_split_routes_notes_from_older_account_revisions(self):
        self.integrated()
        old = self.store.get('identity')
        note = record('attachment', 'old-note', {'target_kind': 'composite', 'target': old['revision'],
                       'text': 'Pinned composite note'}, refs=[old['revision']])
        self.store.commit('note', [note], expected_head=self.store.head)
        integrate(self.store, 'identity', ['a', 'b'], provider=ScriptedProvider(), operation_id='new',
                  question='When is a witness shared?')
        result = split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split',
                             expected_revision=self.store.get('identity')['revision'])
        self.assertEqual(result['metadata']['routing'][0]['target'], old['revision'])
        self.assertEqual(result['metadata']['routing'][0]['placement'], 'original_revision')

    def test_near_duplicate_cannot_bypass_saved_separation_with_fresh_id(self):
        self.integrated()
        split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split',
                    expected_revision=self.store.get('identity')['revision'])
        before = self.store.get('identity')
        data = deepcopy(self.a['data'])
        data['text'] = 'A shared identity requires the same process!'
        duplicate = record('assertion', 'fresh-alias', data, refs=self.a['refs'])
        self.store.commit('duplicate', [duplicate], expected_head=self.store.head)
        result = integrate(self.store, 'identity', ['a', 'b', 'fresh-alias'], provider=ScriptedProvider(),
                           operation_id='regroup', question='When is a witness shared?')
        self.assertEqual(result['status'], 'needs_review')
        self.assertEqual(self.store.get('identity'), before)
        self.assertTrue(self.store.get('generation:regroup'))

    def test_revocation_removes_cached_account_before_projection(self):
        self.integrated()
        save_scene(self.store, 'identity', operation_id='scene')
        denied = record('policy', 'revoke', {'target': 'source:a', 'denied': ['owner']})
        self.store.commit('revoke', [denied], expected_head=self.store.head)
        view = project_scene(self.store)
        self.assertNotIn('same process', str(view))
        self.assertNotIn('source:a', str(view))

    def test_historical_release_guard_preserves_manifest_after_later_work(self):
        self.integrated()
        original = self.store.get('identity')
        release = record('release', 'historical-release-fixture', {'purpose': 'seeded historical guard only',
                         'profile': 'research-swss-app/0.1-m1', 'manifest': {'output_hash': 'fixture-output-hash'}},
                         refs=[original['revision']])
        self.assertEqual(self.store.commit('seed-release', [release], expected_head=self.store.head)['status'], 'accepted')
        split_model(self.store, 'identity', ['a'], reason='Scope', operation_id='split',
                    expected_revision=original['revision'])
        changed = record('release', release['id'], dict(release['data'], manifest={'output_hash': 'changed'}),
                         parents=[release['revision']], refs=release['refs'])
        self.assertEqual(self.store.commit('rewrite-release', [changed], expected_head=self.store.head)['status'], 'rejected')
        self.assertEqual(self.store.get(release['id']), release)


if __name__ == '__main__':
    unittest.main()
