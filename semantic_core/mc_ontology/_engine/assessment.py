"""Request-scoped grounding findings from MC-SPEC 0.4.20 §7.2.1/§10.4.

These are direct-graph assessment helpers, not a currently reachable production
capability: Grounding is a reasoner-produced node that cannot be authored, and
the pinned package has no producer of Grounding instances. The exact grade
comparison also lacks a producer: derived grades cannot be authored and none
of the pinned 24 rules produces them. The registry's RobustnessLevel definition
places the L1–L5 values and order in align-stp.ttl, which is not supplied. No
ladder, role-to-grade mapping, or coverage aggregation is invented here.
"""
import copy
import re

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from .package import graph_digest, rows


E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')

GRADE_PRODUCER_LIMITATION = {
    'code': 'derived-grade-producer-unavailable', 'source_clause': '7.2.1',
    'detail': 'The pinned registry delegates robustness values and their order to '
              'align-stp.ttl, which is absent; no pinned rule produces derived '
              'robustness grades. Ordinary admission rejects authored derived '
              'grades. The comparison branch therefore has no reachable positive '
              'producer in the maintained compiler.',
}

# These are capability limits, not five derived values of a coverage record.
COVERAGE_DIMENSION_LIMITATIONS = [
    {'dimension': 'break', 'source_clause': '10.1',
     'detail': 'Not computed by grounding assessment; requires a structurally '
               'breaking placement under a named posture and evaluation time.'},
    {'dimension': 'liveness', 'source_clause': '10.1',
     'detail': 'Not computed by grounding assessment; requires the watching '
               'faces and their deployment health at the evaluation time.'},
    {'dimension': 'grounding', 'source_clause': '7.2.1',
     'detail': 'Findings below assess selected groundings only. They do not '
               'identify the surviving faces of a posture or aggregate their '
               'groundings into a coverage dimension.'},
    {'dimension': 'assurance', 'source_clause': '10.1',
     'detail': 'Not computed by grounding assessment; requires falsifiability '
               'and validation of surviving deployed faces.'},
    {'dimension': 'selectivity', 'source_clause': '10.1',
     'detail': 'Not computed by grounding assessment; requires the surviving '
               'faces and their discrimination from authorized activity.'},
]


def _one(graph, subject, local_name):
    values = set(graph.objects(subject, E[local_name]))
    if len(values) > 1:
        raise ValueError(local_name + ' must have at most one value')
    return next(iter(values), None)


def assess_groundings(graph, request):
    """Assess explicitly selected, named Groundings in a validated closure.

    Request: ``{'operation': 'grounding_assessment', 'groundings': [IRI, ...]}``.
    The list selects subjects; it makes no completeness claim about an
    observable's alternatives. No strongest-role aggregation follows from it.
    Missing position yields an unknown/escalation finding, never a default
    component, grade, or coverage verdict. Missing grades leave comparison
    unassessed. Both observed grades are carried and only an actual difference
    yields the registered ``grounding.grade_disagreement true`` triple.
    """
    if not isinstance(request, dict) or set(request) != {'operation', 'groundings'}:
        raise ValueError('grounding assessment requires exactly operation and groundings')
    if request['operation'] != 'grounding_assessment':
        raise ValueError('unknown grounding assessment operation')
    selected = request['groundings']
    if not isinstance(selected, list) or not selected:
        raise ValueError('groundings must be a nonempty list of absolute IRIs')
    if any(not isinstance(value, str) or
           not re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', value) for value in selected):
        raise ValueError('groundings must contain explicit absolute IRIs')

    proof, derived = Graph(), Graph()
    findings = []
    for subject in sorted({URIRef(value) for value in selected}, key=str):
        if (subject, RDF.type, E.Grounding) not in graph:
            raise ValueError('every selected grounding must be a typed Grounding')
        position = _one(graph, subject, 'grounding.component_position')
        role = _one(graph, subject, 'grounding.role')
        derived_grade = _one(graph, subject, 'grounding.derived_robustness_grade')
        attested_grade = _one(graph, subject, 'grounding.attested_robustness_grade')
        # shape.ungrounded_must_not_be_graded (DSP-4) explicitly permits
        # absent position but prohibits either derived grade or role then.
        if position is None and (role is not None or derived_grade is not None):
            raise ValueError('a grounding with no component position must not be graded')
        comparison = 'unassessed'
        if derived_grade is not None and attested_grade is not None:
            comparison = 'agreement' if derived_grade == attested_grade else 'disagreement'
            if comparison == 'disagreement':
                derived.add((subject, E['grounding.grade_disagreement'],
                             Literal(True, datatype=XSD.boolean)))
        findings.append({
            'grounding': str(subject),
            'component_position': str(position) if position is not None else None,
            'grounding_reading': 'unknown' if position is None else 'component-named',
            'escalation_required': position is None,
            'reason': 'missing-component-position' if position is None else None,
            'role': str(role) if role is not None else None,
            'derived_grade': str(derived_grade) if derived_grade is not None else None,
            'attested_grade': str(attested_grade) if attested_grade is not None else None,
            'grade_comparison': comparison, 'defect': False,
        })
        for triple in graph.triples((subject, None, None)):
            proof.add(triple)
        for run in graph.objects(subject, P.derived_in_run):
            for triple in graph.triples((run, P['run.library_revision'], None)):
                proof.add(triple)

    result = {
        'operation': 'grounding_assessment', 'request': copy.deepcopy(request),
        'groundings': findings, 'input_graph_digest': graph_digest(graph),
        'provenance': 'derived-analysis',
        'library_revisions': sorted({str(revision) for revision in
                                    graph.objects(None, P['run.library_revision'])}),
        'qualifications': [{
            'code': 'grounding-node-producer-unavailable', 'source_clause': '7.2.1',
            'detail': 'Grounding is a derived fact node and cannot be authored '
                      'through ordinary admission. The pinned rules supply no '
                      'producer of these nodes, so these findings are direct-graph '
                      'helper results until a source-grounded producer exists.',
        }, copy.deepcopy(GRADE_PRODUCER_LIMITATION)],
        'coverage_dimension_limitations': copy.deepcopy(COVERAGE_DIMENSION_LIMITATIONS),
        'proof_triples': rows(proof), 'proof_graph_digest': graph_digest(proof),
    }
    return {'derived': derived, 'result': result,
            'source_clauses': ['2.3', '7.2.1', '7.2.2', '10.1', '10.4']}
