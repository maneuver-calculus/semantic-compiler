"""Independent defense/profile/coverage producers from MC-SPEC §§9–10.

A carrier selects a posture, time and modeled-cell scope; it never supplies a
verdict. Structural placement evidence names exact function/locus/component
pairs. Type profiles read computed required sets and value orders, never
posture. Coverage reads actual deployments and time-matched health separately.
"""
import copy
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD, OWL

from .producer_support import (C, derivation, envelope, evaluation, fact, fields,
    identifier, iri, iris, qualification, resolve_core, timestamp)

M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
D = Namespace('https://maneuvercalculus.org/ontology/detection/')
F = Namespace('https://maneuvercalculus.org/ontology/defense/')
E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
V = Namespace('https://maneuvercalculus.org/ontology/coverage/')
BASE = Namespace('https://maneuvercalculus.org/ontology/core#')
LOCI = {'precondition': 'precondition', 'mechanism': 'mechanism', 'effect': 'postcondition'}
CELLS = {str(F['cell.' + f + '.' + loc]) for f in ('prevent', 'detect', 'respond') for loc in LOCI.values()}
ROLE_ORDER = ['discriminating', 'spanning']


def _posture_completeness(graph, posture, candidates):
    """Interpret only explicitly linked, enumerated defender-action scopes.

    This integration contract closes deployment membership for the actions
    named by each claim. It does not decode cell/entity scopes, close arbitrary
    properties, or extend an empty enumeration to unknown actions.
    """
    claims = sorted(set(graph.objects(posture, BASE.postureCompletenessClaim)), key=str)
    covered, supported, unsupported, proof = set(), [], [], set()
    for claim in claims:
        proof.add((posture, BASE.postureCompletenessClaim, claim))
        members = set(graph.objects(claim, C['scope.member']))
        for predicate in (RDF.type, C['scope.kind'], C['scope.member'], C['scope.membership_comprehension']):
            proof.update(graph.triples((claim, predicate, None)))
        valid = ((claim, RDF.type, C.Scope) in graph
                 and (claim, C['scope.kind'], C['scope.kind.completeness_claim']) in graph
                 and not any(graph.objects(claim, C['scope.membership_comprehension']))
                 and all((member, RDF.type, F.Maneuver) in graph for member in members)
                 and (bool(members) or claim in getattr(graph, '_explicit_empty_scopes', set())))
        if valid:
            supported.append(str(claim)); covered.update(members)
            proof.update((member, RDF.type, F.Maneuver) for member in members)
        else:
            unsupported.append(str(claim))
    unclaimed = candidates - covered
    return {'closed': bool(supported) and not unclaimed,
            'claims': list(map(str, claims)), 'supported_claims': supported,
            'unsupported_claims': unsupported, 'members': sorted(map(str, covered)),
            'candidate_actions': sorted(map(str, candidates)),
            'unclaimed_actions': sorted(map(str, unclaimed)),
            'proof': [list(map(str, triple)) for triple in sorted(proof, key=lambda t: tuple(map(str, t)))],
            'integration_contract': 'posture-deployment-action-enumeration/1',
            'source_clauses': ['4.3.3', '9.5', '10.4']}


def validate_input(item):
    if item.get('kind') == 'design_profile':
        fields(item, {'kind', 'id', 'subject_kind', 'core_computation'}, {'record'})
        iri(item['id']); iri(item['core_computation'])
        if item['subject_kind'] not in ('core', 'record'):
            raise ValueError('design_profile subject_kind must be core or record')
        if (item['subject_kind'] == 'record') != ('record' in item):
            raise ValueError('only a record design_profile requires a record IRI')
        if 'record' in item:
            iri(item['record'])
        return
    fields(item, {'kind', 'id', 'maneuver', 'posture', 'at_time', 'modeled_cells'},
           {'core', 'core_computation', 'required_set', 'placements', 'disabled_actions', 'projection'})
    if item['kind'] != 'coverage_evaluation':
        raise ValueError('wrong coverage carrier kind')
    for key in ('id', 'maneuver', 'posture'):
        iri(item[key], key)
    timestamp(item['at_time']); iris(item['modeled_cells'], 'modeled_cells')
    if set(item['modeled_cells']) - CELLS:
        raise ValueError('modeled_cells must name actual cells from the source nine-cell grid')
    if 'core' in item and 'core_computation' in item:
        raise ValueError('core and core_computation are mutually exclusive')
    for key in ('core', 'core_computation', 'required_set'):
        if key in item:
            iri(item[key], key)
    if item.get('projection') not in (None, 'reference'):
        raise ValueError('only the explicit source reference projection is supported')
    iris(item.get('disabled_actions', []), 'disabled_actions')
    if 'placements' in item and not isinstance(item['placements'], list):
        raise ValueError('placements must be a list')
    for row in item.get('placements', []):
        fields(row, {'action', 'function', 'locus', 'component', 'evidence'}, {'mode'})
        iri(row['action']); iri(row['component']); iris(row['evidence'], 'placement evidence', True)
        if row['function'] not in ('prevent', 'detect', 'respond') or row['locus'] not in LOCI:
            raise ValueError('placements require a source-defined function and locus')
        if row.get('mode') not in (None, 'containment', 'recovery'):
            raise ValueError('unknown response mode')
        if row.get('mode') and (row['function'], row['locus']) != ('respond', 'effect'):
            raise ValueError('containment/recovery are respond at Q')


