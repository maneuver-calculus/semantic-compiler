"""Query defender reachability without turning the §3.1.2 default into fact."""
from rdflib import Graph, Namespace, RDF

from .analysis_requests import _iri
from .package import graph_digest, rows

S = Namespace('https://maneuvercalculus.org/ontology/state/')


def assess_reachability(graph, request):
    if (not isinstance(request, dict) or set(request) != {'operation', 'variable', 'value'}
            or request['operation'] != 'defender_reachability'):
        raise ValueError('defender_reachability requires variable and value bindings')
    variable = _iri(request['variable'], 'variable')
    value = _iri(request['value'], 'value')
    if (variable, RDF.type, S.Variable) not in graph:
        raise ValueError('reachability subject must be a typed StateVariable')
    proof = Graph()
    proof.add((variable, RDF.type, S.Variable))
    for predicate in ('variable.origin', 'variable.admits_value', 'variable.reachable_value'):
        for triple in graph.triples((variable, S[predicate], None)):
            proof.add(triple)
    origins = set(graph.objects(variable, S['variable.origin']))
    admitted = set(graph.objects(variable, S['variable.admits_value']))
    declared = set(graph.objects(variable, S['variable.reachable_value']))
    reachable, qualifications = None, []
    if S['origin.defender'] not in origins:
        basis = 'defender-agency-not-declared'
    elif value not in admitted:
        basis = 'value-not-in-declared-domain'
    elif declared:
        reachable, basis = value in declared, 'declared-range'
    else:
        reachable, basis = True, 'default-open-assumption'
        qualifications.append({'code': 'default-open-reachable-range', 'source_clause': '3.1.2',
            'detail': 'No reachable range is declared. This admitted value is assumed reachable; every dependent verdict must retain this assumption.'})
    if reachable is None:
        qualifications.append({'code': basis, 'source_clause': '10.4',
            'detail': 'The model does not establish the requested defender reachability. This is undetermined, not a defended or unreachable verdict.'})
    return {'derived': Graph(), 'source_clauses': ['3.1.1', '3.1.2', '10.4'], 'result': {
        'request': dict(request), 'operation': request['operation'], 'reachable': reachable,
        'basis': basis, 'qualifications': qualifications,
        'input_graph_digest': graph_digest(graph), 'proof_triples': rows(proof),
        'proof_graph_digest': graph_digest(proof)}}
