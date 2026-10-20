"""Participant summaries with full native details available through inspect.

These views do not change compiler inputs, native truth, or the decision ledger.
Every alternative support environment survives; only its dimensions equal to
the aggregate are inherited. The broker retains the original body and receipts.
"""
from copy import deepcopy
from collections import Counter
import hashlib
import json


VIEW_VERSION = 'mc-world.participant-view/2'


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode('utf-8')).hexdigest()


def _audit(result):
    return {'version': VIEW_VERSION, 'full_result_sha256': _digest(result),
            'full_details_tool': 'inspect', 'retained_host_audit': True}


def _support(environments, dimensions, assertion_ids, intern):
    rows = []
    for environment in environments:
        row = deepcopy(environment)
        # Empty overrides means every dimension equals the parent assessment.
        # Preserve keys missing from the aggregate rather than losing them.
        qualifiers = row.pop('dimensions', {})
        row['dimension_overrides'] = {key: value for key, value in qualifiers.items()
                                      if key not in dimensions or dimensions[key] != value}
        if set(dimensions) - set(qualifiers):
            row['dimension_absences'] = sorted(set(dimensions) - set(qualifiers))
        # Provenance strings are retained in inspect, while the exact atomic
        # assertion identifiers below preserve every evidence support set.
        row.pop('provenance', None)
        assertions = row.pop('assertions', [])
        if assertions != assertion_ids:
            row['assertion_refs'] = [intern(identity) for identity in assertions]
        rows.append(row)
    return rows


def _assessment(row, defaults, intern):
    if not isinstance(row, dict):
        return deepcopy(row)
    receipt = row.get('receipt', {})
    value = {key: deepcopy(row[key]) for key in ('value', 'established', 'valid_intervals') if key in row}
    dimensions = row.get('dimensions', {})
    value['dimensions'] = {key: item for key, item in dimensions.items() if key not in defaults or defaults[key] != item}
    assertion_ids = receipt.get('atomic_assertion_ids', [])
    value['assertion_refs'] = [intern(identity) for identity in assertion_ids]
    value['support'] = _support(row.get('support_environments', []), dimensions, assertion_ids, intern)
    if len(value.get('valid_intervals', [])) == 1 and value['support'] == [{'valid_time': value['valid_intervals'][0], 'dimension_overrides': {}}]:
        # Ordinary single-environment evidence uses the exact aggregate interval,
        # complete resolved dimensions and assertion_refs. All other sets remain.
        del value['support']
    if not value['dimensions']:
        del value['dimensions']
    for key in ('negative_selectors', 'premise_receipts'):
        if receipt.get(key):
            value[key] = deepcopy(receipt[key])
    # Future semantic additions and nonempty native findings remain visible;
    # omit only identified receipt/display/provenance verification boilerplate.
    handled = {'id', 'scope', 'value', 'established', 'dimensions', 'valid_intervals', 'receipt',
               'support_environments', 'input_fingerprint', 'provenance'}
    for key, extra in row.items():
        if key not in handled and extra not in ({}, []):
            value[key] = deepcopy(extra)
    return value


def _summaries(rows):
    dimensions = [row.get('dimensions', {}) for row in rows.values()]
    shared_keys = set.intersection(*(set(row) for row in dimensions)) if dimensions else set()
    defaults = {key: Counter(row[key] for row in dimensions).most_common(1)[0][0] for key in sorted(shared_keys)}
    assertions, lookup = {}, {}
    def intern(identity):
        if identity not in lookup:
            ref = 'a' + str(len(lookup) + 1)
            lookup[identity] = ref
            assertions[ref] = identity
        return lookup[identity]
    values = {key: _assessment(row, defaults, intern) for key, row in rows.items()}
    return values, defaults, assertions


