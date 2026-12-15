"""Source-grounded core construction from explicit measured/estimated inputs.

The computation carrier names a run, never authors core content. A core's IRI
is determined only by its normalized P/m/Q triple. Source rules which assume
every carried record element is required need the qualified rule view exported
below; the raw source graph remains unchanged.
"""
import copy
from itertools import combinations

from rdflib import Graph, Literal, Namespace, RDF, URIRef

from . import required_sets as rs
from .package import sha

M, S = rs.M, rs.S
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')


def validate_input(item):
    expected = {'kind', 'id', 'mode', 'population_scope', 'library_scope', 'library_revision'}
    if not isinstance(item, dict) or set(item) != expected or item['kind'] != 'core_computation':
        raise ValueError('core_computation has an invalid closed input schema')
    for field in ('id', 'population_scope', 'library_scope'):
        rs.iri(item[field], field)
    if item['mode'] not in ('measured', 'estimated'):
        raise ValueError('core mode must be measured or estimated')
    if not isinstance(item['library_revision'], str) or not item['library_revision'].strip():
        raise ValueError('core computation requires an explicit library revision')


def identifier(kind, value):
    return URIRef('urn:mc:' + kind + ':' + sha(rs.stable(value).encode()))


def _triple(graph, records):
    p, pq = rs.common_patterns(graph, [r['P'] for r in records])
    q, qq = rs.common_patterns(graph, [r['Q'] for r in records])
    mechanism = sorted(set.intersection(*(set(r['m']) for r in records))) if records else []
    return {'P': p, 'm': mechanism, 'Q': q}, pq + qq


def _satisfies(graph, row, triple):
    return (set(triple['m']) <= set(row['m'])
            and all(any(rs.implies(graph, own, required) for own in row['P']) for required in triple['P'])
            and all(any(rs.implies(graph, own, required) for own in row['Q']) for required in triple['Q']))


def _establishes(graph, yielded, required):
    """§6.1's value test, distinct from whole-pattern requiredness implication."""
    if yielded['variable'] != required['variable']:
        return False
    operator = required['operator']
    relation = {str(S['operator.dominates']): S['order.dominates'],
                str(S['operator.subsumes']): S['order.subsumes']}.get(operator)
    if operator not in (str(S['operator.equals']), str(S['operator.dominates']), str(S['operator.subsumes'])):
        return False
    return any(y == r or relation is not None and URIRef(r) in rs.reachable(graph, URIRef(y), relation)
               for y in yielded['values'] for r in required['values'])


def _naming_declaration(graph, library_scope):
    scope = URIRef(library_scope)
    bases = sorted(set(graph.objects(scope, rs.C['scope.core_naming_basis'])), key=str)
    return {'scope': library_scope, 'bases': list(map(str, bases)),
            'basis_proof': [[str(scope), str(rs.C['scope.core_naming_basis']), str(basis)] for basis in bases],
            'source_fields': sorted([[s.n3(), p.n3(), o.n3()] for s, p, o in graph.triples((scope, None, None))]),
            'source_clause': '4.4.5.5', 'selection_applied': False}


def _materialize_pattern(derived, spec):
    node = identifier('pattern', spec)
    derived.add((node, RDF.type, S.ConditionPattern))
    derived.add((node, S['pattern.variable'], URIRef(spec['variable'])))
    derived.add((node, S['pattern.operator'], URIRef(spec['operator'])))
    for role in spec['roles']:
        derived.add((node, S['pattern.role'], URIRef(role)))
    for value in spec['values']:
        derived.add((node, S['pattern.required_value'], URIRef(value)))
    return node


def _provenance(derived, node, run):
    derived.add((node, P.kind, P['kind.derived']))
    derived.add((node, P.derived_in_run, run))


def _canonical_records(derived, records):
    groups = {}
    for row in records.values():
        if row['complete'] and row['provenance'] == 'measured':
            signature = rs.stable({k: row[k] for k in ('P', 'm', 'Q')})
            if row['P'] or row['m'] or row['Q']:
                groups.setdefault(signature, []).append(row['record'])
    canonical = {record: record for record in records}
    for members in groups.values():
        first = min(members)
        for left in members:
            canonical[left] = first
            for right in members:
                if left != right:
                    derived.add((URIRef(left), M['record.same_maneuver_as'], URIRef(right)))
    return canonical


