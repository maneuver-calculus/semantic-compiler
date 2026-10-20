"""Capability-bound loopback workspace. Source content is inert application data."""
from copy import deepcopy
import base64
import binascii
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from urllib.parse import parse_qs, urlsplit
import uuid

from .capture import capture_text, stable_id, revision
from .concepts import nominate_memberships
from .contracts import PROFILE, record
from .exchange import export_world, import_world
from .integration import compose_bridge, integrate
from .scenes import project_scene, save_scene
from .split import correct_meaning, save_author_text, split_model, undo_split
from .tasks import evaluate_task
from .repository_ingest import refresh_repository
from .dependencies import impact
from .operations import request_identity, replay_receipt, pinned_members
from .worker import ResearchWorker

MAX_BODY = 8 * 1024 * 1024
STATIC = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
          '/style.css': ('style.css', 'text/css; charset=utf-8'),
          '/map.js': ('map.js', 'text/javascript; charset=utf-8'),
          '/scene.js': ('scene.js', 'text/javascript; charset=utf-8')}
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
FIELDS = {
    'capture': {'text', 'origin'}, 'integrate': {'model_id', 'assertion_ids', 'question', 'expected_revision'},
    'new_question': {'assertion_ids', 'question', 'title'},
    'scene': {'model_id', 'model_revision', 'selected', 'selected_revision', 'route', 'mode', 'next_start'},
    'concept': {'concept_id'}, 'author': {'text'},
    'split_preview': {'model_id', 'members', 'reason', 'expected_revision'},
    'split': {'model_id', 'members', 'reason', 'expected_revision'},
    'undo': {'split_operation_id'},
    'correct': {'assertion_id', 'text', 'reason', 'expected_revision'},
    'bridge': {'source_id', 'target_id', 'text', 'preserved', 'differences'},
    'attachment': {'target_kind', 'target', 'text'},
    'evaluate': {'mode', 'selected', 'answer', 'withdraw', 'model_id', 'model_revision'},
    'publish': set(),
}


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + ' requires text')
    return value


def _ids(value):
    if not isinstance(value, list) or len(value) > 1000 or any(not isinstance(i, str) or not i for i in value):
        raise ValueError('IDs require a bounded text list')
    return list(dict.fromkeys(value))


def _public_receipt(receipt, operation_id):
    return {'status': receipt['status'], 'operation_id': operation_id,
            **({'reason': receipt['reason']} if 'reason' in receipt else {})}


def save_exact_scene(store, data, operation_id):
    identity = request_identity('browser-scene', 'owner', request={k: v for k, v in data.items() if k != 'operation_id'})
    replay = replay_receipt(store, operation_id, identity, 'owner')
    if replay: return replay
    model = store.get(data['model_id'], revision=data.get('model_revision'))
    if model['type'] != 'model': raise ValueError('scene requires a model')
    refs = [model['revision']]
    selected = data.get('selected')
    if selected:
        item = store.get(selected, revision=data.get('selected_revision'))
        selected = {'id': item['id'], 'revision': item['revision']}
        refs.append(item['revision'])
    old = next((s for s in store.list_records('scene') if s['id'] == 'scene:owner'), None)
    mode = data.get('mode', 'exploratory')
    if mode not in ('exploratory', 'checked', 'hypothetical'): raise ValueError('unsupported scene mode')
    route = data.get('route') or []
    if not isinstance(route, list) or any(not isinstance(r, str) for r in route): raise ValueError('invalid route')
    scene = record('scene', 'scene:owner', {'model_id': model['id'], 'model_revision': model['revision'],
                   'question': model['data']['question'], 'selected': selected, 'route': route, 'mode': mode,
                   'next_start': data.get('next_start', 'Continue the active question')},
                   parents=[old['revision']] if old else [], refs=list(dict.fromkeys(refs)))
    return store.commit(operation_id, [scene], expected_head=store.head, metadata={'request_digest': identity})


