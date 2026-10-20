"""Conservative state eligibility for the pinned unary satisfaction rule.

MC-SPEC 3.4.1.1 forbids resolving unordered writes by arrival; 3.4.2 excludes
out-of-interval and consumed facts. The pinned source supplies datetime fields
but no write-order evaluator or consumption-history relation. Unsupported cases
therefore carry an explicit withheld qualification instead of a fabricated
ordering, first-use history, or native-integer-to-datetime conversion.

This is a rule-input view, not a rewritten source graph. Use it for r-c3-1;
validate and retain the original graph. It is not full temporal semantics.
"""
from collections import defaultdict
from datetime import datetime

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD


S = Namespace('https://maneuvercalculus.org/ontology/state/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')


def _datetime(value):
    if not isinstance(value, Literal) or value.datatype != XSD.dateTime:
        return None
    result = value.toPython()
    # An absent timezone must not silently inherit the host timezone.
    if not isinstance(result, datetime) or result.tzinfo is None or result.utcoffset() is None:
        return None
    return result


def _evaluation(graph, selector):
    contexts = {c for c in graph.subjects(RDF.type, C.EvaluationContext)
                if isinstance(c, URIRef)}
    if selector is not None:
        selected = URIRef(str(selector))
        if selected not in contexts:
            return None, None
    elif len(contexts) == 1:
        selected = next(iter(contexts))
    else:
        return None, None
    times = set(graph.objects(selected, C['evaluation.time']))
    if len(times) != 1:
        return selected, None
    return selected, _datetime(next(iter(times)))


