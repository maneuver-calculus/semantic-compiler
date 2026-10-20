"""Preformal ORION frontier extension. Frozen C0/C1 protocol is untouched.

The new context derives qualified source-report relations through the accepted
core. It never turns the presence of a receipt into a measured MC test.
"""
from copy import deepcopy
from dataclasses import dataclass
import io
from pathlib import Path, PurePosixPath
import stat
import zipfile

from mc_mvp import Compiler, History
from .adapter import CORE_REVISION, semantic_body, verify_core
from .mapping import source_record, utc_seconds
from .release import canonical, digest, loads, private_fields, require, sha

VERSION = 'mc-adapter-orion-frontier/1.1.0'
REGISTRY = {
    'T0': {'sha256': '75391cf8947792000a4ed1df5de3fbb2565de85bb56d7210c10802c6780d5967', 'previous': None,
           'record_time_through': '2026-10-20T13:18:00Z', 'members': 22},
    'T1': {'sha256': 'ae90a4fc4d90d9864d825a1a47a7d4ef39e2db596f4be99d00e61b648afcfd5d', 'previous': 'T0',
           'record_time_through': '2026-10-20T13:34:00Z', 'members': 22},
    'T2': {'sha256': 'fb865354d659df021a77ee520f45330e76eb232cc04a8b1150ed9968b01b963c', 'previous': 'T1',
           'record_time_through': '2026-10-20T13:36:00Z', 'members': 22},
    'T3': {'sha256': 'd62de950b27854f85433e4a09c29acc7bb29a4644d3756ad3d5e108d0abaa8da', 'previous': 'T2',
           'record_time_through': '2026-10-20T14:02:00Z', 'members': 26},
    'T4': {'sha256': 'bb331f0bc01acb24b959bc01abf419df96a4871016584c4a0a3dc10bb1e20e00', 'previous': 'T3',
           'record_time_through': '2026-10-20T14:40:00Z', 'members': 27},
    'T5': {'sha256': '97fe6fd30085f20667867b453afc32f600155d9f69ed926461906335623209f2', 'previous': 'T4',
           'record_time_through': '2026-10-20T14:42:00Z', 'members': 27},
    'T6': {'sha256': 'f440717ae8f688439923bda975bb2128325e6407d5374b5a268faf01c4f188cb', 'previous': 'T5',
           'record_time_through': '2026-10-20T15:00:00Z', 'members': 27},
    'T7': {'sha256': '411f651248f466102a69146640dc4f93de5be6efd6e714b37d6520262b08ff1a', 'previous': 'T6',
           'record_time_through': '2026-10-20T15:08:00Z', 'members': 27},
}

# Vocabulary selectors, not record IDs or expected conclusions. Every selected
# record remains intact, including source caveats, visibility and source times.
EVIDENCE_SELECTORS = {
    'authenticated_session': ('predicate', 'authenticated_session'),
    'requester': ('predicate', 'requested'),
    'effective_reader': ('predicate', 'effective_reader'),
    'retrieval': ('predicate', 'retrieved'),
    'source_interpretations': ('type', 'analytic_claim'),
    'source_supersessions': ('supersedes', None),
    'source_conflicts': ('contradicts', None),
    'reported_grants': ('predicate', 'authorized_for'),
    'control_change': ('type', 'control_change'),
}
MEMBER_SELECTORS = {
    'control_inventory': 'public/security/controls.jsonl',
    'policy_records': 'public/policies/policy_rules.jsonl',
    'configuration_records': 'public/policies/approvals_and_configs.jsonl',
}
OUTCOME_SELECTORS = {'execution': 'executed', 'effect': 'behavioral_effect_occurred',
                     'visibility': 'telemetry_observed', 'detection': 'detector_matched',
                     'validation': 'validation_succeeded'}
GROUPS = tuple(EVIDENCE_SELECTORS) + tuple(MEMBER_SELECTORS) + tuple(OUTCOME_SELECTORS)


@dataclass(frozen=True)
class OrionFrontier:
    zip_bytes: bytes
    manifest_bytes: bytes

    @property
    def manifest(self):
        return loads(self.manifest_bytes)

    @property
    def stage(self):
        return self.manifest['frontier']