def scoped_account(store, concept_id, operation_id):
    """Create an inspectable fixture account; this is never live synthesis."""
    concept = store.get(concept_id)
    if concept['type'] != 'concept': raise ValueError('select a concept')
    model_id = 'account:' + concept_id
    try:
        model = store.get(model_id)
    except KeyError:
        assertions = pinned_members(store, concept, 'owner')
        assertions = [a for a in assertions if a['type'] == 'assertion']
        if not assertions:
            raise ValueError('This curator concept has no attributed assertion account; inspect its exact curator record.')
        source_spans = []
        for candidate in store.list_records('model'):
            source_spans.extend(s for s in candidate['data']['spans'] if s['id'] == 'account:' + concept_id)
        spans = source_spans or [{'id': 'account:' + a['id'], 'text': a['data']['text'],
                                 'bindings': [a['revision']], 'status': 'candidate'} for a in assertions]
        model = record('model', model_id, {'title': concept['data']['label'], 'question': concept['data']['question'],
            'members': [a['id'] for a in assertions], 'spans': spans, 'bridges': [], 'distinctions': [],
            'next_actions': ['Compare source-scoped meanings', 'Inspect an exact occurrence'],
            'fixture_kind': 'authored_grounded_candidate_account'},
            refs=list(dict.fromkeys([concept['revision']] + [a['revision'] for a in assertions]
                 + [r for s in spans for r in s['bindings']])))
        receipt = store.commit(operation_id + ':account', [model], expected_head=store.head)
        if receipt['status'] != 'accepted': return _public_receipt(receipt, operation_id)
    receipt = save_scene(store, model_id, operation_id=operation_id, selected=concept_id,
                         route=['whole', concept_id], next_start='Continue this concept question')
    return {**_public_receipt(receipt, operation_id), 'model_id': model_id}


def refresh_into_account(store, root, *, repository_id, paths, operation_id,
                         model_id=None, expected_revision=None, provider=None, authorization=None):
    """User-selected read-only collection refresh, preserved as new candidates.

    Candidate placement uses exact paragraphs under the declared nomination
    policy. Similarity never replaces prior source meanings or evidence.
    """
    old = store.get(repository_id)
    if old['type'] != 'repository': raise ValueError('refresh requires a registered collection')
    if Path(root).resolve() != Path(old['data']['root']).resolve():
        raise ValueError('refresh root must match the registered collection')
    before_assertions = store.list_records('assertion')
    refreshed = refresh_repository(store, root, repository_id=repository_id,
                                  operation_id=operation_id, paths=paths,
                                  origin=old['data'].get('origin') or old['data'].get('snapshot', {}).get('origin'))
    if refreshed['receipt']['status'] != 'accepted': return _public_receipt(refreshed['receipt'], operation_id)
    changed_sources = [s for s in refreshed['sources'] if s['data']['metadata']['path'] in refreshed['changed_paths']]
    proposals = nominate_memberships(changed_sources, max_per_theme=None)
    assertions, themes = [], {}
    for theme, candidates in proposals.items():
        themes[theme] = []
        for proposal in candidates:
            identifier = stable_id('assertion:refresh', theme + '\0' + proposal['source_revision'] + '\0' + proposal['anchor']['sha256'])
            item = record('assertion', identifier, {k: proposal[k] for k in
                          ('text', 'role', 'status', 'source_id', 'source_revision', 'anchor')},
                          refs=[proposal['source_revision']], revision=revision(operation_id + ':candidates', identifier))
            assertions.append(item); themes[theme].append(identifier)
    if assertions:
        try: receipt = store.receipt(operation_id + ':candidates')
        except KeyError: receipt = store.commit(operation_id + ':candidates', assertions, expected_head=store.head,
                                                metadata={'kind': 'refresh_candidates', 'repository_id': repository_id})
        if receipt['status'] != 'accepted': return _public_receipt(receipt, operation_id)
    changed_source_ids = {s['id'] for s in changed_sources}
    affected = {a['id'] for a in before_assertions if a['data']['source_id'] in changed_source_ids}
    # General research paragraph changes lack native predicate selectors, so
    # impact must conservatively remain stale rather than pretending exact reuse.
    uses = store.list_records('use')
    statuses = impact({u['id']: u['data'].get('dependencies', []) for u in uses},
                      [{'type': 'new_assertion'}] if assertions else [])
    result = {'status': 'captured_pending', 'operation_id': operation_id,
              'changed_paths': refreshed['changed_paths'], 'assertion_ids': [a['id'] for a in assertions],
              'affected_existing_assertions': sorted(affected), 'concept_candidates': themes,
              'use_impact': statuses,
              'unplaced_sources': [s['id'] for s in changed_sources if not any(a['data']['source_id'] == s['id'] for a in assertions)]}
    status_record = record('job', 'refresh-status:' + operation_id, {'state': 'captured_pending',
                           'operation_id': operation_id, 'repository_id': repository_id, 'result': result},
                           refs=list(dict.fromkeys([s['revision'] for s in changed_sources]
                              + [a['revision'] for a in assertions]
                              + [a['revision'] for a in before_assertions if a['id'] in affected]
                              + [u['revision'] for u in uses])))
    try: store.receipt(operation_id + ':status')
    except KeyError: store.commit(operation_id + ':status', [status_record], expected_head=store.head)
    if model_id and provider and assertions:
        model = store.get(model_id)
        ids = list(dict.fromkeys(model['data']['members'] + [a['id'] for a in assertions]))
        integrated = run_integrator(store, model_id, ids, provider=provider, authorization=authorization,
                                    operation_id=operation_id + ':integration', question=model['data']['question'],
                                    expected_revision=expected_revision)
        result['integration'] = integrated
        if integrated['status'] == 'accepted':
            result['status'] = 'integrated_candidate'
            save_scene(store, model_id, operation_id=operation_id + ':scene', next_start='Inspect refreshed source versions and preserved earlier meanings')
            saved_status = store.get('refresh-status:' + operation_id)
            accepted_model = store.get(model_id)
            updated_status = record('job', saved_status['id'], {'state': 'integrated_candidate',
                                    'operation_id': operation_id, 'repository_id': repository_id, 'result': result},
                                    parents=[saved_status['revision']],
                                    refs=list(dict.fromkeys(saved_status['refs'] + [accepted_model['revision']])) )
            store.commit(operation_id + ':integrated-status', [updated_status], expected_head=store.head)
    return result


