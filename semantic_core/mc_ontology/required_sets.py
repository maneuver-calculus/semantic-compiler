"""Versioned perturbation evidence and population-relative required sets.

Compiler JSON carriers are integration inputs, not new ontology vocabulary.
Source §4.4.3.1 supplies the measured removal test; §4.4.4.4 supplies an
independent estimation population. Estimated common requirements remain weaker
claims. A negative measured test removes its candidate before recomputation.
"""
from collections import defaultdict
import copy
import json
import re

from rdflib import Graph, Namespace, RDF, URIRef

from .analysis_requests import _scope
from .package import graph_digest, rows

C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')


def iri(value, field):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9+.-]*:[^\s<>"{}|^`\\]+', value):
        raise ValueError(field + ' must be an absolute IRI')
    return URIRef(value)


def validate_input(item):
    fields = {'kind', 'id', 'record', 'element_kind', 'element', 'alteration',
              'observation', 'population_scope'}
    if not isinstance(item, dict) or set(item) != fields or item['kind'] != 'perturbation_test':
        raise ValueError('perturbation_test has an invalid closed input schema')
    for field in ('id', 'record', 'element', 'population_scope'):
        iri(item[field], field)
    if item['element_kind'] not in ('precondition', 'primitive'):
        raise ValueError('perturbation tests P/m; yielded requiredness uses continuations')
    alteration, observed = item['alteration'], item['observation']
    if not isinstance(alteration, dict) or set(alteration) != {'mode', 'replacement'}:
        raise ValueError('alteration must state mode and replacement')
    if alteration['mode'] == 'removed':
        if alteration['replacement'] is not None:
            raise ValueError('removed element has null replacement')
    elif alteration['mode'] == 'replaced':
        iri(alteration['replacement'], 'replacement')
    else:
        raise ValueError('unknown perturbation alteration')
    if (not isinstance(observed, dict) or set(observed) != {'postcondition_reached', 'criterion'}
            or type(observed['postcondition_reached']) is not bool
            or not isinstance(observed['criterion'], str) or not observed['criterion'].strip()):
        raise ValueError('observation requires a boolean outcome and explicit postcondition criterion')


def stable(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def reachable(graph, value, relation):
    found, todo = {value}, [value]
    while todo:
        current = todo.pop()
        for other in graph.objects(current, relation):
            if other not in found:
                found.add(other)
                todo.append(other)
    return found


def _single(graph, subject, predicate):
    values = set(graph.objects(subject, predicate))
    if len(values) != 1:
        raise ValueError('required-set pattern must have exactly one ' + str(predicate))
    return next(iter(values))


def read_pattern(graph, pattern):
    if (pattern, RDF.type, S.ConditionPattern) not in graph:
        raise ValueError('required-set computation requires a typed unary ConditionPattern')
    variable = _single(graph, pattern, S['pattern.variable'])
    operator = _single(graph, pattern, S['pattern.operator'])
    roles = sorted(map(str, set(graph.objects(pattern, S['pattern.role']))))
    values = set(graph.objects(pattern, S['pattern.required_value']))
    if not roles or not values:
        raise ValueError('required-set pattern must carry roles and required values')
    relation = {S['operator.dominates']: S['order.dominates'],
                S['operator.subsumes']: S['order.subsumes']}.get(operator)
    if relation:
        # Quotient a declared preorder by mutual reachability. Multiple required
        # values are alternatives, so a weaker threshold subsumes a stronger one.
        values = {min((v for v in reachable(graph, value, relation)
                       if value in reachable(graph, v, relation)), key=str) for value in values}
        values = {v for v in values if not any(v != w and w in reachable(graph, v, relation)
                                              for w in values)}
    return {'variable': str(variable), 'roles': roles, 'operator': str(operator),
            'values': sorted(map(str, values))}


def implies(graph, stronger, weaker):
    """Sound implication for the three declared baseline operators.

    Role identity remains exact. No alpha-renaming or generalized n-ary rule is
    inferred. Disjunction stays inside each pattern's required-value set.
    """
    if stronger['variable'] != weaker['variable'] or stronger['roles'] != weaker['roles']:
        return False
    if stronger == weaker:
        return True
    sop, wop = stronger['operator'], weaker['operator']
    if wop == str(S['operator.equals']):
        return sop == wop and set(stronger['values']) <= set(weaker['values'])
    relation = {str(S['operator.dominates']): S['order.dominates'],
                str(S['operator.subsumes']): S['order.subsumes']}.get(wop)
    if relation is None or sop not in (wop, str(S['operator.equals'])):
        return False
    return all(any(URIRef(w) in reachable(graph, URIRef(v), relation) for w in weaker['values'])
               for v in stronger['values'])


def normalize(graph, specs):
    unique = {stable(p): p for p in specs}
    ordered = [unique[k] for k in sorted(unique)]
    # A conjunction need not repeat a requirement already entailed by another.
    return [p for i, p in enumerate(ordered) if not any(
        i != j and implies(graph, q, p) and (not implies(graph, p, q) or j < i)
        for j, q in enumerate(ordered))]


def common_patterns(graph, populations):
    """Compute a unique strongest common representable baseline bound.

    Different coordinate/role groups are conjuncts. Several incomparable
    maximal bounds in one changed group are reported, never chosen lexically.
    An unchanged conjunction remains that conjunction.
    """
    if not populations:
        return [], [{'code': 'empty-estimator-unresolved', 'source_clause': '4.4.5.4'}]
    normalized = [normalize(graph, p) for p in populations]
    groups = [{(p['variable'], tuple(p['roles'])) for p in row} for row in normalized]
    shared = set.intersection(*groups) if groups else set()
    output, qualifications = [], []
    for variable, roles in sorted(shared):
        per_record = [[p for p in row if (p['variable'], tuple(p['roles'])) == (variable, roles)]
                      for row in normalized]
        if all(stable(row) == stable(per_record[0]) for row in per_record):
            output.extend(per_record[0])
            continue
        candidates = {stable(p): p for row in per_record for p in row}
        order_kinds = set(graph.objects(URIRef(variable), S['variable.order_kind']))
        for kind, operator, relation in [
            (S['order.kind.dominates'], S['operator.dominates'], S['order.dominates']),
            (S['order.kind.subsumes'], S['operator.subsumes'], S['order.subsumes'])]:
            if kind not in order_kinds:
                continue
            values = set(graph.objects(URIRef(variable), S['variable.admits_value']))
            for row in per_record:
                for p in row:
                    for v in p['values']:
                        values.update(reachable(graph, URIRef(v), relation))
            for value in values:
                spec = {'variable': variable, 'roles': list(roles), 'operator': str(operator),
                        'values': [str(value)]}
                candidates[stable(spec)] = spec
        common = [p for p in candidates.values()
                  if all(any(implies(graph, own, p) for own in row) for row in per_record)]
        strongest = normalize(graph, common)
        if len(strongest) > 1:
            qualifications.append({'code': 'common-bound-ambiguous', 'source_clause': '4.4.4',
                                   'variable': variable, 'roles': list(roles), 'candidates': strongest})
        else:
            output.extend(strongest)
    return normalize(graph, output), qualifications


def record_elements(graph, record):
    result = {'P': {}, 'm': {}, 'Q': {}}
    for component, relation in [('P', M['record.precondition_clause']), ('Q', M['record.postcondition_clause'])]:
        for clause in graph.objects(record, relation):
            pattern = _single(graph, clause, S['clause.pattern'])
            result[component][str(clause)] = {'pattern': str(pattern), 'spec': read_pattern(graph, pattern)}
    for primitive in graph.objects(record, M['record.composes_primitive']):
        if (primitive, RDF.type, M.Primitive) not in graph:
            raise ValueError('record mechanism element must be a typed Primitive')
        result['m'][str(primitive)] = str(primitive)
    return result


def required_effects(graph, elements, targets):
    by_signature = defaultdict(list)
    for clause, value in elements['Q'].items():
        by_signature[stable(value['spec'])].append(value)
    contributors = defaultdict(set)
    for target in targets:
        for wanted in record_elements(graph, target)['P'].values():
            for key, alternatives in by_signature.items():
                if any((URIRef(item['pattern']), S['pattern.establishes'], URIRef(wanted['pattern'])) in graph
                       for item in alternatives):
                    contributors[str(target)].add(key)
    required = {next(iter(values)) for values in contributors.values() if len(values) == 1}
    specs = [by_signature[k][0]['spec'] for k in sorted(required)]
    return normalize(graph, specs), {k: sorted(target for target, values in contributors.items() if values == {k})
                                    for k in required}


def produce(graph, bindings, *, context, evaluation_time):
    tests, computations, identities = [], [], {}
    for binding in bindings:
        item = binding['input']
        if item.get('kind') not in ('perturbation_test', 'core_computation'):
            continue
        if item['id'] in identities and identities[item['id']] != item:
            raise ValueError('input id identifies conflicting immutable carriers')
        identities[item['id']] = item
        if item['kind'] == 'perturbation_test':
            validate_input(item)
            tests.append(binding)
        else:
            computations.append(binding)
    proof = Graph()
    measured = defaultdict(list)
    for binding in tests:
        item = binding['input']
        record = URIRef(item['record'])
        members = _scope(graph, URIRef(item['population_scope']), proof)
        if record not in members:
            raise ValueError('perturbation population does not include the tested record')
        elements = record_elements(graph, record)
        component = 'P' if item['element_kind'] == 'precondition' else 'm'
        if item['element'] not in elements[component]:
            raise ValueError('perturbation element is not carried by its tested record')
        measured[(str(record), item['element'])].append(binding)
    results, all_qualifications = [], []
    for binding in computations:
        item = binding['input']
        members = sorted(_scope(graph, URIRef(item['population_scope']), proof), key=str)
        library = _scope(graph, URIRef(item['library_scope']), proof, allow_empty=True)
        elements = {str(record): record_elements(graph, record) for record in members}
        qualifications, sets = [], []
        candidate_P, candidate_m = [], []
        states = {}
        for record in members:
            key = str(record)
            verdicts = []
            for component in ('P', 'm'):
                for element in sorted(elements[key][component]):
                    evidence = measured.get((key, element), [])
                    outcomes = {not b['input']['observation']['postcondition_reached'] for b in evidence}
                    verdict = next(iter(outcomes)) if len(outcomes) == 1 else None
                    if len(outcomes) > 1:
                        qualifications.append({'code': 'measured-verdict-conflict', 'source_clause': '4.4.3.1.2',
                                               'record': key, 'element': element})
                    verdicts.append({'element': element, 'component': component, 'required': verdict,
                                     'path': 'measured' if evidence else 'unestablished',
                                     'tests': [copy.deepcopy(b) for b in evidence]})
            states[key] = verdicts
            excluded = {v['element'] for v in verdicts if v['required'] is False or
                        (v['path'] == 'measured' and v['required'] is None)}
            # These candidates are included verbatim in replay receipts. RDF
            # iteration order is not a semantic ordering and varies by process.
            candidate_P.append(sorted((x['spec'] for e, x in elements[key]['P'].items()
                                       if e not in excluded), key=stable))
            candidate_m.append(set(elements[key]['m']) - excluded)
        common_P, common_qualifications = common_patterns(graph, candidate_P)
        common_m = set.intersection(*candidate_m) if candidate_m else set()
        if item['mode'] == 'estimated':
            qualifications.extend(common_qualifications)
            if any(v['path'] == 'measured' for row in states.values() for v in row):
                qualifications.append({'code': 'measured-precedence-recomputed', 'source_clause': '4.4.3.1.2',
                                       'detail': 'Measured verdicts were applied before the population intersection; no averaging.'})
        for index, record in enumerate(members):
            key = str(record)
            verdicts = states[key]
            from .scopes import incomplete_preconditions
            incomplete = incomplete_preconditions(graph, record)
            complete = not incomplete
            for marker in incomplete:
                for reason in marker['qualifications']:
                    if reason not in qualifications:
                        qualifications.append(copy.deepcopy(reason))
            P, mechanism = [], []
            for verdict in verdicts:
                component, element = verdict['component'], verdict['element']
                if verdict['path'] == 'unestablished':
                    if item['mode'] == 'estimated':
                        verdict['path'] = 'estimated'
                        verdict['required'] = (element in common_m if component == 'm' else any(
                            implies(graph, elements[key]['P'][element]['spec'], p)
                            and implies(graph, p, elements[key]['P'][element]['spec']) for p in common_P))
                    else:
                        qualifications.append({'code': 'required-test-missing', 'source_clause': '4.4.3.1.1',
                                               'record': key, 'element': element})
                        complete = False
                if verdict['required'] is None:
                    complete = False
                if verdict['required'] is True:
                    if component == 'P':
                        P.append(elements[key]['P'][element]['spec'])
                    else:
                        mechanism.append(element)
            if item['mode'] == 'estimated':
                P.extend(common_P)
                mechanism.extend(common_m)
                complete = complete and not common_qualifications
            Q, lost = required_effects(graph, elements[key], library)
            sets.append({'record': key, 'P': normalize(graph, P), 'm': sorted(set(mechanism)), 'Q': Q,
                         'complete': complete, 'provenance': item['mode'], 'element_verdicts': verdicts,
                         'estimation_candidates': {'P': candidate_P[index], 'm': sorted(candidate_m[index]), 'Q': Q},
                         'effect_lost_continuations': lost, 'carried_elements': elements[key]})
        result = {'kind': 'required_sets', 'input_id': item['id'], 'input': copy.deepcopy(item),
                  'context': context, 'evaluation_time': evaluation_time, 'source_event': binding['source_event'],
                  'population': list(map(str, members)), 'library_scope': item['library_scope'],
                  'library_revision': item['library_revision'], 'required_sets': sets,
                  'qualifications': qualifications, 'input_graph_digest': graph_digest(graph),
                  'source_clauses': ['2.3', '2.5', '4.4.3.1', '4.4.3.1.1', '4.4.3.1.2', '4.4.4', '4.4.4.4', '4.4.5.2']}
        results.append(result)
        all_qualifications.extend(qualifications)
    return {'derived': Graph(), 'results': results, 'qualifications': all_qualifications}
