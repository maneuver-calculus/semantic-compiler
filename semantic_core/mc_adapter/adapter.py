"""Narrow local MC boundary. Does not orchestrate or execute external actions."""
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from mc_mvp import Compiler, History
from .release import canonical, digest, sha, require, validate_release, validate_transition
from .mapping import build_mapping, observation_record, UNKNOWN_IDS

CORE_MANIFEST_SHA = 'b4d0a216a436a50721699f5fd1b433f22d63568d2b410d84a3a6261a52188b6e'
CORE_REVISION = 'mc-mvp-core/1.0.1;manifest-sha256:' + CORE_MANIFEST_SHA
VERSION = '1.0.0'


def verify_core():
    import json
    root = Path(__file__).resolve().parents[1]
    payload = (root / 'SEMANTIC_VERSION_MANIFEST.json').read_bytes()
    require(sha(payload) == CORE_MANIFEST_SHA, 'accepted core manifest changed')
    manifest = json.loads(payload)
    for item in manifest['files']:
        require(sha((root / item['path']).read_bytes()) == item['sha256'], 'accepted core file changed: ' + item['path'])


@dataclass
class Session:
    history: History
    release_data: dict
    native: dict


def semantic_body(world):
    return {key: value for key, value in world.items() if key != 'execution_stats'}


def compile_world(release, *, evaluation_time, history=None, previous_world=None, previous_release=None):
    validate_release(release)
    verify_core()
    data = release.data
    history = history if history is not None else History()
    context, records = build_mapping(release)
    if history.events:
        require(previous_world is not None and previous_release is not None, 'append needs prior world and release')
        validate_transition(previous_release, data)
        require(history.events[0]['payload'] == context, 'mapping context changed')
        old = Compiler().compile(history, evaluation_time=previous_world['evaluation_time'])
        require(semantic_body(old) == semantic_body(previous_world), 'previous world/history mismatch')
        # The prior history must be exactly the deterministic C0 input mapping.
        require([x['payload'] for x in history.events[1:]] == records, 'unexpected prior history records')
    else:
        require(previous_world is None and previous_release is None, 'empty history with previous state')
        history.append('context', context, record_time=0)
        for item in records:
            history.append('record', item, record_time=len(history.events))
    for observation in data['synthetic']['observations']:
        history.append('record', observation_record(observation), record_time=len(history.events))
    compiler = Compiler()
    if previous_world is None:
        world = compiler.compile(history, evaluation_time=evaluation_time)
        calls = [{'operation': 'Compiler.compile', 'evaluation_time': evaluation_time}]
    else:
        world = compiler.incremental(history, previous_world, evaluation_time=evaluation_time)
        calls = [{'operation': 'Compiler.compile', 'purpose': 'verify supplied prior history',
                  'evaluation_time': previous_world['evaluation_time']},
                 {'operation': 'Compiler.incremental', 'evaluation_time': evaluation_time}]
    snapshot_id = history.save_snapshot(world)
    lineage = {atom['id']: {'public_handle': event['payload']['public_handle'],
               'envelope_id': event['payload']['id'], 'event_id': event['id']}
               for event in history.events if event['kind'] == 'record' for atom in event['payload']['assertions']}
    native = {'schema_version': 'mc-adapter.native.v1', 'source_type': 'DRY_RUN_STUB',
        'core_revision': CORE_REVISION, 'input_digest': release.input_digest,
        'request': {'operation': 'compile_world', 'mission_id': data['mission_id'],
                    'checkpoint_id': data['checkpoint_id'], 'evaluation_time': evaluation_time},
        'frontier': data['orion'], 'world': world, 'snapshot_id': snapshot_id,
        'history_head': world['history_head'], 'atomic_public_lineage': lineage,
        'derivation_trace': {key: row['receipt'] for key, row in world['assessments'].items()},
        'compiler_call_trace': calls, 'before_after_changes': [], 'target_refusals': []}
    if previous_world:
        native['before_after_changes'] = [{'result_id': key, 'before': previous_world['assessments'].get(key), 'after': value}
             for key, value in world['assessments'].items() if previous_world['assessments'].get(key) != value]
    native['qualified_mission_result'] = evaluate_mission(native)
    return Session(history, data, native)