def run_integrator(store, model_id, ids, *, provider, authorization, operation_id, question, expected_revision):
    if provider.info.get('kind') == 'scripted_test_double':
        return integrate(store, model_id, ids, provider=provider, operation_id=operation_id,
                         question=question, expected_revision=expected_revision)
    if authorization is None: raise PermissionError('Configured provider requires explicit bounded run authorization')
    return ResearchWorker(store, authorization, provider).run(model_id, ids, operation_id=operation_id,
                             question=question, expected_revision=expected_revision)


def split_preview(store, data):
    model = store.get(data['model_id'])
    if model['revision'] != data['expected_revision']:
        return {'status': 'conflict', 'reason': 'Selected account has a newer revision'}
    members = _ids(data['members'])
    if not members or not set(members) < set(model['data']['members']):
        raise ValueError('Choose a nonempty proper subset of account members')
    _text(data['reason'], 'separation reason')
    original_revisions = [m['revision'] for m in store.list_records('model', latest=False) if m['id'] == model['id']]
    attachments = [a for a in store.list_records('attachment') if a['data']['target']
                   in model['data']['members'] + [model['id']] + original_revisions]
    return {'status': 'preview', 'expected_revision': model['revision'], 'common_parent': model['id'],
            'selected_members': members, 'remaining_members': [i for i in model['data']['members'] if i not in members],
            'preference_scope': {'question': model['data']['question'], 'model_id': model['id'], 'members': members},
            'routing': [{'id': a['id'], 'target': a['data']['target'], 'target_kind': a['data']['target_kind'],
                         'placement': 'same member' if a['data']['target_kind'] == 'member' else
                                      'original revision; placement question retained' if a['data']['target_kind'] == 'unresolved' else
                                      'original composite revision'} for a in attachments]}


