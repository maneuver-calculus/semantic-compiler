"""Task-authorized checked use and immutable-base hypothetical evaluation."""
from copy import deepcopy

from mc_mvp import digest
from .contracts import record
from .dependencies import for_evaluation
from .kernel_adapter import Boundary, PROFILE, evaluate


def _ids(value):
    if not isinstance(value, list) or len(value) > 1000 or any(type(x) is not str or not x.strip() for x in value) or len(set(value)) != len(value):
        raise Boundary('unique-selected-persisted-ids-required')
    return value


def _input(store, identifier, principal):
    """Get an assertion and its exact source binding, with no existence oracle."""
    try:
        assertion = store.get(identifier, principal=principal)
        if assertion['type'] != 'assertion':
            raise KeyError()
        # The assertion's refs bind an exact source revision. A latest source
        # must never replace the original captured source behind an old claim.
        authorized = {r['revision']: r for r in store.list_records(principal=principal, latest=False)}
        candidates = [authorized[ref] for ref in assertion['refs'] if ref in authorized
                      and authorized[ref]['type'] == 'source'
                      and authorized[ref]['id'] == assertion['data']['source_id']]
        exact = assertion['data'].get('source_revision')
        if exact is not None:
            candidates = [source for source in candidates if source['revision'] == exact]
        if len(candidates) != 1:
            raise KeyError()
        source = candidates[0]
    except (KeyError, StopIteration):
        raise Boundary('selected-input-unavailable') from None
    return assertion, source


def _origin(source):
    lineage = source['data'].get('lineage', {})
    if isinstance(lineage, str) and lineage:
        return lineage
    if isinstance(lineage, dict):
        for key in ('origin_source_id', 'common_origin', 'source_id'):
            if isinstance(lineage.get(key), str) and lineage[key]:
                return lineage[key]
    return source['id']


def _boundary(task, reason):
    return {'task_id': task.get('id', 'task'), 'mode': task.get('mode', 'checked'),
            'profile': PROFILE, 'qualification': 'unsupported', 'answer': 'unknown',
            'status': 'refused', 'reason': reason, 'results': {}, 'bindings': [],
            'coverage': {'scope': 'no accepted evaluation', 'inspected_extent': 'none',
                         'limitations': ['unsupported or unavailable declared inputs']},
            'dependencies': []}


