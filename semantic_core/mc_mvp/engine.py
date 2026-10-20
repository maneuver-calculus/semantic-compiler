"""Pure bounded rule engine; rules and policy data are pinned in input history."""
from __future__ import annotations

from copy import deepcopy
from itertools import product
from .history import History, canonical, digest
from mc_rules_visibility import derive as derive_visibility, VERSION as VISIBILITY_VERSION

CORE_VERSION = 'mc-mvp-core/1.0.1'
MISSING = object()
RANKS = {
    'availability': ['down', 'unreported', 'up'],
    'trust': ['untrusted', 'unreported', 'trusted'],
    'freshness': ['stale', 'unknown', 'fresh'],
    'conflict': ['contested', 'clear'],
    'observability': ['not-observable', 'unknown', 'observable'],
    'validation': ['failed', 'unknown', 'provisional', 'validated'],
    'support': ['withdrawn', 'unknown', 'active'],
}
GOOD = {k: v[-1] for k, v in RANKS.items()}
UNKNOWN = dict(GOOD, availability='unreported', trust='unreported', freshness='unknown',
               observability='unknown', validation='unknown', support='unknown')
FRONTIER = ['premise-records', 'policy-interpretation', 'transition-rule',
            'execution-fidelity', 'unmodeled-conditions', 'outcome-observation']


def field(value, path, default=None):
    for part in path.split('.') if path else []:
        if not isinstance(value, dict) or part not in value:
            return default
        value = value[part]
    return value


def aggregate(dimensions, best=False):
    if not dimensions:
        return dict(UNKNOWN)
    result = {}
    for name, order in RANKS.items():
        indices = [order.index(d[name]) for d in dimensions]
        result[name] = order[(max if best else min)(indices)]
    return result


def intersect(intervals):
    start = max(i[0] for i in intervals)
    ends = [i[1] for i in intervals if i[1] is not None]
    end = min(ends) if ends else None
    return None if end is not None and start >= end else [start, end]


def union(intervals):
    result = []
    for start, end in sorted({(i[0], i[1]) for i in intervals}, key=lambda x: (x[0], float('inf') if x[1] is None else x[1])):
        if result and (result[-1][1] is None or start <= result[-1][1]):
            result[-1][1] = None if end is None or result[-1][1] is None else max(end, result[-1][1])
        else:
            result.append([start, end])
    return result


def holds(interval, tau):
    return interval[0] <= tau and (interval[1] is None or tau < interval[1])


def conjunction(groups):
    if not groups or any(not g for g in groups):
        return []
    result = []
    for envs in product(*groups):
        valid = intersect([e['valid_time'] for e in envs])
        if valid is None:
            continue
        result.append({'assertions': sorted({a for e in envs for a in e['assertions']}),
                       'valid_time': valid, 'dimensions': aggregate([e['dimensions'] for e in envs]),
                       'provenance': sorted({p for e in envs for p in e['provenance']})})
    return unique(result)


def unique(values):
    return [v for _, v in sorted({canonical(v): v for v in values}.items())]


def selected(atoms, subject, predicate, tau, *, proposals=False):
    matches = [a for a in atoms if a['subject'] == subject and a['predicate'] == predicate
               and a['valid_time'][0] <= tau and (proposals or a['_origin'] != 'proposal')]
    # Order keys only relate writes in the SAME declared ordering domain. Arrival
    # position and record time never break a tie or compare unrelated domains.
    groups = {}
    for a in matches:
        groups.setdefault(a['order']['domain'], []).append(a)
    output = []
    for group in groups.values():
        # A later ordered write supersedes its predecessor once it begins.
        # Expiring the later write must not resurrect the superseded value.
        key = max(a['order']['key'] for a in group)
        output.extend(a for a in group if a['order']['key'] == key)
    return sorted(output, key=lambda a: a['id'])


def atomic_env(atom, tau):
    q = dict(atom['qualifiers'])
    for key, order in RANKS.items():
        if q.get(key) not in order:
            raise ValueError('missing/unknown dimension ' + key + ' on ' + atom['id'])
    if not holds(atom['valid_time'], tau):
        q['freshness'] = 'stale'
    if atom['_origin'] == 'proposal':
        q['validation'] = RANKS['validation'][min(2, RANKS['validation'].index(q['validation']))]
    return {'assertions': [atom['id']], 'valid_time': atom['valid_time'],
            'dimensions': q, 'provenance': [atom['provenance'] + ':' + atom['_record']]}


