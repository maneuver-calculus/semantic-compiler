"""Host-owned aggregate resource accounting for one arm history.

Tool admission is enforced before side effects. Token and storage limits are
observed boundaries, not a claim of provider-side generation limits or an OS
disk quota. Every reported overrun and denied attempt remains in the ledger.
"""
from contextlib import closing, contextmanager
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import threading
import time


VERSION = 'mc-world.product-budget/1'


class BudgetExceeded(ValueError):
    """Observed resource exhaustion; incomplete work is not a semantic error."""


class BudgetIntegrityError(ValueError):
    """Accounting cannot support a metered result; fail closed."""


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def _sha(value):
    return hashlib.sha256(_json(value).encode('utf-8')).hexdigest()


def _positive(value, label):
    if type(value) is not int or value < 1:
        raise ValueError(label + ' must be a positive integer')


class ProductBudget:
    """One ledger shared by participant, helpers and the closed tool broker.

    `stream_id` identifies a runtime instance; the provider thread ID further
    separates cumulative counters. Keep both stable across continuation turns.
    Helpers use distinct stream IDs. Never charge a usage snapshot twice by
    adding totals: record_usage derives monotonic input/output deltas itself.
    """

    def __init__(self, directory, *, history_root, storage_limit=1024 ** 3):
        _positive(storage_limit, 'storage_limit')
        self.directory = Path(directory).absolute()
        self.history_root = Path(history_root).absolute()
        if not self.directory.is_relative_to(self.history_root):
            raise ValueError('budget ledger must be inside the charged history root')
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'budget.sqlite3'
        self.seal = self.directory / 'budget.manifest.json'
        self.config = {'version': VERSION, 'history_root': str(self.history_root), 'storage_limit': storage_limit,
            'token_basis': 'provider cumulative inputTokens plus outputTokens; cached/reasoning subsets not added',
            'token_enforcement': 'PROVIDER_EVENT_BOUNDARY', 'storage_enforcement': 'HOST_OPERATION_BOUNDARY',
            'tool_enforcement': 'BEFORE_DISPATCH_SIDE_EFFECTS'}
        self._config_text = _json(self.config)
        self._lock = threading.RLock()
        if self.path.exists() != self.seal.exists():
            raise BudgetIntegrityError('incomplete budget custody files')
        if not self.path.exists():
            with self.seal.open('x', encoding='utf-8') as stream:
                stream.write(self._config_text)
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute('CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
                db.execute('CREATE TABLE events (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
                db.executemany('INSERT INTO metadata VALUES (?,?)', [('config', self._config_text),
                    ('head', _json({'seq': 0, 'id': '0' * 64}))])
                for operation in ('UPDATE', 'DELETE'):
                    db.execute(f"CREATE TRIGGER immutable_events_{operation} BEFORE {operation} ON events BEGIN SELECT RAISE(ABORT, 'append-only budget capture'); END")
        self.audit()

    @contextmanager
    def _db(self):
        with self._lock:
            if not self.path.is_file() or not self.seal.is_file() or self.seal.read_text(encoding='utf-8') != self._config_text:
                raise BudgetIntegrityError('budget custody/configuration changed')
            db = sqlite3.connect(self.path, timeout=30)
            try:
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    yield db
            except sqlite3.DatabaseError as error:
                raise BudgetIntegrityError('invalid budget database') from error
            finally:
                db.close()

    @staticmethod
    def _apply(state, event):
        kind, data = event['kind'], event['data']
        active = state['products'].get(state['active'])
        if kind == 'begin':
            state['active'] = data['product_id']
            state['products'][data['product_id']] = dict(data, attempted_calls=0, admitted_calls=0,
                metered_tokens=0, input_tokens=0, output_tokens=0, cached_input_tokens=0,
                metering_errors=[], usage_observations=0, requests={}, denials=[], completion=None,
                history_storage_bytes=state['storage_bytes'])
        elif kind == 'call':
            active['attempted_calls'] += 1
            active['admitted_calls'] += int(data['admitted'])
            state['call_ids'].add(data['call_id'])
            if not data['admitted']:
                active['denials'].append(data)
        elif kind == 'model_request':
            state['request_ids'].add(data['request_id'])
            if data['admitted']:
                active['requests'][data['request_id']] = dict(data, usage_observed=False, completed=False)
            else:
                active['denials'].append(data)
        elif kind == 'model_completed':
            active['requests'][data['request_id']]['completed'] = True
        elif kind == 'usage':
            state['streams'][data['key']] = data['counters']
            active['input_tokens'] += data['input_delta']
            active['output_tokens'] += data['output_delta']
            active['metered_tokens'] += data['input_delta'] + data['output_delta']
            if active['cached_input_tokens'] is not None and data['cached_delta'] is not None:
                active['cached_input_tokens'] += data['cached_delta']
            else:
                active['cached_input_tokens'] = None
            active['usage_observations'] += 1
            for request in active['requests'].values():
                if request['stream_id'] == data['stream_id']:
                    request['usage_observed'] = True
        elif kind == 'invalid_usage':
            active['metering_errors'].append(data)
        elif kind == 'storage':
            state['storage_bytes'] = data['bytes']
            if active:
                active['history_storage_bytes'] = max(active['history_storage_bytes'], data['bytes'])
        elif kind == 'finish':
            active['completion'] = data['completion']
            state['active'] = None
        else:
            raise BudgetIntegrityError('unknown budget event')

    def _load(self, db):
        state = {'active': None, 'products': {}, 'streams': {}, 'call_ids': set(), 'request_ids': set(),
                 'storage_bytes': 0, 'events': [], 'head': '0' * 64}
        try:
            metadata = dict(db.execute('SELECT key,value FROM metadata'))
            if metadata.get('config') != self._config_text:
                raise BudgetIntegrityError('budget configuration mismatch')
            for seq, payload in db.execute('SELECT seq,payload FROM events ORDER BY seq'):
                event = json.loads(payload)
                if (seq != len(state['events']) + 1 or event['seq'] != seq or event['previous'] != state['head']
                        or event['id'] != _sha({k: v for k, v in event.items() if k != 'id'})):
                    raise BudgetIntegrityError('budget hash chain mismatch')
                self._apply(state, event)
                state['events'].append(event)
                state['head'] = event['id']
            if metadata.get('head') != _json({'seq': len(state['events']), 'id': state['head']}):
                raise BudgetIntegrityError('budget head changed or truncated')
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
            raise BudgetIntegrityError('malformed budget capture') from error
        return state

    def _append(self, db, state, kind, data):
        event = {'seq': len(state['events']) + 1, 'previous': state['head'],
                 'kind': kind, 'data': data, 'at_ns': time.time_ns()}
        event['id'] = _sha(event)
        db.execute('INSERT INTO events VALUES (?,?)', (event['seq'], _json(event)))
        db.execute("UPDATE metadata SET value=? WHERE key='head'", (_json({'seq': event['seq'], 'id': event['id']}),))
        self._apply(state, event)
        state['events'].append(event)
        state['head'] = event['id']

    @staticmethod
    def _active(state):
        if state['active'] is None:
            raise BudgetIntegrityError('no active product budget')
        return state['products'][state['active']]

    def _denial(self, state, *, call=False):
        active = self._active(state)
        if active['metering_errors']:
            return 'METERING_INVALID'
        if active['metered_tokens'] >= active['token_limit']:
            return 'TOKEN_LIMIT'
        if state['storage_bytes'] >= self.config['storage_limit']:
            return 'STORAGE_LIMIT'
        if any(row['reason'] == 'CALL_LIMIT' for row in active['denials']):
            return 'CALL_LIMIT'
        if call and active['admitted_calls'] >= active['call_limit']:
            return 'CALL_LIMIT'
        return None

    @staticmethod
    def _raise_denial(reason):
        if reason == 'METERING_INVALID':
            raise BudgetIntegrityError('provider usage invalid; work cannot continue')
        if reason:
            raise BudgetExceeded('aggregate product budget exhausted: ' + reason)

    def begin_product(self, product_id, *, call_limit=150, token_limit=1000000):
        _positive(call_limit, 'call_limit')
        _positive(token_limit, 'token_limit')
        if not isinstance(product_id, str) or not product_id:
            raise ValueError('product_id must be nonempty text')
        with self._db() as db:
            state = self._load(db)
            if state['active'] is not None or product_id in state['products']:
                raise BudgetIntegrityError('finish the active product; previous product budgets cannot be reset')
            self._append(db, state, 'begin', {'product_id': product_id, 'call_limit': call_limit, 'token_limit': token_limit})

    def observe_storage(self):
        """Charge every file under history_root, including captures and this ledger.

        Shared read-only evidence should live outside this root. Symlinks,
        junctions and other reparse entries are rejected, never followed.
        """
        total = 0
        for directory, dirs, files in os.walk(self.history_root, followlinks=False):
            for name in dirs + files:
                path = Path(directory) / name
                info = path.lstat()
                if path.is_symlink() or getattr(info, 'st_file_attributes', 0) & 0x400:
                    raise BudgetIntegrityError('history storage contains a link/reparse entry')
                if name in files:
                    total += info.st_size
        with self._db() as db:
            state = self._load(db)
            self._append(db, state, 'storage', {'bytes': total})
        if total >= self.config['storage_limit']:
            raise BudgetExceeded('arm history storage budget exhausted')
        return total

    def _capture_storage(self):
        try:
            self.observe_storage()
        except BudgetExceeded:
            pass  # Already captured; denied attempt still needs its own event.

    def attempt_call(self, call_id, *, channel):
        self._capture_storage()
        with self._db() as db:
            state = self._load(db)
            self._active(state)
            if not isinstance(call_id, str) or not call_id or call_id in state['call_ids']:
                raise BudgetIntegrityError('tool call identifiers must be unique; automatic replay refused')
            if not isinstance(channel, str) or not channel:
                raise ValueError('call channel must be nonempty text')
            reason = self._denial(state, call=True)
            self._append(db, state, 'call', {'call_id': call_id, 'channel': channel, 'admitted': reason is None, 'reason': reason})
        self._raise_denial(reason)

    def before_model_request(self, stream_id, request_id):
        self._capture_storage()
        with self._db() as db:
            state = self._load(db)
            self._active(state)
            if not isinstance(stream_id, str) or not stream_id or not isinstance(request_id, str) or not request_id:
                raise ValueError('stream and request IDs must be nonempty text')
            if request_id in state['request_ids']:
                raise BudgetIntegrityError('model request identifier already recorded')
            reason = self._denial(state)
            self._append(db, state, 'model_request', {'stream_id': stream_id, 'request_id': request_id,
                'admitted': reason is None, 'reason': reason})
        self._raise_denial(reason)

    def record_usage(self, stream_id, event):
        """Persist provider notification params; record even over-limit usage.

        This method does not throw on a numerical overrun: transport must first
        retain/deliver any already-produced tool result, then call check().
        Malformed or regressing counters do raise after recording the failure.
        """
        problem = None
        with self._db() as db:
            state = self._load(db)
            self._active(state)
            try:
                if not isinstance(stream_id, str) or not stream_id:
                    raise ValueError('invalid stream ID')
                thread_id = event['threadId']
                counters = event['tokenUsage']['total']
                if not isinstance(thread_id, str) or not thread_id or not isinstance(counters, dict):
                    raise ValueError('invalid provider thread/counter object')
                incoming, outgoing = counters['inputTokens'], counters['outputTokens']
                if any(type(v) is not int or v < 0 for v in (incoming, outgoing)):
                    raise ValueError('input/output usage must be nonnegative integers')
                if counters.get('totalTokens') != incoming + outgoing:
                    raise ValueError('provider total does not equal input plus output')
                key = _json([stream_id, thread_id])
                prior = state['streams'].get(key, {'inputTokens': 0, 'outputTokens': 0, 'cachedInputTokens': 0})
                if incoming < prior['inputTokens'] or outgoing < prior['outputTokens']:
                    raise ValueError('cumulative provider counters regressed')
                cached = counters.get('cachedInputTokens')
                cached_delta = None
                if cached is not None:
                    if type(cached) is not int or not 0 <= cached <= incoming:
                        raise ValueError('cached input must be a subset of input')
                    if prior.get('cachedInputTokens') is not None:
                        cached_delta = cached - prior['cachedInputTokens']
                        if cached_delta < 0:
                            raise ValueError('cumulative cache counter regressed')
                self._append(db, state, 'usage', {'stream_id': stream_id, 'key': key,
                    'counters': deepcopy(counters), 'provider_event': deepcopy(event),
                    'input_delta': incoming - prior['inputTokens'], 'output_delta': outgoing - prior['outputTokens'],
                    'cached_delta': cached_delta})
            except (KeyError, TypeError, ValueError) as error:
                problem = str(error)
                self._append(db, state, 'invalid_usage', {'stream_id': stream_id,
                    'provider_event': deepcopy(event), 'error': problem})
        if problem is not None:
            raise BudgetIntegrityError('provider usage invalid: ' + problem)

    def complete_model_request(self, request_id):
        """Host marker after actual turn/completed and its usage was observed.

        An interrupted request cannot be certified by this method. Runtime
        callers must leave it open when generation/cleanup completion is unknown.
        """
        with self._db() as db:
            state = self._load(db)
            active = self._active(state)
            request = active['requests'].get(request_id)
            if request is None or request['completed']:
                raise BudgetIntegrityError('unknown or already completed model request')
            self._append(db, state, 'model_completed', {'request_id': request_id})

    def check(self):
        """Use after each provider event/operation to stop further work promptly."""
        self._capture_storage()
        with self._db() as db:
            reason = self._denial(self._load(db))
        self._raise_denial(reason)

    def _summary(self, product):
        result = deepcopy(product)
        result['metering_status'] = ('INVALID' if product['metering_errors'] else
            'MISSING' if any(not request['usage_observed'] for request in product['requests'].values()) else
            'PARTIAL' if any(not request['completed'] for request in product['requests'].values()) else 'COMPLETE')
        result['token_overrun'] = max(0, product['metered_tokens'] - product['token_limit'])
        result['storage_overrun'] = max(0, product['history_storage_bytes'] - self.config['storage_limit'])
        result['resource_status'] = ('RESOURCE_EXHAUSTED' if product['denials'] or result['token_overrun']
            or result['storage_overrun'] else 'WITHIN_OBSERVED_LIMITS')
        result.update(token_enforcement='PROVIDER_EVENT_BOUNDARY', storage_enforcement='HOST_OPERATION_BOUNDARY')
        return result

    def finish_product(self, completion):
        if not isinstance(completion, str) or not completion:
            raise ValueError('completion must be nonempty text')
        self._capture_storage()
        with self._db() as db:
            state = self._load(db)
            active = self._active(state)
            self._append(db, state, 'finish', {'completion': completion})
            return self._summary(active)

    def audit(self):
        with self._db() as db:
            state = self._load(db)
        products = {key: self._summary(value) for key, value in state['products'].items()}
        return {'config': deepcopy(self.config), 'active_product': state['active'], 'products': products,
            'history_metered_tokens': sum(p['metered_tokens'] for p in products.values()),
            'history_storage_bytes': state['storage_bytes'], 'events': state['events'], 'head': state['head']}
