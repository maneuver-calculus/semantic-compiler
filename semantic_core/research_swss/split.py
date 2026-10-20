"""Append-only organizational correction and operation-specific compensation."""
from copy import deepcopy

from .contracts import record, semantic_diff
from .operations import request_identity, replay_receipt, pinned_members


def _get(store, object_id, principal):
    try:
        return store.get(object_id, principal=principal)
    except KeyError:
        return None


def save_author_text(store, artifact_id, text, *, operation_id, principal='owner'):
    if not isinstance(text, str):
        raise ValueError('author text must be exact text')
    identity = request_identity('author_text', principal, artifact_id=artifact_id, text=text)
    prior = replay_receipt(store, operation_id, identity, principal)
    if prior is not None:
        return prior
    old = _get(store, artifact_id, principal)
    artifact = record('author_artifact', artifact_id, {'text': text, 'order': old['data'].get('order', 0) if old else 0},
                      parents=[old['revision']] if old else [], access=[principal], actor=principal)
    return store.commit(operation_id, [artifact], expected_head=store.head, actor=principal,
                        metadata={'request_digest': identity})


def split_model(store, model_id, members, *, reason, operation_id, expected_revision,
                principal='owner'):
    identity = request_identity('split', principal, model_id=model_id, members=sorted(set(members)),
                                reason=reason, expected_revision=expected_revision)
    prior = replay_receipt(store, operation_id, identity, principal)
    if prior is not None:
        return prior
    model = store.get(model_id, principal=principal)
    if model['revision'] != expected_revision:
        intent = record('job', 'split-intent:' + operation_id, {'state': 'conflicted', 'operation_id': operation_id,
                        'model_id': model_id, 'members': members, 'reason': reason,
                        'expected_revision': expected_revision}, refs=[model['revision']], access=[principal])
        store.commit(operation_id + ':intent', [intent], expected_head=store.head, actor=principal)
        return {'status': 'conflict', 'intent_retained': True}
    selected = list(dict.fromkeys(members))
    if not selected or not set(selected) < set(model['data']['members']):
        raise ValueError('select a nonempty proper subset of members')
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('a scoped correction reason is required')
    meanings = pinned_members(store, model, principal)
    selected_revs = {r['revision'] for r in meanings if r['id'] in selected}
    branch_id = model_id + ':separation:' + operation_id
    branch_data = deepcopy(model['data'])
    branch_data.pop('generation_id', None)
    branch_data.update({'title': 'Separate meaning: ' + model['data']['title'], 'members': selected,
                        'spans': [s for s in model['data']['spans'] if set(s['bindings']) <= selected_revs],
                        'groups': [], 'shared_parent': model_id})
    if not branch_data['spans']:
        branch_data['spans'] = [{'id': 'meaning:' + r['id'], 'text': r['data']['text'],
                                'bindings': [r['revision']], 'status': 'candidate'}
                               for r in meanings if r['id'] in selected]
    branch = record('model', branch_id, branch_data, refs=list(selected_revs), access=[principal], actor=principal)
    after = deepcopy(model['data'])
    after['groups'] = after.get('groups', []) + [{'model_id': branch_id, 'members': selected, 'reason': reason}]
    # Keep the common account with the correction visibly alongside it. The
    # branch contains only spans supported entirely by the selected meanings.
    after['spans'] = deepcopy(model['data']['spans']) + [{'id': 'shared-question:' + operation_id,
                      'text': 'These source-scoped meanings address the shared question: ' + after['question'] +
                              ' Their separation is retained: ' + reason,
                      'bindings': [r['revision'] for r in meanings], 'status': 'candidate'}]
    after['distinctions'] = after.get('distinctions', []) + [{'id': 'separation:' + operation_id,
                            'text': reason, 'members': selected, 'status': 'user_correction'}]
    parent = record('model', model_id, after, parents=[model['revision']],
                    refs=model['refs'], access=[principal], actor=principal)
    preference = record('preference', 'preference:' + operation_id, {
        'model_id': model_id, 'question': after['question'], 'members': selected, 'reason': reason,
        'active': True, 'operation_id': operation_id,
        'meaning_texts': [r['data'].get('text', '') for r in meanings if r['id'] in selected]},
        refs=[r['revision'] for r in meanings], access=[principal], actor=principal)
    # Attachment targets remain stable. Member targets resolve in either model;
    # composite/unresolved targets continue to resolve to the immutable old revision.
    historical_targets = {r['revision'] for r in store.list_records('model', principal=principal, latest=False)
                          if r['id'] == model_id}
    targets = set(model['data']['members'] + [model_id]) | historical_targets
    attachments = [a for a in store.list_records('attachment', principal=principal)
                   if a['data']['target'] in targets]
    routing = [{'attachment_id': a['id'], 'target_kind': a['data']['target_kind'],
                'target': a['data']['target'],
                'placement': 'original_revision' if a['data']['target_kind'] in ('composite', 'unresolved')
                else 'same_member' if a['data']['target_kind'] == 'member' else 'shared_parent'} for a in attachments]
    return store.commit(operation_id, [parent, branch, preference], expected_head=store.head, actor=principal,
                        metadata={'kind': 'split', 'request_digest': identity,
                                  'model_id': model_id, 'before': model, 'after': parent,
                                  'branch_id': branch_id, 'preference_id': preference['id'], 'routing': routing})