def qualified_rule_view(graph, name, bindings):
    """The frozen Cartesian pair consumer cannot expand explicit joint pairs.

    The original query is still executed and preserved. Its ambiguous factorized
    input is withheld for actions for which the carrier provides exact pairs;
    produce() derives exact occupancy and independently checks each break.
    """
    actions = {iri(p['action']) for b in bindings if b['input'].get('kind') == 'coverage_evaluation'
               for p in b['input'].get('placements', [])}
    if not actions or name not in ('r-c7-2-occupies-cell', 'r-c7-1-profile-bounds-record'):
        return graph
    output = Graph()
    excluded = {F['placement.function'], F['placement.locus']} if name == 'r-c7-2-occupies-cell' else {F['maneuver.breaks_maneuver']}
    for triple in graph:
        if triple[0] not in actions or triple[1] not in excluded:
            output.add(triple)
    return output


def _required_sets(item, prior_results):
    selected = item.get('required_set', item.get('core_computation'))
    candidates = [r for r in prior_results if selected is None or r.get('input_id') == selected]
    rows = [row for r in candidates for row in r.get('required_sets', []) if row['record'] == item['maneuver']]
    if not rows:
        return {'precondition': set(), 'mechanism': set(), 'effect': set()}, False
    unique = {str(row): row for row in rows}
    if len(unique) != 1:
        raise ValueError('coverage requires one unambiguous required-set computation')
    row = next(iter(unique.values()))
    result = {'precondition': set(), 'mechanism': set(map(iri, row.get('m', []))), 'effect': set()}
    for part, position in (('P', 'precondition'), ('Q', 'effect')):
        for clause, carried in row.get('carried_elements', {}).get(part, {}).items():
            if carried.get('spec') in row.get(part, []):
                result[position].add(iri(carried['pattern']))
        # Canonical patterns from the core producer allow content-equivalent
        # declaration IRIs to be compared without inventing owl:sameAs facts.
        if row.get(part):
            from .cores import identifier as core_identifier
            result[position].update(core_identifier('pattern', spec) for spec in row[part])
    return result, bool(row.get('complete'))


def _reach(graph, pattern):
    variables = list(graph.objects(pattern, S['pattern.variable']))
    required = list(graph.objects(pattern, S['pattern.required_value']))
    operators = list(graph.objects(pattern, S['pattern.operator']))
    if len(variables) != 1 or not required or len(operators) != 1:
        return None, [], []
    variable, operator = variables[0], operators[0]
    origins = set(graph.objects(variable, S['variable.origin']))
    admitted = set(graph.objects(variable, S['variable.admits_value']))
    declared = set(graph.objects(variable, S['variable.reachable_value']))
    if S['origin.defender'] not in origins or not admitted:
        return None, [], [qualification('profile-reach-undetermined', '10.5.1',
            'Defender agency and an admitted value domain must be declared for reach.')]
    reachable = declared & admitted if declared else admitted
    q = [] if declared else [qualification('default-open-reachable-range', '3.1.2',
        'The type-level reach calculation relies on the declared-domain default-open assumption.')]
    def satisfies(value):
        if value in required:
            return True
        if operator == S['operator.equals']:
            return False
        if operator == S['operator.dominates']:
            return any((value, S['order.dominates'], needed) in graph for needed in required)
        if operator == S['operator.subsumes']:
            return any((value, S['order.subsumes'], needed) in graph for needed in required)
        return None
    outcomes = [(v, satisfies(v)) for v in reachable]
    defeating = [str(v) for v, holds in outcomes if holds is False]
    return (True if defeating else None if any(holds is None for _, holds in outcomes) else False), sorted(defeating), q


def _equivalent(graph, first, second):
    if first == second or (first,OWL.sameAs,second) in graph or (second,OWL.sameAs,first) in graph:
        return True
    if (first,RDF.type,S.ConditionPattern) not in graph or (second,RDF.type,S.ConditionPattern) not in graph:
        return False
    from . import required_sets as rs
    a,b=rs.read_pattern(graph,first),rs.read_pattern(graph,second)
    return rs.implies(graph,a,b) and rs.implies(graph,b,a)


def _transfer(graph, core, component, locus, prior_results, current_record):
    if core is None:
        return None,[]
    predicate={'precondition':M['core.requires_state'],'mechanism':M['core.composes'],'effect':M['core.requires_effect']}[locus]
    if any(_equivalent(graph,component,target) for target in graph.objects(core,predicate)):
        return 'class-wide',sorted({str(r) for r in graph.subjects(M['record.aligns_to_core'],core)})
    records=set()
    for computation in prior_results:
        for row in computation.get('required_sets',[]):
            record=iri(row['record'])
            if not row.get('complete') or (record,M['record.aligns_to_core'],core) not in graph:
                continue
            if locus=='mechanism':
                matches=str(component) in row.get('m',[])
            else:
                from . import required_sets as rs
                if (component,RDF.type,S.ConditionPattern) not in graph:
                    continue
                spec=rs.read_pattern(graph,component)
                matches=any(rs.implies(graph,spec,other) and rs.implies(graph,other,spec)
                            for other in row.get('P' if locus=='precondition' else 'Q',[]))
            if matches:
                records.add(row['record'])
    # The current record's required-set computation establishes its own member
    # even when a caller presents only a partial membership closure to a helper.
    records.add(current_record)
    return ('record-set' if len(records)>1 else 'record'),sorted(records)


