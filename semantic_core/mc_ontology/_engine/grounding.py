"""Grounding production and explicit-order grade algebra, MC-SPEC §§7.2/8.6.

Relation evidence is input. Core/variation membership, roles, aggregation and
findings are outputs. The absent align-stp crosswalk is never replaced with an
invented role-to-L1–L5 mapping. Supplied constituent grades retain their asserted
or measured premises; the derived grade is only their declared-order aggregate.
"""
import copy
from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD

from .producer_support import (derivation, envelope, fact, fields, identifier, iri,
    iris, qualification, resolve_core)

E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
D = Namespace('https://maneuvercalculus.org/ontology/detection/')
POSITIONS = {'precondition': ('core.requires_state', 'core.component_position.invariant_precondition'),
             'mechanism': ('core.composes', 'core.component_position.invariant_mechanism'),
             'effect': ('core.requires_effect', 'core.component_position.required_effect')}
ROLE_ORDER = ['discriminating', 'spanning']


def _grade(row, observable=False):
    required = {'grade', 'provenance', 'evidence'} | ({'observable'} if observable else set())
    fields(row, required, {'test'})
    iri(row['grade']); iris(row['evidence'], 'grade evidence', True)
    if observable:
        iri(row['observable'])
    if row['provenance'] not in ('asserted', 'measured'):
        raise ValueError('grade premises must be asserted or measured, never authored derived')
    if row['provenance'] == 'measured' and 'test' not in row:
        raise ValueError('a measured grade requires its test')
    if 'test' in row:
        iri(row['test'])


def validate_input(item):
    fields(item, {'kind', 'id', 'observables', 'component', 'record', 'evidence'},
           {'core', 'core_computation', 'component_position', 'constitution',
            'grade_order', 'observable_grades', 'attested_grade'})
    if item['kind'] != 'grounding_evidence':
        raise ValueError('wrong grounding carrier kind')
    for name in ('id', 'component', 'record'):
        iri(item[name], name)
    iris(item['observables'], 'observables', True); iris(item['evidence'], 'evidence', True)
    if ('core' in item) == ('core_computation' in item):
        raise ValueError('grounding requires exactly one core or core_computation reference')
    iri(item.get('core', item.get('core_computation')))
    if 'component_position' in item and item['component_position'] not in POSITIONS:
        raise ValueError('component_position must name precondition, mechanism, or effect')
    if item.get('constitution', 'conjunctive' if len(item['observables']) > 1 else 'alternative') not in ('alternative', 'conjunctive'):
        raise ValueError('invalid grounding constitution')
    if len(item['observables']) > 1 and item.get('constitution') != 'conjunctive':
        raise ValueError('several observables in one grounding require explicit conjunctive constitution')
    if 'grade_order' in item:
        iris(item['grade_order'], 'grade_order', True)
    if 'observable_grades' in item and not isinstance(item['observable_grades'], list):
        raise ValueError('observable_grades must be a list')
    for row in item.get('observable_grades', []):
        _grade(row, True)
        if row['observable'] not in item['observables']:
            raise ValueError('grade premise must concern a constituent observable')
    if 'attested_grade' in item:
        _grade(item['attested_grade'])
        if item['attested_grade']['provenance'] != 'measured':
            raise ValueError('attested grade is measured and must carry test/evidence')


def _aggregate(values, orders, *, strongest):
    if not values or any(value is None for value in values):
        return None
    unique_orders = {tuple(order) for order in orders if order}
    if len(unique_orders) != 1:
        return None
    order = next(iter(unique_orders))
    if any(value not in order for value in values):
        return None
    return (max if strongest else min)(values, key=order.index)


