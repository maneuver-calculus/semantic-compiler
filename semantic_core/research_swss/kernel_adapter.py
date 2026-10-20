"""Authorized, bounded adapter over the unchanged native 1.0.1 compiler.

The caller supplies only permission-checked records. The native history is an
ephemeral projection, never the canonical store's unfiltered native history.
"""
from copy import deepcopy

from mc_mvp import Compiler, History, canonical, digest
from mc_mvp.engine import GOOD, RANKS, field, holds
from mc_mvp.fixtures import context, record, rule
from mc_mvp.history import interval

PROFILE = 'research-swss-app/0.1-m1'
ADAPTER = 'research-swss-native-adapter/0.1-m1'
ACCEPTED = {'source_statement', 'user_intended_meaning', 'approved_definition', 'empirical_result'}
OPS = {'query', 'all', 'any', 'copy', 'report'}


class Boundary(ValueError):
    """Unsupported or invalid task; messages contain no restricted identifiers."""


def _string(value):
    return type(value) is str and bool(value.strip()) and len(value) <= 512


def _validate_task(task):
    if not isinstance(task, dict) or task.get('profile', PROFILE) != PROFILE:
        raise Boundary('unsupported-profile')
    if type(task.get('mode', 'checked')) is not str or task.get('mode', 'checked') not in {'checked', 'hypothetical'}:
        raise Boundary('unsupported-mode')
    if type(task.get('evaluation_time')) is not int:
        raise Boundary('explicit-integer-evaluation-time-required')
    if any(task.get(k) for k in ('mapping', 'mappings', 'substitution', 'substitutions', 'completeness')):
        raise Boundary('unsupported-mapping-or-completeness')
    query = task.get('query')
    if not isinstance(query, dict) or type(query.get('op')) is not str or query.get('op') not in {'shared_witness', 'rules'}:
        raise Boundary('unsupported-query-fragment')
    allowed = ({'op', 'answer', 'predicates', 'witness_key', 'transmission_predicate'}
               if query['op'] == 'shared_witness' else {'op', 'rules', 'outputs'})
    if set(query) - allowed:
        raise Boundary('unsupported-query-fields')
    if query['op'] == 'shared_witness':
        predicates = query.get('predicates', ['Read', 'Connect'])
        if not isinstance(predicates, list) or len(predicates) != 2 or not all(_string(x) for x in predicates) or len(set(predicates)) != 2:
            raise Boundary('two-distinct-predicates-required')
        if type(query.get('answer', 'same')) is not str or query.get('answer', 'same') not in {'activity', 'same', 'transfer'}:
            raise Boundary('unsupported-witness-answer')
        if not _string(query.get('witness_key', 'process')) or not _string(query.get('transmission_predicate', 'ContentObservedAt')):
            raise Boundary('invalid-witness-selector')
        if query.get('transmission_predicate', 'ContentObservedAt') in predicates:
            raise Boundary('transmission-requires-separate-predicate')
    else:
        _validate_rules(query.get('rules'), query.get('outputs'))
    return query


def _validate_rules(rules, outputs):
    if not isinstance(rules, list) or not 0 < len(rules) <= 128 or not isinstance(outputs, list) or not outputs:
        raise Boundary('bounded-rules-and-outputs-required')
    seen = {}
    for r in rules:
        if not isinstance(r, dict) or not _string(r.get('id')) or r['id'] in seen or type(r.get('op')) is not str or r.get('op') not in OPS:
            raise Boundary('unsupported-rule-or-duplicate-id')
        allowed = {'id', 'op', 'version'} | ({'subject', 'predicate', 'value_path'} if r['op'] == 'query' else {'inputs', 'joins'})
        if set(r) - allowed or r.get('version', '1.0.1') != '1.0.1':
            raise Boundary('unsupported-rule-fields-or-version')
        if r['op'] == 'query':
            if not _string(r.get('subject')) or not _string(r.get('predicate')):
                raise Boundary('query-selector-required')
            if 'value_path' in r and not _string(r['value_path']):
                raise Boundary('invalid-value-path')
        else:
            inputs = r.get('inputs')
            if not isinstance(inputs, list) or not inputs or any(not _string(x) or x not in seen for x in inputs):
                raise Boundary('acyclic-topological-inputs-required')
            if r['op'] in {'copy', 'report'} and len(inputs) != 1:
                raise Boundary('copy-or-report-requires-one-input')
            if 'joins' in r:
                if r['op'] != 'all' or not isinstance(r['joins'], list):
                    raise Boundary('joins-only-supported-for-all')
                for join in r['joins']:
                    if not isinstance(join, dict) or set(join) != {'left', 'left_field', 'right', 'right_field'}:
                        raise Boundary('invalid-join')
                    for side in ('left', 'right'):
                        idx = join[side]
                        if type(idx) is not int or not 0 <= idx < len(inputs) or seen[inputs[idx]]['op'] != 'query' or not _string(join[side + '_field']):
                            raise Boundary('joins-require-direct-query-string-keys')
        seen[r['id']] = r
    if any(not _string(x) or x not in seen for x in outputs):
        raise Boundary('unknown-output')