def qualify_state(graph, evaluation_time=None, *, evaluation_context=None, context=None, lifecycle=None):
    """Return ``(inference_graph, qualifications)`` without mutating ``graph``.

    ``evaluation_time`` is the caller's opaque native time and is recorded only;
    it is never interpreted as Unix time. Datetime intervals use exactly one
    named, typed RDF EvaluationContext with a timezone-bearing evaluation.time,
    or the explicitly selected ``evaluation_context`` when several are present.

    Source 3.4.2 does not specify interval endpoint inclusivity, so an exact
    endpoint is withheld as unresolved. Multiple currently possible writes to
    the same entity/variable/context are withheld until a declared-ordering
    evaluator exists. Consumable writes are withheld until their use history
    can be established. These limitations are returned, never called false.
    """
    view = Graph()
    for triple in graph:
        view.add(triple)
    selected, stated_time = _evaluation(graph, evaluation_context)
    lifecycle = lifecycle or {}
    if 'clock_time' in lifecycle:
        stated_time = lifecycle['clock_time']
        selected = None
    facts = sorted(set(graph.subjects(RDF.type, S.ConditionState)), key=str)
    qualifications = {}

    def withhold(fact, reason, clauses, detail):
        qualifications[fact] = {
            'fact': str(fact), 'status': 'withheld', 'reason': reason,
            'source_clauses': clauses, 'detail': detail,
            'native_evaluation_time': evaluation_time,
            'rdf_evaluation_context': str(selected) if selected is not None else None,
            'rdf_evaluation_time': stated_time.isoformat() if stated_time is not None else None,
        }

    for fact in facts:
        threaded = lifecycle.get('threaded_at', {}).get(str(fact))
        if threaded is not None and evaluation_time < threaded:
            withhold(fact, 'not-yet-threaded', ['3.4', '3.4.2'],
                     'The supplied threading event is after this evaluation time.')
            continue
        starts = set(graph.objects(fact, S['condition.valid_from']))
        ends = set(graph.objects(fact, S['condition.valid_until']))
        if starts or ends:
            if len(starts) > 1 or len(ends) > 1:
                withhold(fact, 'validity-interval-unresolved', ['3.4.2'],
                         'Multiple starts or ends do not identify one validity interval.')
                continue
            start = _datetime(next(iter(starts))) if starts else None
            end = _datetime(next(iter(ends))) if ends else None
            if (starts and start is None) or (ends and end is None) or (start and end and start > end):
                withhold(fact, 'validity-interval-unresolved', ['3.4.2'],
                         'The declared interval is malformed or has no comparable timezone-bearing datetime bounds.')
                continue
            if stated_time is None:
                withhold(fact, 'evaluation-context-unresolved', ['2.2', '3.4.2'],
                         'No unambiguous named RDF EvaluationContext supplies a timezone-bearing datetime. Native time has no declared RDF clock mapping.')
                continue
            if (start and stated_time < start) or (end and stated_time > end):
                withhold(fact, 'outside-validity-interval', ['3.4.2'],
                         'The explicitly stated RDF evaluation time falls outside the fact validity interval.')
                continue
            if stated_time == start or stated_time == end:
                withhold(fact, 'interval-endpoint-policy-unresolved', ['3.4.2'],
                         'The source does not define endpoint inclusivity; no closed/open interval convention is assumed.')
                continue
        consumable = set(graph.objects(fact, S['condition.consumable']))
        if consumable and consumable != {Literal(False)}:
            if str(fact) in lifecycle.get('consumed', {}):
                withhold(fact, 'consumed-fact', ['3.4.2'],
                         'This fact was spent by a qualifying use in the explicit consumption history.')
            elif not lifecycle.get('history_complete', False):
                withhold(fact, 'consumption-history-unresolved', ['3.4.2'],
                         'An unconsumed conclusion requires an explicitly complete use history.')

    from .admission import instance_identity_map
    identities = instance_identity_map(graph)
    identify = lambda node: identities.get(node, node)
    before = lifecycle.get('before', set())
    coordinates = {}
    for fact in facts:
        entities = {identify(n) for n in graph.objects(fact, S['condition.entity'])}
        variables = {identify(n) for n in graph.objects(fact, S['condition.variable'])}
        frames = {identify(n) for n in graph.objects(fact, S['fact.context'])}
        if not frames and context is not None:
            frames = {identify(URIRef(context))}
        if len(entities) == 1 and len(variables) == 1:
            coordinates[fact] = (frozenset(entities), frozenset(variables), frozenset(frames))
    # Expiry does not resurrect an earlier write that was superseded.
    for old in facts:
        old_keys = {str(k) for k in graph.objects(old, S['condition.order_key'])}
        for new in facts:
            if old == new or old not in coordinates or coordinates.get(old) != coordinates.get(new):
                continue
            if lifecycle.get('threaded_at', {}).get(str(new), evaluation_time) > evaluation_time:
                continue
            new_keys = {str(k) for k in graph.objects(new, S['condition.order_key'])}
            if any((a, b) in before for a in old_keys for b in new_keys):
                withhold(old, 'superseded-write', ['3.4.1.1'],
                         'A later write at the same effective coordinate is related by the declared source ordering.')
                break
    candidates = defaultdict(lambda: defaultdict(list))
    for fact in facts:
        if fact in qualifications:
            continue
        entities = {identify(node) for node in graph.objects(fact, S['condition.entity'])}
        variables = {identify(node) for node in graph.objects(fact, S['condition.variable'])}
        # Missing/type-confused structure is validated separately. No missing
        # identity is made into a common coordinate or a state conflict.
        if len(entities) != 1 or len(variables) != 1:
            continue
        contexts = tuple(sorted({identify(node) for node in graph.objects(fact, S['fact.context'])}, key=str))
        if not contexts and context is not None:
            contexts = (identify(URIRef(context)),)
        coordinate = (next(iter(entities)), next(iter(variables)), contexts)
        candidates[coordinate][identify(fact)].append(fact)
    for members in candidates.values():
        if len(members) < 2:
            continue
        for aliases in members.values():
            for fact in aliases:
                withhold(fact, 'write-order-policy-unresolved', ['3.4.1.1', '10.4'],
                         'Multiple currently possible writes share this entity/variable/context. Their declared orderings have no executable comparison contract; neither arrival order nor equal values establishes supersession.')

    for fact in qualifications:
        # The source rule requires condition.variable. Removing its input edge
        # also works after RDF type closure, unlike only removing rdf:type.
        view.remove((fact, S['condition.variable'], None))
        view.remove((fact, S['condition.satisfies'], None))
    return view, [qualifications[fact] for fact in sorted(qualifications, key=str)]