def _tiers(graph, derived, result, row, core, run):
    nodes = []
    variation = identifier('variation', [row['record'], str(core)])
    required = {v['element']: v['required'] for v in row['element_verdicts']}
    for component in ('P', 'm', 'Q'):
        for element, carried in row['carried_elements'][component].items():
            if component == 'Q':
                # Tier yielded patterns, not the postcondition wrapper.
                element = carried['pattern']
                needed = any(rs.implies(graph, carried['spec'], p) and rs.implies(graph, p, carried['spec'])
                             for p in row['Q'])
            else:
                needed = required.get(element)
            if needed is None:
                continue
            in_core = (element in result['triple']['m'] if component == 'm' else any(
                rs.implies(graph, carried['spec'], p) and rs.implies(graph, p, carried['spec'])
                for p in result['triple'][component]))
            tier = 'incidental' if not needed else 'core' if in_core else 'variation'
            node = identifier('element-tiering', [row['record'], element, str(core)])
            nodes.append(str(node))
            derived.add((node, RDF.type, M['core.ElementTiering']))
            derived.add((node, M['core.element_tiering.element'], URIRef(element)))
            derived.add((node, M['core.element_tiering.core'], core))
            derived.add((node, M['core.element_tiering.tier'], M['core.element_tier.' + tier]))
            _provenance(derived, node, run)
            if tier == 'variation':
                derived.add((variation, RDF.type, M.Variation))
                derived.add((variation, M['variation.record'], URIRef(row['record'])))
                derived.add((variation, M['variation.core'], core))
                derived.add((variation, M['variation.element'], URIRef(element)))
                _provenance(derived, variation, run)
    return nodes


