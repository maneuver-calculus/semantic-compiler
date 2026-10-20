"""Explicit analysis bindings for two source-defined MC operations.

These operations consume a validated, already reasoned graph. They do not infer
a population from alignment, mint a required-yield ontology predicate, or claim
to estimate a full invariant core. Keep each returned derived graph with its
request/scope; unioning scalar core.support across different populations would
erase the qualification required by MC-SPEC 4.4.5.4.
"""
from collections import defaultdict
import copy
import re

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from .package import graph_digest, rows


C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')


def _iri(value, field):
    if not isinstance(value, str) or not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', value):
        raise ValueError(field + ' must be an explicit absolute IRI')
    return URIRef(value)


def _scope(graph, scope, proof, *, allow_empty=False):
    if (scope, RDF.type, C.Scope) not in graph:
        raise ValueError('analysis scope must be a typed Scope')
    kind = (scope, C['scope.kind'], C['scope.kind.completeness_claim'])
    if kind not in graph:
        raise ValueError('analysis scope must explicitly declare completeness-claim kind')
    if list(graph.objects(scope, C['scope.membership_comprehension'])):
        raise ValueError('analysis requires explicit enumeration; membership comprehension is unresolved')
    members = set(graph.objects(scope, C['scope.member']))
    if not members and allow_empty and scope not in getattr(graph, '_explicit_empty_scopes', set()):
        raise ValueError('empty library requires an explicit empty enumeration carrier')
    if not members and not allow_empty:
        raise ValueError('analysis scope must explicitly enumerate a nonempty population')
    proof.add((scope, RDF.type, C.Scope))
    proof.add(kind)
    for record in members:
        if not isinstance(record, URIRef) or (record, RDF.type, M.Record) not in graph:
            raise ValueError('every analysis scope member must be a named typed ManeuverRecord')
        proof.add((scope, C['scope.member'], record))
        proof.add((record, RDF.type, M.Record))
    return members


def _patterns(graph, record, relation, proof):
    patterns = set()
    for clause in graph.objects(record, relation):
        values = set(graph.objects(clause, S['clause.pattern']))
        if len(values) != 1:
            raise ValueError('each analysis clause must wrap exactly one pattern')
        pattern = next(iter(values))
        if (pattern, RDF.type, S.ConditionPattern) not in graph:
            raise ValueError('analysis requires typed baseline ConditionPatterns')
        proof.add((record, relation, clause))
        proof.add((clause, S['clause.pattern'], pattern))
        proof.add((pattern, RDF.type, S.ConditionPattern))
        patterns.add(pattern)
    return patterns