def _atoms(records, origins):
    atoms, origin_map, excluded = [], {}, False
    if not isinstance(records, list) or len(records) > 1000:
        raise Boundary('input-budget-exceeded')
    seen = set()
    for rec in records:
        if not isinstance(rec, dict) or rec.get('type') != 'assertion' or not _string(rec.get('revision')) or rec['revision'] in seen:
            raise Boundary('unique-persisted-assertions-required')
        seen.add(rec['revision'])
        data = rec.get('data', {})
        if not isinstance(data, dict):
            raise Boundary('assertion-data-required')
        if type(data.get('status')) is not str or data.get('status') not in ACCEPTED:
            excluded = True
            continue
        n = deepcopy(data.get('native'))
        if not isinstance(n, dict) or set(n) - {'subject', 'predicate', 'value', 'valid_time', 'qualifiers'} or any(k not in n for k in ('subject', 'predicate', 'value', 'valid_time')):
            raise Boundary('explicit-native-binding-required')
        if not _string(n['subject']) or not _string(n['predicate']) or not _string(data.get('source_id')):
            raise Boundary('invalid-native-selector-or-source')
        try:
            interval(n['valid_time'])
            canonical(n['value'])
        except (ValueError, TypeError):
            raise Boundary('invalid-native-value-or-validity') from None
        q = n.get('qualifiers', {})
        if not isinstance(q, dict) or any(k not in RANKS or v not in RANKS[k] for k, v in q.items()):
            raise Boundary('unsupported-native-qualification')
        n.update(id=rec['revision'], order={'domain': 'authorized-' + rec['revision'], 'key': 1},
                 provenance='asserted', qualifiers={**GOOD, **q})
        atoms.append(n)
        origin_map[n['id']] = origins.get(data['source_id'], data['source_id'])
    return sorted(atoms, key=lambda a: a['id']), origin_map, excluded


def _preflight_joins(rules, atoms, tau):
    indexed = {r['id']: r for r in rules}
    for r in rules:
        for join in r.get('joins', []):
            for side in ('left', 'right'):
                q = indexed[r['inputs'][join[side]]]
                selected = [a for a in atoms if a['subject'] == q['subject'] and a['predicate'] == q['predicate'] and a['valid_time'][0] <= tau]
                values = [field(a['value'], q.get('value_path')) if q.get('value_path') else a['value'] for a in selected]
                if any(not _string(field(v, join[side + '_field'])) for v in values):
                    raise Boundary('missing-null-or-nonstring-identity-key')
                # Native joins inspect the first scalar value; refuse multivalue
                # joins rather than treating its behavior as an existential join.
                if len({canonical(v) for v in values}) > 1:
                    raise Boundary('multi-value-native-join-unsupported')


def _witness_rules(query, atoms):
    predicates = query.get('predicates', ['Read', 'Connect'])
    transfer = query.get('transmission_predicate', 'ContentObservedAt')
    key = query.get('witness_key', 'process')
    selected = [a for a in atoms if a['predicate'] in predicates + [transfer]]
    if any(not _string(field(a['value'], key)) for a in selected if a['predicate'] in predicates):
        raise Boundary('missing-null-or-nonstring-identity-key')
    rules, leaves, groups = [], {p: [] for p in predicates + [transfer]}, {}
    # Isolate each retained atomic value before joining. The finite task's
    # identity equality is explicit in the grouping, not a native unsafe join.
    for a in selected:
        a['subject'] = 'bound-assertion/' + a['id']
        rid = 'leaf/' + a['id']
        rules.append(rule(rid, 'query', subject=a['subject'], predicate=a['predicate']))
        leaves[a['predicate']].append(rid)
        if a['predicate'] in predicates:
            groups.setdefault(field(a['value'], key), {p: [] for p in predicates})
            groups[field(a['value'], key)][a['predicate']].append(rid)
    for index, p in enumerate(predicates):
        rules.append(rule('activity/' + str(index), 'any', inputs=leaves[p]))
    rules.append(rule('activity', 'all', inputs=['activity/0', 'activity/1']))
    witnesses = []
    for index, (identity, group) in enumerate(sorted(groups.items())):
        if not all(group[p] for p in predicates):
            continue
        parts = []
        for side, p in enumerate(predicates):
            rid = 'witness/' + str(index) + '/' + str(side)
            rules.append(rule(rid, 'any', inputs=group[p]))
            parts.append(rid)
        rid = 'witness/' + str(index)
        rules.append(rule(rid, 'all', inputs=parts))
        witnesses.append(rid)
    rules.append(rule('same', 'any', inputs=witnesses))
    rules.append(rule('transfer', 'any', inputs=leaves[transfer]))
    return rules, ['activity', 'same', 'transfer'], groups


