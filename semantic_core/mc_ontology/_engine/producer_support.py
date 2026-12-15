"""Compiler carrier utilities; no new upstream ontology concepts are defined."""
import copy
from datetime import datetime
import hashlib
import json
import re

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

P = Namespace('https://maneuvercalculus.org/ontology/provenance/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')


def iri(value, name='IRI'):
    if not isinstance(value, str) or not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:[^\s<>]+$', value):
        raise ValueError(name + ' must be an absolute IRI')
    return URIRef(value)


def fields(item, required, optional=()):
    if not isinstance(item, dict) or not set(required) <= set(item) or set(item) - set(required) - set(optional):
        raise ValueError('carrier requires ' + ', '.join(sorted(required)) + '; unknown fields are prohibited')


def iris(values, name, nonempty=False):
    if not isinstance(values, list) or (nonempty and not values):
        raise ValueError(name + ' must be ' + ('a nonempty ' if nonempty else 'a ') + 'list of IRIs')
    for value in values:
        iri(value, name)
    if len(values) != len(set(values)):
        raise ValueError(name + ' must not contain duplicates')


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError('at_time must be an explicit timezone-qualified ISO8601 dateTime')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise ValueError('invalid explicit dateTime') from exc
    if parsed.tzinfo is None:
        raise ValueError('dateTime requires an explicit timezone')
    return parsed


def identifier(kind, *values):
    raw = json.dumps(values, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    return URIRef('urn:mc:derived:' + kind + ':' + hashlib.sha256(raw).hexdigest())


def derivation(graph, item, context, evaluation_time):
    run = identifier('run', item, context, evaluation_time)
    graph.add((run, RDF.type, P.DerivationRun))
    return run


def attach_library_provenance(output, prior_results):
    """Carry §2.5's selected maneuver library through the producer stage.

    The ontology execution profile is retained by the runtime receipt. It is
    not a maneuver-library revision. Unselected or conflicting library bases
    stay explicit JSON qualifications rather than invented RDF revision values.
    """
    supported = {'grounding_evidence', 'coverage_evaluation', 'health_evaluation', 'design_profile'}
    for result in output['results']:
        if result.get('kind') not in supported:
            continue
        item = result['input']
        selected = sorted({item[key] for key in ('core_computation', 'required_set') if key in item})
        selections, unresolved, nested_unresolved = [], [], []
        for name in selected:
            matches = [r for r in prior_results if r.get('input_id') == name
                       and r.get('kind') == 'core_computation']
            if (len(matches) != 1 or not matches[0].get('library_revision')
                    or not matches[0].get('library_scope')):
                unresolved.append(name)
                continue
            row = matches[0]
            events = set(row.get('source_events', []))
            if row.get('source_event'):
                events.add(row['source_event'])
            selections.append({'input_id': row['input_id'], 'library_scope': row['library_scope'],
                'library_revision': row['library_revision'], 'population_scope': row.get('population_scope'),
                'source_events': sorted(events), 'input': copy.deepcopy(row.get('input'))})

        def nested_bases(value):
            if isinstance(value, dict):
                basis = value.get('library_basis')
                if isinstance(basis, dict):
                    selections.extend(copy.deepcopy(basis.get('selections', [])))
                    if basis.get('status') != 'selected':
                        nested_unresolved.append({'input_id': value.get('input_id'),
                                                  'status': basis.get('status')})
                for key, child in value.items():
                    if key not in ('input', 'library_basis', 'qualifications'):
                        nested_bases(child)
            elif isinstance(value, list):
                for child in value:
                    nested_bases(child)

        for key, value in result.items():
            if key not in ('input', 'library_basis', 'qualifications'):
                nested_bases(value)
        # The same selected grounding may be carried in several coverage limbs.
        # Keep its one source basis, without choosing between distinct premises.
        unique = {json.dumps(row, sort_keys=True, separators=(',', ':')): row for row in selections}
        selections = [unique[key] for key in sorted(unique)]
        selections.sort(key=lambda row: (row['input_id'], row['library_scope'], row['library_revision']))
        keys = {(row['library_scope'], row['library_revision']) for row in selections}
        candidates = sorted({r['input_id'] for r in prior_results
            if item.get('core') and r.get('kind') == 'core_computation' and r.get('core') == item['core']})
        if not selected:
            status = 'unselected' if 'core' in item else 'unreported'
        elif unresolved or nested_unresolved or not keys:
            status = 'unresolved'
        elif len(keys) > 1:
            status = 'multiple-bases'
        else:
            status = 'selected'
        revision = next(iter(keys))[1] if status == 'selected' else None
        basis = {'status': status, 'library_revision': revision, 'selections': selections,
            'unresolved_computations': unresolved, 'candidate_computations': candidates,
            'unresolved_dependencies': sorted(nested_unresolved,
                key=lambda row: (str(row['input_id']), str(row['status']))), 'source_clauses': ['2.5']}
        result['library_basis'] = basis
        run = identifier('run', item, result['context'], result['evaluation_time'])
        if (run, RDF.type, P.DerivationRun) in output['derived']:
            output['derived'].remove((run, P['run.library_revision'], None))
            if revision is not None:
                output['derived'].add((run, P['run.library_revision'], Literal(revision, datatype=XSD.string)))
        if status != 'selected':
            issue = qualification('maneuver-library-basis-' + status, '2.5',
                'No single selected maneuver-library basis is established for this output. '
                'The execution profile is not substituted for a library revision; this qualification '
                'does not change the separately reported evidence or verdict.',
                input_id=result['input_id'], basis=copy.deepcopy(basis))
            result.setdefault('qualifications', []).append(issue)
            output.setdefault('qualifications', []).append(copy.deepcopy(issue))
        result['source_clauses'] = sorted(set(result.get('source_clauses', [])) | {'2.5'})


def fact(graph, subject, kind, run):
    graph.add((subject, RDF.type, kind))
    graph.add((subject, P.kind, P['kind.derived']))
    graph.add((subject, P.derived_in_run, run))


def evaluation(graph, at_time):
    node = identifier('evaluation', at_time)
    graph.add((node, RDF.type, C.EvaluationContext))
    graph.add((node, C['evaluation.time'], Literal(at_time, datatype=XSD.dateTime)))
    return node


def qualification(code, clause, detail, **extra):
    return {'code': code, 'source_clause': clause, 'detail': detail, **extra}


def envelope(binding, context, evaluation_time, **result):
    return {'input_id': binding['input']['id'], 'kind': binding['input']['kind'],
            'input': copy.deepcopy(binding['input']), 'source_events': [binding['source_event']],
            'context': context, 'evaluation_time': evaluation_time, **result}


def resolve_core(item, prior_results, *, with_support=False):
    def resolved(core, qualifications, support=None):
        return (core, qualifications, copy.deepcopy(support)) if with_support else (core, qualifications)
    if 'core' in item:
        candidates=[r for r in prior_results if r.get('core')==item['core'] and r.get('support_basis') is not None]
        q=[qualification('core-support-computation-unselected','7.2.3',
            'Core identity alone does not select a population-relative support; name its computation.',
            computations=sorted(r['input_id'] for r in candidates))] if candidates else []
        return resolved(iri(item['core'], 'core'), q)
    matches = [r for r in prior_results if r.get('input_id') == item.get('core_computation')]
    if len(matches) == 1 and matches[0].get('core'):
        result=matches[0]
        return resolved(iri(result['core']), copy.deepcopy(result.get('qualifications', [])), result.get('support_basis'))
    return resolved(None, [qualification('core-computation-unresolved', '4.4.4',
        'The named computation has not produced a usable core; no grounding or transfer default is assumed.')])
