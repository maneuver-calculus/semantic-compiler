"""MC-SPEC §6.1 correction for a reused post/pre ConditionPattern.

The frozen r-c4-1 implementation excludes identical pattern nodes. The governing
exactly-when predicate has no such restriction: equal values pass all three
operators, which are explicitly reflexive. Preserve that source artifact and
record these supplemental conclusions under their own compiler receipt.
"""
from rdflib import Graph, Namespace, RDF

S = Namespace('https://maneuvercalculus.org/ontology/state/')


def reflexive_establishment(graph):
    result = Graph()
    operators = {S['operator.equals'], S['operator.dominates'], S['operator.subsumes']}
    for pattern in graph.subjects(RDF.type, S.ConditionPattern):
        if (any(graph.objects(pattern, S['pattern.variable']))
                and any(graph.objects(pattern, S['pattern.required_value']))
                and any(op in operators for op in graph.objects(pattern, S['pattern.operator']))):
            result.add((pattern, S['pattern.establishes'], pattern))
    return result