def run_analysis(graph, request):
    """Return a request-scoped graph, JSON result and governing clause IDs.

    ``core_support`` uses explicit ``core`` and ``population_scope``.
    ``required_yields`` uses explicit ``record`` and ``library_scope``.
    Populations must be nonempty enumerated completeness claims. A library
    completeness claim may explicitly enumerate no records: deleting a yield
    then loses no continuation in that declared library, not in every domain.
    Derived membership/establishes inputs must come from the staged
    engine; normal compiler admission already prohibits authoring them.

    The request and exact input digest are retained alongside source proof
    triples. No input or caller-owned request is modified.
    """
    if not isinstance(request, dict):
        raise ValueError('analysis request must be an object')
    operation = request.get('operation')
    if operation == 'core_support':
        fields = {'operation', 'core', 'population_scope'}
    elif operation == 'required_yields':
        fields = {'operation', 'record', 'library_scope'}
    else:
        raise ValueError('unknown ontology analysis operation')
    if set(request) != fields:
        raise ValueError('analysis request must contain exactly ' + ', '.join(sorted(fields)))
    subject_key = 'core' if operation == 'core_support' else 'record'
    scope_key = 'population_scope' if operation == 'core_support' else 'library_scope'
    subject = _iri(request[subject_key], subject_key)
    scope = _iri(request[scope_key], scope_key)
    expected_type = M.Core if operation == 'core_support' else M.Record
    if (subject, RDF.type, expected_type) not in graph:
        raise ValueError('analysis subject must have the declared ' + subject_key + ' type')
    proof, derived = Graph(), Graph()
    members = _scope(graph, scope, proof, allow_empty=operation == 'required_yields')
    proof.add((subject, RDF.type, expected_type))
    qualifications = []
    result = {
        'operation': operation, 'request': copy.deepcopy(request),
        'scope': str(scope), 'scope_members': sorted(map(str, members)),
        'input_graph_digest': graph_digest(graph),
        'library_revisions': sorted({str(revision) for revision in graph.objects(None, P['run.library_revision'])}),
        'provenance': 'derived-analysis',
        'qualifications': qualifications,
    }
    if operation == 'core_support':
        clauses = ['2.3', '2.5', '4.4.2.1', '4.4.4.4', '4.4.5.1', '4.4.5.3', '4.4.5.4']
        counted = {record for record in members if (record, M['record.aligns_to_core'], subject) in graph}
        canonical = {}
        for record in members:
            representatives = set(graph.objects(record, M['record.canonical_representative']))
            if len(representatives) > 1 or any(not isinstance(value, URIRef) for value in representatives):
                raise ValueError('analysis record must have one unambiguous named canonical representative')
            # The staged source rule emits a self-representative for singletons.
            # A low-level caller without that redundant edge retains identity.
            representative = next(iter(representatives)) if representatives else record
            canonical[record] = representative
            for representative in representatives:
                proof.add((record, M['record.canonical_representative'], representative))
        for record in counted:
            proof.add((record, M['record.aligns_to_core'], subject))
        canonical_counted = {canonical[record] for record in counted}
        support = len(canonical_counted)
        derived.add((subject, M['core.support'], Literal(support, datatype=XSD.integer)))
        result.update(core=str(subject), support=support, counted_records=sorted(map(str, counted)),
                      counted_record_count=len(counted),
                      canonical_counted_maneuvers=sorted(map(str, canonical_counted)),
                      record_canonical_mapping={str(record): str(canonical[record])
                                                for record in sorted(members, key=str)},
                      uncounted_population_records=sorted(map(str, members - counted)))
        if support == 1:
            qualifications.append({
                'code': 'no-transfer-demonstrated', 'source_clause': '4.4.5.3',
                'detail': 'Only one canonical maneuver in this declared population aligns. Duplicate authored records preserve provenance but do not demonstrate transfer; this does not discount the core or close its membership.'})
    else:
        clauses = ['2.3', '2.5', '4.4.4.3', '4.4.5.2', '6.1', '6.2', '6.2.1']
        yielded = _patterns(graph, subject, M['record.postcondition_clause'], proof)
        # The source canUnlock rule needs only one establishing pair. It is
        # deliberately distinct from whole-precondition availability.
        contributors = defaultdict(set)
        for target in sorted(members, key=str):
            required = _patterns(graph, target, M['record.precondition_clause'], proof)
            for produced in yielded:
                for wanted in required:
                    edge = (produced, S['pattern.establishes'], wanted)
                    if edge in graph:
                        contributors[target].add(produced)
                        proof.add(edge)
        pattern_results = []
        for pattern in sorted(yielded, key=str):
            lost = sorted(str(target) for target, alternatives in contributors.items()
                          if alternatives == {pattern})
            pattern_results.append({'pattern': str(pattern), 'required': bool(lost),
                                    'lost_continuations': lost})
        required_patterns = [row['pattern'] for row in pattern_results if row['required']]
        result.update(record=str(subject), patterns=pattern_results,
                      required_patterns=required_patterns,
                      unlocked_continuations=sorted(map(str, contributors)))
        qualifications.append({
            'code': 'library-relative-required-yields', 'source_clause': '4.4.5.2',
            'detail': 'Requiredness is relative to this explicitly enumerated library. A canUnlock contribution does not establish whole-precondition availability or actual occurrence.'})
        if not required_patterns:
            qualifications.append({
                'code': 'empty-required-yields-library-relative', 'source_clause': '4.4.4.3',
                'detail': 'No yielded pattern is required by the modeled continuations under this deletion test. This is not a claim that the maneuver has no effects.'})
        # core.requires_effect relates a derived core to its Q*, not a record
        # to a deletion-test finding. Keep the latter as qualified result data.
    result['proof_triples'] = rows(proof)
    result['proof_graph_digest'] = graph_digest(proof)
    return {'derived': derived, 'result': result, 'source_clauses': clauses}