class Compiler:
    def compile(self, history, *, evaluation_time, prefix=None, previous=None):
        if type(evaluation_time) is not int:
            raise ValueError('evaluation time must be an explicit integer')
        events = history.events if isinstance(history, History) else deepcopy(history)
        if prefix is None:
            prefix = len(events)
        if type(prefix) is not int or not 0 <= prefix <= len(events):
            raise ValueError('invalid history prefix')
        events = events[:prefix]
        History.verify(events)
        contexts = [e for e in events if e['kind'] == 'context']
        if not contexts:
            raise ValueError('a recorded semantic context is required')
        ce = contexts[-1]
        context = ce['payload']
        ontology_profile = context.get('ontology')
        ontology_records = any('ontology' in e['payload'] for e in events if e['kind'] != 'context')
        if context['versions']['core'] == CORE_VERSION:
            if 'ontology' in context or ontology_records:
                raise ValueError('ontology records require an explicit source-locked ontology core context')
        else:
            if context['versions']['core'] != 'mc-ontology-core/0.3.1-public.2':
                raise ValueError('unsupported historical engine version; replay refused '
                                 '(supported ontology core: mc-ontology-core/0.3.1-public.2)')
            # Import only for the explicitly selected current ontology profile;
            # native compilation remains dependency-free.
            from mc_ontology import compile_records, locked_profile, ONTOLOGY_CORE_VERSION
            if context['versions']['core'] != ONTOLOGY_CORE_VERSION:
                raise ValueError('unsupported historical engine version; replay refused')
            if ontology_profile != locked_profile():
                raise ValueError('ontology context does not match the locked source profile')
            if context['versions']['ontology'] != ontology_profile['id']:
                raise ValueError('ontology version does not match the locked source profile')
        if context['versions']['visibility'] != VISIBILITY_VERSION:
            raise ValueError('unsupported visibility rule package')
        atoms = []
        sources = []
        for event in events:
            if event['kind'] not in ('record', 'proposal'):
                continue
            p = event['payload']
            sources.append({'envelope_id': p['id'], 'event_id': event['id'], 'kind': event['kind'],
                            'record_time': event['record_time'], 'source': p.get('source', p.get('model'))})
            for item in p['assertions']:
                a = deepcopy(item)
                if a['order']['domain'] not in context.get('order_domains', []):
                    raise ValueError('write uses an undeclared ordering domain')
                a.update(_record=p['id'], _origin=event['kind'], _event=event['id'])
                atoms.append(a)
        rule_ids = [r['id'] for r in context['rules']]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError('duplicate rule ID')
        cached = {}
        if previous and previous.get('context_id') == ce['id'] and previous.get('evaluation_time') == evaluation_time:
            pp = previous.get('history_prefix', -1)
            if 0 < pp <= len(events) and events[pp-1]['id'] == previous.get('history_head'):
                cached = previous['assessments']
        assessments, dependencies = {}, {}
        recomputed, reused = [], []
        scopes = ['shared'] + sorted(context['reference_points'])
        for scope in scopes:
            rows = {}
            for rule in context['rules']:
                deps = list(dict.fromkeys(rule.get('inputs', []) + rule.get('annotations', [])))
                if any(d not in rows for d in deps):
                    raise ValueError('rules must be an acyclic topological list; unknown dependency')
                if rule['op'] == 'query':
                    picked = selected(atoms, rule['subject'], rule['predicate'], evaluation_time,
                                      proposals=rule.get('allow_proposals', False))
                    # Visibility is a separately versioned typed-relation rule pack.
                    visibility = [self._visibility(a, atoms, scope, evaluation_time, rule) for a in picked]
                    material = {'atoms': picked, 'visibility': visibility}
                elif rule['op'] == 'absence':
                    picked = selected(atoms, rule['subject'], rule['predicate'], evaluation_time)
                    # Completeness is an ordered state input, not a union of all
                    # historical scope declarations. Proposals cannot close scope.
                    current_scopes = []
                    for subject in sorted({a['subject'] for a in atoms if a['predicate'] == 'completeness'}):
                        current_scopes.extend(selected(atoms, subject, 'completeness', evaluation_time))
                    scopes_found = [a for a in current_scopes
                                    if [rule['subject'], rule['predicate']] in a['value']
                                    and holds(a['valid_time'], evaluation_time)]
                    material = {'atoms': picked, 'completeness': scopes_found,
                                'examined_completeness': current_scopes}
                else:
                    material = {'inputs': [rows[d]['receipt']['id'] for d in deps]}
                fp = digest({'rule': rule, 'material': material, 'scope': scope,
                             'context': ce['id'], 'time': evaluation_time})
                key = scope + ':' + rule['id']
                dependencies[key] = {'rules': [scope + ':' + d for d in deps],
                                     'selectors': [[rule['subject'], rule['predicate']]] if 'predicate' in rule else []}
                if key in cached and cached[key]['input_fingerprint'] == fp:
                    row = deepcopy(cached[key])
                    reused.append(key)
                else:
                    row = self._evaluate(rule, material, rows, atoms, evaluation_time, scope)
                    row.update(id=rule['id'], scope=scope, input_fingerprint=fp,
                               annotations={d: rows[d] for d in rule.get('annotations', [])})
                    row['valid_intervals'] = union([e['valid_time'] for e in row['support_environments']])
                    receipt = {'rule_id': rule['id'], 'rule_version': rule['version'],
                               'rule_package': rule.get('package', context['versions']['mapping']),
                               'library_revision': context['versions']['library'], 'context_id': ce['id'],
                               'evaluation_time': evaluation_time, 'input_fingerprint': fp,
                               'premise_receipts': [rows[d]['receipt']['id'] for d in deps],
                               'atomic_assertion_ids': sorted({a for e in row['support_environments'] for a in e['assertions']}),
                               'negative_selectors': dependencies[key]['selectors'] if not row['support_environments'] else []}
                    receipt['id'] = digest(receipt)
                    row['receipt'] = receipt
                    recomputed.append(key)
                assessments[key] = rows[rule['id']] = row
        world = {'schema_version': 'mc-world-ir/1.0.0', 'source_type': context.get('source_type', 'AUTHORED'),
                 'history_prefix': prefix, 'history_head': events[-1]['id'], 'context_id': ce['id'],
                 'evaluation_time': evaluation_time, 'versions': context['versions'],
                 'completeness': context['completeness'], 'source_envelopes': sources,
                 'assessments': assessments, 'dependencies': dependencies,
                 'typed_visibility': self._visibility_relations(atoms, context, evaluation_time),
                 'execution_stats': {'recomputed': recomputed, 'reused': reused}}
        if ontology_profile is not None:
            world['ontology'] = compile_records(events, evaluation_time=evaluation_time,
                                                profile=ontology_profile)
        world['semantic_digest'] = digest({k: v for k, v in world.items() if k != 'execution_stats'})
        return world

    def incremental(self, history, previous, *, evaluation_time=None):
        return self.compile(history, evaluation_time=previous['evaluation_time'] if evaluation_time is None else evaluation_time,
                            previous=previous)

    def _visibility(self, a, atoms, scope, tau, rule):
        return derive_visibility(a, atoms, scope, tau,
                                 requires_function=rule.get('requires_function', False),
                                 select=selected, env=atomic_env, holds=holds)

    def _visibility_relations(self, atoms, context, tau):
        out = []
        for a in atoms:
            if not a.get('function') or a['_origin'] == 'proposal':
                continue
            for scope in sorted(context['reference_points']):
                v = self._visibility(a, atoms, scope, tau, {'requires_function': True})
                support = [atomic_env(a, tau)] + v['support']
                envs = conjunction([[e] for e in support])
                receipt = {'rule_id': 'typed-visibility', 'rule_version': VISIBILITY_VERSION.rsplit('/', 1)[1],
                           'rule_package': context['versions']['visibility'],
                           'library_revision': context['versions']['library'],
                           'evaluation_time': tau, 'examined_assertions': v['examined_assertions'],
                           'atomic_assertion_ids': sorted({i for e in envs for i in e['assertions']})}
                receipt['id'] = digest(receipt)
                out.append({'reference_point': scope, 'assertion': a['id'], 'provenance': 'derived',
                            'could-observe': v['could_observe'], 'actually-observed': v['actually_observed'],
                            'derivable': v['actually_observed'], 'believed': 'unmodeled',
                            'reasoning_profile': context['reference_points'][scope],
                            'rule': context['versions']['visibility'], 'support_environments': envs,
                            'valid_intervals': union([e['valid_time'] for e in envs]), 'receipt': receipt,
                            'examined_assertions': v['examined_assertions'], 'evaluation_time': tau})
        return sorted(out, key=lambda x: (x['reference_point'], x['assertion']))

    def _evaluate(self, rule, material, rows, atoms, tau, scope):
        op = rule['op']
        envs, values, findings = [], [], []
        if op == 'query':
            picked = material['atoms']
            contested = len({canonical(a['value']) for a in picked if holds(a['valid_time'], tau)}) > 1
            for a, visibility in zip(picked, material['visibility']):
                env = atomic_env(a, tau)
                env['dimensions']['conflict'] = 'contested' if contested or visibility['conflict'] else env['dimensions']['conflict']
                if not visibility['could_observe'] or not visibility['actually_observed']:
                    env['dimensions']['observability'] = 'not-observable'
                extracted = field(a['value'], rule.get('value_path'), MISSING)
                required = field(a['value'], rule.get('requires_path'), MISSING)
                if extracted is MISSING or ('requires_value' in rule and required is MISSING):
                    env['dimensions']['support'] = 'unknown'
                    env['dimensions']['validation'] = 'unknown'
                    findings.append('Requested attribute is unmodeled in the source assertion.')
                elif 'requires_value' in rule and required != rule['requires_value']:
                    env['dimensions']['support'] = 'withdrawn'
                if visibility['support']:
                    joined = conjunction([[env]] + [[e] for e in visibility['support']])
                    envs.extend(joined)
                else:
                    envs.append(env)
                if extracted is not MISSING and (visibility['actually_observed'] or scope == 'shared'):
                    values.append(extracted)
            # Agreement is one value with several independently retained supports.
            values = unique(values)
        elif op in ('all', 'any', 'copy', 'report'):
            inputs = [rows[i] for i in rule.get('inputs', [])]
            if op == 'any':
                envs = unique([e for r in inputs for e in r['support_environments']])
            else:
                envs = conjunction([r['support_environments'] for r in inputs])
            values = [r['value'] for r in inputs]
            for join in rule.get('joins', []):
                left, right = inputs[join['left']]['value'], inputs[join['right']]['value']
                if not left or not right or field(left[0], join['left_field']) != field(right[0], join['right_field']):
                    envs = []
                    findings.append('Required identity join is not established.')
            if op in ('copy', 'report') and len(values) == 1:
                values = values[0]
        elif op == 'policy':
            inputs = [rows[i] for i in rule['inputs']]
            envs = conjunction([r['support_environments'] for r in inputs])
            vals = [unique(r['value']) for r in inputs]
            # Versioned table policy. No fixture ID or preloaded expected outcome.
            # Required posture/function capability gates are ordinary rule inputs.
            if all(len(v) == 1 for v in vals):
                facts = dict(zip(rule['fields'], (v[0] for v in vals)))
                viable = all(facts.get(k) == v for k, v in rule.get('requires', {}).items())
                if viable:
                    for branch in rule['branches']:
                        if all(facts.get(k) == v for k, v in branch['when'].items()):
                            values = [branch['then']]
                            break
                if not values:
                    values = ['Unknown']
            else:
                values = ['Unknown']
        elif op == 'compare':
            expected, observed = [rows[i] for i in rule['inputs']]
            envs = conjunction([expected['support_environments'], observed['support_environments']])
            # Measurement provenance belongs to the observed value itself.
            # A measured prerequisite (e.g. sensor configuration) cannot measure
            # an asserted outcome that merely depends on that prerequisite.
            measured = observed['provenance'] == 'measured' and bool(observed['test_receipts'])
            definite = (expected['established'] and observed['established']
                        and len(expected['value']) == 1 and len(observed['value']) == 1
                        and expected['value'] != ['Unknown'])
            if measured and definite:
                match = expected['value'] == observed['value']
                values = [{'expected': expected['value'], 'observed': observed['value'],
                           'observed_field_governed_by': 'measured', 'finding': 'confirmatory' if match else 'mismatch',
                           'diagnostic_frontier': [] if match else FRONTIER,
                           'premises_falsified': [], 'test_scope_only': True}]
                if not match:
                    findings = ['Mismatch is a finding; it does not falsify a premise.']
            else:
                values = [{'finding': 'unresolved', 'reason': 'complete measured observation and expected outcome required'}]
        elif op == 'absence':
            if material['atoms']:
                envs = [atomic_env(a, tau) for a in material['atoms']]
                values = ['present']
            elif material['completeness']:
                envs = [atomic_env(a, tau) for a in material['completeness']]
                values = ['absent']
            else:
                values = ['unreported' if rule.get('source_status') else 'unmodeled']
        elif op == 'diagnostic':
            inputs = [rows[i] for i in rule['inputs']]
            envs = conjunction([r['support_environments'] for r in inputs])
            values = [dict(test=question, eliminates_now=[]) for question in rule.get('questions', [])]
        else:
            raise ValueError('unsupported rule operation ' + str(op))
        envs = unique(envs)
        cap = rule.get('validation_cap')
        if cap:
            for env in envs:
                env['dimensions']['validation'] = RANKS['validation'][min(
                    RANKS['validation'].index(cap), RANKS['validation'].index(env['dimensions']['validation']))]
        active = [e for e in envs if holds(e['valid_time'], tau) and e['dimensions']['support'] == 'active']
        dimensions = aggregate([e['dimensions'] for e in active or envs], best=True)
        # Empty/disjoint conjunctions are unresolved, not vacuously established.
        # Independent per-dimension best summaries are not a synthetic support
        # path: the establishment projection requires one whole usable path.
        established = any(e['dimensions']['conflict'] == 'clear'
                          and e['dimensions']['observability'] == 'observable' for e in active)
        if dimensions['conflict'] == 'contested':
            findings.append('Unordered competing writes retained; satisfaction is undetermined.')
        if op == 'policy' and not established:
            values = ['Unknown']
        return {'value': values, 'provenance': ('measured' if op == 'query' and material['atoms'] and all(a['provenance'] == 'measured' for a in material['atoms']) else 'derived'),
                'test_receipts': [a['test'] for a in material.get('atoms', []) if a.get('test')] if op == 'query' else [],
                'dimensions': dimensions,
                'established': established, 'support_environments': envs, 'findings': findings,
                'presentation': rule.get('presentation', {})}