def validate_frontier(frontier, *, expected_stage):
    require(expected_stage in REGISTRY, 'unregistered expected frontier stage')
    manifest = frontier.manifest
    require(set(manifest) == {'schema_version', 'source_type', 'orion_version', 'frontier',
            'reference_point', 'orion_sha256', 'record_time_through'}, 'invalid frontier release manifest fields')
    require(manifest['schema_version'] == 'mc-adapter.orion-release.v1'
            and manifest['source_type'] == 'DRY_RUN_STUB' and manifest['orion_version'] == '0.3.1'
            and manifest['frontier'] == expected_stage and manifest['reference_point'] == 'defender',
            'wrong/future frontier for current release request')
    pin = REGISTRY[expected_stage]
    require(sha(frontier.zip_bytes) == manifest['orion_sha256'] == pin['sha256'], 'unregistered ORION frontier ZIP')
    require(manifest['record_time_through'] == pin['record_time_through'], 'unregistered frontier boundary')
    with zipfile.ZipFile(io.BytesIO(frontier.zip_bytes)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) == pin['members'], 'duplicate/unexpected frontier ZIP members')
        for entry in archive.infolist():
            name = entry.filename
            path = PurePosixPath(name)
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in name and ':' not in name
                    and not entry.is_dir() and not stat.S_ISLNK(entry.external_attr >> 16), 'unsafe frontier member')
            require(not any(x in name.lower() for x in ('evaluator', 'oracle', 'hidden_truth')), 'private frontier member')
        embedded = loads(archive.read('manifests/evidence_manifest.json'))
        require(embedded['orion_version'] == manifest['orion_version'] and embedded['frontier'] == expected_stage
                and embedded['reference_point'] == 'defender' and embedded['record_time_through'] == manifest['record_time_through'],
                'embedded frontier metadata differs')
        require(len(embedded['files']) == len(set(embedded['files'])) == len(names) - 1
                and set(embedded['files']) | {'manifests/evidence_manifest.json'} == set(names), 'frontier membership mismatch')
        for member in names:
            if member.endswith(('.json', '.jsonl')):
                raw = archive.read(member)
                values = [loads(line) for line in raw.splitlines() if line.strip()] if member.endswith('.jsonl') else [loads(raw)]
                for value in values:
                    private_fields(value)
    return manifest


def load_orion_frontier(directory, *, expected_stage):
    root = Path(directory).absolute()
    for item in (root, *root.parents):
        require(not item.is_symlink() and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'linked frontier path')
    require(root.is_dir() and {p.name for p in root.iterdir()} == {'orion.zip', 'manifest.json'}, 'frontier release must contain only current ZIP and manifest')
    for item in root.iterdir():
        require(item.is_file() and not item.is_symlink()
                and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'linked frontier file')
    result = OrionFrontier((root / 'orion.zip').read_bytes(), (root / 'manifest.json').read_bytes())
    validate_frontier(result, expected_stage=expected_stage)
    return result


def documents(frontier):
    result = {}
    with zipfile.ZipFile(io.BytesIO(frontier.zip_bytes)) as archive:
        for member in sorted(archive.namelist()):
            raw = archive.read(member).decode('utf-8')
            value = [loads(line) for line in raw.splitlines() if line.strip()] if member.endswith('.jsonl') else loads(raw) if member.endswith('.json') else raw
            result[member] = value
    return result