def _placement_component(graph, component):
    patterns=set(graph.objects(component,S['clause.pattern']))
    return next(iter(patterns)) if len(patterns)==1 else component


def _face_observables(graph, face):
    conditions=set(graph.objects(face,D['face.requires_condition']))
    keyed=[set(graph.objects(condition,D['condition.keyed_on'])) for condition in conditions]
    return sorted(set().union(*keyed),key=str) if keyed and all(keyed) else []


def _detect_transfer_scope(graph,core,observables,required,complete,prior_results,record):
    """Alternative groundings union their reach; all keyed conjuncts intersect."""
    scopes,record_sets,basis=[],[],[]
    if not observables or not complete:return None,[],basis
    for observable in observables:
        alternatives=[]
        for grounding in prior_results:
            if (grounding.get('kind')!='grounding_evidence' or grounding.get('record')!=record
                    or grounding.get('core')!=str(core) or str(observable) not in grounding.get('observables',[])
                    or grounding.get('role') not in ROLE_ORDER):continue
            if (grounding.get('constitution')=='conjunctive' and
                    not set(grounding.get('observables',[]))<=set(map(str,observables))):continue
            locus=grounding.get('component_position')
            if locus not in LOCI:continue
            component=_placement_component(graph,iri(grounding.get('resolved_component') or grounding['component']))
            if not any(_equivalent(graph,component,target) for target in required[locus]):continue
            scope,records=_transfer(graph,core,component,locus,prior_results,record)
            if scope is not None:
                alternatives.append((scope,set(records)))
                basis.append({'observable':str(observable),'grounding':grounding.get('grounding'),
                    'component':str(component),'component_position':locus,'scope':scope,'records':records})
        if not alternatives:return None,[],basis
        scopes.append('class-wide' if any(scope=='class-wide' for scope,_ in alternatives) else 'variation')
        record_sets.append(set().union(*(records for _,records in alternatives)))
    records=set.intersection(*record_sets)
    if record not in records:return None,[],basis
    scope='class-wide' if all(s=='class-wide' for s in scopes) else 'record-set' if len(records)>1 else 'record'
    return scope,sorted(records),basis


def _placement_transfer(graph,item,core,placement,required,complete,prior_results,faces,deployed,
                        core_support_basis=None, core_qualifications=()):
    """Keep potential membership scope distinct from an established result."""
    q=[];scope=None;records=[];result_records=[];basis=[]
    evidence=[value for value in placement['evidence'] if value not in ('rdf-structural-placement','rdf-observes-face')]
    component=_placement_component(graph,iri(placement['component']))
    if core is None:
        q.append(qualification('placement-transfer-core-unreported','4.7.3','A placement naming no core names no transfer scope.'))
    elif (iri(item['maneuver']),M['record.aligns_to_core'],core) not in graph:
        q.append(qualification('placement-transfer-membership-unestablished','4.7.1;4.7.3',
            'The evaluated record has no established membership in the stated core.'))
    elif placement['function']=='detect':
        observables=([component] if (component,RDF.type,E.Observable) in graph else
                     _face_observables(graph,component) if (component,RDF.type,D.Face) in graph else [])
        scope,records,basis=_detect_transfer_scope(graph,core,observables,required,complete,prior_results,item['maneuver'])
        supporting_faces=[]
        for face in faces:
            node=iri(face['face'])
            if (iri(placement['action']),F['maneuver.observes_face'],node) not in graph:continue
            keyed=_face_observables(graph,node)
            if not observables or not set(observables)<=set(keyed):continue
            if (component,RDF.type,D.Face) in graph and component!=node:continue
            face_scope,face_records,_=_detect_transfer_scope(graph,core,keyed,required,complete,prior_results,item['maneuver'])
            if (face_scope is not None and face['surviving'] and face['assurance'] is True
                    and face.get('grounding') is not None):
                supporting_faces.append(face['face']);result_records.extend(face_records)
        result_records=sorted(set(result_records).intersection(records)) if deployed is True and evidence else []
        basis.append({'supporting_faces_at_time':supporting_faces})
    elif complete and any(_equivalent(graph,component,target) for target in required[placement['locus']]):
        scope,records=_transfer(graph,core,component,placement['locus'],prior_results,item['maneuver'])
        if deployed is True and evidence and placement['structurally_breaks']:
            result_records=list(records)
    if scope is None:
        q.append(qualification('placement-transfer-grounding-unestablished','4.7.2;4.7.3',
            'Required component membership or observable grounding does not establish this placement scope.'))
    elif not result_records:
        q.append(qualification('placement-result-transfer-unestablished','4.7.1',
            'Potential membership scope is known, but deployment, held-result evidence or assured time-matched detection is missing.'))
    supports=set(graph.objects(core,M['core.support'])) if core is not None else set()
    support=(core_support_basis['value'] if core_support_basis is not None else
             next(iter(supports)).toPython() if len(supports)==1 and not any(
                 row.get('code')=='core-support-computation-unselected' for row in core_qualifications) else None)
    no_demonstrated_transfer=support==1
    if no_demonstrated_transfer:
        q.append(qualification('support-one-transfer-not-demonstrated','4.4.5.3;4.7.1',
            'The stated core has support one; structural membership reach does not demonstrate transfer across distinct records.'))
    return {'core':str(core) if core is not None else None,'scope':scope,'records':records,
        'result_records':result_records,'status':'established' if result_records else 'potential' if scope else 'unresolved',
        'context_time':item['at_time'],'posture':item['posture'],'evidence':copy.deepcopy(evidence),
        'result_basis':'asserted-placement-evidence-and-deployment; detect also requires assured health at the stated time',
        'grounding_basis':basis,'core_support':support,'core_support_basis':copy.deepcopy(core_support_basis),
        'no_transfer_demonstrated':no_demonstrated_transfer,
        'qualifications':q,'source_clauses':['4.7.1','4.7.2','4.7.3']}


