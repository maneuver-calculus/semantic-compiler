"""Application impact dependencies; these never replace native warrant paths."""
from copy import deepcopy
from mc_mvp import digest

DEPENDENCY_TYPES = {'uses_assertion_version', 'uses_definition_version', 'uses_mapping',
                    'member_of', 'all_of_premise', 'alternative_support', 'permission_dependency',
                    'query_condition', 'author_artifact_reference', 'scene_pin'}
CHANGE_TYPES = {'withdraw', 'revision', 'new_assertion', 'permission', 'mapping', 'definition', 'membership'}


def for_evaluation(result, records, query):
    deps = [{'type': 'uses_assertion_version', 'id': r['id'], 'revision': r['revision']} for r in records]
    deps.extend({'type': 'permission_dependency', 'revision': r['revision']} for r in records)
    for rid, row in result.get('results', {}).items():
        environments = row['support_environments']
        for env in environments:
            deps.append({'type': 'all_of_premise', 'output': rid, 'revisions': env['assertions']})
        if len(environments) > 1:
            deps.append({'type': 'alternative_support', 'output': rid,
                         'environments': [e['assertions'] for e in environments]})
    if query.get('op') == 'shared_witness':
        selectors = [(r['data'].get('native', {}).get('subject', 'fixture'), p)
                     for r in records for p in query.get('predicates', ['Read', 'Connect']) + [query.get('transmission_predicate', 'ContentObservedAt')]]
        if not selectors:
            selectors = [('fixture', p) for p in query.get('predicates', ['Read', 'Connect']) + [query.get('transmission_predicate', 'ContentObservedAt')]]
    else:
        selectors = [(r['subject'], r['predicate']) for r in query.get('rules', []) if r['op'] == 'query']
    deps.extend({'type': 'query_condition', 'subject': subject, 'predicate': predicate,
                 'scope': 'authorized-selected-inputs', 'input_digest': result['permitted_input_digest'],
                 'query_digest': digest(query)} for subject, predicate in sorted(set(selectors)))
    return deps


def impact(dependents, changes):
    """Classify each authorized dependent as retain, recompute or stale.

    A matching condition invalidates a prior no-match even without a positive
    support edge. Membership/scene/manuscript edges do not assert warrant.
    Unrecognized dependencies or changes fall back to stale, not exact reuse.
    """
    result = {}
    for identifier, dependencies in dependents.items():
        reasons, status = [], 'retain'
        unknown = any(c.get('type') not in CHANGE_TYPES for c in changes) or any(d.get('type') not in DEPENDENCY_TYPES for d in dependencies)
        incomplete = any(c.get('type') == 'new_assertion' and any(not isinstance(c.get(k), str) for k in ('subject', 'predicate'))
                         or c.get('type') in {'withdraw', 'revision', 'permission', 'definition', 'mapping'} and not c.get('revision') and not c.get('id')
                         for c in changes)
        if unknown or incomplete:
            result[identifier] = {'status': 'stale', 'reasons': ['impact cannot be bounded']}
            continue
        for change in changes:
            for dep in dependencies:
                kind = dep['type']
                if kind == 'query_condition' and change['type'] == 'new_assertion':
                    matched = all(dep.get(k) == change.get(k) for k in ('subject', 'predicate')) and ('scope' not in change or dep.get('scope') == change['scope'])
                    if matched:
                        status = 'recompute'; reasons.append('new data matches query condition')
                elif kind == 'permission_dependency' and change['type'] == 'permission':
                    if dep.get('revision') == change.get('revision') or dep.get('id') == change.get('id') and 'id' in change:
                        status = 'recompute'; reasons.append('permission changed; authorize before reuse')
                elif kind in {'uses_assertion_version', 'uses_definition_version', 'uses_mapping', 'all_of_premise', 'alternative_support'}:
                    revisions = dep.get('revisions', []) + [dep.get('revision')]
                    revisions += [r for e in dep.get('environments', []) for r in e]
                    matched_revision = change.get('revision') in revisions and change.get('revision') is not None
                    matched_object = 'id' in change and dep.get('id') == change['id']
                    if matched_revision or matched_object:
                        status = 'recompute'; reasons.append('used revision or native support changed')
        result[identifier] = {'status': status, 'reasons': sorted(set(reasons)) or ['dependencies unchanged']}
    return deepcopy(result)