def dispatch(server, data):
    if not isinstance(data, dict): raise ValueError('request requires an object')
    command = data.get('command')
    if command not in FIELDS or set(data) - (FIELDS[command] | {'command', 'operation_id'}):
        raise ValueError('unsupported command or fields')
    operation_id = data.get('operation_id') or 'browser:' + str(uuid.uuid4())
    _text(operation_id, 'operation ID')
    store = server.store
    if command == 'publish': raise PermissionError('Public publication is not supported')
    if command == 'capture':
        result = capture_text(store, _text(data['text'], 'capture'), _text(data['origin'], 'origin'), operation_id=operation_id)
        if result['receipt']['status'] != 'accepted': return _public_receipt(result['receipt'], operation_id)
        source = result['source']
        assertion = record('assertion', 'assertion:' + operation_id,
            {'text': source['data']['text'], 'role': 'source_statement', 'status': 'candidate',
             'source_id': source['id'], 'anchor': {'start': 0, 'end': len(source['data']['text']), 'coordinate_source': source['revision']},
             'scope': {'extent': 'captured note', 'interpretation': 'candidate; unreviewed'}}, refs=[source['revision']],
             revision='assertion-revision:' + operation_id)
        try: store.get(assertion['id'])
        except KeyError:
            receipt = store.commit(operation_id + ':assertion', [assertion], expected_head=store.head)
            if receipt['status'] != 'accepted': return _public_receipt(receipt, operation_id)
        return {'status': 'accepted', 'operation_id': operation_id, 'source_id': source['id'], 'assertion_id': assertion['id']}
    if command == 'integrate':
        if server.provider is None: raise ValueError('Configure a provider, or explicitly start with --scripted for a test double')
        old = store.get(data['model_id'])
        # The default preserves all existing meanings while adding captured input.
        selected = _ids(data.get('assertion_ids', []))
        ids = list(dict.fromkeys(old['data']['members'] + selected))
        result = run_integrator(store, old['id'], ids, provider=server.provider, authorization=server.authorization,
                                operation_id=operation_id, question=_text(data['question'], 'question'),
                                expected_revision=data['expected_revision'])
        if result['status'] == 'accepted': save_scene(store, old['id'], operation_id=operation_id + ':scene',
                                                    next_start='Inspect the account change and distinctions')
        return result
    if command == 'new_question':
        question, title = _text(data['question'], 'question'), _text(data['title'], 'title')
        ids = _ids(data['assertion_ids'])
        if not ids: raise ValueError('A separate question requires captured input')
        identity = request_identity('new-question', 'owner', question=question, title=title, assertion_ids=ids)
        replay = replay_receipt(store, operation_id, identity, 'owner')
        model_id = 'question:' + operation_id
        if replay: return {**_public_receipt(replay, operation_id), 'model_id': model_id}
        assertions = [store.get(i) for i in ids]
        if any(a['type'] != 'assertion' for a in assertions): raise ValueError('Question members must be assertions')
        model = record('model', model_id, {'title': title, 'question': question, 'members': ids,
                       'spans': [{'id': 'captured:' + a['id'], 'text': a['data']['text'], 'bindings': [a['revision']],
                                  'status': 'candidate'} for a in assertions],
                       'bridges': [], 'distinctions': [], 'next_actions': ['Inspect this captured question on its own terms',
                           'Return to the whole MC picture when useful'], 'fixture_kind': 'captured_question_area'},
                       refs=[a['revision'] for a in assertions])
        receipt = store.commit(operation_id, [model], expected_head=store.head, metadata={'request_digest': identity})
        if receipt['status'] == 'accepted': save_scene(store, model_id, operation_id=operation_id + ':scene',
                                  route=['whole', model_id], next_start='Continue this separate captured question')
        return {**_public_receipt(receipt, operation_id), 'model_id': model_id}
    if command == 'concept': return scoped_account(store, data['concept_id'], operation_id)
    if command == 'scene':
        receipt = save_exact_scene(store, data, operation_id)
    elif command == 'author': receipt = save_author_text(store, 'author:paragraph', data['text'], operation_id=operation_id)
    elif command == 'split_preview': return split_preview(store, data)
    elif command == 'split':
        receipt = split_model(store, data['model_id'], _ids(data['members']), reason=_text(data['reason'], 'reason'),
                              operation_id=operation_id, expected_revision=data['expected_revision'])
        if receipt['status'] == 'accepted': save_scene(store, data['model_id'], operation_id=operation_id + ':scene',
                                                     next_start='Inspect separated meanings and retained parent')
    elif command == 'undo':
        receipt = undo_split(store, data['split_operation_id'], operation_id=operation_id)
        if receipt['status'] == 'accepted':
            model_id = store.receipt(data['split_operation_id'])['metadata']['model_id']
            save_scene(store, model_id, operation_id=operation_id + ':scene')
    elif command == 'correct':
        receipt = correct_meaning(store, data['assertion_id'], _text(data['text'], 'meaning'), reason=_text(data['reason'], 'reason'),
                                  expected_revision=data['expected_revision'], operation_id=operation_id)
    elif command == 'bridge':
        receipt = compose_bridge(store, data['source_id'], data['target_id'], text=_text(data['text'], 'bridge'),
                                 preserved=_text(data['preserved'], 'preserved structure'), differences=_text(data['differences'], 'differences'),
                                 operation_id=operation_id)
    elif command == 'attachment':
        identity = request_identity('browser-attachment', 'owner', target_kind=data['target_kind'], target=data['target'], text=data['text'])
        replay = replay_receipt(store, operation_id, identity, 'owner')
        if replay: return _public_receipt(replay, operation_id)
        kind = data['target_kind']
        if kind not in ('member', 'composite', 'unresolved'): raise ValueError('unsupported attachment target kind')
        target = data['target']
        if kind == 'member':
            item = store.get(target)
            if item['type'] != 'assertion': raise ValueError('member note requires an assertion')
        else:
            item = next((i for i in store.list_records('model', latest=False) if i['revision'] == target), None)
            if item is None: raise KeyError()
        note = record('attachment', 'attachment:' + operation_id, {'target_kind': kind, 'target': target,
                      'text': _text(data['text'], 'attachment')}, refs=[item['revision']])
        receipt = store.commit(operation_id, [note], expected_head=store.head, metadata={'request_digest': identity})
    elif command == 'evaluate':
        mode = data.get('mode', 'checked')
        task = {'id': 'shared-witness', 'operation_id': operation_id, 'mode': mode, 'profile': PROFILE,
                'evaluation_time': 100, 'selected': _ids(data['selected']),
                'query': {'op': 'shared_witness', 'answer': data.get('answer', 'same'), 'predicates': ['Read', 'Connect'],
                          'witness_key': 'process', 'transmission_predicate': 'ContentObservedAt'}}
        if data.get('model_id'):
            task.update(model_id=data['model_id'], model_revision=data['model_revision'])
        if mode == 'hypothetical': task['branch'] = {'id': operation_id, 'base_head': store.head,
                                                    'withdraw': _ids(data.get('withdraw', [])), 'assume': []}
        return evaluate_task(store, task)
    else: raise ValueError('unsupported command')
    return _public_receipt(receipt, operation_id)