def ingest_observation(session, released_observation, current_release):
    require(released_observation in current_release.data['synthetic']['observations'], 'observation not in current release')
    # Clone the append-only prefix: caller's prior session remains immutable.
    history = History()
    for event in session.history.events:
        history.append(event['kind'], event['payload'], record_time=event['record_time'])
    return compile_world(current_release, evaluation_time=session.native['world']['evaluation_time'],
                         history=history, previous_world=session.native['world'], previous_release=session.release_data)


def evaluate_mission(native_result):
    """Named view of core rows. Never reads original public inputs or fixture answers."""
    rows = native_result['world']['assessments']
    refusals = []

    def single(name, default=None):
        row = rows['shared:' + name]
        if len(row['value']) != 1 or row['dimensions']['conflict'] == 'contested' or not row['established']:
            if row['value'] or row['support_environments']:
                refusals.append({'result_id': 'shared:' + name, 'cause': 'Cannot normalize ambiguous, inactive or incomplete value; native alternatives retained'})
            return deepcopy(default)
        return deepcopy(row['value'][0])

    requested = single('mission.requested_scenario', {})
    candidate_rows = [row for key, row in rows.items() if key.startswith('shared:candidate.') and row['established']]
    selected_index = candidate_rows[0]['id'].split('.')[-1] if len(candidate_rows) == 1 else None
    comparisons, prerequisites = [], []
    policy = {'status': 'UNKNOWN', 'declared_value': 'UNKNOWN', 'occurrence_outcome': 'UNKNOWN', 'kind': 'CATALOG_DECLARATION'}
    if selected_index is not None:
        prefix = 'catalog.' + selected_index + '.'
        comparisons = [{'scenario_id': requested.get('scenario_id'), 'verdict': 'CANDIDATE_ONLY',
            'basis': ['behavior', 'prerequisites', 'mechanism', 'effect', 'observables']}]
        names = single(prefix + 'prerequisites', [])
        prerequisites = [{'name': name, 'status': 'UNKNOWN'} for name in names]
        declaration = single(prefix + 'declared_effect_token', 'UNKNOWN')
        policy = {'status': 'CONDITIONAL' if declaration in ('BLOCK', 'ALLOW') else 'UNKNOWN',
                  'declared_value': declaration, 'occurrence_outcome': 'UNKNOWN', 'kind': 'CATALOG_DECLARATION'}
    else:
        refusals.append({'result_id': 'candidate', 'cause': 'Unique identity-based catalog candidate not established'})
    defaults = {'execution': 'NOT_SUPPLIED', 'effect': 'UNKNOWN', 'visibility': 'UNKNOWN',
                'detection_query': 'NOT_SUPPLIED', 'detection': 'UNKNOWN'}
    values, evidence = {}, {}
    for name, default in defaults.items():
        values[name] = single('observation.' + name, default)
        row = rows['shared:observation.' + name]
        evidence[name] = sorted({native_result['atomic_public_lineage'][atom]['public_handle']
            for env in row['support_environments'] for atom in env['assertions']}) if values[name] != default or row['established'] else []
    outcomes = {
        'execution': {'status': values['execution'], 'evidence_refs': evidence['execution']},
        'effect': {'outcome': values['effect'], 'evidence_refs': evidence['effect']},
        'visibility': {'status': values['visibility'], 'evidence_refs': evidence['visibility']},
        'detection': {'query_status': values['detection_query'], 'outcome': values['detection'],
                      'evidence_refs': sorted(set(evidence['detection_query'] + evidence['detection']))}}
    conflicts = [{'result_id': key, 'values': row['value'], 'findings': row['findings']}
                 for key, row in rows.items() if row['dimensions']['conflict'] == 'contested']
    result = {'source_assertions': single('mission.source_assertions', []), 'claims': [],
        'unknowns': [name for name in UNKNOWN_IDS if not rows['shared:unknown.' + name]['established']],
        'conflicts': conflicts, 'applicability': {'status': 'UNKNOWN', 'host_mapping': None},
        'scenario_comparisons': comparisons, 'prerequisites': prerequisites, 'policy_expectation': policy,
        'qualification': {'synthetic': True, 'authoritative': False, 'real_threat_fidelity_evaluable': False,
                          'orion_macro_link_established': False}, 'outcomes': outcomes,
        'provenance': {'mission_ref': 'mission:' + native_result['request']['mission_id'],
                      'catalog_refs': ['catalog:' + requested['scenario_id']] if selected_index is not None else [],
                      'observation_refs': sorted({x for refs in evidence.values() for x in refs})}}
    details = {'view': 'mc-adapter.qualified-mission/1.0.0',
        'projection_rule': 'Read single established source-content values; preserve unknowns, alternatives and raw qualified rows. Candidate identity is not behavioral equivalence.',
        'narrowing': 'Shared source-content scope; ORION rows retained only in native World IR. No claim about defender observability of occurrence facts.',
        'ordering': 'Catalog order; lexical conflict result IDs; no chronology inferred',
        'results': result, 'hypotheses': {'kind': 'SUPPLIED_SYNTHETIC_INTERPRETATION', 'value': single('mission.interpretation')},
        'evidence_requests': {'kind': 'SUPPLIED_MISSION_QUESTIONS', 'questions': single('mission.questions', [])},
        'comparison_details': {key: row for key, row in rows.items() if key.startswith(('shared:catalog.', 'shared:candidate.', 'shared:mission.footprint', 'shared:prerequisite.'))},
        'refusals': refusals + [{'result_id': 'additional-capture-claims', 'cause': 'Native multi-dimensional source-content qualification is preserved in World IR; this minimal capture profile emits no additional substantive claims.'}],
        'narrative': 'Supplied synthetic source statements only. Host applicability and occurrence policy outcome remain UNKNOWN. Catalog expectation is conditional. '
                     + ('The supplied report states execution=' + str(values['execution']) + ', effect=' + str(values['effect'])
                        + ', visibility=' + str(values['visibility']) + ', detector query=' + str(values['detection_query'])
                        + ', detector outcome=' + str(values['detection']) + '. This is not a measured execution receipt.')}
    return details


