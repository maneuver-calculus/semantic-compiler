"""Application request identity and authorized lost-response recovery."""
from mc_mvp.history import digest


def request_identity(kind, principal, **arguments):
    return digest({'kind': kind, 'principal': principal, 'arguments': arguments})


def replay_receipt(store, operation_id, identity, principal):
    try:
        receipt = store.receipt(operation_id)
    except KeyError:
        return None
    if (receipt.get('actor') != principal
            or (receipt.get('metadata') or {}).get('request_digest') != identity):
        raise ValueError('operation ID reused with different request')
    # Even a historical successful response may no longer be disclosed.
    permitted = {r['revision'] for r in store.list_records(principal=principal, latest=False)}
    for proposed in receipt.get('proposal', []):
        if proposed['revision'] not in permitted:
            raise PermissionError('operation result is no longer available')
    return receipt


def pinned_members(store, model, principal):
    permitted = {r['revision']: r for r in store.list_records(principal=principal, latest=False)}
    result = []
    for member in model['data']['members']:
        matches = [permitted[ref] for ref in model['refs'] if ref in permitted
                   and permitted[ref]['id'] == member]
        if len(matches) != 1:
            raise ValueError('model must pin one authorized revision for each member')
        result.append(matches[0])
    return result