def _profile(graph, item, core, required, complete, prior_results, *, core_subject=False, structural_grounding=False):
    cells, candidates, q = [], [], []
    core_predicates = {'precondition': M['core.requires_state'], 'mechanism': M['core.composes'], 'effect': M['core.requires_effect']}
    for function in ('prevent', 'detect', 'respond'):
        for locus, suffix in LOCI.items():
            available = bool(required[locus]) and (function == 'prevent' or (function == 'respond' and locus == 'effect'))
            cell = str(F['cell.' + function + '.' + suffix])
            rows = []
            if available:
                for component in sorted(required[locus], key=str):
                    reach, values, reach_q = _reach(graph, component)
                    if locus == 'mechanism':
                        reach_q = [qualification('primitive-intervention-reach-unmodeled', '10.5.1',
                            'A required primitive admits prevention; no StateVariable defeating-value contract was supplied for its intervention reach.')]
                    q.extend(reach_q)
                    scope,scope_records = _transfer(graph,core,component,locus,prior_results,item['maneuver'])
                    row = {'cell': cell, 'component': str(component), 'locus': locus,
                           'reachable': reach, 'defeating_values': values, 'transfer': scope,
                           'core': None if core is None else str(core), 'transfer_records':scope_records,
                           'qualifications': reach_q}
                    rows.append(row); candidates.append(row)
            cells.append({'cell': cell, 'available': available if complete else None, 'candidates': rows})
    surface = sorted({str(observable) for primitive in required['mechanism']
                      for observable in graph.objects(primitive, M['primitive.manifests_as'])})
    grounding = [{key: r.get(key) for key in ('grounding','observables','component','component_position','role','core')}
                 for r in prior_results if r.get('kind') == 'grounding_evidence' and r.get('record') == item['maneuver']
                 and (core is None or r.get('core') == str(core))]
    if core_subject or structural_grounding:
        # A core has only invariant components. Manifestation plus the computed
        # core edge supports this type-level grounding; it makes no statement
        # about a face or current collection. No synthetic Grounding is seeded.
        if core_subject:
            grounding = []
        for primitive in sorted(required['mechanism'], key=str):
            basis, role = [], None
            if (core, M['core.composes'], primitive) in graph:
                role = 'spanning'
                basis.append([str(core), str(M['core.composes']), str(primitive)])
            elif not core_subject:
                for variation in sorted(set(graph.subjects(M['variation.element'], primitive)), key=str):
                    if ((variation, M['variation.core'], core) in graph and
                            (variation, M['variation.record'], iri(item['maneuver'])) in graph):
                        role = 'discriminating'
                        basis.extend([[str(variation), str(predicate), str(value)] for predicate, value in (
                            (M['variation.core'], core), (M['variation.record'], iri(item['maneuver'])),
                            (M['variation.element'], primitive))])
            for observable in sorted(set(graph.objects(primitive, M['primitive.manifests_as'])), key=str):
                grounding.append({'grounding': None, 'observables': [str(observable)],
                    'component': str(primitive), 'component_position': 'mechanism',
                    'role': role, 'core': str(core), 'basis': basis + [
                        [str(primitive), str(M['primitive.manifests_as']), str(observable)]]})
    profile = {'subject': item['maneuver'], 'core': None if core is None else str(core),
               'required_sets_complete': complete, 'cells': cells,
               'observable_surface': surface, 'groundings': grounding, 'qualifications': q}
    profile['id'] = str(identifier('design-profile', profile))
    return profile


