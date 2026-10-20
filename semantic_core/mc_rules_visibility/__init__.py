"""mc-rules-visibility/1.0.1: declared N1/N2 composition, separate from mc-core.

Typed access, attribute exposure, observation testimony, and occurrence posture
remain distinct premises. Every consulted posture assertion travels in support.
"""
import json

VERSION = 'mc-rules-visibility/1.0.1'


def derive(a, atoms, scope, tau, *, requires_function, select, env, holds):
    if not requires_function:
        return {'could_observe': True, 'actually_observed': True, 'support': [],
                'examined_assertions': [], 'conflict': False}
    functions = select(atoms, a.get('function'), 'function_instance', tau)
    access = [] if scope == 'shared' else select(atoms, scope, 'canAccess:' + str(a.get('function')), tau)
    witnessed = [] if scope == 'shared' else select(atoms, scope, 'observedBy:' + a['_record'], tau)

    def contested(writes):
        return len({json.dumps(x['value'], sort_keys=True) for x in writes if holds(x['valid_time'], tau)}) > 1

    function_conflict, access_conflict, observation_conflict = map(contested, (functions, access, witnessed))
    conflict = function_conflict or access_conflict or observation_conflict
    valid_functions, postures = [], []
    for f in functions:
        v = f['value']
        referenced = [x for x in atoms if x['id'] == v.get('posture_evidence') and x['_origin'] != 'proposal']
        postures.extend(referenced)
        posture = any(holds(x['valid_time'], tau) and x['value'] is not False for x in referenced)
        if (holds(f['valid_time'], tau) and v.get('altitude') == 'occurrence' and posture
            and v.get('runtime_state') == 'up' and a['predicate'] in v.get('attributes_exposed', [])
            and all(v.get('configuration', {}).get(k) == val for k, val in
                    v.get('configuration_required_per_attribute', {}).get(a['predicate'], {}).items())):
            valid_functions.append(f)
    permitted = scope == 'shared' or (not access_conflict and any(x['value'] is True and holds(x['valid_time'], tau) for x in access))
    could = bool(valid_functions) and permitted and not function_conflict
    observed = could and not observation_conflict and (scope == 'shared' or any(x['value'] is True and holds(x['valid_time'], tau) for x in witnessed))
    # Deduplicate a function that names itself as its posture evidence; external
    # posture evidence remains a separate conjunct, including its valid interval.
    supporting = sorted({x['id']: x for x in functions + access + witnessed + postures}.values(), key=lambda x: x['id'])
    support_envs = [env(x, tau) for x in supporting]
    if conflict:
        for item in support_envs:
            item['dimensions']['conflict'] = 'contested'
    return {'could_observe': could, 'actually_observed': observed, 'conflict': conflict,
            'support': support_envs, 'examined_assertions': [x['id'] for x in supporting]}