def evaluate_task(store, task, *, principal='owner'):
    """Persist one UseReceipt using ResearchStore/WorldSession's write authority.

    ``task`` carries operation_id, id, mode, profile, evaluation_time, selected,
    query and optional coverage/model_id/model_revision. Hypothetical adds
    branch={id,base_head,withdraw:[assertion IDs],assume:[assertion IDs]}.
    Branch assumptions are explicit persisted inputs used only in the branch;
    the accepted assertion's status and value are never changed.
    """
    if not isinstance(task, dict) or type(task.get('operation_id')) is not str or not task['operation_id'].strip():
        raise Boundary('operation-id-required')
    task = deepcopy(task)
    operation_id = task['operation_id']
    request_digest = digest({'task': task, 'principal': principal})
    use_id = 'use:' + operation_id
    try:
        existing = store.get(use_id, principal=principal)
        if existing['data'].get('request_digest') == request_digest:
            return existing['data']
        return _boundary(task, 'operation-id-reused-with-changed-request')
    except KeyError:
        pass
    before_head = store.head  # Internal concurrency boundary; not emitted.
    records, sources, refs, assumptions, delta, branch_record = [], {}, [], [], [], None
    try:
        selected = _ids(task.get('selected'))
        for identifier in selected:
            assertion, source = _input(store, identifier, principal)
            records.append(assertion); sources[source['id']] = source
            refs.extend([assertion['revision'], source['revision']])
        if task.get('model_id') or task.get('model_revision'):
            try:
                model = store.get(task['model_id'], principal=principal, revision=task['model_revision'])
                if model['type'] != 'model': raise KeyError()
                refs.append(model['revision'])
            except (KeyError, TypeError):
                raise Boundary('selected-input-unavailable') from None
        if task.get('mode') == 'hypothetical':
            branch = task.get('branch')
            if not isinstance(branch, dict) or set(branch) != {'id', 'base_head', 'withdraw', 'assume'} or type(branch['id']) is not str or not branch['id'].strip():
                raise Boundary('bounded-branch-contract-required')
            if branch['base_head'] != before_head:
                raise Boundary('branch-base-is-not-current')
            withdraw, assume = _ids(branch['withdraw']), _ids(branch['assume'])
            if set(withdraw) - set(selected) or set(assume) & set(selected):
                raise Boundary('branch-delta-must-name-distinct-persisted-inputs')
            base_revisions = [r['revision'] for r in records]
            for rec in records:
                if rec['id'] in withdraw:
                    delta.append({'op': 'withdraw', 'id': rec['id'], 'revision': rec['revision']})
            records = [r for r in records if r['id'] not in withdraw]
            for identifier in assume:
                assertion, source = _input(store, identifier, principal)
                assumed = deepcopy(assertion)
                assumed['data']['status'] = 'source_statement'
                records.append(assumed); sources[source['id']] = source
                refs.extend([assertion['revision'], source['revision']])
                assumptions.append(assertion['revision'])
                delta.append({'op': 'assume', 'id': identifier, 'revision': assertion['revision'],
                              'original_status': assertion['data']['status'], 'status': 'hypothetical_assumption'})
        elif task.get('branch'):
            raise Boundary('branch-requires-hypothetical-mode')
        result = evaluate(task, records, origins={identifier: _origin(s) for identifier, s in sources.items()})
        result.update(task_id=task.get('id', 'task'), mode=task.get('mode', 'checked'), status='completed',
                      request_digest=request_digest, selected_revisions=[r['revision'] for r in records],
                      assumptions=assumptions, hypothetical=task.get('mode') == 'hypothetical',
                      model_revision=task.get('model_revision'), query=deepcopy(task['query']))
        result['dependencies'] = for_evaluation(result, records, task['query'])
        # Source authorization participates even if its atomic evidence was
        # withdrawn in the hypothetical or excluded by the checked policy.
        result['dependencies'].extend({'type': 'permission_dependency', 'id': s['id'], 'revision': s['revision']} for s in sources.values())
        result['costs'] = {'native_compile_calls': 3, 'provider_calls': 0,
                           'tokens': 0, 'elapsed_seconds': None}
        if result['hypothetical']:
            branch_data = {'base_revisions': base_revisions, 'base_model_revision': task.get('model_revision'),
                           'delta': delta, 'status': 'hypothetical', 'profile': PROFILE,
                           'permitted_input_digest': result['permitted_input_digest']}
            branch_record = record('branch', 'branch:' + task['branch']['id'], branch_data,
                                   refs=sorted(set(refs)), access=[principal], actor=principal,
                                   revision=digest({'operation_id': operation_id, 'branch': branch_data}))
            refs.append(branch_record['revision'])
            result['branch_revision'] = branch_record['revision']
            result['delta'] = delta
    except Boundary as exc:
        result = _boundary(task, str(exc))
        result['request_digest'] = request_digest
        refs, branch_record = [], None
    use = record('use', use_id, result, refs=sorted(set(refs)), access=[principal], actor=principal,
                 revision=digest({'operation_id': operation_id, 'result': result}))
    receipt = store.commit(operation_id, ([branch_record] if branch_record else []) + [use],
                           expected_head=before_head, actor=principal,
                           metadata={'task_request_digest': request_digest, 'profile': PROFILE})
    if receipt['status'] != 'accepted':
        return _boundary(task, 'task-commit-' + receipt['status'])
    # Read through authorization again after acceptance. A concurrent policy
    # change must not produce a now-unauthorized last-valid response.
    try:
        return store.get(use_id, principal=principal)['data']
    except KeyError:
        return _boundary(task, 'selected-input-unavailable')
