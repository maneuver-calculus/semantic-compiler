"""Versioned source-content mapping expressed only in the accepted core DSL."""
from datetime import datetime, timezone
import io
import zipfile
from .release import digest, loads, require, T0_SHA

VERSION = 'mc-adapter-dry-run-mapping/1.0.0'
UNKNOWN_IDS = ['ORION_HOST_MAPPING', 'HOST_ENFORCEMENT', 'REAL_EXECUTION_PROVIDER', 'THREAT_ATTRIBUTION']
OBS_FIELDS = {'execution': ('execution', 'status'), 'effect': ('behavioral_effect', 'outcome'),
              'visibility': ('telemetry', 'status'), 'telemetry_refs': ('telemetry', 'record_refs'),
              'detection_query': ('detector', 'query_status'), 'detection': ('detector', 'outcome')}


def utc_seconds(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.tzinfo is not None and parsed.microsecond == 0, 'timestamp needs UTC offset and whole seconds')
    return int(parsed.astimezone(timezone.utc).timestamp())


def source_record(handle, content, fields, *, suffix='', start=0, source_time=None):
    identity = handle + suffix
    atoms = []
    for predicate, value in fields.items():
        atoms.append({'id': 'atom:' + digest([identity, predicate, value]), 'subject': handle,
            'predicate': predicate, 'value': value, 'valid_time': [start, None],
            'order': {'domain': 'source-content-unordered', 'key': 1}, 'provenance': 'asserted',
            'qualifiers': {'availability': 'up', 'trust': 'unreported', 'freshness': 'fresh', 'conflict': 'clear',
                           'observability': 'observable', 'validation': 'provisional', 'support': 'active'}})
    return {'id': 'envelope:' + digest([identity, content]), 'source': handle, 'source_type': 'DRY_RUN_STUB',
            'custody': ['current-public-release', VERSION], 'raw_artifact': 'release-content://' + digest(content),
            'raw_content': content, 'source_record_time': source_time,
            'parser': {'id': 'public-source-content', 'version': '1.0.0'},
            'semantic_scope': 'Supplied source statement only; no admission of occurrence truth or measured fact',
            'public_handle': handle, 'assertions': atoms}


def build_mapping(release):
    data = release.data
    mission = data['synthetic']['mission']
    mission_handle = 'mission:' + mission['fixture_id']
    requested = mission['mission_request']['scenario_id']
    records = [source_record(mission_handle, mission, {
        'source_assertions': mission['source_package']['source_assertions'],
        'requested_scenario': {'scenario_id': requested}, 'interpretation': mission['maneuver_interpretation'],
        'questions': mission['orion_applicability']['questions'], 'footprint': mission['observable_footprint']})]
    rules = []

    def query(name, subject, predicate):
        rules.append({'id': name, 'op': 'query', 'version': '1.0.0', 'subject': subject, 'predicate': predicate})
        return name

    for field in ('source_assertions', 'requested_scenario', 'interpretation', 'questions', 'footprint'):
        query('mission.' + field, mission_handle, field)
    for index, item in enumerate(data['synthetic']['catalog']):
        handle = 'catalog:' + item['scenario_id']
        declared = item['expected_effect'].partition(' ')[0]
        fields = {key: item[key] for key in ('behavior_description', 'prerequisites', 'expected_mechanism',
                  'expected_effect', 'expected_telemetry', 'expected_detector_relationship')}
        fields['identity'] = {'scenario_id': item['scenario_id']}
        fields['declared_effect_token'] = declared if declared in ('BLOCK', 'ALLOW') else 'UNKNOWN'
        records.append(source_record(handle, item, fields))
        keys = [query('catalog.' + str(index) + '.' + key, handle, key) for key in fields]
        rules.append({'id': 'candidate.' + str(index), 'op': 'all', 'version': '1.0.0',
                      'inputs': ['mission.requested_scenario'] + keys,
                      'joins': [{'left': 0, 'left_field': 'scenario_id', 'right': 7, 'right_field': 'scenario_id'}]})
        for position, name in enumerate(item['prerequisites']):
            query('prerequisite.' + str(index) + '.' + str(position), 'occurrence:' + requested, 'satisfied:' + name)
    for name in UNKNOWN_IDS:
        query('unknown.' + name, 'occurrence:' + requested, name)
    for name in OBS_FIELDS:
        query('observation.' + name, 'observation-subject:' + requested, name)
    # Keep the actual current ORION rows, including source time/visibility/notes.
    # These are source-content statements; no macro links or observation functions are inferred.
    with zipfile.ZipFile(io.BytesIO(release.orion_bytes)) as archive:
        for member in sorted(archive.namelist()):
            raw = archive.read(member).decode('utf-8')
            rows = [loads(line) for line in raw.splitlines() if line.strip()] if member.endswith('.jsonl') else [loads(raw) if member.endswith('.json') else raw]
            for index, row in enumerate(rows):
                handle = 'orion:' + T0_SHA
                content = {'member': member, 'row_index': index, 'row': row}
                predicate = 'content:' + member + ':' + str(index)
                records.append(source_record(handle, content, {predicate: row}, suffix=':' + predicate,
                              source_time=row.get('record_time') if isinstance(row, dict) else None))
                query('orion.' + digest([member, index])[:20], handle, predicate)
    context = {'source_type': 'DRY_RUN_STUB', 'versions': {
        'contract': 'admission-clauses/0.2.0', 'spec': 'MC-SPEC/0.4.20', 'ontology': 'mc-core/0.4.20.2',
        'library': 'dry-run-library/1.0.0', 'core': 'mc-mvp-core/1.0.1', 'mapping': VERSION,
        'visibility': 'mc-rules-visibility/1.0.1', 'policy': 'catalog-declaration-parser/1.0.0'},
        'rules': rules, 'reference_points': {}, 'order_domains': ['source-content-unordered'],
        'completeness': {'scope': 'Only released source-content statements; no occurrence completeness declaration',
            'extensions': ['A1-A8 source qualification and replay; N1/N2 retained core capability, not inferred posture'],
            'declared_limits': ['DRY_RUN_STUB; no execution provider invocation', 'Synthetic reports lack measured test receipts',
                'No occurrence host mapping, enforcement, threat attribution or real CTI',
                'MC-SPEC 6.3 interference unspecified; 7.1.2 collection/manifestation limitation retained where no function supplied',
                'No per-reference-point engine or generalized belief model; ontology stamp pending'],
            'tiebreak': None,
            'clock': 'History.record_time is explicit canonical collection sequence, not source time. Source ISO times are retained in envelopes. Observation valid_time is Unix UTC whole seconds [start,null). Untimed source-content availability starts at 0; original ORION temporal fields remain source content, not asserted occurrence intervals.'}}
    return context, records


def observation_record(observation):
    fields = {name: observation[area][field] for name, (area, field) in OBS_FIELDS.items()}
    record = source_record('observation:' + observation['observation_id'], observation, fields,
                           start=utc_seconds(observation['valid_time']), source_time=observation['record_time'])
    record['source_record_time_utc_seconds'] = utc_seconds(observation['record_time'])
    for atom in record['assertions']:
        atom['subject'] = 'observation-subject:' + observation['scenario_id']
    return record