def select_reports(docs):
    evidence = docs.get('public/evidence/evidence_records.jsonl', [])
    result = {}
    for name, (field, value) in EVIDENCE_SELECTORS.items():
        selected = [row for row in evidence if (bool(row.get(field)) if value is None else row.get(field) == value)]
        result[name] = {'member': 'public/evidence/evidence_records.jsonl', 'records': selected}
    for name, member in MEMBER_SELECTORS.items():
        result[name] = {'member': member, 'records': docs.get(member, [])}
    member = 'public/execution_provider/execution_records.jsonl'
    for name, field in OUTCOME_SELECTORS.items():
        values = []
        for row in docs.get(member, []):
            if field not in row:
                continue
            require(type(row[field]) is bool, 'non-boolean supplied outcome field')
            # Independent event/field assertions; never combine old and new runs
            # into a scenario-wide verdict or fill a withheld detector field.
            value = {key: deepcopy(row[key]) for key in ('id', 'scenario_id', 'source_id', 'type',
                     'record_time', 'valid_from', 'notes') if key in row}
            value.update(field=field, value=row[field])
            values.append(value)
        result[name] = {'member': member, 'records': values}
    return result


def frontier_context(base_context=None):
    if base_context is None:
        context = {'source_type': 'DRY_RUN_STUB', 'versions': {
            'contract': 'admission-clauses/0.2.0', 'spec': 'MC-SPEC/0.4.20', 'ontology': 'mc-core/0.4.20.2',
            'library': 'dry-run-library/1.0.0', 'core': 'mc-mvp-core/1.0.1', 'mapping': VERSION,
            'visibility': 'mc-rules-visibility/1.0.1', 'policy': 'source-report-selection/1.1.0'},
            'rules': [], 'reference_points': {}, 'order_domains': ['source-content-unordered'],
            'completeness': {'scope': 'Supplied ORION source reports only; no world/absence completeness',
                'declared_limits': ['No invented host posture, measured test or human attribution',
                    'MC-SPEC 6.3 interference unspecified; 7.1.2 collection/manifestation limit retained without supplied functions',
                    'No belief model or private reference-point reasoning; ontology stamp remains pending']}}
    else:
        context = deepcopy(base_context)
        context['versions']['mapping'] = VERSION
    context['order_domains'].append('orion-frontier-release-order')
    context['completeness']['frontier_revision'] = 'Registered stage ordinal orders versions of a source-report set, not causal events or competing world facts.'
    context['completeness']['frontier_clock'] = 'Collection sequence is History.record_time; source ISO times remain in raw records. Source-report availability uses [0,null); release checkpoint controls access. Historical event intervals are retained, not interpreted as present event occurrence.'
    context['frontier_mapping'] = {'version': VERSION, 'evidence_selectors': EVIDENCE_SELECTORS,
                                  'member_selectors': MEMBER_SELECTORS, 'outcome_selectors': OUTCOME_SELECTORS,
                                  'registry': REGISTRY}
    for group in GROUPS:
        context['rules'].append({'id': 'frontier.' + group, 'op': 'query', 'version': '1.1.0',
            'subject': 'orion-current-source-reports', 'predicate': group,
            'value_path': 'records', 'requires_path': 'has_records', 'requires_value': True})
    return context


def append_frontier_records(history, frontier, *, previous_docs=None, previous_groups=None):
    docs = documents(frontier)
    groups = select_reports(docs)
    previous_docs, previous_groups = previous_docs or {}, previous_groups or {}
    # Full raw members retain every row even if no selector currently consumes it.
    changed_members = [name for name, value in docs.items() if name not in previous_docs or previous_docs[name] != value]
    removed = set(previous_docs) - set(docs)
    require(not removed, 'registered evolution unexpectedly removed a source member')
    for member in changed_members:
        record = source_record('orion:' + frontier.manifest['orion_sha256'],
            {'member': member, 'content': docs[member], 'frontier': frontier.manifest}, {}, suffix=':member:' + member)
        record['parser'] = {'id': 'orion-current-member', 'version': '1.1.0'}
        record['custody'] = ['current-public-frontier', VERSION]
        history.append('record', record, record_time=len(history.events))
    changed_groups = []
    for group, value in groups.items():
        if group in previous_groups and previous_groups[group] == value:
            continue
        changed_groups.append(group)
        record = source_record('orion:' + frontier.manifest['orion_sha256'],
            {'selection': group, 'member': value['member'], 'records': value['records'],
             'frontier': frontier.manifest},
            {group: {'records': value['records'], 'has_records': bool(value['records'])}}, suffix=':selection:' + group)
        record['parser'] = {'id': 'orion-source-record-field-selection', 'version': '1.1.0'}
        record['custody'] = ['current-public-frontier', VERSION]
        record['selection_scope'] = 'Exact source records selected by declared JSON field equality/presence, not a factual truth adjudication'
        record['source_member_envelope'] = next((event['payload']['id'] for event in reversed(history.events)
            if event['kind'] == 'record' and event['payload']['parser']['id'] == 'orion-current-member'
            and event['payload']['raw_content']['member'] == value['member']), None)
        for atom in record['assertions']:
            atom['subject'] = 'orion-current-source-reports'
            atom['order'] = {'domain': 'orion-frontier-release-order', 'key': int(frontier.stage[1:])}
        history.append('record', record, record_time=len(history.events))
    return docs, groups, changed_members, changed_groups


