"""Grounded occurrence composition, MC-SPEC §§6.4 and 13.1.

The closed carrier maps each asserted occurrence state to its type pattern.
Concrete compatibility is a receipt result because the source has no separate
compatibility predicate. occurrence.enables is emitted only with an explicit
supplier attestation identifying the yielded fact, required fact and evidence.
No type-level canUnlock edge or coincidence becomes a causal claim.
"""
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from .admission import instance_identity_map, validation_graph
from .lifecycle import normalize_role_bindings, satisfies
from .producer_support import envelope, fields, iri, iris, qualification, timestamp
from .required_sets import reachable
from .temporal import qualify_state

O = Namespace('https://maneuvercalculus.org/ontology/runtime/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
W = Namespace('https://maneuvercalculus.org/ontology/world/')
CLAUSES = ['3.2.1', '3.3', '3.4.1', '3.4.1.1', '3.4.2', '6.3.1', '6.4', '13.1']


def validate_input(item):
    fields(item, {'kind', 'id', 'at_time', 'occurrences', 'causal_evidence'}, {'lifecycle_computation'})
    if item['kind'] != 'occurrence_chain': raise ValueError('invalid occurrence chain kind')
    iri(item['id']); timestamp(item['at_time'])
    if 'lifecycle_computation' in item: iri(item['lifecycle_computation'])
    if not isinstance(item['occurrences'], list) or not item['occurrences']:
        raise ValueError('occurrences must be a nonempty list')
    names = set()
    for row in item['occurrences']:
        fields(row, {'occurrence', 'context', 'required', 'yielded'})
        iri(row['occurrence']); iri(row['context'])
        if row['occurrence'] in names: raise ValueError('duplicate occurrence input')
        names.add(row['occurrence'])
        for key in ('required', 'yielded'):
            if not isinstance(row[key], list): raise ValueError('grounded states must be a list')
            seen = set()
            for grounding in row[key]:
                fields(grounding, {'fact', 'pattern'})
                iri(grounding['fact']); iri(grounding['pattern'])
                pair = grounding['fact'], grounding['pattern']
                if pair in seen: raise ValueError('duplicate occurrence grounding')
                seen.add(pair)
    if not isinstance(item['causal_evidence'], list): raise ValueError('causal_evidence must be a list')
    seen = set()
    for row in item['causal_evidence']:
        fields(row, {'earlier', 'later', 'yielded_fact', 'required_fact', 'evidence'})
        for key in ('earlier', 'later', 'yielded_fact', 'required_fact'): iri(row[key])
        iris(row['evidence'], 'causal evidence', True)
        if row['earlier'] not in names or row['later'] not in names or row['earlier'] == row['later']:
            raise ValueError('causal evidence must identify two enumerated occurrences')
        key = tuple(row[k] for k in ('earlier', 'later', 'yielded_fact', 'required_fact'))
        if key in seen: raise ValueError('duplicate supplier attestation')
        seen.add(key)


def _one(graph, subject, predicate):
    values = set(graph.objects(subject, predicate))
    if len(values) != 1:
        raise ValueError('occurrence grounding requires exactly one ' + str(predicate) + ' on ' + str(subject))
    return next(iter(values))


def _roles(graph, occurrence):
    bindings = {}
    for binding in graph.objects(occurrence, O['occurrence.role_binding']):
        if (binding, RDF.type, S.RoleBinding) not in graph:
            raise ValueError('occurrence role binding must be a typed RoleBinding')
        role = _one(graph, binding, S['role_binding.role'])
        entity = _one(graph, binding, S['role_binding.entity'])
        if (role, RDF.type, S.Role) not in graph or (entity, RDF.type, W.Entity) not in graph:
            raise ValueError('occurrence role binding requires a Role and an Entity')
        if str(role) in bindings and bindings[str(role)] != str(entity):
            raise ValueError('occurrence role bindings conflict for one semantic role')
        bindings[str(role)] = str(entity)
    return normalize_role_bindings(graph, bindings)


def _fact(graph, fact, context):
    if (fact, RDF.type, S.ConditionState) not in graph:
        raise ValueError('occurrence grounding requires a typed ConditionState')
    coordinate = tuple(_one(graph, fact, p) for p in
                       (S['condition.entity'], S['condition.variable'], S['condition.value']))
    contexts = set(graph.objects(fact, S['fact.context']))
    if contexts and contexts != {context}:
        raise ValueError('occurrence grounded fact belongs to another context')
    return coordinate


def _groundings(graph, row, occurrence, record, roles, phase, context, identify):
    relation, clause_relation = (O['occurrence.requires_state'], M['record.precondition_clause']) if phase == 'required' else (
        O['occurrence.yields_state'], M['record.postcondition_clause'])
    facts = set(graph.objects(occurrence, relation))
    patterns = {_one(graph, clause, S['clause.pattern']) for clause in graph.objects(record, clause_relation)}
    rows = sorted({(identify(g['fact']), identify(g['pattern'])) for g in row[phase]}, key=lambda pair: tuple(map(str, pair)))
    if {f for f, _ in rows} != facts or {p for _, p in rows} != patterns:
        raise ValueError('occurrence grounding must cover exactly its asserted states and type clauses')
    output = []
    for fact, pattern in rows:
        entity, variable, value = _fact(graph, fact, context)
        pattern_roles = set(graph.objects(pattern, S['pattern.role']))
        if not pattern_roles or any(str(role) not in roles for role in pattern_roles):
            raise ValueError('occurrence patterns require explicit alpha role bindings; binds_role is only a summary')
        if not satisfies(graph, fact, pattern, roles):
            raise ValueError('occurrence fact does not satisfy its grounded type pattern')
        operator = _one(graph, pattern, S['pattern.operator'])
        if operator not in (S['operator.equals'], S['operator.dominates'], S['operator.subsumes']):
            raise ValueError('occurrence chain has no supplied semantics for this operator')
        output.append({'fact': str(fact), 'pattern': str(pattern), 'entity': str(entity),
                       'variable': str(variable), 'value': str(value), 'operator': str(operator)})
    return output


def _view(graph, item, executed, phase, prior, context, evaluation_time):
    """Map the event boundary without narrowing the shared lifecycle history."""
    history = [r for r in prior if r.get('kind') == 'state_lifecycle' and r.get('context') == context
               and r.get('evaluation_time') == evaluation_time]
    if 'lifecycle_computation' in item and len([
            r for r in history if r.get('input_id') == item['lifecycle_computation']]) != 1:
        return None, [qualification('occurrence-lifecycle-unresolved', '3.4.2',
            'The named lifecycle computation is unavailable in this source context and evaluation.')]
    if not history:
        return qualify_state(graph, evaluation_time, context=context, lifecycle={'clock_time': executed})
    declared_clocks = {(row['native_time'], timestamp(row['at_time']))
                       for result in history for row in result['input']['clock']}
    if any(a < b and a_time > b_time for a, a_time in declared_clocks for b, b_time in declared_clocks):
        return None, [qualification('occurrence-lifecycle-clock-order-conflict', '3.4.2',
            'Explicit native and datetime clock orderings disagree. No consumption history is reordered or ignored.')]
    clocks = {native for native, at_time in declared_clocks if at_time == executed}
    if len(clocks) != 1 or next(iter(clocks)) > evaluation_time:
        return None, [qualification('occurrence-lifecycle-clock-unresolved', '3.4.2',
            'Occurrence time needs one explicit, already evaluated native clock binding; no epoch conversion is inferred.')]
    from .lifecycle import qualify
    # A reference may identify a receipt, never a private history. Other source
    # carriers can record writes, consumption or ordering for the same fact.
    bindings = [{'input': result['input'], 'source_event': result['source_events'][0]}
                for result in sorted(history, key=lambda r: (r['input_id'], r['source_events']))]
    view, q, _ = qualify(graph, bindings,
        context=context, evaluation_time=next(iter(clocks)), before_events=phase == 'required')
    return view, q


def _supports(graph, yielded, required):
    if (yielded['entity'], yielded['variable']) != (required['entity'], required['variable']): return False
    operator = iri(required['operator'])
    relation = {S['operator.dominates']: S['order.dominates'], S['operator.subsumes']: S['order.subsumes']}.get(operator)
    values = reachable(graph, iri(yielded['value']), relation) if relation else {iri(yielded['value'])}
    return iri(required['value']) in values


def produce(graph, bindings, *, context, evaluation_time, prior_results=()):
    derived, results, all_q = Graph(), [], []
    identity = instance_identity_map(graph)
    identify = lambda value: identity.get(iri(value), iri(value))
    source = validation_graph(graph)
    frame = identify(context)
    for binding in bindings:
        item = binding['input']; validate_input(item)
        at_time = timestamp(item['at_time'])
        occurrences, views, q = {}, {}, []
        for row in sorted(item['occurrences'], key=lambda r: r['occurrence']):
            occurrence = identify(row['occurrence'])
            if occurrence in occurrences: raise ValueError('occurrence aliases cannot duplicate one input row')
            if identify(row['context']) != frame: raise ValueError('occurrence belongs to another context')
            if (occurrence, RDF.type, O.ManeuverOccurrence) not in source:
                raise ValueError('occurrence chain requires asserted ManeuverOccurrences')
            record = _one(source, occurrence, O['occurrence.instantiates'])
            variant = _one(source, occurrence, O['occurrence.uses_variant'])
            if (record, RDF.type, M.Record) not in source or (variant, RDF.type, M.ImplementationVariant) not in source:
                raise ValueError('occurrence must instantiate one Record and use one ImplementationVariant')
            time = _one(source, occurrence, O['occurrence.executed_at'])
            if not isinstance(time, Literal) or time.datatype != XSD.dateTime:
                raise ValueError('occurrence execution requires an explicit xsd:dateTime')
            executed = timestamp(str(time)); roles = _roles(source, occurrence)
            result = {'occurrence': str(occurrence), 'record': str(record), 'variant': str(variant),
                'executed_at': executed.isoformat(), 'context': context, 'role_bindings': dict(sorted(roles.items()))}
            from .scopes import incomplete_preconditions
            markers = incomplete_preconditions(graph, record, prior_results=prior_results)
            if markers:
                # Observed grounded states and explicit supplier attestations
                # remain evidence; neither claims that the enumerated P is full.
                result['possibly_incomplete_preconditions'] = markers
                for marker in markers:
                    for reason in marker['qualifications']:
                        scoped = dict(reason, occurrence=str(occurrence))
                        if scoped not in q:
                            q.append(scoped)
            for phase in ('required', 'yielded'):
                result[phase] = _groundings(source, row, occurrence, record, roles, phase, frame, identify)
                # Pass the original graph to lifecycle: carrier aliases refer
                # to source identities, and the lifecycle helper understands
                # their equality. Quotient only the returned structural view.
                view, reasons = _view(graph, item, executed, phase, prior_results, context, evaluation_time)
                view = validation_graph(view) if view is not None else None
                views[(occurrence, phase)] = view
                facts = {r['fact'] for r in result[phase]}
                for reason in reasons:
                    if 'fact' not in reason or str(identify(reason['fact'])) in facts:
                        q.append(dict(reason, occurrence=str(occurrence), phase=phase))
                for grounding in result[phase]:
                    grounding['usable_at_execution'] = bool(view is not None and
                        list(view.objects(iri(grounding['fact']), S['condition.variable'])))
            result['within_requested_time'] = executed <= at_time
            if executed > at_time:
                q.append(qualification('occurrence-after-requested-time', '6.4',
                    'A future occurrence is outside this explicitly timed chain evaluation.', occurrence=str(occurrence)))
            occurrences[occurrence] = result
        causal = []
        for row in item['causal_evidence']:
            earlier, later = identify(row['earlier']), identify(row['later'])
            yielded, required = identify(row['yielded_fact']), identify(row['required_fact'])
            if str(yielded) not in {r['fact'] for r in occurrences[earlier]['yielded']} or str(required) not in {
                    r['fact'] for r in occurrences[later]['required']}:
                raise ValueError('supplier attestation must identify an actual yielded and required occurrence state')
            evidence = sorted({str(identify(e)) for e in row['evidence']})
            if any((iri(e), RDF.type, E.Item) not in source for e in evidence):
                raise ValueError('causal evidence must name typed source Evidence Items')
            causal.append({'earlier': str(earlier), 'later': str(later), 'yielded_fact': str(yielded),
                           'required_fact': str(required), 'evidence': evidence})
        pairs, compatible, enabling = [], [], []
        for earlier, left in sorted(occurrences.items(), key=lambda pair: str(pair[0])):
            for later, right in sorted(occurrences.items(), key=lambda pair: str(pair[0])):
                if earlier == later: continue
                pair = {'earlier': str(earlier), 'later': str(later), 'earlier_time': left['executed_at'],
                        'later_time': right['executed_at'], 'context': context, 'matches': []}
                if not left['within_requested_time'] or not right['within_requested_time']:
                    pair['status'] = 'outside-requested-time'
                elif timestamp(left['executed_at']) >= timestamp(right['executed_at']):
                    pair['status'] = 'not-earlier'
                    if timestamp(left['executed_at']) == timestamp(right['executed_at']):
                        q.append(qualification('simultaneous-occurrence-order-unresolved', '6.3.1',
                            'An incident step index does not establish an earlier event at an equal execution time.',
                            earlier=str(earlier), later=str(later)))
                else:
                    later_view = views[(later, 'required')]
                    for yielded in left['yielded']:
                        for required in right['required']:
                            if (yielded['usable_at_execution'] and required['usable_at_execution']
                                and later_view is not None and list(later_view.objects(iri(yielded['fact']), S['condition.variable']))
                                and _supports(source, yielded, required)):
                                pair['matches'].append({'yielded_fact': yielded['fact'], 'required_fact': required['fact'],
                                    'required_pattern': required['pattern'], 'entity': required['entity'],
                                    'variable': required['variable'], 'yielded_value': yielded['value'],
                                    'required_value': required['value'], 'operator': required['operator']})
                    pair['status'] = 'compatible' if pair['matches'] else 'grounding-not-supported'
                pairs.append(pair)
                if not pair['matches']: continue
                compatible.append(pair)
                evidence = sorted({e for row in causal if (row['earlier'], row['later']) == (str(earlier), str(later))
                    and any((m['yielded_fact'], m['required_fact']) == (row['yielded_fact'], row['required_fact'])
                            for m in pair['matches']) for e in row['evidence']})
                if evidence:
                    derived.add((earlier, O['occurrence.enables'], later))
                    enabling.append(dict(pair, evidence=evidence, causal_basis='explicit-supplier-attestation'))
        results.append(envelope(binding, context, evaluation_time, at_time=item['at_time'],
            occurrences=[occurrences[o] for o in sorted(occurrences, key=str)], pairs=pairs,
            compatibilities=compatible, enabling=enabling, causal_evidence=sorted(causal,
                key=lambda row: (row['earlier'], row['later'], row['yielded_fact'], row['required_fact'])),
            qualifications=q, source_clauses=CLAUSES,
            limitations=['Compatibility has no separate source RDF predicate and is carried in this receipt.',
                        'Supplier evidence is an explicit source attestation; no domain warrant or causal inference is invented.',
                        'General parallel interaction and interval endpoint conventions remain unspecified.']))
        all_q.extend(q)
    return {'derived': derived, 'results': results, 'qualifications': all_q, 'source_clauses': CLAUSES}