def grounding_usable_for_face(graph, face, grounding, condition_results=None):
    """Keep one conjunctive basis intact at a face/evidence consumer boundary.

    Without health rows this checks structural completeness only. With rows,
    every joint constituent also needs an established contributing condition.
    """
    from .admission import instance_identity_map
    identities=instance_identity_map(graph)
    identify=lambda node:identities.get(node,node)
    observables={identify(iri(o)) for o in grounding.get('observables',[])}
    keyed={identify(c):{identify(o) for o in graph.objects(c,D['condition.keyed_on'])}
           for c in graph.objects(face,D['face.requires_condition'])}
    if not observables or not observables <= set().union(set(),*keyed.values()):
        return False
    if len(observables)<=1:
        return True
    if grounding.get('constitution')!='conjunctive':
        return False
    if condition_results is not None:
        readings={}
        for row in condition_results:
            readings.setdefault(identify(iri(row['condition'])),set()).add(row.get('satisfied'))
        return all(any(o in values and readings.get(c)=={True} for c,values in keyed.items()) for o in observables)
    return True


def _alternative_summary(alternatives):
    roles=[r['role'] for r in alternatives if r['role'] in ROLE_ORDER]
    known=[r for r in alternatives if r['derived_grade'] is not None]
    return {'role':max(roles,key=ROLE_ORDER.index) if roles else None,
        'derived_grade':_aggregate([r['derived_grade'] for r in known],[r['grade_order'] for r in known],strongest=True),
        'grade_order':known[0]['grade_order'] if known else [],
        'groundings':sorted(r['grounding'] for r in alternatives),
        'core_supports':[r['core_support'] for r in alternatives],
        'unknown_alternatives':sorted(r['grounding'] for r in alternatives if r['role'] is None)}


def _swap_prediction(graph, item, core, resolved_component, role):
    """Predict only the consequence of a stated kind of key change (§7.3).

    An absent core edge does not establish incidentalness. Match the producer's
    record/core/element tiering identity, which also keeps an incidental element
    of one record from being applied to another record using the same core.
    This receipt makes no assertion that a change occurred or a face is dark.
    """
    position = item.get('component_position')
    if core is None or position not in POSITIONS:
        return None
    basis = {'tierings': [], 'core_membership': []}
    if role == 'spanning':
        basis['core_membership'] = [[str(core), str(M[POSITIONS[position][0]]), str(resolved_component)]]
        condition, expectation = 'incidental-components-change', 'grounding-survives-incidental-swaps'
    else:
        from .cores import identifier as core_identifier
        from .required_sets import S
        component = iri(item['component'])
        elements = {component, resolved_component} | set(graph.objects(component, S['clause.pattern']))
        for element in sorted(elements, key=str):
            node = core_identifier('element-tiering', [item['record'], str(element), str(core)])
            if ((node, RDF.type, M['core.ElementTiering']) in graph
                    and (node, M['core.element_tiering.element'], element) in graph
                    and (node, M['core.element_tiering.core'], core) in graph
                    and set(graph.objects(node, M['core.element_tiering.tier'])) == {M['core.element_tier.incidental']}):
                basis['tierings'].append(str(node))
        if not basis['tierings']:
            return None
        condition, expectation = 'named-incidental-component-changes', 'keyed-detection-expected-dark'
    return {'condition': condition, 'expectation': expectation,
        'component': item['component'], 'record': item['record'], 'core': str(core),
        'basis': basis, 'source_clauses': ['7.3'], 'does_not_assert_current_health': True}


