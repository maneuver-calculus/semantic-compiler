"""Prospective decision capture over trusted, persisted native World IR snapshots.

This adapter certifies its input bindings and bounded evaluation, not the meaning
of extracted assertions, the completeness of chosen premises, or prose semantics.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import json
import sqlite3
import time

from mc_mvp.history import canonical, digest


RULE_VERSION = 'mc-decision-rule/1'
LEDGER_VERSION = 'mc-decision-ledger/1'
SHARED_FIELDS = {'recommendation_id', 'action', 'status', 'scope', 'key_basis_refs'}


class DecisionError(ValueError):
    """A rejected submission, preserved in the ledger when it is intact."""


def _require(test, message):
    if not test:
        raise DecisionError(message)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _semantic_body(world):
    return {key: value for key, value in world.items() if key != 'execution_stats'}


def _shared(value):
    _require(isinstance(value, dict) and set(value) == SHARED_FIELDS,
             'commitment requires exactly the five shared fields')
    _require(all(_text(value[k]) for k in ('recommendation_id', 'action', 'status')),
             'shared recommendation_id, action and status must be nonempty strings')
    _require(isinstance(value['scope'], (str, dict)) and bool(value['scope']),
             'shared scope must be a nonempty string or object')
    _require(isinstance(value['key_basis_refs'], list) and
             all(_text(item) for item in value['key_basis_refs']),
             'shared key_basis_refs must be an array of strings')


def _rule(rule, conditions):
    _require(isinstance(conditions, list) and 1 <= len(conditions) <= 32,
             'decisive_conditions requires 1..32 conditions')
    names = set()
    for condition in conditions:
        _require(isinstance(condition, dict) and
                 set(condition) == {'id', 'assessment_id', 'equals'},
                 'condition must contain only id, assessment_id and equals')
        _require(_text(condition['id']) and _text(condition['assessment_id']) and
                 condition['id'] not in names, 'invalid or duplicate condition identity')
        _require(condition['equals'] is None or
                 type(condition['equals']) in (str, int, float, bool),
                 'condition equality must compare a JSON scalar')
        names.add(condition['id'])
    _require(isinstance(rule, dict) and set(rule) == {'version', 'when', 'then', 'otherwise'}
             and rule['version'] == RULE_VERSION, 'unsupported decision rule schema/version')
    for branch in ('then', 'otherwise'):
        _require(isinstance(rule[branch], dict) and set(rule[branch]) == {'action', 'status'}
                 and all(_text(v) for v in rule[branch].values()),
                 'rule branches require action and status')
    visited = []
    used = set()

    def visit(node, depth=0):
        visited.append(node)
        _require(len(visited) <= 128 and depth <= 8, 'decision rule exceeds size/depth bounds')
        _require(isinstance(node, dict), 'rule node must be an object')
        if set(node) == {'condition', 'requires'}:
            _require(node['condition'] in names and node['requires'] in ('true', 'false'),
                     'rule condition is undeclared or prerequisite is invalid')
            used.add(node['condition'])
            return
        _require(len(node) == 1 and next(iter(node)) in ('all', 'any'),
                 'rule supports only all, any and explicit true/false prerequisites')
        children = next(iter(node.values()))
        _require(isinstance(children, list) and 1 <= len(children) <= 32,
                 'rule conjunction/disjunction requires 1..32 children')
        for child in children:
            visit(child, depth + 1)

    visit(rule['when'])
    _require(used == names, 'all decisive conditions must occur in the decision rule')


def _world(value):
    _require(isinstance(value, dict) and all(k in value for k in
             ('snapshot_id', 'history_id', 'world')), 'trusted world envelope is incomplete')
    world = value['world']
    _require(_text(value['history_id']) and isinstance(world, dict), 'invalid world/history identity')
    body = _semantic_body(world)
    _require(digest(body) == value['snapshot_id'], 'snapshot ID does not match current world')
    _require(world.get('semantic_digest') == digest({k: v for k, v in body.items()
             if k != 'semantic_digest'}), 'world semantic digest mismatch')
    _require(world.get('schema_version') == 'mc-world-ir/1.0.0' and
             type(world.get('evaluation_time')) is int and
             type(world.get('history_prefix')) is int and world['history_prefix'] > 0 and
             _text(world.get('history_head')) and _text(world.get('context_id')) and
             isinstance(world.get('assessments'), dict), 'incomplete native world binding')
    return deepcopy(value)


def _state(row, expected, time):
    dimensions = row['dimensions']
    if dimensions.get('conflict') == 'contested':
        return 'contested'
    if dimensions.get('freshness') == 'stale':
        return 'stale'
    usable = []
    for env in row['support_environments']:
        d = env['dimensions']
        start, end = env['valid_time']
        if (start <= time and (end is None or time < end) and
                d.get('support') == 'active' and d.get('conflict') == 'clear' and
                d.get('freshness') == 'fresh' and d.get('observability') == 'observable' and
                d.get('validation') in ('provisional', 'validated') and
                d.get('trust') in ('unreported', 'trusted') and d.get('availability') == 'up'):
            usable.append(env)
    if not row.get('established') or not usable or len(row['value']) != 1:
        return 'unknown'
    value = row['value'][0]
    # Native policy/absence operations use uncertainty sentinel values. Such a
    # value cannot become supported false through an inequality comparison.
    if (isinstance(value, str) and value.casefold() in
            ('unknown', 'unmodeled', 'unreported', 'undetermined')) or isinstance(value, (list, dict)):
        return 'unknown'
    # canonical equality keeps a Boolean distinct from the integers 0 and 1.
    return 'true' if canonical(row['value'][0]) == canonical(expected) else 'false'


def _evaluate(rule, bindings):
    requirements = []

    def evaluate(node):
        if 'condition' in node:
            actual = bindings[node['condition']]['state']
            state = ('true' if actual == node['requires'] else 'false') if actual in ('true', 'false') else actual
            requirements.append({'condition': node['condition'], 'requires': node['requires'],
                                 'actual_state': actual, 'state': state})
            return {'condition': node['condition'], 'requires': node['requires'], 'state': state}
        operator, children = next(iter(node.items()))
        evaluated = [evaluate(child) for child in children]
        states = [child['state'] for child in evaluated]
        if operator == 'all' and 'false' in states:
            state = 'false'
        elif operator == 'any' and 'true' in states:
            state = 'true'
        elif all(s == ('true' if operator == 'all' else 'false') for s in states):
            state = states[0]
        else:
            state = next(s for s in ('contested', 'stale', 'unknown') if s in states)
        return {operator: evaluated, 'state': state}

    tree = evaluate(rule['when'])
    satisfied = tree['state'] == 'true'

    def blockers(node):
        if node['state'] == 'true':
            return set()
        if 'condition' in node:
            return {node['condition']}
        children = node['all'] if 'all' in node else node['any']
        return set().union(*(blockers(child) for child in children))

    return {'version': RULE_VERSION, 'state': tree['state'], 'satisfied': satisfied,
            'selected_branch': 'then' if satisfied else 'otherwise',
            'result': deepcopy(rule['then' if satisfied else 'otherwise']),
            'requirements': requirements, 'tree': tree,
            'blockers': sorted(blockers(tree))}


class DecisionAdapter:
    """Append-only capture. Callbacks belong to the trusted service, never participants.

    MC requires both a current-world reader and a durable-snapshot reader. Control
    needs neither. SQLite transaction serialization prevents concurrent ledger
    forks; deployment must also serialize world updates with decision calls.
    """

    def __init__(self, directory, world_reader=None, snapshot_reader=None):
        verification_start = time.perf_counter_ns()
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'decisions.sqlite3'
        self.world_reader = world_reader
        self.snapshot_reader = snapshot_reader
        with self._connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
            for operation in ('UPDATE', 'DELETE'):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_events_{operation} BEFORE {operation} ON events BEGIN SELECT RAISE(ABORT, 'append-only decisions'); END")
            events = self._load(db)
        # Reopen validates every previously sealed native binding. Read costs of
        # this integrity check are additional to ordinary decision evaluation.
        archived = {}
        checks = 0
        for event in events:
            extension = event['payload'].get('extension')
            if extension is None:
                continue
            _require(callable(self.snapshot_reader), 'MC ledger reopen requires a trusted snapshot reader')
            identity = extension['state_snapshot']
            snapshot_id = identity['snapshot_id']
            if snapshot_id not in archived:
                saved = self.snapshot_reader(snapshot_id)
                if isinstance(saved, dict) and 'world' not in saved:
                    saved = {'snapshot_id': snapshot_id, 'history_id': identity['history_id'], 'world': saved}
                archived[snapshot_id] = _world(saved)
            saved = archived[snapshot_id]
            _require(self._snapshot_identity(saved) == identity and
                     self._extension(extension['decision_rule'], extension['decisive_conditions'], saved) == extension,
                     'archived snapshot/decision binding integrity failure')
            checks += 1
        self.verification_stats = {'snapshot_reads': len(archived), 'extensions_recomputed': checks,
                                  'duration_ns': time.perf_counter_ns() - verification_start}

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _load(db):
        events = []
        previous = '0' * 64
        try:
            for seq, encoded in db.execute('SELECT seq,payload FROM events ORDER BY seq'):
                event = json.loads(encoded)
                body = {k: v for k, v in event.items() if k != 'id'}
                _require(seq == len(events) + 1 == event['seq'] and
                         event['previous'] == previous and digest(body) == event['id'] and
                         event['version'] == LEDGER_VERSION, 'decision ledger integrity failure')
                previous = event['id']
                events.append(event)
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise DecisionError('decision ledger integrity failure') from exc
        return events

    @property
    def events(self):
        with self._connect() as db:
            return self._load(db)

    def _run(self, operation, attempted, checkpoint, callback):
        started_at_ns, started = time.time_ns(), time.perf_counter_ns()
        failure = None
        audit = {'state_reads': [], 'rule_evaluations': []}
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            events = self._load(db)
            try:
                captured = json.loads(canonical(attempted))
                _require(_text(checkpoint), 'checkpoint must be a nonempty string')
                kind, payload = callback(events, captured, audit)
            except Exception as exc:
                failure = DecisionError(str(exc))
                try:
                    captured = json.loads(canonical(attempted))
                except (ValueError, TypeError):
                    captured = {'unserializable_attempt': repr(attempted)[:4096]}
                kind, payload = 'failure', {'operation': operation, 'attempt': captured,
                                           'error': str(exc), 'error_type': type(exc).__name__}
            if audit['state_reads'] or audit['rule_evaluations']:
                payload['capture'] = audit
            identity_field = {'commitment': 'commitment_id', 'reassessment': 'reassessment_id',
                              'publication': 'publication_id'}.get(kind)
            if identity_field:
                payload[identity_field] = digest({k: v for k, v in payload.items() if k != identity_field})
            event = {'version': LEDGER_VERSION, 'seq': len(events) + 1,
                     'previous': events[-1]['id'] if events else '0' * 64,
                     'kind': kind, 'checkpoint': checkpoint if isinstance(checkpoint, str) else repr(checkpoint),
                     'started_at_ns': started_at_ns, 'recorded_at_ns': time.time_ns(),
                     'prewrite_duration_ns': time.perf_counter_ns() - started,
                     'payload': payload}
            event['id'] = digest(event)
            db.execute('INSERT INTO events VALUES (?,?)', (event['seq'], canonical(event)))
        if failure is not None:
            raise failure
        return deepcopy(payload)

    @staticmethod
    def _latest(events, recommendation_id):
        return next((e['payload'] for e in reversed(events) if e['kind'] == 'commitment' and
                     e['payload']['commitment']['recommendation_id'] == recommendation_id), None)

    def _current(self, audit):
        _require(callable(self.world_reader) and callable(self.snapshot_reader),
                 'MC requires trusted current-world and durable-snapshot readers')
        raw = self.world_reader()
        audit['state_reads'].append(deepcopy(raw))
        current = _world(raw)
        saved = self.snapshot_reader(current['snapshot_id'])
        if isinstance(saved, dict) and 'world' not in saved:
            saved = {'snapshot_id': current['snapshot_id'], 'history_id': current['history_id'], 'world': saved}
        saved = _world(saved)
        _require(saved['history_id'] == current['history_id'] and
                 saved['snapshot_id'] == current['snapshot_id'] and
                 _semantic_body(saved['world']) == _semantic_body(current['world']),
                 'current snapshot does not match persisted snapshot')
        return current

    @staticmethod
    def _snapshot_identity(current):
        world = current['world']
        return dict(snapshot_id=current['snapshot_id'], history_id=current['history_id'],
                    **{k: world[k] for k in ('history_head', 'history_prefix', 'context_id',
                                           'evaluation_time', 'semantic_digest')})

    def _extension(self, rule, conditions, current, audit=None):
        _rule(rule, conditions)
        world = current['world']
        snapshot = self._snapshot_identity(current)
        bindings = {}
        for condition in conditions:
            assessment_id = condition['assessment_id']
            _require(assessment_id in world['assessments'], 'condition assessment is not present in current world')
            row = world['assessments'][assessment_id]
            receipt = row.get('receipt')
            _require(isinstance(receipt, dict) and receipt.get('id') ==
                     digest({k: v for k, v in receipt.items() if k != 'id'}),
                     'missing or invalid assessment receipt')
            _require(receipt.get('evaluation_time') == world['evaluation_time'] and
                     receipt.get('context_id') == world['context_id'] and
                     receipt.get('input_fingerprint') == row.get('input_fingerprint') and
                     receipt.get('rule_id') == row.get('id') and
                     assessment_id == row.get('scope', '') + ':' + row.get('id', ''),
                     'stale or mismatched assessment receipt binding')
            _require(isinstance(row.get('dimensions'), dict) and isinstance(row.get('value'), list) and
                     isinstance(row.get('support_environments'), list), 'incomplete native assessment')
            bindings[condition['id']] = dict(snapshot, assessment_id=assessment_id,
                scope=row['scope'], value=deepcopy(row['value']), dimensions=deepcopy(row['dimensions']),
                receipt=deepcopy(receipt), assessment=deepcopy(row),
                state=_state(row, condition['equals'], world['evaluation_time']))
        result = {'decision_rule': deepcopy(rule), 'decisive_conditions': deepcopy(conditions),
                  'state_snapshot': snapshot, 'condition_state_bindings': bindings,
                  'rule_evaluation': _evaluate(rule, bindings)}
        if audit is not None:
            audit['rule_evaluations'].append(deepcopy(result))
        return result

    @staticmethod
    def _fresh_reassessment(events, previous, current, checkpoint):
        snapshot = DecisionAdapter._snapshot_identity(current)
        return next((e['payload'] for e in reversed(events) if e['kind'] == 'reassessment' and
                     e['payload']['commitment_id'] == previous['commitment_id'] and
                     e['checkpoint'] == checkpoint and
                     e['payload']['extension']['state_snapshot'] == snapshot), None)

    def commit_control(self, commitment, *, checkpoint):
        def commit(events, data, audit):
            value = data['commitment']
            _shared(value)
            previous = self._latest(events, value['recommendation_id'])
            _require(previous is None or previous['arm'] == 'control', 'recommendation arm cannot change')
            payload = {'arm': 'control', 'checkpoint': checkpoint, 'commitment': value,
                       'supersedes': previous['commitment_id'] if previous else None,
                       'sequence': len(events) + 1}
            payload['commitment_id'] = digest(payload)
            return 'commitment', payload
        return self._run('commit_control', {'commitment': commitment}, checkpoint, commit)

    def commit_mc(self, commitment, decision_rule, decisive_conditions, *, checkpoint):
        def commit(events, data, audit):
            value = data['commitment']
            _shared(value)
            current = self._current(audit)
            previous = self._latest(events, value['recommendation_id'])
            reassessment = None
            latest = {}
            for event in events:
                if event['kind'] == 'commitment' and event['payload']['arm'] == 'mc':
                    item = event['payload']
                    latest[item['commitment']['recommendation_id']] = item
            inherited = []
            current_identity = self._snapshot_identity(current)
            for item in latest.values():
                if item['checkpoint'] != checkpoint or item['extension']['state_snapshot'] != current_identity:
                    prior_assessment = self._fresh_reassessment(events, item, current, checkpoint)
                    _require(prior_assessment is not None,
                             'reassess every inherited MC recommendation at current state/checkpoint before a new commitment')
                    inherited.append(prior_assessment['reassessment_id'])
            if previous:
                _require(previous['arm'] == 'mc', 'recommendation arm cannot change')
                _require(previous['extension']['state_snapshot']['history_id'] == current['history_id'],
                         'recommendation cannot switch persisted history identity')
                reassessment = self._fresh_reassessment(events, previous, current, checkpoint)
                _require(reassessment is not None, 'reassess inherited rule against current state before replacement')
            extension = self._extension(data['decision_rule'], data['decisive_conditions'], current, audit)
            _require(extension['rule_evaluation']['result'] == {k: value[k] for k in ('action', 'status')},
                     'submitted action/status incompatible with current rule evaluation')
            payload = {'arm': 'mc', 'checkpoint': checkpoint, 'commitment': value,
                       'extension': extension, 'supersedes': previous['commitment_id'] if previous else None,
                       'inherited_reassessments': sorted(inherited),
                       'sequence': len(events) + 1}
            if reassessment:
                payload['amendment'] = {'reassessment_id': reassessment['reassessment_id'],
                    'changed_conditions': reassessment['changed_conditions'],
                    'unchanged_blockers': reassessment['unchanged_blockers'],
                    'rule_changed': previous['extension']['decision_rule'] != data['decision_rule'],
                    'decisive_conditions_changed': previous['extension']['decisive_conditions'] != data['decisive_conditions'],
                    'commitment_changed': previous['commitment'] != value,
                    'prior_result': previous['extension']['rule_evaluation']['result'],
                    'inherited_result': reassessment['extension']['rule_evaluation']['result'],
                    'replacement_result': extension['rule_evaluation']['result'],
                    'reason': 'replacement after captured inherited-rule evaluation'}
            payload['commitment_id'] = digest(payload)
            return 'commitment', payload
        return self._run('commit_mc', {'commitment': commitment, 'decision_rule': decision_rule,
                                      'decisive_conditions': decisive_conditions}, checkpoint, commit)

    def reassess(self, recommendation_id, *, checkpoint):
        def assess(events, data, audit):
            previous = self._latest(events, data['recommendation_id'])
            _require(previous is not None and previous['arm'] == 'mc', 'no inherited MC commitment to reassess')
            current = self._current(audit)
            old = previous['extension']
            _require(old['state_snapshot']['history_id'] == current['history_id'],
                     'reassessment cannot switch persisted history identity')
            extension = self._extension(old['decision_rule'], old['decisive_conditions'], current, audit)
            old_bindings, bindings = old['condition_state_bindings'], extension['condition_state_bindings']
            # Time/history/receipt IDs often change at no-op updates. Only semantic
            # value, effective state and qualifications count as condition changes.
            changed = sorted(name for name in bindings if any(old_bindings[name][k] != bindings[name][k]
                             for k in ('value', 'state', 'dimensions')))
            blockers = extension['rule_evaluation']['blockers']
            payload = {'commitment_id': previous['commitment_id'], 'recommendation_id': data['recommendation_id'],
                       'checkpoint': checkpoint, 'extension': extension, 'changed_conditions': changed,
                       'unchanged_blockers': sorted(set(blockers) - set(changed)),
                       'result_changed': old['rule_evaluation']['result'] != extension['rule_evaluation']['result'],
                       'sequence': len(events) + 1}
            payload['reassessment_id'] = digest(payload)
            return 'reassessment', payload
        return self._run('reassess', {'recommendation_id': recommendation_id}, checkpoint, assess)

    def publish(self, commitment_id, prose, *, checkpoint):
        def publish(events, data, audit):
            _require(_text(data['prose']), 'publication prose must be a nonempty string')
            previous = next((e['payload'] for e in events if e['kind'] == 'commitment' and
                             e['payload']['commitment_id'] == data['commitment_id']), None)
            _require(previous is not None, 'publication requires a prior sealed commitment')
            latest = self._latest(events, previous['commitment']['recommendation_id'])
            _require(latest['commitment_id'] == data['commitment_id'], 'cannot publish superseded commitment')
            reassessment = None
            if previous['arm'] == 'mc':
                current = self._current(audit)
                current_id = self._snapshot_identity(current)
                if previous['checkpoint'] != checkpoint or previous['extension']['state_snapshot'] != current_id:
                    reassessment = self._fresh_reassessment(events, previous, current, checkpoint)
                    _require(reassessment is not None, 'reassess inherited rule against current state before publishing')
                    expected = {k: previous['commitment'][k] for k in ('action', 'status')}
                    _require(reassessment['extension']['rule_evaluation']['result'] == expected,
                             'current evaluation requires a replacement commitment before prose')
            else:
                _require(previous['checkpoint'] == checkpoint, 'control publication needs a commitment at this checkpoint')
            payload = {'commitment_id': data['commitment_id'], 'prose': data['prose'], 'checkpoint': checkpoint,
                       'reassessment_id': reassessment['reassessment_id'] if reassessment else None,
                       'semantic_consistency': 'NOT_AUTOMATICALLY_VERIFIED', 'sequence': len(events) + 1}
            payload['publication_id'] = digest(payload)
            return 'publication', payload
        return self._run('publish', {'commitment_id': commitment_id, 'prose': prose}, checkpoint, publish)