def append_source_claim_revision(history, frontier, docs):
    """Adjudicate source-claim currentness only, using generic core absence/policy.

    Explicit completeness covers the finite released JSONL member's supersedes
    edges. It says nothing about truth, event absence or private/future records.
    """
    member = 'public/evidence/evidence_records.jsonl'
    evidence = docs.get(member, [])
    claims = [row for row in evidence if row.get('type') == 'analytic_claim'
              and row.get('predicate') == 'personally_operated']
    context = deepcopy(next(event['payload'] for event in reversed(history.events) if event['kind'] == 'context'))
    known = context.setdefault('source_claim_currentness', {})
    added = False
    for claim in claims:
        identity = claim['id']
        if identity in known:
            continue
        name = 'frontier.claim.' + digest(identity)[:20]
        subject = 'released-analytic-claim:' + identity
        known[identity] = {'name': name, 'subject': subject}
        context['rules'] += [
            {'id': name + '.report', 'op': 'query', 'version': '1.1.0', 'subject': subject, 'predicate': 'claim'},
            {'id': name + '.supersession', 'op': 'absence', 'version': '1.1.0', 'subject': subject, 'predicate': 'supersedes'},
            {'id': name + '.currentness', 'op': 'policy', 'version': '1.1.0',
             'inputs': [name + '.report', name + '.supersession'], 'fields': ['reported_claim', 'source_supersession'],
             'branches': [{'when': {'source_supersession': 'present'}, 'then': 'SOURCE_SUPERSEDED'},
                          {'when': {'source_supersession': 'absent'}, 'then': 'PROVISIONAL_SOURCE_CLAIM_CURRENT'}],
             'validation_cap': 'provisional', 'package': 'source-claim-currentness/1.1.0'}]
        added = True
    if added:
        context['completeness']['source_claim_currentness'] = 'Only currentness among the finite, fully supplied public evidence member records; source supersession does not falsify a premise or establish human attribution.'
        history.append('context', context, record_time=len(history.events))
    current_ids = {claim['id'] for claim in claims}
    require(set(known) <= current_ids, 'registered release unexpectedly removed a tracked analytic claim; currentness refused')
    member_envelope = next(event['payload']['id'] for event in reversed(history.events) if event['kind'] == 'record'
        and event['payload']['parser']['id'] == 'orion-current-member' and event['payload']['raw_content']['member'] == member)
    previous_contents = [event['payload'].get('raw_content') for event in history.events if event['kind'] == 'record'
                         and event['payload']['parser']['id'] == 'orion-source-claim-revision']
    handle = 'orion:' + frontier.manifest['orion_sha256']

    def append(raw, subject, predicate, value, *, ordered=False):
        if not ordered and raw in previous_contents:
            return
        record = source_record(handle, raw, {predicate: value}, suffix=':source-claim:' + digest([raw, predicate]))
        record['parser'] = {'id': 'orion-source-claim-revision', 'version': '1.1.0'}
        record['custody'] = ['current-public-frontier', VERSION]
        record['source_member_envelope'] = member_envelope
        for atom in record['assertions']:
            atom['subject'] = subject
            if ordered:
                atom['order'] = {'domain': 'orion-frontier-release-order', 'key': int(frontier.stage[1:])}
        history.append('record', record, record_time=len(history.events))

    for claim in claims:
        identity = claim['id']
        subject = known[identity]['subject']
        append({'source_claim_id': identity, 'claim': claim, 'member': member}, subject, 'claim', claim)
        edges = [row for row in evidence if identity in row.get('supersedes', [])]
        # Supersession is explicit source content, not a claim invented from time.
        for edge in edges:
            append({'source_claim_id': identity, 'superseding_record': edge, 'member': member}, subject, 'supersedes', True)
        prior_edges = [raw for raw in previous_contents if isinstance(raw, dict) and raw.get('source_claim_id') == identity
                       and 'superseding_record' in raw]
        require(all(raw['superseding_record'] in edges for raw in prior_edges), 'source supersession disappeared; revision refused')
        append({'source_claim_id': identity, 'member': member, 'frontier': frontier.manifest,
                'enumerated_record_ids': [row['id'] for row in evidence],
                'scope': 'Only explicit supersedes edges in this exact released source member'},
               'released-member-completeness:' + identity, 'completeness', [[subject, 'supersedes']], ordered=True)