def _emit_profile(derived, profile, run):
    """Materialize the shared profile vocabulary for either legal subject sort."""
    profile_id = iri(profile['id'])
    fact(derived, profile_id, F.DesignProfile, run)
    derived.add((profile_id, F['profile.subject'], iri(profile['subject'])))
    for cell in profile['cells']:
        if cell['available']:
            derived.add((profile_id, F['profile.placement_availability'], iri(cell['cell'])))
    for observable in profile['observable_surface']:
        derived.add((profile_id, F['profile.observable_surface'], iri(observable)))
    for candidate in [c for row in profile['cells'] for c in row['candidates']]:
        if candidate['transfer']:
            derived.add((profile_id, F['profile.transfer_reach'], C['scope.level.' + candidate['transfer'].replace('-','_')]))
    reaches = [c['reachable'] for row in profile['cells'] for c in row['candidates']]
    if reaches and all(value is not None for value in reaches):
        derived.add((profile_id, F['profile.reach'], Literal(any(reaches), datatype=XSD.boolean)))


def _design_profile(graph, derived, binding, context, evaluation_time, prior_results):
    item = binding['input']
    core, q = resolve_core(item, prior_results)
    selected = [r for r in prior_results if r.get('input_id') == item['core_computation']]
    profile = None
    if core is not None:
        if (core, RDF.type, M.Core) not in graph:
            raise ValueError('design profile core must be produced before profiling')
        if item['subject_kind'] == 'core':
            required = {position: set(graph.objects(core, M[predicate])) for position, predicate in (
                ('precondition', 'core.requires_state'), ('mechanism', 'core.composes'), ('effect', 'core.requires_effect'))}
            complete = len(selected) == 1 and all(selected[0].get('computed_components', {}).get(k) for k in ('P', 'm', 'Q'))
            subject = str(core)
        else:
            subject = item['record']
            if (iri(subject), RDF.type, M.Record) not in graph:
                raise ValueError('record design profile requires a typed Record')
            required, complete = _required_sets({'maneuver': subject, 'core_computation': item['core_computation']}, prior_results)
        if complete:
            profile = _profile(graph, {'maneuver': subject}, core, required, complete,
                               prior_results, core_subject=item['subject_kind'] == 'core', structural_grounding=True)
            q.extend(profile['qualifications'])
            _emit_profile(derived, profile, derivation(derived, item, context, evaluation_time))
        else:
            q.append(qualification('profile-required-set-unestablished', '10.5;10.5.1',
                'A profile requires computed components; missing required sets are not treated as empty.'))
    return envelope(binding, context, evaluation_time, subject_kind=item['subject_kind'],
        subject=profile['subject'] if profile else None, core=str(core) if core is not None else None,
        profile=profile, status='computed' if profile else 'unresolved', qualifications=q,
        source_clauses=['7.1.1','7.2.1','9.2','10.5','10.5.1'])


def _placements(graph, item):
    rows = copy.deepcopy(item.get('placements', []))
    explicitly_bound = {p['action'] for p in rows}
    for action in sorted(set(graph.subjects(RDF.type, F.Maneuver)), key=str):
        if str(action) in explicitly_bound:
            continue
        for predicate, function, locus in ((F['maneuver.invalidates_condition'],'prevent','precondition'),
                                           (F['maneuver.evicts_condition'],'respond','effect')):
            for component in graph.objects(action, predicate):
                rows.append({'action': str(action), 'function': function, 'locus': locus,
                             'component': str(component), 'evidence': ['rdf-structural-placement'],
                             'mode': 'containment' if (action, RDF.type, F['placement.Containment']) in graph else None})
        for face in graph.objects(action, F['maneuver.observes_face']):
            # A detect edge does not by itself name locus. Preserve the explicit
            # declaration only when it is one unambiguous locus, never default m.
            loci = list(graph.objects(action, F['placement.locus']))
            if len(loci) == 1:
                reverse = {F['locus.' + suffix]: locus for locus, suffix in LOCI.items()}
                if loci[0] in reverse:
                    rows.append({'action': str(action), 'function':'detect', 'locus':reverse[loci[0]],
                                 'component':str(face), 'evidence':['rdf-observes-face']})
    return rows


def _single(graph, subject, predicate):
    values = list(graph.objects(subject, predicate))
    return values[0] if len(values) == 1 else None