def produce(graph, bindings, *, context, evaluation_time):
    for binding in bindings:
        if binding['input'].get('kind') == 'core_computation':
            validate_input(binding['input'])
    computed = rs.produce(graph, bindings, context=context, evaluation_time=evaluation_time)
    derived, results, qualifications = Graph(), [], list(computed['qualifications'])
    measured_by_library, managed_records, managed_cores, managed_tierings = {}, set(), [], []
    library_keys = {(r['library_scope'], r['library_revision']) for r in computed['results']}
    for required in computed['results']:
        key = (required['library_scope'], required['library_revision'])
        known = measured_by_library.setdefault(key, {})
        for row in required['required_sets']:
            managed_records.add(row['record'])
            if row['provenance'] == 'measured' and row['complete']:
                known[row['record']] = row
    for required in computed['results']:
        result = copy.deepcopy(required)
        result.update(kind='core_computation', core=None, status='unresolved',
                      computed_components={'P': False, 'm': False, 'Q': False},
                      stability=None, nonempty_subset_stability=None, core_enablement=[],
                      naming_declaration=_naming_declaration(graph, required['library_scope']))
        rows = required['required_sets']
        library_key = (required['library_scope'], required['library_revision'])
        known_records = dict(measured_by_library[library_key])
        for row in rows:
            # An estimate from another declared population is not this record's
            # authoritative required-set. Complete measured evidence governs.
            if row['record'] not in known_records:
                known_records[row['record']] = row
        canonical_graph = derived if len(library_keys) == 1 else Graph()
        canonical = _canonical_records(canonical_graph, known_records)
        if len(library_keys) > 1:
            result['qualifications'].append({'code': 'record-identity-library-scoped', 'source_clause': '2.5',
                'detail': 'Canonical support is computed within the declared library scope/revision. No cross-library record-identity edge is asserted.'})
        if not all(row['complete'] for row in rows):
            results.append(result)
            continue
        triple, unresolved = _triple(graph, rows)
        result['qualifications'].extend(unresolved)
        qualifications.extend(unresolved)
        if unresolved:
            results.append(result)
            continue
        result['triple'] = triple
        result['computed_components'] = {k: True for k in ('P', 'm', 'Q')}
        result['components'] = {'P': [str(identifier('pattern', p)) for p in triple['P']],
                                'm': list(triple['m']), 'Q': [str(identifier('pattern', p)) for p in triple['Q']]}
        mode = required['input']['mode']
        result['identity_status'] = 'exact-measured-required-sets' if mode == 'measured' else 'provisional-estimated'
        if mode == 'estimated':
            result['qualifications'].append({'code': 'estimated-identity-provisional', 'source_clause': '4.4.3',
                'detail': 'The declared population produced a weaker estimated required-set; a changed triple names a different core.'})
            if len(rows) < 3:
                result['qualifications'].append({'code': 'small-estimation-population', 'source_clause': '4.4.4',
                    'detail': 'An intersection over fewer than three records should not be relied on.'})
        if not any(triple.values()):
            result['status'] = 'trivial'
            result['qualifications'].append({'code': 'trivial-core-not-named', 'source_clause': '4.4.5.3'})
            results.append(result)
            continue
        if mode == 'estimated' and len(rows) == 1:
            result.update(status='provisional-record', provisional_record=rows[0]['record'])
            result['qualifications'].append({'code': 'estimated-singleton-not-distinct', 'source_clause': '4.4.5.3'})
            results.append(result)
            continue
        core = identifier('core', triple)
        run = identifier('core-run', [required['input_id'], context, required['input_graph_digest'],
                                      required['input']['library_revision'],
                                      [b for b in bindings if b['input'].get('kind') in ('core_computation', 'perturbation_test')]])
        result.update(core=str(core), status='computed', derivation_run=str(run))
        managed_cores.append(str(core))
        derived.add((core, RDF.type, M.Core))
        derived.add((run, RDF.type, P.DerivationRun))
        derived.add((run, P['run.library_revision'], Literal(required['input']['library_revision'])))
        _provenance(derived, core, run)
        for component, predicate in [('P', 'core.requires_state'), ('m', 'core.composes'), ('Q', 'core.requires_effect')]:
            for value in triple[component]:
                node = URIRef(value) if component == 'm' else _materialize_pattern(derived, value)
                derived.add((core, M[predicate], node))
        aligned = []
        for record, row in sorted(known_records.items()):
            if row['complete'] and _satisfies(graph, row, triple):
                aligned.append(record)
                derived.add((URIRef(record), M['record.aligns_to_core'], core))
                managed_tierings.extend(_tiers(graph, derived, result, row, core, run))
        counted = [r for r in required['population'] if r in aligned]
        result.update(aligned_records=aligned, counted_records=counted, counted_record_count=len(counted),
                      canonical_counted_maneuvers=sorted({canonical[r] for r in counted}),
                      support=len({canonical[r] for r in counted}))
        result['support_basis'] = {'value': result['support'], 'core':str(core),
            'computation':required['input_id'], 'population_scope':required['input']['population_scope'],
            'population':copy.deepcopy(required['population']), 'library_scope':required['library_scope'],
            'library_revision':required['library_revision'], 'mode':mode,
            'required_sets_complete':all(row['complete'] for row in rows),
            'completeness_basis':{'population_claim':required['input']['population_scope'],
                                  'library_claim':required['library_scope']},
            'counted_records':list(counted), 'canonical_counted_maneuvers':list(result['canonical_counted_maneuvers']),
            'identity_status':result['identity_status'], 'source_event':required['source_event']}
        # Scalar measures are request/population scoped JSON, never unioned into
        # one unqualified core.support property across independent populations.
        if result['support'] == 1:
            result['qualifications'].append({'code': 'no-transfer-demonstrated', 'source_clause': '4.4.5.3'})
        if not triple['m']:
            result['qualifications'].append({'code': 'empty-mechanism-no-spanning-observable', 'source_clause': '4.4.4.2'})
        if not triple['Q']:
            result['qualifications'].extend([
                {'code': 'empty-effect-membership-unconstrained', 'source_clause': '4.4.4.3'},
                {'code': 'empty-effect-no-response-transfer', 'source_clause': '4.4.4.3'},
                {'code': 'empty-effect-library-relative', 'source_clause': '4.4.4.3',
                 'detail': 'No modeled continuation requires an invariant effect; the maneuver is not effectless.',
                 'library_scope': required['library_scope']}])
        if not result['naming_declaration']['bases']:
            result['qualifications'].append({'code': 'core-naming-basis-not-declared', 'source_clause': '4.4.5.5',
                'detail': 'A deterministic core identity does not declare a deployment naming cut.'})
        else:
            result['qualifications'].append({'code': 'core-naming-selection-not-evaluated', 'source_clause': '4.4.5.5',
                'detail': 'The library completeness claim declares the preserved naming basis. No undeclared structural threshold or task selection procedure is applied.'})
        result['qualifications'].extend([
            {'code': 'stability-empty-subset-unresolved', 'source_clause': '4.4.5.4',
             'detail': 'Nonempty-subset numerator/denominator are reported separately; no full stability scalar is invented.'}])
        # Measured required-sets are immutable across population restrictions.
        # Estimated subsets must recompute their weaker sets from original
        # candidates, so reuse of the full-population estimate is not valid.
        # One member of each semantic class present in this selected extent.
        # Its preferred global name can lie outside the requested population.
        extent_members = {}
        for record in sorted(counted):
            extent_members.setdefault(canonical[record], known_records[record])
        extent = [extent_members[name] for name in sorted(extent_members)]
        numerator, denominator, ambiguous = 0, 0, False
        subset_inputs = extent if mode == 'measured' else [r['estimation_candidates'] for r in extent]
        for n in range(1, len(subset_inputs) + 1):
            for subset in combinations(subset_inputs, n):
                subtriple, subissues = _triple(graph, subset)
                denominator += 1
                ambiguous = ambiguous or bool(subissues)
                numerator += not subissues and subtriple == triple
        if not ambiguous:
            result['nonempty_subset_stability'] = {'numerator': numerator, 'denominator': denominator}
        else:
            result['qualifications'].append({'code': 'subset-common-bound-ambiguous', 'source_clause': '4.4.5.4',
                'detail': 'At least one nonempty subset has no unique declared common-bound result; its stability count is withheld.'})
        result['source_clauses'] = sorted(set(result['source_clauses'] + ['4.4.2.1', '4.4.3', '4.4.3.2',
            '4.4.4.1', '4.4.4.2', '4.4.4.3', '4.4.5.1', '4.4.5.3', '4.4.5.4', '4.4.5.5', '6.1', '6.2.2']))
        results.append(result)
    completed = [result for result in results if result['core']]
    for weaker in completed:
        for stronger in completed:
            if (weaker['library_scope'], weaker['library_revision']) != (stronger['library_scope'], stronger['library_revision']):
                continue
            if _satisfies(graph, stronger['triple'], weaker['triple']):
                derived.add((URIRef(weaker['core']), M['core.subsumes'], URIRef(stronger['core'])))
            pairs = [{'yielded_pattern': str(identifier('pattern', yielded)),
                      'required_pattern': str(identifier('pattern', required))}
                     for yielded in weaker['triple']['Q'] for required in stronger['triple']['P']
                     if _establishes(graph, yielded, required)]
            if pairs:
                derived.add((URIRef(weaker['core']), M['core.can_unlock'], URIRef(stronger['core'])))
                for pair in pairs:
                    derived.add((URIRef(pair['yielded_pattern']), S['pattern.establishes'], URIRef(pair['required_pattern'])))
                weaker['core_enablement'].append({'source_core': weaker['core'], 'target_core': stronger['core'],
                    'target_computation': stronger['input_id'], 'target_source_event': stronger['source_event'],
                    'library_scope': weaker['library_scope'], 'library_revision': weaker['library_revision'],
                    'establishing_pairs': pairs, 'source_clauses': ['6.1', '6.2.2']})
                weaker['source_clauses'] = sorted(set(weaker['source_clauses'] + ['6.1', '6.2.2']))
    qualifications = [dict(q, input_id=result['input_id']) for result in results for q in result['qualifications']]
    return {'derived': derived, 'results': results, 'qualifications': qualifications,
            'managed_records': sorted(managed_records), 'managed_cores': sorted(set(managed_cores)),
            'managed_tierings': sorted(set(managed_tierings)),
            'source_clauses': ['4.4.2.1', '4.4.3', '4.4.3.1', '4.4.3.2', '4.4.4', '4.4.5', '6.1', '6.2.2']}


def qualified_rule_view(graph, name, output):
    """Prevent older all-carried-is-required rules from undoing the producer."""
    view = Graph()
    for triple in graph:
        view.add(triple)
    if name == 'r-c2-1-core-membership':
        for core in output.get('managed_cores', []):
            view.remove((URIRef(core), RDF.type, M.Core))
    elif name == 'r-c2-3-denotes-same-maneuver':
        for record in output.get('managed_records', []):
            view.remove((URIRef(record), RDF.type, M.Record))
    elif name == 'r-c2-2-element-tier':
        for tiering in output.get('managed_tierings', []):
            view.remove((URIRef(tiering), RDF.type, M['core.ElementTiering']))
    return view