def _usable(env, tau):
    return holds(env['valid_time'], tau) and all(env['dimensions'][k] == v for k, v in GOOD.items())


def evaluate(task, records, *, origins=None):
    """Evaluate selected authorized inputs; never alter source/application data."""
    query = _validate_task(task)
    atoms, origin_map, excluded = _atoms(records, origins or {})
    tau = task['evaluation_time']
    if query['op'] == 'shared_witness':
        rules, outputs, groups = _witness_rules(query, atoms)
    else:
        rules = [dict(deepcopy(r), version='1.0.1') for r in query['rules']]
        outputs, groups = query['outputs'], {}
        _preflight_joins(rules, atoms, tau)
    history = History()
    ctx = context(rules)
    ctx['source_type'] = 'RESEARCH_BOUNDED_INPUT'
    ctx['versions']['library'] = ADAPTER
    ctx['order_domains'] = [a['order']['domain'] for a in atoms]
    ctx['completeness'] = {'scope': 'authorized selected inputs only; no corpus completeness',
                           'declared_limits': ['no exact absence, substitution, equivalence or scientific ratification'],
                           'clock': 'explicit integer evaluation time; half-open validity intervals'}
    history.append('context', ctx, record_time=0)
    for index, a in enumerate(atoms, 1):
        envelope = record('authorized-envelope/' + a['id'], origin_map[a['id']], [a])
        envelope['source_type'] = 'RESEARCH_BOUNDED_INPUT'
        envelope['raw_artifact'] = 'research-revision://' + a['id']
        envelope['parser'] = {'id': ADAPTER, 'version': '0.1-m1'}
        history.append('record', envelope, record_time=index)
    compiler = Compiler()
    world = compiler.compile(history, evaluation_time=tau)
    # Verify an actual changed native prefix: compile the same recorded rule
    # context before its inputs, then append all authorized atomic envelopes.
    # This exercises recomputation rather than merely reusing an unchanged row.
    empty_prefix = compiler.compile(history, evaluation_time=tau, prefix=1)
    incremental = compiler.incremental(history, empty_prefix)
    agreement = incremental['semantic_digest'] == world['semantic_digest']
    if not agreement:
        raise Boundary('native-clean-incremental-disagreement')
    results = {rid: deepcopy(world['assessments']['shared:' + rid]) for rid in outputs}
    for row in results.values():
        row['checked_supported'] = any(_usable(e, tau) for e in row['support_environments'])
    if query['op'] == 'shared_witness':
        chosen = query.get('answer', 'same')
        any_admitted = any(_usable(e, tau) for row in world['assessments'].values() for e in row['support_environments'])
        answer = 'supported' if results[chosen]['checked_supported'] else 'no-witness' if chosen == 'same' and any_admitted and not excluded and not results['same']['support_environments'] else 'unknown'
        by_id = {a['id']: a for a in atoms}
        bindings = sorted({field(by_id[env['assertions'][0]]['value'], query.get('witness_key', 'process'))
                           for env in results['same']['support_environments'] if _usable(env, tau)})
    else:
        answer = 'supported' if all(r['checked_supported'] for r in results.values()) else 'unknown'
        bindings = []
    return {'qualification': 'incomplete' if excluded else 'exact', 'answer': answer,
            'profile': PROFILE, 'adapter': ADAPTER, 'versions': world['versions'],
            'evaluation_time': tau, 'results': results, 'bindings': bindings,
            'permitted_input_digest': digest(history.events), 'native_clean_incremental_agreement': agreement,
            'origin_map': origin_map, 'independent_origin_count': len(set(origin_map.values())),
            'coverage': deepcopy(task.get('coverage', {'scope': 'selected authorized inputs',
                         'inspected_extent': 'explicit native bindings only', 'limitations': ['not exhaustive literature or repository coverage']}))}
