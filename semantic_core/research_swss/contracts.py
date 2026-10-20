"""Typed application records; these payloads assert no native temporal atoms."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from pathlib import Path

from mc_mvp.history import canonical, digest

SCHEMA = 'research-swss/1'
PROFILE = 'research-swss-app/0.1-m1'
KINDS = frozenset('corpus repository source occurrence assertion concept model bridge distinction attachment preference decision author_artifact scene task use branch generation job policy release'.split())
FIELDS = frozenset(('type', 'id', 'revision', 'parents', 'refs', 'access', 'actor', 'data'))


class StaleParent(ValueError):
    """The retained proposal needs reconciliation against a newer revision."""


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + ' must be nonempty text')


def record(kind, object_id, data, *, parents=(), refs=(), access=('owner',), actor='owner', revision=None):
    result = dict(type=kind, id=object_id, revision=revision or str(uuid.uuid4()),
                  parents=list(parents), refs=list(refs), access=list(access), actor=actor, data=data)
    validate_record(result)
    return json.loads(canonical(result))


def validate_record(value):
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise ValueError('record has missing or unsupported envelope fields')
    if value['type'] not in KINDS:
        raise ValueError('unsupported research record kind')
    for name in ('id', 'revision', 'actor'):
        _text(value[name], name)
    for name in ('parents', 'refs', 'access'):
        if not isinstance(value[name], list):
            raise ValueError(name + ' must be a list')
        for item in value[name]:
            _text(item, name)
        if len(set(value[name])) != len(value[name]):
            raise ValueError(name + ' contains duplicate IDs')
    if not value['access']:
        raise ValueError('access must declare at least one principal')
    data = value['data']
    if not isinstance(data, dict) or not data:
        raise ValueError('record data must be a nonempty object')
    canonical(value)  # Reject non-JSON values and nonfinite numbers.
    required = {
        'source': ('text', 'blob', 'origin', 'inspected_extent'),
        'occurrence': ('source_id', 'source_revision', 'repository_id', 'snapshot', 'path', 'anchor', 'lineage'),
        'assertion': ('text', 'role', 'status', 'source_id', 'anchor'),
        'concept': ('label', 'question', 'members'),
        'model': ('title', 'question', 'members', 'spans', 'bridges', 'distinctions', 'next_actions'),
        'scene': ('model_id', 'model_revision', 'question', 'selected', 'route', 'mode', 'next_start'),
        'policy': ('target', 'denied'),
        'repository': ('root', 'manifest'),
        'corpus': ('members', 'coverage'),
        'bridge': ('source', 'target', 'status'),
        'distinction': ('text',),
        'attachment': ('target_kind', 'target', 'text'),
        'preference': ('model_id', 'question', 'members', 'reason'),
        'author_artifact': ('text',),
        'generation': ('provider', 'input_bundle', 'output', 'usage', 'state'),
        'job': ('state', 'operation_id'),
        'decision': ('target', 'before_revision', 'diff'),
        'task': ('mode', 'query'),
        'use': ('qualification', 'answer', 'profile'),
        'branch': ('base_revisions', 'delta', 'status', 'profile'),
        'release': ('purpose', 'profile'),
    }.get(value['type'], ())
    if any(field not in data for field in required):
        raise ValueError('missing required ' + value['type'] + ' data fields')
    for name in ('text', 'label', 'title', 'question', 'role', 'status'):
        if name in data and not isinstance(data[name], str):
            raise ValueError(name + ' must be text')
    for name in ('members', 'spans', 'bridges', 'distinctions', 'next_actions', 'denied'):
        if name in data and not isinstance(data[name], list):
            raise ValueError(name + ' must be a list')
    if value['type'] == 'policy':
        _text(data['target'], 'policy target')
        for principal in data['denied']:
            _text(principal, 'denied principal')
    if value['type'] == 'decision':
        _text(data['target'], 'decision target')
        if data['before_revision'] is not None:
            _text(data['before_revision'], 'decision before revision')
        if not isinstance(data['diff'], dict) or not data['diff']:
            raise ValueError('decision requires an explicit semantic diff')
    if value['type'] == 'model':
        for span in data['spans']:
            if not isinstance(span, dict) or any(k not in span for k in ('id', 'text', 'bindings', 'status')):
                raise ValueError('account span requires id/text/bindings/status')
            _text(span['id'], 'span id')
            if not isinstance(span['text'], str) or not isinstance(span['bindings'], list):
                raise ValueError('invalid account span')


def blob_bytes(directory, blob):
    if not isinstance(blob, str) or not re.fullmatch(r'[0-9a-f]{64}', blob):
        raise ValueError('invalid blob digest')
    try:
        result = (Path(directory) / 'blobs' / blob).read_bytes()
    except OSError as exc:
        raise ValueError('missing source blob') from exc
    if hashlib.sha256(result).hexdigest() != blob:
        raise ValueError('source blob digest mismatch')
    return result


def referenced_blobs(item):
    """Declared top-level data blob slots; ordinary IDs/digests are not blobs."""
    return [value for key, value in item['data'].items() if key == 'blob' or key.endswith('_blob')]


def policies(records):
    latest = {}
    for item in records:
        if item['type'] == 'policy':
            latest[item['id']] = item
    denied = {}
    for item in latest.values():
        denied.setdefault(item['data']['target'], set()).update(item['data']['denied'])
    return denied


def authorized(item, principal, by_revision, denied, visiting=None):
    if principal in denied.get(item['id'], ()) or '*' in denied.get(item['id'], ()):
        return False
    if principal not in item['access'] and '*' not in item['access']:
        return False
    visiting = set() if visiting is None else visiting
    if item['revision'] in visiting:
        return False
    visiting = visiting | {item['revision']}
    return all(ref in by_revision and authorized(by_revision[ref], principal, by_revision, denied, visiting)
               for ref in item['refs'])


def _protected(item):
    data = item['data']
    def semantic_approval(value):
        if isinstance(value, list):
            return any(semantic_approval(v) for v in value)
        if not isinstance(value, dict):
            return False
        status = value.get('status', '')
        return ((isinstance(status, str) and (status.startswith('approved') or status in
                    ('user_intended_meaning', 'authoritative', 'established', 'validated')))
                or value.get('authoritative_equivalence') not in (None, False)
                or value.get('role') in ('approved_definition', 'user_intended_meaning')
                or any(semantic_approval(v) for v in value.values()))
    return (item['type'] in ('policy', 'decision', 'release', 'author_artifact')
            or (item['type'] in ('assertion', 'model', 'bridge', 'distinction') and semantic_approval(data))
            or (data.get('relation') in ('equivalent', 'equivalence', 'same_as') and data.get('status') != 'candidate'))


def _bundle_records(value):
    if isinstance(value, dict):
        if all(k in value for k in ('revision', 'id', 'type')):
            yield value
        else:
            for child in value.values():
                yield from _bundle_records(child)
    elif isinstance(value, list):
        for child in value:
            yield from _bundle_records(child)


def semantic_diff(before, data, *, refs, access):
    """Complete proposed semantic snapshot; refs omit only the new decision itself.

    The decision also names target and exact before_revision (None for creation).
    Full data snapshots deliberately include unknown future scope/inference fields.
    """
    return json.loads(canonical({'data': [before['data'] if before else None, data],
                                 'refs': [before['refs'] if before else [], list(refs)],
                                 'access': [before['access'] if before else [], list(access)]}))


def _typed_ref(item, by_revision, field, kind, object_id):
    revision = item['data'][field]
    _text(revision, field)
    target = by_revision.get(revision)
    if (revision not in item['refs'] or target is None or target['type'] != kind
            or target['id'] != object_id):
        raise ValueError(field + ' must bind the exact authorized ' + kind + ' revision and object')


def validate_changeset(records, existing, *, actor, directory):
    """Validate under the write lock, using current history and current policy."""
    _text(actor, 'actor')
    if not isinstance(records, list):
        raise ValueError('records must be a list')
    by_revision = {r['revision']: r for r in existing}
    latest = {r['id']: r for r in existing}
    denied = policies(existing)
    for item in records:
        validate_record(item)
        if item['actor'] != actor:
            raise ValueError('record actor differs from authenticated operation actor')
        if item['revision'] in by_revision:
            raise ValueError('immutable revision ID collision')
        old = latest.get(item['id'])
        if old:
            if old['type'] == 'release':
                raise ValueError('release manifests are immutable; a new release requires a new identity')
            if old['type'] != item['type']:
                raise ValueError('object kind cannot change')
            if not authorized(old, actor, by_revision, denied):
                raise ValueError('operation is not authorized')
            if not item['parents'] or old['revision'] not in item['parents']:
                raise StaleParent('stale or missing semantic parent')
            if actor != 'owner' and (_protected(old) or item['access'] != old['access']):
                raise ValueError('protected content/access change requires owner')
        elif item['parents']:
            raise ValueError('new object cannot claim another object parent')
        for parent in item['parents']:
            if parent not in by_revision or by_revision[parent]['id'] != item['id']:
                raise ValueError('parent does not belong to object')
        if actor != 'owner' and _protected(item):
            raise ValueError('protected approval requires owner')
        if actor not in item['access'] and '*' not in item['access']:
            raise ValueError('operation actor cannot create inaccessible content')
        for ref in item['refs']:
            if ref not in by_revision or not authorized(by_revision[ref], actor, by_revision, denied):
                raise ValueError('reference is missing or unauthorized')
        if item['type'] in ('assertion', 'model', 'bridge', 'distinction') and (
                _protected(item) or (old is not None and _protected(old))):
            decisions = [by_revision[ref] for ref in item['refs'] if by_revision[ref]['type'] == 'decision']
            if not any(d['actor'] == 'owner' and d['data']['target'] == item['id']
                       and d['data']['before_revision'] == (old['revision'] if old else None)
                       and d['data']['diff'] == semantic_diff(old, item['data'],
                           refs=[ref for ref in item['refs'] if ref != d['revision']], access=item['access'])
                       for d in decisions):
                raise ValueError('protected semantics require an exact owner decision and before revision')
        for blob in referenced_blobs(item):
            blob_bytes(directory, blob)
        if item['type'] == 'source':
            # Captured bytes may use another encoding; text is a reading, not the blob identity.
            if not isinstance(item['data']['text'], str):
                raise ValueError('source text must be text')
        # Mandatory revision-valued dependencies must participate in permission closure.
        required_refs = []
        if item['type'] in ('assertion', 'occurrence'):
            if 'source_revision' in item['data']:
                _typed_ref(item, by_revision, 'source_revision', 'source', item['data']['source_id'])
            else:
                matching = [by_revision[ref] for ref in item['refs']
                            if by_revision[ref]['type'] == 'source' and by_revision[ref]['id'] == item['data']['source_id']]
                if len(matching) != 1:
                    raise ValueError('assertion requires one exact source binding or explicit source_revision')
        if item['type'] == 'occurrence':
            _typed_ref(item, by_revision, 'snapshot', 'repository', item['data']['repository_id'])
            required_refs.append(item['data']['source_revision'])
        if item['type'] == 'scene':
            required_refs.append(item['data']['model_revision'])
        if item['type'] == 'model':
            required_refs.extend(ref for span in item['data']['spans'] for ref in span['bindings'])
        if item['type'] == 'generation':
            for embedded in _bundle_records(item['data']['input_bundle']):
                if by_revision.get(embedded['revision']) != embedded:
                    raise ValueError('generation input differs from canonical revision')
                required_refs.append(embedded['revision'])
        if any(ref not in item['refs'] for ref in required_refs):
            raise ValueError('semantic binding missing from permission closure')
        object_dependencies = []
        if item['type'] == 'assertion':
            object_dependencies.append(item['data']['source_id'])
        if item['type'] in ('concept', 'model', 'preference'):
            object_dependencies.extend(item['data']['members'])
        if item['type'] == 'bridge':
            object_dependencies.extend([item['data']['source'], item['data']['target']])
        if item['type'] == 'attachment':
            target = item['data']['target']
            if target in by_revision:
                if target not in item['refs']:
                    raise ValueError('attachment revision missing from permission closure')
            else:
                object_dependencies.append(target)
        if item['type'] == 'model' and item['data'].get('generation_id'):
            object_dependencies.append(item['data']['generation_id'])
        bound_objects = {by_revision[ref]['id'] for ref in item['refs']}
        if any(not isinstance(obj, str) or obj not in bound_objects for obj in object_dependencies):
            raise ValueError('object dependency missing from permission closure')
        by_revision[item['revision']] = item
        latest[item['id']] = item
        if item['type'] == 'policy':
            denied = policies(list(by_revision.values()))


def native_envelope(item, operation_id):
    return {'id': 'research:' + item['revision'], 'source': 'research-swss',
            'custody': {'actor': item['actor'], 'operation_id': operation_id},
            'raw_artifact': item['data'].get('blob'), 'parser': SCHEMA, 'assertions': [],
            'research_payload': {'schema': SCHEMA, 'profile': PROFILE,
                                 'operation_id': operation_id, 'record': item}}


def research_records(events):
    return [e['payload']['research_payload']['record'] for e in events
            if 'research_payload' in e['payload']]


def verify_research(events, receipts, *, directory):
    """Bind every application event to exactly one accepted audit seal."""
    by_id = {e['id']: e for e in events}
    seen_operations, sealed = set(), set()
    accepted_records = []
    last_seq = 0
    for receipt in receipts:
        operation_id = receipt['operation_id']
        if operation_id in seen_operations or receipt['schema'] != SCHEMA:
            raise ValueError('duplicate or unsupported research operation')
        seen_operations.add(operation_id)
        request = {'records': receipt['proposal'], 'expected_head': receipt['expected_head'],
                   'actor': receipt['actor'], 'metadata': receipt['metadata']}
        if digest(request) != receipt['request_digest']:
            raise ValueError('research request digest mismatch')
        if receipt['status'] != 'accepted':
            if receipt['status'] not in ('conflict', 'rejected') or receipt['event_ids'] or receipt['revision_ids']:
                raise ValueError('invalid rejected research seal')
            continue
        batch = receipt['proposal']
        validate_changeset(batch, accepted_records, actor=receipt['actor'], directory=directory)
        if receipt['revision_ids'] != [r['revision'] for r in batch] or len(receipt['event_ids']) != len(batch):
            raise ValueError('research revision custody mismatch')
        previous = receipt['before_head']
        if previous != receipt['expected_head']:
            raise ValueError('accepted research parent mismatch')
        for item, event_id in zip(batch, receipt['event_ids']):
            event = by_id.get(event_id)
            if (event is None or event_id in sealed or event['seq'] <= last_seq
                    or event['kind'] != 'record' or event['previous'] != previous
                    or event['payload'] != native_envelope(item, operation_id)):
                raise ValueError('research acceptance seal mismatch')
            sealed.add(event_id)
            previous, last_seq = event_id, event['seq']
        if receipt['head'] != previous:
            raise ValueError('research resulting head mismatch')
        accepted_records.extend(batch)
    expected = {e['id'] for e in events if 'research_payload' in e['payload']}
    if expected != sealed:
        raise ValueError('research acceptance custody is incomplete')