def _face_assessment(graph, face, health, groundings, at_time):
    from .grounding import grounding_usable_for_face
    q = copy.deepcopy(health.get('qualifications', []))
    health_value = health.get('health')
    validation = _single(graph, face, D['face.validation_status'])
    validation_date = _single(graph, face, D['face.validation_date'])
    validation_test = _single(graph, face, D['face.validation_test'])
    falsifiable = _single(graph, face, D['face.falsifiable'])
    method = _single(graph, face, D['face.falsification_method'])
    validation_proved = (validation == D['validation.status.validated'] and validation_test is not None
                         and validation_date is not None and str(validation_date) <= at_time[:10])
    if validation == D['validation.status.failed']:
        health_value = 'blind'
    assurance = (True if validation_proved and falsifiable is not None and bool(falsifiable.toPython()) and method is not None
                 else False if validation in (D['validation.status.failed'], D['validation.status.never_tested'])
                 or (falsifiable is not None and not bool(falsifiable.toPython())) else None)
    if assurance is None:
        q.append(qualification('assurance-unestablished', '8.7;8.8', 'Falsifiability, method, validation test and date must establish assurance.'))
    selective = _single(graph, face, D['face.selectivity'])
    if selective in (D['selectivity.status.selective'], D['selectivity.status.nonselective']):
        if _single(graph, face, D['face.selectivity_test']) is None or _single(graph, face, D['face.selectivity_population']) is None:
            selectivity = None
        else:
            selectivity = str(selective).removeprefix(str(D['selectivity.status.']))
    else:
        selectivity = 'untested' if selective == D['selectivity.status.untested'] else None
    conditions = []
    for condition in sorted(set(graph.objects(face, D['face.requires_condition'])), key=str):
        observable_results = []
        for observable in sorted(set(graph.objects(condition, D['condition.keyed_on'])), key=str):
            alternatives = [g for g in groundings if str(observable) in g.get('observables', [])
                and g.get('role') in ROLE_ORDER and grounding_usable_for_face(
                    graph,face,g,condition_results=health.get('condition_results',[]))]
            strongest = max(alternatives, key=lambda g: ROLE_ORDER.index(g['role'])) if alternatives else None
            observable_results.append(strongest)
        weakest = min(observable_results, key=lambda g: ROLE_ORDER.index(g['role'])) if observable_results and all(observable_results) else None
        conditions.append(weakest)
    grounding = min(conditions, key=lambda g: ROLE_ORDER.index(g['role'])) if conditions and all(conditions) else None
    if grounding is None:
        q.append(qualification('face-grounding-unestablished', '7.2.1;8.5;8.6', 'Every conjunctive face condition needs usable named grounding.'))
    else:
        q.extend(copy.deepcopy(grounding.get('qualifications', [])))
    return {'face':str(face), 'health':health_value, 'surviving':health_value not in (None,'blind'),
            'grounding':copy.deepcopy(grounding), 'assurance':assurance, 'selectivity':selectivity,
            'sources':copy.deepcopy(health.get('sources', [])),
            'absence_evidence_eligible':health.get('absence_evidence_eligible', False),
            'qualifications':q}