def undo_split(store, split_operation_id, *, operation_id, principal='owner'):
    identity = request_identity('undo_split', principal, split_operation_id=split_operation_id)
    prior = replay_receipt(store, operation_id, identity, principal)
    if prior is not None:
        return prior
    receipt = store.receipt(split_operation_id)
    metadata = receipt.get('metadata', {})
    if metadata.get('kind') != 'split' or receipt['status'] != 'accepted':
        raise ValueError('operation is not an accepted split')
    current = store.get(metadata['model_id'], principal=principal)
    before, after = metadata['before']['data'], metadata['after']['data']
    restored = deepcopy(current['data'])
    unresolved = []
    for key in ('groups', 'spans', 'distinctions'):
        if restored.get(key) == after.get(key):
            restored[key] = deepcopy(before.get(key, []))
        else:
            unresolved.append(key)
    restored['compensation_notes'] = unresolved
    model = record('model', current['id'], restored, parents=[current['revision']],
                   refs=current['refs'], access=current['access'], actor=principal)
    preference = store.get(metadata['preference_id'], principal=principal)
    data = deepcopy(preference['data'])
    data.update(active=False, superseded_by=operation_id)
    corrected = record('preference', preference['id'], data, parents=[preference['revision']],
                       refs=preference['refs'], access=preference['access'], actor=principal)
    return store.commit(operation_id, [model, corrected], expected_head=store.head, actor=principal,
                        metadata={'kind': 'compensation', 'request_digest': identity,
                                  'compensates': split_operation_id,
                                  'unresolved_later_changes': unresolved})


def correct_meaning(store, assertion_id, text, *, operation_id, expected_revision,
                    reason, principal='owner'):
    """A specific local author decision, separate from scientific support."""
    if principal != 'owner':
        raise PermissionError('protected semantic decision requires the author')
    identity = request_identity('correct_meaning', principal, assertion_id=assertion_id, text=text,
                                expected_revision=expected_revision, reason=reason)
    prior = replay_receipt(store, operation_id, identity, principal)
    if prior is not None:
        return prior
    assertion = store.get(assertion_id, principal=principal)
    if assertion['revision'] != expected_revision:
        return {'status': 'conflict'}
    data = deepcopy(assertion['data'])
    data.update(text=text, role='user_intended_meaning', status='user_intended_meaning')
    # Original source assertion remains at its immutable historical revision.
    decision = record('decision', 'decision:' + operation_id, {
        'target': assertion_id, 'before': assertion['data']['text'], 'after': text,
        'before_revision': assertion['revision'],
        'reason': reason, 'authorization': 'specific_author_decision',
        'diff': semantic_diff(assertion, data, refs=assertion['refs'], access=[principal])},
        refs=[assertion['revision']], access=[principal], actor=principal)
    correction = record('assertion', assertion_id, data, parents=[assertion['revision']],
                        refs=assertion['refs'] + [decision['revision']], access=[principal], actor=principal)
    return store.commit(operation_id, [decision, correction], expected_head=store.head, actor=principal,
                        metadata={'kind': 'protected_semantic_decision', 'request_digest': identity,
                                  'decision_id': decision['id']})