def _queries(queries):
    """Factor shared exact selector bases, without changing any query identity."""
    if not isinstance(queries, list):
        return deepcopy(queries), {}
    bases, identities, summaries = {}, {}, {}
    for query in queries:
        base = {key: deepcopy(query[key]) for key in ('subject', 'predicate', 'scope') if key in query}
        fingerprint = json.dumps(base, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        if fingerprint not in identities:
            identity = 's' + str(len(identities) + 1)
            identities[fingerprint] = identity
            bases[identity] = base
        summary = {key: deepcopy(value) for key, value in query.items()
                   if key not in {'id', 'subject', 'predicate', 'scope'}}
        summary['selector_ref'] = identities[fingerprint]
        summaries[query['id']] = summary
    return summaries, bases


def _world_result(result):
    world = result.get('world')
    if not isinstance(world, dict) or not isinstance(world.get('assessments'), dict):
        return deepcopy(result)
    value = {key: deepcopy(result[key]) for key in ('snapshot_id', 'history_id', 'evaluation_time',
             'checkpoint', 'accepted_source_count', 'source_type') if key in result}
    value['schema_version'] = 'mc-world.participant-state/2'
    summaries, defaults, assertions = _summaries(world['assessments'])
    value['world'] = {'assessments': summaries, 'qualification_defaults': defaults, 'assertions': assertions,
        'inheritance': 'dimensions override qualification_defaults; absent support means one environment using valid_intervals[0], resolved dimensions and assertion_refs; support dimension_overrides override resolved dimensions, minus dimension_absences; omitted support assertion_refs inherit row assertion_refs; assertion_refs resolve in assertions'}
    for key in ('completeness', 'typed_visibility'):
        if world.get(key):
            value['world'][key] = deepcopy(world[key])
    value['query_ids'] = [query['id'] for query in result.get('queries', [])]
    literal = {'status': 'literal', 'alias_assertion_ids': [], 'targets': []}
    value['literal_resolution_default'] = literal
    value['query_resolution'] = {key: deepcopy(row) for key, row in result.get('query_resolution', {}).items()
                                  if row != literal}
    value['participant_view'] = _audit(result)
    return value


def _catalog_result(result):
    if not isinstance(result.get('entries'), list):
        return deepcopy(result)
    value = {key: deepcopy(result[key]) for key in ('history_id', 'snapshot_id', 'evaluation_time',
             'accepted_source_count', 'offset', 'next_offset', 'meaning') if key in result}
    value['schema_version'] = 'mc-world.participant-catalog/2'
    value['total_scalar_entries'] = result.get('total', len(result['entries']))
    claims, groups = [], {}
    field_keys = {'value', 'value_preview', 'value_characters', 'value_sha256', 'value_truncated',
                  'value_kind', 'limitation', 'value_location', 'queryable_scalar'}
    common_keys = {'source_id', 'claim_id', 'assertion_id', 'revision', 'valid_time', 'qualification', 'correction_of'}
    value['qualification_defaults'] = {'validation': 'provisional', 'trust': 'unreported'}
    value['queryable_scalar_default'] = True
    for entry in result['entries']:
        if 'selector' not in entry:
            # Preserve a bounded-catalog limitation row verbatim. It has no
            # usable selector and must never become an invented query path.
            claims.append(deepcopy(entry))
            continue
        base = {key: deepcopy(item) for key, item in entry['selector'].items() if key != 'value_path'}
        common = {key: deepcopy(entry[key]) for key in common_keys if key in entry}
        if common.get('qualification') == value['qualification_defaults']:
            del common['qualification']
        common['selector'] = base
        identity = json.dumps(common, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        if identity not in groups:
            grouped = dict(common, fields=[])
            groups[identity] = grouped
            claims.append(grouped)
        field = {key: deepcopy(entry[key]) for key in field_keys if key in entry}
        if 'value_path' in entry['selector']:
            field['value_path'] = entry['selector']['value_path']
        # Value location is redundant for queryable scalars: value_path is the
        # exact native path. Unsupported shapes retain their location for review.
        if field.get('queryable_scalar'):
            field.pop('value_location', None)
            del field['queryable_scalar']
        groups[identity]['fields'].append(field)
    value['claims'] = claims
    value['pagination'] = 'next_offset pages original scalar entries; a claim can continue on the next page'
    value['quote_available_via_read'] = True
    value['source_detail'] = 'read({source_id}) returns full supporting text; field queryable_scalar defaults true; claim qualification defaults qualification_defaults; valid_time is half-open and is not current truth'
    return value


def _evaluation(value):
    return {key: deepcopy(value[key]) for key in ('version', 'state', 'satisfied', 'selected_branch', 'result', 'blockers')
            if key in value}


def _decision_result(result):
    extension = result.get('extension')
    if not isinstance(extension, dict):
        # Publication/control bodies are already concise, apart from duplicated
        # native-world audit capture on MC publication.
        value = deepcopy(result)
        if isinstance(value.get('capture'), dict):
            capture = value.pop('capture')
            value['capture'] = {'retained_host_audit': True, 'sha256': _digest(capture)}
        return value
    value = {key: deepcopy(item) for key, item in result.items() if key not in {'extension', 'capture', 'participant_view'}}
    bindings, defaults, assertions = _summaries({name: binding.get('assessment', {})
                                               for name, binding in extension.get('condition_state_bindings', {}).items()})
    declared = {condition['id']: condition for condition in extension.get('decisive_conditions', [])}
    for name, binding in extension.get('condition_state_bindings', {}).items():
        bindings[name].update({key: deepcopy(binding[key]) for key in ('assessment_id', 'state', 'value') if key in binding})
        if name in declared:
            bindings[name]['equals'] = deepcopy(declared[name]['equals'])
    # Full submitted rule and condition definitions remain; only repeated trees,
    # evaluated requirement lists, and verification copies move to host audit.
    value['extension'] = {key: deepcopy(extension[key]) for key in ('decision_rule', 'state_snapshot')
                          if key in extension}
    value['extension']['condition_state_bindings'] = bindings
    value['extension']['qualification_defaults'] = defaults
    value['extension']['assertions'] = assertions
    # One top-level result prevents re-running reassess to discover its nesting.
    value['rule_evaluation'] = _evaluation(extension.get('rule_evaluation', {}))
    value['participant_view'] = _audit(result)
    value['participant_view']['inheritance'] = 'dimensions override extension.qualification_defaults; support inherits row dimensions and assertion_refs; absent support is one environment at valid_intervals[0]; assertion_refs resolve in extension.assertions'
    return value


def participant_view(method, body):
    value = deepcopy(body)
    if not isinstance(value, dict) or not value.get('ok') or not isinstance(value.get('result'), dict):
        return value
    if method in {'ingest', 'query', 'current'}:
        value['result'] = _world_result(value['result'])
    elif method == 'catalog':
        value['result'] = _catalog_result(value['result'])
    elif method in {'commit', 'reassess', 'publish'}:
        value['result'] = _decision_result(value['result'])
    return value