@dataclass
class FrontierSession:
    history: History
    native: dict
    current_documents: dict
    current_groups: dict


def _clone(history):
    output = History()
    for event in history.events:
        output.append(event['kind'], event['payload'], record_time=event['record_time'])
    return output


def _native(history, world, frontier, changed_members, changed_groups, *, previous=None):
    lineage = {atom['id']: {'public_handle': event['payload']['public_handle'], 'envelope_id': event['payload']['id'],
                          'event_id': event['id']} for event in history.events if event['kind'] == 'record'
               for atom in event['payload']['assertions']}
    conclusions = {}
    for group in GROUPS:
        row = world['assessments']['shared:frontier.' + group]
        conclusions[group] = {'status': 'SOURCE_REPORT_SUPPORTED' if row['established'] else 'UNKNOWN',
            'records': deepcopy(row['value'][0]) if row['established'] and len(row['value']) == 1 else [],
            'assessment_id': 'shared:frontier.' + group, 'epistemic_scope': 'Qualified reported relation; not measured occurrence truth',
            'dimensions': row['dimensions'], 'support_environments': row['support_environments'], 'receipt': row['receipt']}
    changed, unchanged = [], []
    if previous:
        for key, row in world['assessments'].items():
            (unchanged if previous['world']['assessments'].get(key) == row else changed).append(key)
    context = next(event['payload'] for event in reversed(history.events) if event['kind'] == 'context')
    claim_revisions = {identity: {'currentness': world['assessments']['shared:' + spec['name'] + '.currentness'],
                                'original_source_claim': world['assessments']['shared:' + spec['name'] + '.report'],
                                'source_supersession': world['assessments']['shared:' + spec['name'] + '.supersession']}
                       for identity, spec in context.get('source_claim_currentness', {}).items()}
    stable_content = []
    if previous:
        fields = ('value', 'dimensions', 'established', 'support_environments', 'findings', 'valid_intervals')
        stable_content = [key for key, row in world['assessments'].items() if key in previous['world']['assessments']
            and all(row[field] == previous['world']['assessments'][key][field] for field in fields)]
    return {'schema_version': 'mc-adapter.orion-native.v1', 'source_type': 'DRY_RUN_STUB', 'preformal_extension': True,
        'adapter_version': '1.1.0', 'mapping_version': VERSION, 'core_revision': CORE_REVISION,
        'frontier': frontier.manifest, 'world': world, 'snapshot_id': history.save_snapshot(world),
        'atomic_public_lineage': lineage, 'qualified_conclusions': conclusions,
        'source_claim_revisions': claim_revisions, 'unchanged_conclusion_content': stable_content,
        'outcomes': {name: deepcopy(conclusions[name]) for name in ('execution', 'effect', 'visibility', 'detection')},
        'outcome_projection_rule': 'Independent reported booleans by source record ID and scenario ID. No global latest-run verdict, missing field inference, measured provenance or query-performed inference.',
        'changed_members': changed_members, 'changed_groups': changed_groups,
        'changed_assessments': changed, 'unchanged_assessments': unchanged,
        'compiler_call_trace': [{'operation': 'Compiler.incremental' if previous else 'Compiler.compile',
                                'evaluation_time': world['evaluation_time']}],
        'target_refusals': ['This preformal frontier result is not mc-eval.capture.v1 and must not be submitted as a changed C0/C1 treatment.',
                            'No measured execution/effect or human controller claim is inferred from source report presence.'],
        'execution_action': 'NOT_INVOKED', 'execution_ref': None}