def display_status(row):
    """Named atlas-status/1 projection. This label never replaces the dimensions."""
    d = row['dimensions']
    if d['conflict'] == 'contested':
        return 'undetermined'
    if d['observability'] == 'not-observable' or d['availability'] == 'down':
        return 'unavailable' if row['presentation'].get('kind') == 'evidence' else 'unknown'
    if d['support'] == 'withdrawn':
        return 'withdrawn'
    if d['freshness'] == 'stale':
        return 'stale'
    if not row['established'] or d['validation'] in ('unknown', 'failed') or d['support'] == 'unknown':
        return 'unknown'
    if d['validation'] == 'provisional' or d['trust'] != 'trusted':
        return 'provisional'
    return row['presentation'].get('supported_label', 'supported')


MANDATORY = {'dimensions', 'support_environments', 'receipt', 'valid_intervals', 'scope', 'provenance', 'annotations'}


def project(world, *, reference_point='shared', target='rich', ids=None, name='atlas-status/1'):
    if name != 'atlas-status/1':
        raise ValueError('unknown named projection')
    if target not in ('rich', 'flat'):
        raise ValueError('unknown target profile')
    rows = [v for _, v in sorted(world['assessments'].items()) if v['scope'] == reference_point and (ids is None or v['id'] in ids)]
    if reference_point not in {'shared'} | {v['scope'] for v in world['assessments'].values()}:
        raise ValueError('unknown reference point')
    carries = MANDATORY if target == 'rich' else {'scope'}
    rendered, refusals = [], []
    for row in rows:
        missing = sorted(MANDATORY - carries)
        if missing:
            refusals.append({'claim': row['id'], 'cause': 'mandatory-qualifiers-unrepresentable', 'missing': missing})
        else:
            rendered.append(dict(deepcopy(row), status=display_status(row)))
    return {'projection': name, 'rule': 'read independent dimensions in declared precedence; supported label is presentation metadata',
            'reference_point': reference_point, 'target': target, 'narrowing': {'reference_point': reference_point, 'ids': ids},
            'ordering': 'lexical rule ID, not occurrence chronology', 'completeness': world['completeness'],
            'rows': rendered, 'refusals': refusals, 'verdict': None}