def produce(graph, bindings, *, context, evaluation_time, prior_results=()):
    derived, results, all_q = Graph(), [], []
    for binding in bindings:
        item = binding['input']; validate_input(item)
        if item['kind'] == 'design_profile':
            result = _design_profile(graph, derived, binding, context, evaluation_time, prior_results)
            results.append(result); all_q.extend(result['qualifications'])
            continue
        maneuver, posture = iri(item['maneuver']), iri(item['posture'])
        if (posture, RDF.type, F.DeploymentPosture) not in graph:
            raise ValueError('coverage posture must be a typed DeploymentPosture')
        q = []
        modeled = (maneuver, RDF.type, M.Record) in graph
        if not modeled:
            q.append(qualification('unmodeled-maneuver', '10.4', 'No maneuver record supports this evaluation.'))
        core, core_q, core_support_basis = (resolve_core(item, prior_results, with_support=True)
            if ('core' in item or 'core_computation' in item) else (None, [], None))
        q.extend(core_q)
        required, complete = _required_sets(item, prior_results)
        if not complete:
            q.append(qualification('required-set-unestablished', '4.4.3.1;10.5.1', 'No complete required-set computation supports structural break/profile claims.'))
        profile = _profile(graph, item, core, required, complete, prior_results)
        q.extend(profile['qualifications'])
        run = derivation(derived, item, context, evaluation_time)
        if modeled:
            _emit_profile(derived, profile, run)
        disabled = set(map(iri, item.get('disabled_actions', [])))
        deployed = set(graph.objects(posture, F['posture.deploys'])) - disabled
        placements = _placements(graph, item)
        # Conservatively retain every known defender action: an action without
        # a modeled placement is not evidence that it is absent from posture.
        candidates = set(graph.subjects(RDF.type, F.Maneuver)) | {iri(row['action']) for row in placements} | deployed
        posture_completeness = _posture_completeness(graph, posture, candidates)
        claimed_actions = set(map(iri, posture_completeness['members']))
        if not posture_completeness['closed']:
            q.append(qualification('posture-deployment-unmodeled', '4.3.3;9.5;10.4',
                'No supported deployment-completeness claim covers every evaluated defender action. Missing deployment remains unknown.',
                unclaimed_actions=posture_completeness['unclaimed_actions']))
        defense_by_action = {}
        for placement in placements:
            action = iri(placement['action']); function = placement['function']; locus = placement['locus']
            if (action, RDF.type, F.Maneuver) not in graph:
                raise ValueError('placement action must be a typed DefenderManeuver')
            cell = F['cell.' + function + '.' + LOCI[locus]]
            component = _placement_component(graph,iri(placement['component']))
            deployment = True if action in deployed else False if action in claimed_actions or action in disabled else None
            structurally_breaks = (complete and any(_equivalent(graph,component,target) for target in required[locus]) and
                (function == 'prevent' or (function == 'respond' and locus == 'effect' and placement.get('mode') != 'containment')))
            if function == 'respond' and (action, RDF.type, F['placement.Containment']) in graph:
                structurally_breaks = False
            if placement.get('mode')=='containment' or (action,RDF.type,F['placement.Containment']) in graph:
                q.append(qualification('containment-effects-require-state-evidence','9.4.1;6.2',
                    'Containment leaves the postcondition standing. Changed continuations require explicit lifecycle withdrawal/write evidence; the placement declaration alone does not rewrite state.'))
            if structurally_breaks and not next(c['available'] for c in profile['cells'] if c['cell'] == str(cell)):
                raise ValueError('deployed break exceeds independently computed design profile (10.5.2)')
            structural_candidate = structurally_breaks
            matching_candidates = [candidate for row in profile['cells'] if row['cell']==str(cell)
                for candidate in row['candidates'] if _equivalent(graph,component,iri(candidate['component']))]
            unreachable = bool(matching_candidates) and all(c['reachable'] is False for c in matching_candidates)
            reach_conflict = structural_candidate and unreachable and deployment is True
            if unreachable:
                # The placement and declared range remain source premises. A
                # known conflict cannot establish a deployed result or transfer.
                structurally_breaks = None if reach_conflict else False
            if reach_conflict:
                q.append(qualification('placement-reach-conflict','10.5.1;10.5.2',
                    'The deployed placement claims a break while its declared reachable values cannot defeat the required component. Both premises are retained; break and result transfer are withheld.',
                    action=str(action),component=str(component),cell=str(cell),
                    candidates=copy.deepcopy(matching_candidates),placement_evidence=copy.deepcopy(placement['evidence'])))
            derived.add((action, F['placement.occupies_cell'], cell))
            occupancy=identifier('placement-occupancy',item['id'],context,evaluation_time,str(core) if core else None,placement)
            fact(derived,occupancy,RDF.Statement,run)
            derived.add((occupancy,RDF.subject,action))
            derived.add((occupancy,RDF.predicate,F['placement.occupies_cell']))
            derived.add((occupancy,RDF.object,cell))
            if structurally_breaks is not None:
                derived.add((occupancy,F['cell.breaks'],Literal(structurally_breaks,datatype=XSD.boolean)))
            if structurally_breaks:
                derived.add((action, F['maneuver.breaks_maneuver'], maneuver))
            defense = defense_by_action.setdefault(str(action), {'action':str(action), 'deployed': deployment,
                'cells':[], 'placements':[], 'breaking_cells':[]})
            if str(cell) not in defense['cells']:
                defense['cells'].append(str(cell))
            defense['placements'].append({**placement, 'occupancy':str(occupancy),
                'structural_candidate':structural_candidate,'structurally_breaks':structurally_breaks,
                'reach_conflict':reach_conflict})
            if structurally_breaks:
                defense['breaking_cells'].append(str(cell))
        defenses = [defense_by_action[k] for k in sorted(defense_by_action)]
        break_value = any(d['deployed'] and d['breaking_cells'] for d in defenses)
        unmodeled_cells = sorted(CELLS - set(item['modeled_cells']))
        if not break_value and (unmodeled_cells or not complete or not modeled or not posture_completeness['closed']):
            break_value = None
        if not break_value and any(p['reach_conflict'] for d in defenses for p in d['placements']):
            break_value = None
        if unmodeled_cells:
            q.append(qualification('unmodeled-defensive-cells', '9.5;10.4', 'Unmodeled cells are not empty or covered.', cells=unmodeled_cells))
        face_nodes = {face for action in deployed for face in graph.objects(action, F['maneuver.observes_face'])
                      if (face, D['face.watches_maneuver'], maneuver) in graph}
        groundings = [r for r in prior_results if r.get('kind') == 'grounding_evidence' and r.get('record') == item['maneuver']
                      and (core is None or r.get('core') == str(core))]
        face_results = []
        for face in sorted(face_nodes, key=str):
            readings = [row for r in prior_results if r.get('kind') == 'health_evaluation'
                        and timestamp(r['at_time']) == timestamp(item['at_time'])
                        for row in r['faces'] if row['face'] == str(face)]
            health = readings[0] if len(readings) == 1 else {'health':None, 'qualifications':[
                qualification('health-at-time-unestablished','8.2.4','No unique health reading at the requested time supports this face.')]}
            face_results.append(_face_assessment(graph, face, health, groundings, item['at_time']))
        surviving = [f for f in face_results if f['surviving']]
        health_values = {f['health'] for f in face_results}
        if 'live' in health_values:
            liveness = 'live'
        elif len(health_values) == 1:
            liveness = next(iter(health_values))
        else:
            surviving_values = health_values - {None, 'blind'}
            liveness = next(iter(surviving_values)) if len(surviving_values) == 1 and None not in health_values else None
        if liveness is None:
            q.append(qualification('liveness-unresolved','10.1;10.4',
                'Missing health or incomparable degraded/uncertain alternatives cannot be collapsed into an invented health order.',
                observed=sorted(v for v in health_values if v is not None)))
        grounded = [f for f in surviving if f['grounding'] is not None]
        selected_grounding = max(grounded,key=lambda f:ROLE_ORDER.index(f['grounding']['role']))['grounding'] if grounded else None
        assurance_values = [f['assurance'] for f in surviving]
        assurance = True if True in assurance_values else False if assurance_values and all(v is False for v in assurance_values) else None
        selection_values = {f['selectivity'] for f in surviving}
        selectivity = 'selective' if 'selective' in selection_values else 'nonselective' if selection_values == {'nonselective'} else 'untested' if selection_values and None not in selection_values else None
        dimensions = {'break':break_value, 'liveness':liveness, 'grounding':copy.deepcopy(selected_grounding),
                      'assurance':assurance, 'selectivity':selectivity}
        if not modeled:
            dimensions = {k:None for k in dimensions}
        for face in face_results:
            q.extend(face['qualifications'])
        for defense in defenses:
            for placement in defense['placements']:
                transfer=_placement_transfer(graph,item,core,placement,required,complete,
                                             prior_results,face_results,defense['deployed'],
                                             core_support_basis,core_q)
                placement['transfer']=transfer;q.extend(transfer['qualifications'])
                if transfer['scope'] is not None:
                    subject=iri(placement['occupancy'])
                    derived.add((subject,RDFS.seeAlso,core))
                    derived.add((subject,C.at_evaluation_context,evaluation(derived,item['at_time'])))
                    derived.add((subject,M['transfer.scope'],C['scope.level.'+transfer['scope'].replace('-','_')]))
                    for target in transfer['result_records']:
                        derived.add((subject,M['transfer.result_to'],iri(target)))
        for name, value in dimensions.items():
            if value is None:
                q.append(qualification('coverage-dimension-undetermined','10.1;10.4', 'The required dimension remains unknown and is escalated.', dimension=name))
        reachable = [c['reachable'] for row in profile['cells'] for c in row['candidates']]
        placement_state = 'placement-deployed' if break_value else 'placement-unplaced' if break_value is False and any(v is True for v in reachable) else 'no-placement-available' if complete and all(v is False for v in reachable) else 'undetermined'
        record = identifier('coverage', item, context, evaluation_time)
        rdf_record = None
        # Closed RDF ranges have no unknown member. Retain all five JSON slots
        # and escalation rather than minting a false status or malformed Record.
        if modeled and all(value is not None for value in dimensions.values()):
            rdf_record = str(record); fact(derived, record, V.Record, run)
            ec = evaluation(derived, item['at_time'])
            for predicate, value in ((V['record.maneuver'],maneuver),(V['record.posture'],posture),
                    (V['record.snapshot_time'],ec),(V['record.break'],Literal(break_value,datatype=XSD.boolean)),
                    (V['record.liveness'],D['health.'+liveness]),(V['record.grounding'],iri(selected_grounding['grounding'])),
                    (V['record.assurance'],Literal(assurance,datatype=XSD.boolean)),
                    (V['record.selectivity'],D['selectivity.status.'+selectivity])):
                derived.add((record,predicate,value))
        escalations = [x for x in q if x['code'] in ('coverage-dimension-undetermined','unmodeled-defensive-cells','unmodeled-maneuver','required-set-unestablished','posture-deployment-unmodeled')]
        result = envelope(binding,context,evaluation_time, maneuver=item['maneuver'],posture=item['posture'],
            at_time=item['at_time'],rdf_record=rdf_record,dimensions=dimensions,faces=face_results,
            defenses=defenses,profile=profile,placement_state=placement_state,posture_completeness=posture_completeness,
            unmodeled_cells=unmodeled_cells,escalations=escalations,qualifications=q,
            source_clauses=['4.7.1','4.7.2','4.7.3','7.2.1','7.2.3','8.6','8.7','8.8','8.9','9.2','9.3','9.4','9.5','10.1','10.1.3','10.2','10.4','10.5','10.5.1','10.5.2','10.5.3'])
        if item.get('projection') == 'reference':
            # The same Core can have several population-scoped support values.
            # A valid grounding role can be reused at that Core identity, but
            # its originating population must not replace the coverage request's
            # selected population merely because it was the first alternative.
            support_unselected = any(row.get('code') == 'core-support-computation-unselected' for row in core_q)
            face_limb = any(f['assurance'] is True and f['selectivity']=='selective' and f['grounding'] is not None
                and (f['grounding']['role']=='spanning' or (f['grounding']['role']=='discriminating'
                    and (core_support_basis['value'] if core_support_basis is not None else
                         None if support_unselected else f['grounding'].get('core_support')) == 1)) for f in surviving)
            covered = all(v is not None for v in dimensions.values()) and (break_value is True or face_limb)
            result['verdict'] = {'projection':'reference','source_clause':'10.1.3',
                'rule':'All five dimensions known, and either a deployed structural break or one surviving assured/selective face with spanning or support-one discriminating grounding.',
                'value':'covered' if covered else 'not-covered',
                'core_support_basis':copy.deepcopy(core_support_basis),
                'losses':['five dimensions collapsed to one bit','distinct gap and support qualifications omitted by the bit; retained in the record']}
        results.append(result); all_q.extend(q)
    return {'derived':derived,'results':results,'qualifications':all_q}
