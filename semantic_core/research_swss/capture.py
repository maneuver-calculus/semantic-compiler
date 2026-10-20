"""Bounded capture. Source text is data; capture never executes it."""
import hashlib
import json
from .contracts import record


def digest(value):
    return hashlib.sha256(value).hexdigest()


def stable_id(prefix, value):
    return prefix + ':' + digest(value.encode('utf-8'))[:24]


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def revision(operation_id, object_id):
    return stable_id('revision', operation_id + '\0' + object_id)


def prior(store, object_id, principal='owner'):
    try:
        return store.get(object_id, principal=principal)
    except KeyError:
        return None


def prior_receipt(store, operation_id):
    try:
        return store.receipt(operation_id)
    except KeyError:
        return None


def capture_bytes(store, content, origin, *, operation_id, media_type='text/plain', access=('owner',), actor='owner'):
    if not isinstance(content, bytes) or len(content) > 2_000_000:
        raise ValueError('Capture requires at most 2 MB of original bytes')
    if not isinstance(origin, str) or not origin.strip():
        raise ValueError('An asserted origin is required')
    request_digest = digest(canonical({'origin': origin, 'blob': digest(content), 'media_type': media_type, 'access': list(access), 'actor': actor}))
    existing = prior_receipt(store, operation_id)
    if existing is not None:
        if existing.get('metadata', {}).get('capture_request_digest') != request_digest:
            raise ValueError('Operation ID reused for changed capture')
        source_id = stable_id('source', origin)
        return {'source': store.get(source_id, principal=actor, revision=revision(operation_id, source_id)), 'receipt': existing}
    blob = store.put_blob(content)
    try:
        text = content.decode('utf-8')
        parsed = 'utf8_text'
    except UnicodeDecodeError:
        text = ''
        parsed = 'unparsed_binary'
    source_id = stable_id('source', origin)
    previous = prior(store, source_id, actor)
    source = record('source', source_id, {'text': text, 'blob': blob, 'origin': origin,
        'inspected_extent': {'bytes': len(content), 'parsing': parsed, 'semantic_review': 'not_performed'},
        'metadata': {'media_type': media_type, 'parser': 'research-swss:utf8/1', 'source_status': 'captured_pending'}},
        parents=[previous['revision']] if previous else (), access=access, actor=actor, revision=revision(operation_id, source_id))
    receipt = store.commit(operation_id, [source], expected_head=store.head, actor=actor,
        metadata={'capture_request_digest': request_digest})
    return {'source': source, 'receipt': receipt}


def capture_text(store, text, origin, *, operation_id, access=('owner',), actor='owner'):
    if not isinstance(text, str):
        raise ValueError('Capture text must be a string')
    return capture_bytes(store, text.encode('utf-8'), origin, operation_id=operation_id, access=access, actor=actor)