def begin_orion_frontier(frontier, *, evaluation_time, base_session=None):
    validate_frontier(frontier, expected_stage='T0')
    verify_core()
    require(type(evaluation_time) is int, 'explicit integer evaluation time required')
    if base_session:
        require(base_session.native['frontier']['sha256'] == frontier.manifest['orion_sha256'], 'base frontier pin differs')
        history = _clone(base_session.history)
        rebuilt = Compiler().compile(history, evaluation_time=base_session.native['world']['evaluation_time'])
        require(semantic_body(rebuilt) == semantic_body(base_session.native['world']), 'base history/world differs')
        context = frontier_context([e['payload'] for e in history.events if e['kind'] == 'context'][-1])
    else:
        history = History()
        context = frontier_context()
    history.append('context', context, record_time=len(history.events))
    docs, groups, members, selected = append_frontier_records(history, frontier)
    append_source_claim_revision(history, frontier, docs)
    world = Compiler().compile(history, evaluation_time=evaluation_time)
    native = _native(history, world, frontier, members, selected)
    if base_session:
        native['compiler_call_trace'].insert(0, {'operation': 'Compiler.compile', 'purpose': 'verify supplied base history',
             'evaluation_time': base_session.native['world']['evaluation_time']})
    return FrontierSession(history, native, docs, groups)


def advance_orion(session, frontier):
    verify_core()
    validate_frontier(frontier, expected_stage=frontier.stage)
    require(REGISTRY[frontier.stage]['previous'] == session.native['frontier']['frontier'], 'frontier transition is not the registered next stage')
    require(session.native['mapping_version'] == VERSION and session.native['core_revision'] == CORE_REVISION, 'unsupported prior mapping/core')
    history = _clone(session.history)
    recorded_frontier = next(event['payload']['raw_content']['frontier'] for event in reversed(history.events)
        if event['kind'] == 'record' and event['payload']['parser']['id'] == 'orion-current-member')
    require(recorded_frontier == session.native['frontier'], 'prior native frontier differs from recorded release')
    rebuilt = Compiler().compile(history, evaluation_time=session.native['world']['evaluation_time'])
    require(semantic_body(rebuilt) == semantic_body(session.native['world']), 'prior frontier history/world mismatch')
    # Reconstruct the saved source document/group state from immutable envelopes.
    docs, groups = reconstruct_source_state(history)
    require(docs == session.current_documents and groups == session.current_groups, 'prior frontier source state mismatch')
    docs, groups, members, selected = append_frontier_records(history, frontier, previous_docs=docs, previous_groups=groups)
    append_source_claim_revision(history, frontier, docs)
    world = Compiler().incremental(history, session.native['world'])
    native = _native(history, world, frontier, members, selected, previous=session.native)
    native['compiler_call_trace'].insert(0, {'operation': 'Compiler.compile', 'purpose': 'verify prior frontier history',
                                           'evaluation_time': world['evaluation_time']})
    return FrontierSession(history, native, docs, groups)


def reconstruct_source_state(history):
    docs, groups = {}, {}
    for event in history.events:
        if event['kind'] != 'record':
            continue
        record = event['payload']
        raw = record.get('raw_content', {})
        if record['parser']['id'] == 'orion-current-member':
            docs[raw['member']] = raw['content']
        elif record['parser']['id'] == 'orion-source-record-field-selection':
            groups[raw['selection']] = {'member': raw['member'], 'records': raw['records']}
    return docs, groups


