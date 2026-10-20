"""Local browser authority tests. No provider/network outside loopback."""
import http.client
import json
import tempfile
import threading
import unittest

from research_swss.contracts import record
from research_swss.integration import integrate, ScriptedProvider
from research_swss.server import create_server
from research_swss.server import refresh_into_account
from research_swss.store import ResearchStore


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ResearchStore(self.tmp.name)
        records = []
        for name in ('a', 'b'):
            text = '<script>window.evil=1</script> ' + name
            source = record('source', 'source:' + name, {'text': text,
                'blob': self.store.put_blob(text.encode()), 'origin': 'fixture:' + name,
                'inspected_extent': 'synthetic fixture'})
            assertion = record('assertion', name, {'text': text, 'role': 'source_statement',
                'status': 'candidate', 'source_id': source['id'], 'anchor': {'start': 0, 'end': len(text)}}, refs=[source['revision']])
            records.extend([source, assertion])
        self.store.commit('seed', records, expected_head=self.store.head)
        integrate(self.store, 'model', ['a', 'b'], provider=ScriptedProvider(), operation_id='initial', question='Which scope?')
        self.server = create_server(self.store, port=0, provider=ScriptedProvider())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method='GET', path='/api/state', data=None, **overrides):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        headers = {'X-SWSS-Capability': self.server.capability, 'Origin': self.server.origin}
        headers.update(overrides)
        body = json.dumps(data).encode() if data is not None else None
        if body is not None: headers['Content-Type'] = 'application/json'
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        result = response.status, dict(response.getheaders()), payload
        connection.close()
        return result

    def command(self, command, **data):
        status, _, body = self.request('POST', '/api/command', {'command': command, **data})
        return status, json.loads(body)

    def test_capability_origin_and_exact_host_required(self):
        self.assertEqual(self.request(**{'X-SWSS-Capability': ''})[0], 403)
        self.assertEqual(self.request(Origin='https://evil.invalid')[0], 403)
        self.assertEqual(self.request(Host='evil.invalid')[0], 403)
        self.assertEqual(self.request('POST', '/api/command', {'command': 'author', 'text': 'bad'}, Origin='')[0], 403)
        self.assertEqual(self.request('OPTIONS')[0], 405)

    def test_static_csp_no_capability_and_source_inert(self):
        status, headers, raw = self.request(path='/')
        self.assertEqual(status, 200)
        self.assertIn("default-src 'self'", headers['Content-Security-Policy'])
        self.assertNotIn(self.server.capability.encode(), raw)
        status, _, raw = self.request(path='/api/inspect?id=a')
        self.assertEqual(status, 200)
        self.assertIn('<script>window.evil=1</script>', json.loads(raw)['record']['data']['text'])
        self.assertEqual(self.request(path='/../store.py')[0], 404)

    def test_allowlist_and_malformed_requests(self):
        self.assertEqual(self.command('execute', code='print(1)')[0], 400)
        self.assertEqual(self.command('author', text='x', path='../escape')[0], 400)
        self.assertEqual(self.request('POST', '/api/command', ['bad'])[0], 400)
        self.assertEqual(self.request(path='/api/inspect?id=missing')[0], 404)
        self.assertEqual(self.command('publish')[0], 403)
        self.server.provider = None
        self.assertEqual(self.command('integrate', model_id='model', assertion_ids=['a'], question='Which scope?',
                                      expected_revision=self.store.get('model')['revision'])[0], 400)

    def test_capture_split_exact_author_correction_scene_and_undo(self):
        model = self.store.get('model')
        _, capture = self.command('capture', text='New observation', origin='note:one')
        self.assertEqual(capture['status'], 'accepted')
        _, preview = self.command('split_preview', model_id='model', members=['a'], expected_revision=model['revision'], reason='Different scope')
        self.assertEqual(preview['status'], 'preview')
        self.assertEqual(self.store.get('model')['revision'], model['revision'])
        _, split = self.command('split', model_id='model', members=['a'], expected_revision=model['revision'], reason='Different scope')
        self.assertEqual(split['status'], 'accepted')
        paragraph = 'Exact wording.\n  Keep spacing — and scope.'
        self.assertEqual(self.command('author', text=paragraph)[1]['status'], 'accepted')
        self.assertEqual(self.command('undo', split_operation_id=split['operation_id'])[1]['status'], 'accepted')
        self.assertEqual(self.store.get('author:paragraph')['data']['text'], paragraph)
        a = self.store.get('a')
        result = self.command('correct', assertion_id='a', text='My intended meaning', expected_revision=a['revision'], reason='Author meaning')[1]
        self.assertEqual(result['status'], 'accepted')
        self.assertEqual(self.store.get('a')['data']['status'], 'user_intended_meaning')
        self.assertEqual(self.command('scene', model_id='model', selected='a', route=['whole', 'a'], next_start='Return to scope')[1]['status'], 'accepted')
        self.assertEqual(ResearchStore(self.tmp.name).get('scene:owner')['data']['next_start'], 'Return to scope')

    def test_stale_split_preserves_intent_and_fresh_tokens(self):
        self.assertEqual(self.command('split', model_id='model', members=['a'], expected_revision='old', reason='Scope')[1]['status'], 'conflict')
        self.assertTrue(self.store.list_records('job'))
        other = create_server(self.store, port=0)
        self.addCleanup(other.server_close)
        self.assertNotEqual(other.capability, self.server.capability)

    def test_scene_and_attachment_retries_are_idempotent_and_changed_requests_refused(self):
        data = {'target_kind': 'member', 'target': 'a', 'text': 'Exact note', 'operation_id': 'note:retry'}
        first = self.command('attachment', **data)
        self.assertEqual(self.command('attachment', **data), first)
        self.assertEqual(len(self.store.list_records('attachment')), 1)
        self.assertEqual(self.command('attachment', **{**data, 'text': 'Changed note'})[0], 400)
        scene = {'model_id': 'model', 'selected': 'a', 'route': ['whole', 'model', 'a'], 'operation_id': 'scene:retry'}
        first = self.command('scene', **scene)
        self.assertEqual(self.command('scene', **scene), first)
        self.assertEqual(self.command('scene', **{**scene, 'selected': 'b'})[0], 400)

    def test_unrelated_question_is_own_source_bound_area_without_provider_or_mc_relation(self):
        original = self.store.get('model')
        self.server.provider = None
        capture = self.command('capture', text='Which plants flower in autumn?', origin='note:unrelated')[1]
        result = self.command('new_question', assertion_ids=[capture['assertion_id']], question='Which autumn plants?', title='Autumn plants')[1]
        self.assertEqual(result['status'], 'accepted')
        separate = self.store.get(result['model_id'])
        self.assertEqual(separate['data']['spans'][0]['text'], 'Which plants flower in autumn?')
        self.assertEqual(separate['data']['bridges'], [])
        self.assertEqual(self.store.get('model'), original)
        self.assertEqual(self.store.get('scene:owner')['data']['model_id'], separate['id'])

    def test_non_scripted_provider_cannot_dispatch_without_explicit_authorization(self):
        class NoDispatch:
            info = {'kind': 'model', 'name': 'must-not-dispatch'}
            def generate(self, payload): raise AssertionError('unauthorized provider called')
        self.server.provider = NoDispatch()
        status, _ = self.command('integrate', model_id='model', assertion_ids=['a'], question='Which scope?',
                                 expected_revision=self.store.get('model')['revision'])
        self.assertEqual(status, 403)

    def test_new_concept_account_uses_concept_pins_after_member_revision(self):
        a, b = self.store.get('a'), self.store.get('b')
        concept = record('concept', 'concept:pinned', {'label': 'Pinned concept', 'question': 'Which scope?',
                         'members': ['a', 'b']}, refs=[a['revision'], b['revision']])
        self.store.commit('concept-seed', [concept], expected_head=self.store.head)
        changed = record('assertion', 'a', dict(a['data'], text='A later separate interpretation'),
                         parents=[a['revision']], refs=a['refs'])
        self.store.commit('member-change', [changed], expected_head=self.store.head)
        status, response = self.command('concept', concept_id=concept['id'])
        self.assertEqual(status, 200)
        self.assertEqual(response['status'], 'accepted')
        model = self.store.get(response['model_id'])
        self.assertIn(a['revision'], model['refs'])
        self.assertNotIn(changed['revision'], model['refs'])

    def test_revocation_matches_missing_inspector_and_removes_bound_account(self):
        policy = record('policy', 'revoke-a', {'target': 'source:a', 'denied': ['owner']})
        self.store.commit('revoke-a', [policy], expected_head=self.store.head)
        hidden = self.request(path='/api/inspect?id=a')
        absent = self.request(path='/api/inspect?id=missing')
        self.assertEqual(hidden[0], absent[0])
        self.assertEqual(hidden[2], absent[2])
        _, _, raw = self.request()
        self.assertIsNone(json.loads(raw)['model'])
        self.assertNotIn('source:a', raw.decode())

    def test_scoped_attachments_and_historical_scene_authorization(self):
        model = self.store.get('model')
        for kind, target in [('member', 'a'), ('composite', model['revision']), ('unresolved', model['revision'])]:
            status, result = self.command('attachment', target_kind=kind, target=target, text='Exact note')
            self.assertEqual(status, 200)
            self.assertEqual(result['status'], 'accepted')
        self.assertEqual(len(self.store.list_records('attachment')), 3)
        integrate(self.store, 'model', ['a','b'], provider=ScriptedProvider(), operation_id='new-account', question='Which scope?', expected_revision=model['revision'])
        preview = self.command('split_preview', model_id='model', expected_revision=self.store.get('model')['revision'], members=['a'], reason='Scope')[1]
        self.assertEqual(len(preview['routing']), 3)
        a = self.store.get('a')
        result = self.command('scene', model_id='model', model_revision=model['revision'], selected='a',
                              selected_revision=a['revision'], route=['whole', 'model', 'a'])[1]
        self.assertEqual(result['status'], 'accepted')
        self.assertEqual(self.store.get('scene:owner')['data']['selected'], {'id': 'a', 'revision': a['revision']})

    def test_private_export_and_isolated_import(self):
        status, _, package = self.request('POST', '/api/export', {})
        self.assertEqual(status, 200)
        import base64
        status, _, raw = self.request('POST', '/api/import', {'package': base64.b64encode(package).decode()})
        self.assertEqual(status, 200)
        restored = json.loads(raw)
        self.assertEqual(restored['status'], 'restored_isolated')
        self.assertEqual(self.store.get('model')['id'], 'model')

    def test_registered_collection_refresh_preserves_old_meanings_and_integrates_candidates(self):
        from pathlib import Path
        from research_swss.repository_ingest import refresh_repository
        directory = Path(self.tmp.name) / 'collection'
        directory.mkdir()
        text = 'The identity of a witness process requires a scoped comparison with explicit evidence and source qualifications.'
        (directory / 'README.md').write_text(text, encoding='utf-8')
        initial = refresh_repository(self.store, directory, repository_id='registered', operation_id='repository:first', paths=['README.md'])
        source = initial['sources'][0]
        before = self.store.get('a')
        (directory / 'README.md').write_text(text + ' The implementation remains a candidate treatment.', encoding='utf-8')
        result = refresh_into_account(self.store, directory, repository_id='registered', operation_id='repository:refresh',
                                      paths=['README.md'], model_id='model', expected_revision=self.store.get('model')['revision'],
                                      provider=ScriptedProvider())
        self.assertEqual(result['status'], 'integrated_candidate')
        self.assertTrue(result['assertion_ids'])
        self.assertEqual(self.store.get('a'), before)
        self.assertEqual(self.store.get(source['id'], revision=source['revision']), source)
        self.assertIn('a', self.store.get('model')['data']['members'])
        with self.assertRaises(ValueError):
            refresh_into_account(self.store, Path(self.tmp.name), repository_id='registered', operation_id='wrong', paths=['README.md'])


if __name__ == '__main__': unittest.main()