def produce(graph, bindings, *, context, evaluation_time, prior_results=()):
    derived, results, all_qualifications = Graph(), [], []
    for binding in bindings:
        item = binding['input']; validate_input(item)
        if (iri(item['record']), RDF.type, M.Record) not in graph:
            raise ValueError('grounding record must be an ordinary typed ManeuverRecord')
        for observable in item['observables']:
            if (iri(observable), RDF.type, E.Observable) not in graph:
                raise ValueError('grounding constituents must be typed Observables')
        core, q, support_basis = resolve_core(item, prior_results, with_support=True)
        position = item.get('component_position'); component = iri(item['component'])
        resolved_component = component
        if position in ('precondition', 'effect') and core is not None:
            from . import required_sets as rs
            patterns = list(graph.objects(component, rs.S['clause.pattern']))
            candidate = patterns[0] if len(patterns) == 1 else component
            if (candidate, RDF.type, rs.S.ConditionPattern) in graph:
                spec = rs.read_pattern(graph, candidate)
                equivalents = []
                for target in graph.objects(core, M[POSITIONS[position][0]]):
                    other = rs.read_pattern(graph, target)
                    if rs.implies(graph, spec, other) and rs.implies(graph, other, spec):
                        equivalents.append(target)
                if equivalents:
                    resolved_component = min(equivalents, key=str)
                else:
                    resolved_component = candidate
        role = None
        if core is not None and (core, RDF.type, M.Core) not in graph:
            raise ValueError('grounding core must be constructed before grounding')
        if position is None:
            q.append(qualification('missing-component-position', '7.2.1',
                'No default component is assumed; role and derived grade remain unknown.'))
        elif core is not None:
            predicate = M[POSITIONS[position][0]]
            if (core, predicate, resolved_component) in graph:
                role = 'spanning'
            else:
                variations = set(graph.subjects(M['variation.core'], core))
                if any((v, M['variation.record'], iri(item['record'])) in graph and
                       (v, M['variation.element'], component) in graph for v in variations):
                    role = 'discriminating'
                else:
                    q.append(qualification('grounding-component-unmodeled', '7.2.1',
                        'The component is neither in the named core position nor this record variation.'))
        support_values = set(graph.objects(core, M['core.support'])) if core is not None else set()
        unselected=any(issue['code']=='core-support-computation-unselected' for issue in q)
        support = support_basis['value'] if support_basis is not None else int(next(iter(support_values))) if len(support_values) == 1 and not unselected else None
        if support_basis is None and support is not None:
            q.append(qualification('core-support-scope-unreported', '7.2.3',
                'This RDF support reading has no selected population/computation basis; it is not merged with scoped support.'))
        no_transfer = role == 'discriminating' and support == 1
        if role == 'discriminating' and support is None:
            q.append(qualification('core-support-unavailable', '7.2.3',
                'Discriminating is not a demonstrated sibling weakness without the declared population support.'))
        if no_transfer:
            q.append(qualification('no-transfer-demonstrated', '7.2.3',
                'No other aligned record is known in the measured population; nothing known clears this route.'))
        order = item.get('grade_order', [])
        premises = copy.deepcopy(item.get('observable_grades', []))
        values = []
        for observable in item['observables']:
            grades = {r['grade'] for r in premises if r['observable'] == observable}
            values.append(next(iter(grades)) if len(grades) == 1 else None)
        grade = _aggregate(values, [order], strongest=False) if role is not None else None
        q.append(qualification('robustness-crosswalk-unavailable', '7.2',
            'The governing align-stp role/grade crosswalk is absent. Any grade here aggregates explicit constituent premises under their declared order; it is not a role-to-L1–L5 inference.'))
        if premises and grade is None:
            q.append(qualification('grounding-grade-incomplete', '7.2.2',
                'All conjunct grades, a consistent declared grade order, and a usable component are required.'))
        if any(r['provenance'] == 'asserted' for r in premises):
            q.append(qualification('asserted-grade-premise', '2.3',
                'The aggregate is conditional on asserted grade premises and is not an empirical validation.'))
        attested = item.get('attested_grade', {}).get('grade')
        disagreement = grade is not None and attested is not None and grade != attested
        swap_prediction = _swap_prediction(graph, item, core, resolved_component, role)
        if swap_prediction is not None:
            q.append(qualification('conditional-key-change-prediction', '7.3',
                'This conditional grounding prediction neither establishes a change nor overwrites present health, validation or measured robustness.',
                prediction=copy.deepcopy(swap_prediction)))
        node = identifier('grounding', item, context, evaluation_time)
        run = derivation(derived, item, context, evaluation_time)
        fact(derived, node, E.Grounding, run)
        derived.add((node, E['grounding.component'], resolved_component))
        for observable in item['observables']:
            derived.add((node, E['grounding.observable'], iri(observable)))
        constitution = item.get('constitution', 'alternative')
        derived.add((node, E['grounding.constitution'], E['grounding.constitution.' + constitution]))
        if position is not None:
            derived.add((node, E['grounding.component_position'], M[POSITIONS[position][1]]))
        if core is not None:
            derived.add((node, E['grounding.graded_against_core'], core))
        if role is not None:
            derived.add((node, E['grounding.role'], E['observable.role.' + role]))
        if no_transfer:
            derived.add((node, E['grounding.no_transfer_demonstrated'], Literal(True, datatype=XSD.boolean)))
        if grade is not None:
            derived.add((node, E['grounding.derived_robustness_grade'], iri(grade)))
            derived.add((iri(grade), RDF.type, E.RobustnessLevel))
        if attested is not None:
            derived.add((node, E['grounding.attested_robustness_grade'], iri(attested)))
            derived.add((iri(attested), RDF.type, E.RobustnessLevel))
        if disagreement:
            derived.add((node, E['grounding.grade_disagreement'], Literal(True, datatype=XSD.boolean)))
        all_qualifications.extend(q)
        results.append(envelope(binding, context, evaluation_time, grounding=str(node),
            core=None if core is None else str(core), record=item['record'],
            observables=copy.deepcopy(item['observables']), component=item['component'],
            resolved_component=str(resolved_component),
            component_position=position, constitution=constitution, role=role,
            core_support=support, core_support_basis=copy.deepcopy(support_basis), no_transfer_demonstrated=no_transfer,
            derived_grade=grade, grade_basis='declared-order-constituent-aggregation' if grade else None,
            grade_order=copy.deepcopy(order), grade_premises=premises,
            attested_grade=attested, grade_disagreement=disagreement,
            swap_prediction=swap_prediction,
            qualifications=q, escalation_required=role is None,
            source_clauses=['2.3', '7.2', '7.2.1', '7.2.2', '7.2.3', '7.3', '8.6']))
    # Alternatives can strengthen a role. Unknown alternatives do not erase a
    # demonstrated spanning result, but an unresolved grade cannot beat it.
    by_observable = {}
    for result in results:
        for observable in result['observables']:
            by_observable.setdefault(observable, []).append(result)
    aggregates = []
    for observable, candidates in sorted(by_observable.items()):
        alternatives=[r for r in candidates if len(r['observables'])==1]
        aggregates.append({'observable':observable,**_alternative_summary(alternatives),
            'joint_groundings':[{'grounding':r['grounding'],'observables':copy.deepcopy(r['observables'])}
                                for r in candidates if len(r['observables'])>1]})
    face_aggregates = []
    for face in sorted(set(graph.subjects(D['face.requires_condition'], None)), key=str):
        conditions = []
        usable=[r for r in results if grounding_usable_for_face(graph,face,r)]
        for condition in sorted(set(graph.objects(face, D['face.requires_condition'])), key=str):
            observables = sorted(set(graph.objects(condition, D['condition.keyed_on'])), key=str)
            records = [_alternative_summary([r for r in usable if str(o) in r['observables']]) for o in observables]
            grades = [r.get('derived_grade') for r in records]
            grade = _aggregate(grades, [r.get('grade_order', []) for r in records], strongest=False)
            roles = [r.get('role') for r in records]
            role = min(roles, key=ROLE_ORDER.index) if roles and all(r in ROLE_ORDER for r in roles) else None
            conditions.append({'condition': str(condition), 'observables': list(map(str, observables)),
                'derived_grade': grade, 'role': role,
                'grade_order': records[0].get('grade_order', []) if records else []})
        grade = _aggregate([r['derived_grade'] for r in conditions], [r['grade_order'] for r in conditions], strongest=False)
        roles = [r['role'] for r in conditions]
        role = min(roles, key=ROLE_ORDER.index) if roles and all(r in ROLE_ORDER for r in roles) else None
        face_aggregates.append({'face': str(face), 'conditions': conditions, 'role': role,
                                'derived_grade': grade, 'grade_order': conditions[0]['grade_order'] if conditions else []})
        if grade is not None:
            derived.add((face, D['face.robustness'], iri(grade)))
    for result in results:
        result['observable_aggregates'] = copy.deepcopy(aggregates)
        result['face_aggregates'] = copy.deepcopy(face_aggregates)
    return {'derived': derived, 'results': results, 'qualifications': all_qualifications}