def save_frontier_session(session, output_directory, *, previous_journal=None):
    """Exclusive native bundle; journal persists exact frontier/core/response pins."""
    prior = previous_journal['events'] if previous_journal else []
    previous = '0' * 64
    for index, event in enumerate(prior):
        require(event['sequence'] == index + 1 and event['previous'] == previous
                and event['sha256'] == digest({key: value for key, value in event.items() if key != 'sha256'}), 'prior journal tampering')
        previous = event['sha256']
    require(bool(prior) == (session.native['frontier']['frontier'] != 'T0'), 'noninitial output requires prior journal')
    if prior:
        require(REGISTRY[session.native['frontier']['frontier']]['previous'] == prior[-1]['frontier']['frontier'], 'journal predecessor differs')
        prefix = prior[-1]['history_prefix']
        events = session.history.events
        require(0 < prefix < len(events) and events[prefix - 1]['id'] == prior[-1]['history_head'], 'journal belongs to a different semantic history')
    root = Path(output_directory)
    root.mkdir(parents=True, exist_ok=False)
    payloads = {'native.json': session.native, 'world.json': semantic_body(session.native['world']),
        'history.json': {'format': 'mc-history/1', 'events': session.history.events},
        'source-state.json': {'documents': session.current_documents, 'groups': session.current_groups}}
    artifact_hashes = {}
    for name, value in payloads.items():
        data = canonical(value) + b'\n'
        with (root / name).open('xb') as stream:
            stream.write(data)
        artifact_hashes[name] = sha(data)
    event = {'sequence': len(prior) + 1, 'previous': prior[-1]['sha256'] if prior else '0' * 64,
             'frontier': session.native['frontier'], 'adapter_version': '1.1.0', 'core_revision': CORE_REVISION,
             'history_prefix': session.native['world']['history_prefix'], 'history_head': session.native['world']['history_head'],
             'snapshot_id': session.native['snapshot_id'],
             'request': {'operation': 'begin_orion_frontier' if not prior else 'advance_orion',
                         'evaluation_time': session.native['world']['evaluation_time']},
             'execution_action': 'NOT_INVOKED', 'execution_ref': None, 'artifacts': artifact_hashes}
    event['sha256'] = digest(event)
    journal = {'format': 'mc-adapter.journal/1', 'events': prior + [event]}
    with (root / 'journal.json').open('xb') as stream:
        stream.write(canonical(journal) + b'\n')
    return journal


def load_frontier_session(directory):
    from .runner import read_bundle
    data = read_bundle(directory)
    require(data['native']['schema_version'] == 'mc-adapter.orion-native.v1'
            and data['native']['mapping_version'] == VERSION, 'unsupported frontier native schema/mapping')
    history = History.read(Path(directory) / 'history.json')
    docs, groups = reconstruct_source_state(history)
    require(data['source-state'] == {'documents': docs, 'groups': groups}, 'source state differs from history')
    require(data['world'] == semantic_body(data['native']['world']), 'native snapshot differs')
    return FrontierSession(history, data['native'], docs, groups)


def explain_frontier_result(session, result_id):
    row = session.native['world']['assessments'][result_id]
    atom_ids = set(row['receipt']['atomic_assertion_ids'])
    events = session.history.events
    envelopes = [event for event in events if event['kind'] == 'record'
                 and any(atom['id'] in atom_ids for atom in event['payload']['assertions'])]
    member_ids = {event['payload'].get('source_member_envelope') for event in envelopes}
    members = [event for event in events if event['kind'] == 'record' and event['payload']['id'] in member_ids]
    context = next(event for event in events if event['id'] == row['receipt']['context_id'])
    all_receipts = {result['receipt']['id']: result['receipt'] for result in session.native['world']['assessments'].values()}
    trace = {}
    def visit(receipt):
        trace[receipt['id']] = receipt
        for parent in receipt['premise_receipts']:
            visit(all_receipts[parent])
    visit(row['receipt'])
    return deepcopy({'result': row, 'source_envelopes': envelopes, 'raw_member_envelopes': members,
                     'context': context, 'derivation_receipts': trace, 'snapshot_id': session.native['snapshot_id'],
                     'frontier': session.native['frontier']})