def explain_result(session, result_id):
    native = session.native
    row = native['world']['assessments'][result_id]
    atom_ids = {atom for env in row['support_environments'] for atom in env['assertions']}
    envelopes = [event for event in session.history.events if event['kind'] == 'record'
                 and any(atom['id'] in atom_ids for atom in event['payload']['assertions'])]
    receipts = {value['receipt']['id']: value['receipt'] for value in native['world']['assessments'].values()}
    selected = {}

    def visit(receipt):
        selected[receipt['id']] = receipt
        for identity in receipt['premise_receipts']:
            visit(receipts[identity])
    visit(row['receipt'])
    return deepcopy({'result': row, 'source_envelopes': envelopes, 'derivation_receipts': selected,
                     'context': session.history.events[0], 'snapshot_id': native['snapshot_id']})


def make_capture(session, run_id, previous=None):
    native, data = session.native, session.release_data
    result = deepcopy(native['qualified_mission_result']['results'])
    native['target_refusals'] = native['qualified_mission_result']['refusals']
    producer = {'name': 'mc-local-dry-run-adapter', 'version': VERSION, 'kind': 'LOCAL_ADAPTER',
                'mc_used': True, 'core_revision': CORE_REVISION, 'model': None, 'effort': None}
    require(bool(previous) == (data['checkpoint_id'] == 'C1'), 'capture predecessor required only at C1')
    if previous:
        require(previous['condition'] == 'B' and previous['producer'] == producer and previous['run_id'] == run_id
                and previous['mission_id'] == data['mission_id'] and previous['checkpoint_id'] == 'C0', 'capture lineage mismatch')
    return {'schema_version': 'mc-eval.capture.v1', 'source_type': 'DRY_RUN_STUB', 'run_id': run_id,
        'condition': 'B', 'checkpoint_id': data['checkpoint_id'], 'mission_id': data['mission_id'],
        'input_digest': native['input_digest'], 'producer': producer, 'results': result,
        'revision': {'previous_capture_sha256': digest(previous) if previous else None},
        'metrics': {key: None for key in ('wall_time_ms', 'input_tokens', 'output_tokens', 'tool_calls', 'cost_usd')}}
