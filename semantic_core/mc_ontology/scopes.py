"""Explicit compiler representation of an empty enumerated Scope (§4.3.3).

The source RDF shape correctly rejects a claim with no expressed scope. RDF
has no edge denoting an empty enumeration; this closed carrier expresses that
declaration without inventing a member or a membership-comprehension language.
Nonempty membership continues to use the source scope.member relation.
"""
import copy
import json

from rdflib import Graph, Namespace, RDF, URIRef

from .producer_support import fields, iri, envelope, qualification

C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')


def validate_precondition_input(item):
    """An explicit incomplete declaration; this does not assert completeness."""
    fields(item, {'kind', 'id', 'record', 'claim', 'status'})
    if item['kind'] != 'precondition_completeness' or item['status'] != 'possibly-incomplete':
        raise ValueError('precondition_completeness supports only possibly-incomplete')
    for key in ('id', 'record', 'claim'):
        iri(item[key], key)


def incomplete_preconditions(graph, record=None, *, prior_results=()):
    """Read record-scoped markers, preserving identity aliases and premises."""
    attached = getattr(graph, '_precondition_completeness', {})
    attached = [row for group in attached.values() for row in group] if isinstance(attached, dict) else list(attached)
    candidates = [row for row in attached + list(prior_results)
                  if row.get('kind') == 'precondition_completeness' and row.get('status') == 'possibly-incomplete']
    if not candidates:
        return {} if record is None else []
    from .admission import instance_identity_map
    identities = instance_identity_map(graph)
    identify = lambda node: identities.get(node, node)
    result = {}
    for row in candidates:
        key = str(identify(iri(row['record'])))
        if row not in result.setdefault(key, []):
            result[key].append(copy.deepcopy(row))
    for group in result.values():
        group.sort(key=lambda row: json.dumps(row, sort_keys=True))
    if record is None:
        return result
    return result.get(str(identify(iri(str(record)))), [])


def precondition_completeness(graph, bindings, *, context, evaluation_time):
    """Qualify a named P without fabricating an omitted clause or RDF status."""
    from .admission import instance_identity_map
    identities = instance_identity_map(graph)
    identify = lambda node: identities.get(node, node)
    results, qualifications = [], []
    for binding in bindings:
        item = binding['input']; validate_precondition_input(item)
        record, claim = iri(item['record']), iri(item['claim'])
        if (record, RDF.type, M.Record) not in graph:
            raise ValueError('incomplete precondition record must be a typed ManeuverRecord')
        if ((claim, RDF.type, C.Scope) not in graph or
                (claim, C['scope.kind'], C['scope.kind.completeness_claim']) not in graph):
            raise ValueError('incomplete precondition claim must name a typed completeness Scope')
        if list(graph.objects(claim, C['scope.membership_comprehension'])):
            raise ValueError('incomplete precondition claim requires an explicit enumerated scope')
        members = {identify(node) for node in graph.objects(claim, C['scope.member'])}
        clauses = {identify(node) for node in graph.objects(record, M['record.precondition_clause'])}
        if identify(record) not in members and not (clauses and clauses <= members):
            raise ValueError('incomplete precondition claim must scope the record or all its declared clauses')
        proof = set(graph.triples((claim, None, None)))
        proof.add((record, RDF.type, M.Record))
        proof.update(graph.triples((record, M['record.precondition_clause'], None)))
        for clause in graph.objects(record, M['record.precondition_clause']):
            proof.update(graph.triples((clause, S['clause.pattern'], None)))
        q = qualification('preconditions-possibly-incomplete', '4.3;4.3.3',
            'The declared P may omit a necessary condition. Known clause results remain valid, but full record availability is not established.',
            record=item['record'], claim=item['claim'], input_id=item['id'],
            source_events=[binding['source_event']])
        results.append(envelope(binding, context, evaluation_time, record=item['record'], claim=item['claim'],
            status='possibly-incomplete', availability='undetermined', qualifications=[q],
            proof_triples=sorted([[s.n3(), p.n3(), o.n3()] for s,p,o in proof]),
            source_clauses=['4.3', '4.3.3']))
        qualifications.append(q)
    markers = incomplete_preconditions(graph, prior_results=results)
    return {'derived': Graph(), 'results': results, 'qualifications': qualifications,
            'marked_records': sorted(markers), 'markers': markers}


def qualified_availability_view(graph, bindings=None):
    """Remove marked records only from the source availability-rule input."""
    from .admission import instance_identity_map
    identities = instance_identity_map(graph)
    marked = incomplete_preconditions(graph)
    view = Graph()
    for subject, predicate, object in graph:
        if str(identities.get(subject, subject)) in marked and (
                (predicate == RDF.type and object == M.Record) or predicate == M['record.available_in']):
            continue
        view.add((subject, predicate, object))
    view._precondition_completeness = copy.deepcopy(marked)
    view._explicit_empty_scopes = set(getattr(graph, '_explicit_empty_scopes', set()))
    return view


def validate_input(item):
    if item.get('kind') == 'precondition_completeness':
        return validate_precondition_input(item)
    fields(item, {'kind', 'id', 'scope', 'members'})
    if item['kind'] != 'scope_enumeration':
        raise ValueError('wrong scope carrier kind')
    iri(item['id'], 'id'); iri(item['scope'], 'scope')
    if item['members'] != []:
        raise ValueError('scope_enumeration currently expresses only an explicit empty list; use RDF scope.member for nonempty membership')


def validate_declared_scopes(graph, bindings):
    """Return a set of URIRefs approved as explicit empty completeness scopes.

    This does not modify graph or insert derived/source triples. The caller may
    attach the result as graph._explicit_empty_scopes and use it only to qualify
    the source scope-shape result for precisely those nodes, retaining a receipt.
    """
    declared = set()
    for binding in bindings:
        item = binding['input']
        if item.get('kind') != 'scope_enumeration':
            continue
        validate_input(item)
        scope = URIRef(item['scope'])
        if (scope, RDF.type, C.Scope) not in graph or (scope, C['scope.kind'], C['scope.kind.completeness_claim']) not in graph:
            raise ValueError('explicit empty enumeration requires typed Scope with completeness-claim kind')
        if list(graph.objects(scope, C['scope.member'])) or list(graph.objects(scope, C['scope.membership_comprehension'])):
            raise ValueError('explicit empty enumeration conflicts with RDF membership or membership comprehension')
        declared.add(scope)
    return declared
