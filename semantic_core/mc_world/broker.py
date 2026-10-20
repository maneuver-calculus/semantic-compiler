"""Closed serial development tool broker; evaluator objects are never exposed.

This is an API boundary, not filesystem/process isolation or scored readiness.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import threading
import time

from .decision import DecisionAdapter, DecisionError
from .evidence import EvidenceService
from .pipeline import WorldSession


VERSION = 'mc-world.broker/1'
_NOTE_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')


class BrokerIntegrityError(ValueError):
    """Corrupt or incomplete host state; do not continue the participant run."""


class BrokerRequestError(ValueError):
    """A bounded, participant-safe schema/budget rejection."""


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _digest(value):
    return hashlib.sha256(_json(value).encode('utf-8')).hexdigest()


def _require(test, message):
    if not test:
        raise BrokerRequestError(message)


def _args(value, required=(), optional=()):
    _require(isinstance(value, dict) and set(required) <= set(value) and
             not set(value) - set(required) - set(optional), 'tool arguments do not match the closed schema')


def _note_id(value):
    _require(isinstance(value, str) and _NOTE_ID.fullmatch(value) is not None and '..' not in value,
             'note_id must be an opaque identifier, never a path')


def _public_error(exc):
    if isinstance(exc, BrokerRequestError):
        return str(exc)
    # Whitelist only participant-safe workflow errors. Never forward arbitrary
    # storage, provider, integrity or extraction exceptions to the participant.
    if isinstance(exc, DecisionError) and str(exc) in {
        'reassess every inherited MC recommendation at current state/checkpoint before a new commitment',
        'reassess inherited rule against current state before replacement',
        'reassess inherited rule against current state before publishing',
    }:
        return ('Current state changed after the inherited decision was assessed. '
                'Call reassess for every inherited recommendation_id after your final ingest/query, '
                'then commit or publish against that current state. Registering a new query also changes state.')
    if isinstance(exc, DecisionError) and str(exc) == 'submitted action/status incompatible with current rule evaluation':
        return ('The common action/status must exactly match the branch selected by the current decision rule. '
                'Copy that branch\'s action and status verbatim; do not paraphrase them. '
                'Keep the rule and its evidence requirements unchanged unless you intend to revise the recommendation.')
    return 'The request could not be completed; host diagnostics were retained.'


class WorldBroker:
    """Host owns release clock, frozen raw corpus, callbacks, paths and capture.

    dispatch returns JSON values; only tool_definitions and dispatch should be
    wired to a participant transport. An incomplete operation fails closed rather
    than repeating potentially committed side effects after a restart.
    """

    def __init__(self, directory, sources, *, arm, extractor=None, max_calls=150, budget=None):
        _require(arm in ('mc', 'control'), 'arm must be mc or control')
        _require(type(max_calls) is int and max_calls > 0, 'max_calls must be a positive integer')
        _require((arm == 'mc' and extractor is not None) or (arm == 'control' and extractor is None),
                 'MC requires an extractor; control cannot receive one')
        self._directory = Path(directory).absolute()
        self._directory.mkdir(parents=True, exist_ok=True)
        self._path = self._directory / 'broker.sqlite3'
        self._seal = self._directory / 'broker.manifest.json'
        self._arm, self._max_calls = arm, max_calls
        self._budget = budget
        self._lock = threading.RLock()
        raw = json.loads(_json(sources))
        _require(isinstance(raw, list), 'sources must be an array')
        self._sources = {}
        for source in raw:
            _require(isinstance(source, dict) and isinstance(source.get('id'), str), 'source requires an ID')
            previous = self._sources.get(source['id'])
            _require(previous is None or previous == source, 'source ID collision')
            self._sources[source['id']] = source
        self._config = {'version': VERSION, 'arm': arm, 'max_calls': max_calls,
                        'sources_sha256': _digest(sorted(raw, key=lambda source: source['id'])),
                        'extractor': deepcopy(getattr(extractor, 'provider_info', None))}
        if budget is not None:
            self._config['budget_mode'] = 'EXTERNAL_AGGREGATE_PER_PRODUCT'
        self._config_text = _json(self._config)
        if self._path.exists() != self._seal.exists():
            raise BrokerIntegrityError('incomplete broker custody files')
        if not self._path.exists():
            with self._seal.open('x', encoding='utf-8', newline='') as stream:
                stream.write(self._config_text)
            with self._db(initial=True) as db:
                db.execute('CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
                db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
                db.executemany('INSERT INTO metadata VALUES (?,?)', [
                    ('config', self._config_text), ('head', _json({'seq': 0, 'id': '0' * 64}))])
                for operation in ('UPDATE', 'DELETE'):
                    db.execute(f"CREATE TRIGGER immutable_events_{operation} BEFORE {operation} ON events BEGIN SELECT RAISE(ABORT, 'append-only broker capture'); END")
        with self._db() as db:
            state = self._load(db)
            self._complete(state)
        # Aggregate mode counts participant calls at this broker and helper
        # submissions at their transport. Internal raw deliveries are exposure,
        # not extra model tool calls. Do not accidentally retain a second,
        # cumulative history cap underneath a reset per-product budget.
        self._evidence = EvidenceService(self._directory / 'evidence', raw, arm=arm,
            max_calls=max_calls if budget is None else 2 ** 63 - 1)
        self._world = WorldSession(self._directory / 'world', extractor) if arm == 'mc' else None
        self._decision = DecisionAdapter(self._directory / 'decisions',
            self._world.current if self._world else None, self._world.snapshot if self._world else None)
        if self._evidence.audit()['checkpoint'] != state['checkpoint']:
            raise BrokerIntegrityError('broker and evidence release checkpoints differ')
        if self._world and self._has_world():
            if self._world.current()['evaluation_time'] != state['checkpoint']:
                raise BrokerIntegrityError('broker and world clocks differ')

    @contextmanager
    def _db(self, initial=False):
        if not initial and (not self._path.is_file() or not self._seal.is_file()):
            raise BrokerIntegrityError('broker custody files removed')
        if self._seal.read_text(encoding='utf-8') != self._config_text:
            raise BrokerIntegrityError('frozen broker configuration changed')
        db = sqlite3.connect(self._path, timeout=30)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                yield db
        except sqlite3.DatabaseError as exc:
            raise BrokerIntegrityError('invalid broker database') from exc
        finally:
            db.close()

    @staticmethod
    def _complete(state):
        if state['pending'] is not None:
            raise BrokerIntegrityError('incomplete broker operation requires host reconciliation; automatic retry refused')

    def _load(self, db):
        state = {'checkpoint': -1, 'attempted_calls': 0, 'completed_calls': 0,
                 'pending': None, 'notes': {}, 'events': [], 'head': '0' * 64}
        try:
            metadata = dict(db.execute('SELECT key,value FROM metadata'))
            if metadata.get('config') != self._config_text:
                raise BrokerIntegrityError('broker configuration integrity failure')
            for seq, raw in db.execute('SELECT seq,payload FROM events ORDER BY seq'):
                event = json.loads(raw)
                if (event['seq'] != seq or seq != len(state['events']) + 1 or
                        event['previous'] != state['head'] or
                        event['id'] != _digest({k: v for k, v in event.items() if k != 'id'})):
                    raise BrokerIntegrityError('broker event integrity failure')
                data = event['data']
                if event['kind'] == 'started':
                    if state['pending'] is not None or data['checkpoint'] != state['checkpoint']:
                        raise BrokerIntegrityError('invalid broker operation order')
                    if data['operation'] == 'dispatch':
                        state['attempted_calls'] += 1
                        if data['call_number'] != state['attempted_calls']:
                            raise BrokerIntegrityError('invalid broker call numbering')
                    elif data['operation'] != 'release':
                        raise BrokerIntegrityError('invalid broker operation')
                    state['pending'] = event
                elif event['kind'] == 'completed':
                    pending = state['pending']
                    if pending is None or data['operation_id'] != pending['id']:
                        raise BrokerIntegrityError('broker completion without matching start')
                    output = data['response']
                    wire = _json(output).encode('utf-8')
                    if data['response_sha256'] != hashlib.sha256(wire).hexdigest() or data['response_bytes'] != len(wire):
                        raise BrokerIntegrityError('broker response integrity failure')
                    request = pending['data']
                    if request['operation'] == 'dispatch':
                        state['completed_calls'] += 1
                        if output['ok'] and request['method'] == 'write_note':
                            note = output['result']
                            state['notes'].setdefault(note['note_id'], []).append(note)
                    elif output['ok']:
                        checkpoint = request['target_checkpoint']
                        if type(checkpoint) is not int or checkpoint < max(0, state['checkpoint']):
                            raise BrokerIntegrityError('invalid broker release chronology')
                        state['checkpoint'] = checkpoint
                    state['pending'] = None
                else:
                    raise BrokerIntegrityError('unknown broker capture event')
                state['events'].append(event)
                state['head'] = event['id']
            if metadata.get('head') != _json({'seq': len(state['events']), 'id': state['head']}):
                raise BrokerIntegrityError('broker capture head was changed or truncated')
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise BrokerIntegrityError('malformed broker capture') from exc
        return state

    @staticmethod
    def _append(db, state, kind, data):
        event = {'seq': len(state['events']) + 1, 'previous': state['head'],
                 'kind': kind, 'data': data, 'at_ns': time.time_ns()}
        event['id'] = _digest(event)
        db.execute('INSERT INTO events VALUES (?,?)', (event['seq'], _json(event)))
        db.execute("UPDATE metadata SET value=? WHERE key='head'",
                   (_json({'seq': event['seq'], 'id': event['id']}),))
        return event

    def _operate(self, operation, details, action):
        with self._lock:
            started = time.perf_counter_ns()
            with self._db() as db:
                state = self._load(db)
                self._complete(state)
                data = dict(details, operation=operation, checkpoint=state['checkpoint'])
                if operation == 'dispatch':
                    data['call_number'] = state['attempted_calls'] + 1
                event = self._append(db, state, 'started', data)
            # The durable pending start prevents a second instance/process from
            # running another operation while this callback is active.
            private_error = None
            try:
                if operation == 'dispatch' and self._budget is not None:
                    self._budget.attempt_call('broker:' + _digest(str(self._directory))[:16] + ':' + str(data['call_number']),
                                              channel='broker')
                self._aligned(state)
                result = action(state, data)
                response = {'ok': True, 'result': result}
            except Exception as exc:
                private_error = {'type': type(exc).__name__, 'message': str(exc)}
                response = {'ok': False, 'error': {'type': type(exc).__name__,
                    'message': _public_error(exc)}}
            response.update(call_id=event['id'], checkpoint=(data['target_checkpoint']
                if operation == 'release' and response['ok'] else state['checkpoint']))
            if operation == 'dispatch':
                response['call_number'] = data['call_number']
            wire = _json(response).encode('utf-8')
            with self._db() as db:
                state = self._load(db)
                if state['pending'] is None or state['pending']['id'] != event['id']:
                    raise BrokerIntegrityError('broker pending operation changed')
                self._append(db, state, 'completed', {'operation_id': event['id'], 'response': response,
                    'private_error': private_error,
                    'response_sha256': hashlib.sha256(wire).hexdigest(), 'response_bytes': len(wire),
                    'prewrite_duration_ns': time.perf_counter_ns() - started})
            return response

    def _aligned(self, state):
        # A release can fail after one component commits. Detect that before
        # every further tool/release, including in the same Python instance.
        if self._evidence.audit()['checkpoint'] != state['checkpoint']:
            raise BrokerIntegrityError('broker and evidence release checkpoints differ; host reconciliation required')
        if self._world and self._has_world() and self._world.current()['evaluation_time'] != state['checkpoint']:
            raise BrokerIntegrityError('broker and world clocks differ; host reconciliation required')

    def _has_world(self):
        try:
            self._world.current()
            return True
        except ValueError as exc:
            if str(exc) == 'session has no compiled snapshot':
                return False
            raise

    @staticmethod
    def _checkpoint(checkpoint):
        return 'C' + str(checkpoint)

    def release(self, checkpoint):
        """Host-only release. Participants cannot select either clock or prefix."""
        def advance(state, data):
            _require(type(checkpoint) is int and checkpoint >= max(0, state['checkpoint']),
                     'release checkpoint must be a nonnegative monotonic integer')
            released = self._evidence.release(checkpoint)
            world = self._world.advance([], evaluation_time=checkpoint,
                checkpoint=self._checkpoint(checkpoint)) if self._world and self._has_world() else None
            return {'checkpoint': checkpoint, 'release': released,
                    'snapshot_id': world['snapshot_id'] if world else None}
        return self._operate('release', {'target_checkpoint': checkpoint}, advance)

    def dispatch(self, method, arguments):
        """Only this closed dispatcher belongs in the participant tool transport."""
        try:
            captured = json.loads(_json({'method': method, 'arguments': arguments}))
        except (TypeError, ValueError) as exc:
            captured = {'method': method if isinstance(method, str) else repr(method),
                        'arguments': {'invalid_non_json_arguments': repr(arguments)[:4096]},
                        'serialization_error': str(exc)}

        def execute(state, data):
            if self._budget is None:
                _require(data['call_number'] <= self._max_calls, 'total broker tool-call budget exhausted')
            _require(state['checkpoint'] >= 0, 'host has not released a checkpoint')
            _require('serialization_error' not in captured, 'tool arguments must be JSON')
            _require(isinstance(captured['method'], str) and captured['method'] in
                     {tool['name'] for tool in self.tool_definitions()}, 'tool is not exposed to this arm')
            return self._execute(captured['method'], captured['arguments'], state)
        response = self._operate('dispatch', captured, execute)
        if self._budget is not None:
            from .budget import BudgetExceeded
            try:
                self._budget.observe_storage()
            except BudgetExceeded:
                # The already committed operation/returned bytes remain exact.
                # The host checks the shared ledger before further generation.
                pass
        return response

    def _execute(self, method, arguments, state):
        checkpoint = state['checkpoint']
        label = self._checkpoint(checkpoint)
        if method in ('list_sources', 'list_notes', 'current'):
            _args(arguments)
            if method == 'list_sources':
                return self._evidence.list_sources()
            if method == 'current':
                _require(self._has_world(), 'no maintained state yet; ingest released sources or register a query first')
                return self._world.current()
            return [{k: v for k, v in notes[-1].items() if k != 'content'}
                    for _, notes in sorted(state['notes'].items())]
        if method == 'read':
            _args(arguments, ('source_id',))
            return self._evidence.read(arguments['source_id'])
        if method in ('search', 'request'):
            _args(arguments, ('query',))
            return self._evidence.search(arguments['query']) if method == 'search' else self._evidence.request(arguments['query'])
        if method == 'write_note':
            _args(arguments, ('note_id', 'content'))
            _note_id(arguments['note_id'])
            _require(isinstance(arguments['content'], str), 'note content must be text')
            wire = arguments['content'].encode('utf-8')
            return dict(arguments, version=len(state['notes'].get(arguments['note_id'], [])) + 1,
                        checkpoint=checkpoint, byte_length=len(wire), sha256=hashlib.sha256(wire).hexdigest())
        if method == 'read_note':
            _args(arguments, ('note_id',), ('version',))
            _note_id(arguments['note_id'])
            notes = state['notes'].get(arguments['note_id'], [])
            _require(bool(notes), 'note is not available')
            version = arguments.get('version', len(notes))
            _require(type(version) is int and 1 <= version <= len(notes), 'note version is not available')
            return deepcopy(notes[version - 1])
        if method == 'ingest':
            _args(arguments, ('source_ids',))
            ids = arguments['source_ids']
            _require(isinstance(ids, list) and bool(ids) and all(isinstance(i, str) for i in ids),
                     'source_ids must be a nonempty array of strings')
            _require(len(set(ids)) == len(ids), 'source_ids must be unique within a request')
            # Uniform rejection does not reveal whether a forbidden ID is future,
            # absent or a path. Validate the complete batch before raw exposure.
            _require(all(i in self._sources and self._sources[i]['available_at'] <= checkpoint for i in ids),
                     'source is not available through this interface')
            sources = []
            for source_id in ids:
                source = deepcopy(self._sources[source_id])
                content = self._evidence.read(source_id)
                delivery = self._evidence.audit()['events'][-1]
                _require(delivery.get('accepted') is True and delivery.get('matched_ids') == [source_id]
                         and content == source['content'],
                         'raw source could not be delivered within the evidence budget')
                sources.append(source)
            return self._world.advance(sources, evaluation_time=checkpoint, checkpoint=label)
        if method == 'query':
            _args(arguments, ('queries',))
            return self._world.ensure_queries(arguments['queries'], evaluation_time=checkpoint)
        if method == 'catalog':
            _args(arguments, optional=('source_id', 'subject', 'predicate', 'scope', 'offset', 'limit'))
            for key in ('source_id', 'subject', 'predicate', 'scope'):
                if key in arguments:
                    _require(isinstance(arguments[key], str) and bool(arguments[key].strip()),
                             'catalog filters must be nonempty strings')
            offset, limit = arguments.get('offset', 0), arguments.get('limit', 10)
            _require(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 25,
                     'catalog offset must be nonnegative and limit must be between 1 and 25')
            return self._world.catalog(**arguments)
        if method == 'inspect':
            _args(arguments, ('assessment_id',))
            _require(isinstance(arguments['assessment_id'], str), 'assessment_id must be a string')
            _require(self._has_world(), 'no maintained state yet; ingest released sources or register a query first')
            current = self._world.current()
            world = current['world']
            assessment_id = arguments['assessment_id']
            _require(assessment_id in world['assessments'], 'assessment is not present in current state')
            return {'snapshot_id': current['snapshot_id'], 'history_id': current['history_id'],
                    **{key: world[key] for key in ('evaluation_time', 'context_id', 'history_head',
                                                  'history_prefix', 'semantic_digest')},
                    'assessment_id': assessment_id, 'assessment': deepcopy(world['assessments'][assessment_id]),
                    'query': next((deepcopy(query) for query in current['queries']
                                   if 'shared:' + query['id'] == assessment_id), None),
                    'query_resolution': deepcopy(current.get('query_resolution', {}).get(
                        assessment_id.removeprefix('shared:')))}
        if method == 'reassess':
            _args(arguments, ('recommendation_id',))
            return self._decision.reassess(arguments['recommendation_id'], checkpoint=label)
        if method == 'commit':
            required = ('commitment',) if self._arm == 'control' else ('commitment', 'decision_rule', 'decisive_conditions')
            _args(arguments, required)
            if self._arm == 'control':
                return self._decision.commit_control(arguments['commitment'], checkpoint=label)
            return self._decision.commit_mc(arguments['commitment'], arguments['decision_rule'],
                                            arguments['decisive_conditions'], checkpoint=label)
        if method == 'publish':
            _args(arguments, ('commitment_id', 'prose'))
            return self._decision.publish(arguments['commitment_id'], arguments['prose'], checkpoint=label)
        raise ValueError('tool is not exposed to this arm')

    def audit(self):
        """Host-only complete custody and capture; contains participant-private state."""
        with self._lock, self._db() as db:
            state = self._load(db)
        return {'version': VERSION, 'arm': self._arm, 'checkpoint': state['checkpoint'],
                'attempted_calls': state['attempted_calls'], 'completed_calls': state['completed_calls'],
                'max_calls': self._max_calls, 'pending': state['pending'], 'events': state['events'],
                'evidence': self._evidence.audit(), 'world': self._world.audit() if self._world else None,
                'decisions': self._decision.events, 'decision_reopen_verification': self._decision.verification_stats,
                'qualification': 'DEVELOPMENT_ONLY_NOT_RUNTIME_ISOLATION'}

    def tool_definitions(self):
        """Neutral runtime schemas; no task facts, expected values or worked cases."""
        string = {'type': 'string'}
        array = {'type': 'array', 'items': string}
        schemas = [
            ('list_sources', 'List currently released source identifiers.', {}),
            ('read', 'Read a currently released source by its exact identifier.', {'source_id': string}),
            ('search', 'Search currently released source content with lexical terms.', {'query': string}),
            ('request', 'Retrieve current records by lexical terms or the id: prefix.', {'query': string}),
            ('write_note', 'Save ordinary UTF-8 material as a new retained version, including notes, scripts, CSV tables or JSON.', {'note_id': string, 'content': string}),
            ('read_note', 'Read a saved ordinary note, optionally by version.', {'note_id': string, 'version': {'type': 'integer', 'minimum': 1}}),
            ('list_notes', 'List latest saved ordinary-note metadata.', {}),
            ('publish', 'Submit prose linked to an operative prior commitment.', {'commitment_id': string, 'prose': string})]
        shared = {'type': 'object', 'additionalProperties': False,
                  'required': ['recommendation_id', 'action', 'status', 'scope', 'key_basis_refs'],
                  'properties': {'recommendation_id': string, 'action': string, 'status': string,
                    'scope': {'anyOf': [{'type': 'string'}, {'type': 'object'}]}, 'key_basis_refs': array}}
        commit = {'commitment': shared}
        if self._arm == 'mc':
            branch = {'type': 'object', 'additionalProperties': False,
                      'required': ['action', 'status'], 'properties': {'action': string, 'status': string}}
            node = {'type': 'object', 'description': 'One leaf {condition,requires} or one nested {all:[nodes]} or {any:[nodes]}.',
                    'properties': {'condition': string, 'requires': {'enum': ['true', 'false']},
                                   'all': {'type': 'array', 'items': {'type': 'object'}, 'minItems': 1},
                                   'any': {'type': 'array', 'items': {'type': 'object'}, 'minItems': 1}},
                    'additionalProperties': False}
            commit.update(decision_rule={'type': 'object', 'additionalProperties': False,
                'required': ['version', 'when', 'then', 'otherwise'], 'properties': {
                    'version': {'const': 'mc-decision-rule/1'}, 'when': node, 'then': branch, 'otherwise': branch}},
                decisive_conditions={'type': 'array', 'minItems': 1, 'maxItems': 32, 'items': {
                    'type': 'object', 'additionalProperties': False, 'required': ['id', 'assessment_id', 'equals'],
                    'properties': {'id': string, 'assessment_id': string,
                                   'equals': {'type': ['string', 'number', 'boolean', 'null']}}}})
            query = {'type': 'object', 'additionalProperties': False, 'required': ['id', 'subject', 'predicate'],
                     'properties': {key: string for key in ('id', 'subject', 'predicate', 'scope', 'value_path')}}
            schemas += [
                ('ingest', 'Interpret exact released source IDs into maintained state.', {'source_ids': array}),
                ('query', 'Register immutable scalar query selectors over maintained evidence.', {'queries': {'type': 'array', 'items': query}}),
                ('catalog', 'Discover exact admitted selectors and scalar value paths; paginate with next_offset. Includes older/expired provisional claims, not a current-truth verdict. Omit value_path when absent from selector.',
                    {**{key: string for key in ('source_id', 'subject', 'predicate', 'scope')},
                     'offset': {'type': 'integer', 'minimum': 0}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 25}}),
                ('current', 'Read the current persisted world and native assessments.', {}),
                ('inspect', 'Read one full current native assessment including its receipt and snapshot identity.', {'assessment_id': string}),
                ('reassess', 'Evaluate the inherited decision rule against current state.', {'recommendation_id': string})]
        schemas.append(('commit', 'Record the next operative recommendation before prose.', commit))
        return [{'name': name, 'description': description, 'inputSchema': {
                    'type': 'object', 'additionalProperties': False, 'properties': deepcopy(properties),
                    'required': [key for key in properties if name != 'catalog' and not (name == 'read_note' and key == 'version')]}}
                for name, description, properties in schemas]