class WorkspaceServer(ThreadingHTTPServer):
    daemon_threads = False


class Handler(BaseHTTPRequestHandler):
    server_version = 'ResearchSWSS/0.1'

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass  # Never log source text, capability or request query.

    def send_data(self, status, payload, content_type='application/json; charset=utf-8', filename=None):
        if not isinstance(payload, bytes): payload = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', CSP)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        if filename: self.send_header('Content-Disposition', 'attachment; filename="' + filename + '"')
        self.end_headers()
        self.wfile.write(payload)

    def guard(self, api=False, write=False):
        if len(self.headers.get_all('Host', [])) != 1 or self.headers.get('Host') != self.server.origin.removeprefix('http://'):
            raise PermissionError('Invalid local host')
        origin = self.headers.get('Origin')
        if len(self.headers.get_all('Origin', [])) > 1 or (write and origin != self.server.origin) or (origin is not None and origin != self.server.origin):
            raise PermissionError('Invalid local origin')
        if api and (len(self.headers.get_all('X-SWSS-Capability', [])) != 1 or not secrets.compare_digest(self.headers.get('X-SWSS-Capability', ''), self.server.capability)):
            raise PermissionError('Local session capability required')

    def body(self):
        if self.headers.get('Transfer-Encoding') or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            raise ValueError('JSON content type required')
        try: size = int(self.headers.get('Content-Length', ''))
        except ValueError: raise ValueError('Content length required') from None
        if size < 0 or size > MAX_BODY: raise ValueError('Request exceeds supported size')
        raw = self.rfile.read(size)
        def pairs(items):
            obj = {}
            for key, value in items:
                if key in obj: raise ValueError('Duplicate JSON field')
                obj[key] = value
            return obj
        def invalid(value): raise ValueError('Nonfinite JSON unsupported')
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)

    def handle_route(self, write=False):
        path = urlsplit(self.path)
        api = path.path.startswith('/api/')
        self.guard(api=api, write=write)
        with self.server.operation_lock:
            if not api:
                if write or path.path not in STATIC: self.send_data(404, {'error': 'Unavailable route'}); return
                name, media = STATIC[path.path]
                self.send_data(200, (Path(__file__).parent / 'static' / name).read_bytes(), media)
            elif not write and path.path == '/api/state':
                view = project_scene(self.server.store)
                view.update(provider=self.server.provider.info if self.server.provider else {'kind': 'unconfigured'},
                            assertions=self.server.store.list_records('assertion'),
                            attachments=self.server.store.list_records('attachment'),
                            bridges=self.server.store.list_records('bridge'))
                view['refresh_status'] = [r for r in self.server.store.list_records('job') if r['id'].startswith('refresh-status:')]
                view['repository_labels'] = {r['id']: r['data'].get('label') or Path(r['data']['root']).name
                                             for r in self.server.store.list_records('repository')}
                view['members'] = [r for r in pinned_members(self.server.store, view['model'], 'owner') if r['type'] == 'assertion'] if view['model'] else []
                if view['model'] and view['model']['data'].get('generation_id'):
                    artifact = self.server.store.get(view['model']['data']['generation_id'])
                    view['generation_provider'] = artifact['data']['provider']
                self.send_data(200, view)
            elif not write and path.path == '/api/inspect':
                query = parse_qs(path.query, strict_parsing=True)
                if set(query) - {'id', 'revision'} or any(len(v) != 1 for v in query.values()): raise ValueError('Invalid inspector query')
                item = self.server.store.get(query['id'][0], revision=query.get('revision', [None])[0])
                refs = set(item['refs'])
                related = [r for r in self.server.store.list_records(latest=False) if r['revision'] in refs]
                self.send_data(200, {'record': item, 'related': related})
            elif write and path.path == '/api/command': self.send_data(200, dispatch(self.server, self.body()))
            elif write and path.path == '/api/export':
                data = self.body()
                if data != {}: raise ValueError('Export is only authorized complete private restoration')
                self.send_data(200, export_world(self.server.store), 'application/zip', 'research-world-private.zip')
            elif write and path.path == '/api/import':
                data = self.body()
                if not isinstance(data, dict) or set(data) != {'package'} or not isinstance(data['package'], str): raise ValueError('Invalid import request')
                package = base64.b64decode(data['package'], validate=True)
                # Client cannot choose a path or replace the active world.
                identifier = str(uuid.uuid4())
                destination = self.server.store.directory.parent / 'imports' / identifier
                restored = import_world(package, destination)
                self.send_data(200, {'status': 'restored_isolated', 'restore_id': identifier,
                                     'head': restored.head, 'active_world_changed': False})
            else: self.send_data(404, {'error': 'Unavailable route'})

    def execute(self, write=False):
        try: self.handle_route(write)
        except PermissionError as error: self.send_data(403, {'error': str(error)})
        except KeyError: self.send_data(404, {'error': 'Selected input unavailable'})
        except (ValueError, TypeError, binascii.Error, RecursionError): self.send_data(400, {'error': 'Invalid or unsupported request'})
        except Exception: self.send_data(500, {'error': 'Local operation failed; retained world has not been replaced'})

    def do_GET(self): self.execute()
    def do_POST(self): self.execute(write=True)
    def do_OPTIONS(self): self.send_data(405, {'error': 'Method unavailable'})
    def do_PUT(self): self.do_OPTIONS()
    def do_DELETE(self): self.do_OPTIONS()


def create_server(store, *, port=0, provider=None, authorization=None):
    if isinstance(port, bool) or not isinstance(port, int) or not 0 <= port <= 65535: raise ValueError('invalid port')
    server = WorkspaceServer(('127.0.0.1', port), Handler)
    server.store, server.provider = store, provider
    server.authorization = authorization
    server.capability = secrets.token_urlsafe(32)
    server.origin = 'http://127.0.0.1:' + str(server.server_port)
    server.operation_lock = threading.RLock()
    server.workspace_url = server.origin + '/#capability=' + server.capability
    return server
