"""Bounded sequential reconstruction, MC-SPEC §§11.1–11.4.

The integration carrier declares a finite library, role bindings, depth and a
frame scope. The latter is an assumption, not a universal MC frame law (§6.3).
Hypothetical state identities never enter the world RDF graph. Five scoring
quantities are explicit caller inputs: the source does not define their domain
measurement or occurrence aggregation. Ranking cannot remove a candidate.
Evidence classifications and explicit sequence-scoped reliance separately
produce §7.4 warnings. Numeric score inputs never establish a high/low cutoff.
"""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import product

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD

from .admission import instance_identity_map, validation_graph
from .lifecycle import available, normalize_role_bindings, satisfies
from .producer_support import (C, P, envelope, fact, fields, identifier, iri, iris,
                               qualification, timestamp)
from .required_sets import read_pattern, reachable

S = Namespace('https://maneuvercalculus.org/ontology/state/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
R = Namespace('https://maneuvercalculus.org/ontology/reconstruction/')
E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
D = Namespace('https://maneuvercalculus.org/ontology/detection/')
W = Namespace('https://maneuvercalculus.org/ontology/world/')
QUANTITIES = frozenset(('adversary_cost', 'prior_likelihood', 'parsimony',
                        'observation_consistency', 'fabricability'))
GATE_FIELDS = frozenset(('observable', 'face', 'grounding_computation', 'health_evaluation', 'at_time'))
CLAUSES = ['3.2.1', '3.3', '3.4', '3.4.1.1', '6.3', '7.4', '11.1',
           '11.1.1', '11.1.2', '11.2', '11.2.1', '11.2.2', '11.3', '11.4']


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError('score quantities and weights must be finite decimal numbers')
    try: result = Decimal(str(value))
    except InvalidOperation as exc: raise ValueError('invalid score number') from exc
    if not result.is_finite(): raise ValueError('score numbers must be finite')
    return result


def _observation(row, diagnostic=False):
    required = {'id', 'pattern'} if diagnostic else {'id', 'kind', 'pattern'}
    fields(row, required, GATE_FIELDS | {'step'})
    for key in ('id', 'pattern'): iri(row[key])
    if not diagnostic and row['kind'] not in ('present', 'absent', 'pinned'):
        raise ValueError('hard observation kind must be present, absent or pinned')
    if not diagnostic and row['kind'] == 'pinned' and 'step' not in row:
        raise ValueError('pinned observations require an explicit trajectory step')
    if 'step' in row and (type(row['step']) is not int or row['step'] < 0):
        raise ValueError('observation step must be a nonnegative integer')
    for key in GATE_FIELDS & set(row):
        timestamp(row[key]) if key == 'at_time' else iri(row[key])


def validate_input(item):
    fields(item, {'kind', 'id', 'library_scope', 'library_revision', 'depth_bound',
        'start_facts', 'required_end', 'role_bindings', 'frame_scope',
        'hard_observations', 'score_weights', 'score_features'},
        {'diagnostic_candidates', 'evidence_assessments', 'evidence_reliance'})
    if item['kind'] != 'reconstruction': raise ValueError('invalid reconstruction kind')
    for key in ('id', 'library_scope', 'frame_scope'): iri(item[key])
    if not isinstance(item['library_revision'], str) or not item['library_revision'].strip():
        raise ValueError('reconstruction requires an explicit library revision')
    if type(item['depth_bound']) is not int or item['depth_bound'] < 0:
        raise ValueError('depth_bound must be a nonnegative integer')
    for key in ('start_facts', 'required_end'): iris(item[key], key)
    if not isinstance(item['role_bindings'], dict): raise ValueError('role_bindings must be an object')
    for role, entity in item['role_bindings'].items(): iri(role); iri(entity)
    fields(item['score_weights'], QUANTITIES)
    for value in item['score_weights'].values(): _number(value)
    for key in ('score_features', 'hard_observations', 'diagnostic_candidates'):
        if not isinstance(item.get(key, []), list): raise ValueError(key + ' must be a list')
    seen = set()
    for row in item['score_features']:
        fields(row, {'sequence', 'features'}); fields(row['features'], QUANTITIES)
        if not isinstance(row['sequence'], list): raise ValueError('score sequence must be a list')
        for record in row['sequence']: iri(record)
        sequence = tuple(row['sequence'])
        if sequence in seen: raise ValueError('duplicate score feature sequence')
        seen.add(sequence)
        for value in row['features'].values(): _number(value)
        if _number(row['features']['parsimony']) != len(sequence):
            raise ValueError('parsimony must equal the number of posited steps')
    ids = set()
    for key in ('hard_observations', 'diagnostic_candidates'):
        for row in item.get(key, []):
            _observation(row, key == 'diagnostic_candidates')
            if row['id'] in ids: raise ValueError('duplicate reconstruction observation ID')
            ids.add(row['id'])
    for key in ('evidence_assessments', 'evidence_reliance'):
        if not isinstance(item.get(key, []), list): raise ValueError(key + ' must be a list')
    for row in item.get('evidence_assessments', []):
        fields(row, {'evidence', 'observable', 'classification_source', 'fabricability', 'robustness'})
        for key in ('evidence', 'observable', 'classification_source'): iri(row[key])
        if row['fabricability'] not in ('high', 'not-high', 'unknown'):
            raise ValueError('fabricability classification must be high, not-high, or unknown')
        if row['robustness'] not in ('low', 'not-low', 'unknown'):
            raise ValueError('robustness classification must be low, not-low, or unknown')
    for row in item.get('evidence_reliance', []):
        fields(row, {'sequence', 'evidence', 'complete'})
        if not isinstance(row['sequence'], list): raise ValueError('evidence reliance sequence must be a list')
        for record in row['sequence']: iri(record)
        iris(row['evidence'], 'relied evidence')
        if type(row['complete']) is not bool: raise ValueError('evidence scope completeness must be explicit')


def _evidence_inputs(graph, item, identify, candidates):
    """Validate supplied assessments and source-sequence support declarations.

    No ordinal mapping, numeric threshold or evidence-to-chain relation is
    guessed. Sequence membership is checked before hard-fact elimination.
    """
    assessments, reliance = {}, {}
    def evidence(value):
        node = identify(value)
        if (node, RDF.type, E.Item) not in graph:
            raise ValueError('risk evidence and classification sources must be typed Evidence Items')
        return str(node)
    for row in item.get('evidence_assessments', []):
        key = evidence(row['evidence'])
        if key in assessments: raise ValueError('duplicate risk assessment for one evidence identity')
        observable = identify(row['observable'])
        if (observable, RDF.type, E.Observable) not in graph:
            raise ValueError('risk assessment must name a typed Observable')
        assessments[key] = dict(row, evidence=key, observable=str(observable),
                                classification_source=evidence(row['classification_source']))
    sequences = {tuple(map(str, sequence)) for sequence, _ in candidates}
    for row in item.get('evidence_reliance', []):
        sequence = tuple(str(identify(record)) for record in row['sequence'])
        if sequence not in sequences:
            raise ValueError('evidence reliance must bind an actually enumerated candidate sequence')
        if sequence in reliance: raise ValueError('duplicate evidence reliance for one source sequence')
        names = [evidence(name) for name in row['evidence']]
        if len(set(names)) != len(names): raise ValueError('duplicate relied evidence identity')
        reliance[sequence] = {'evidence': sorted(names), 'complete': row['complete']}
    return assessments, reliance


def _chain_risk(sequence, assessments, reliance, source_event):
    """§7.4 is an OR warning over the chain's explicitly relied-on evidence."""
    scope = reliance.get(tuple(map(str, sequence)))
    flags, qualifications, used = [], [], []
    if scope is None or not scope['complete']:
        qualifications.append(qualification('evidence-reliance-scope-unreported' if scope is None else
            'evidence-reliance-scope-incomplete', '7.4',
            'Missing or incomplete evidence reliance cannot establish absence of chain risk.'))
    for name in scope['evidence'] if scope else []:
        assessment = assessments.get(name)
        if assessment is None:
            qualifications.append(qualification('evidence-risk-assessment-unreported', '7.4',
                'Relied-on evidence has no supplied classification; no ordinal or numeric cutoff is inferred.', evidence=name))
            used.append({'evidence': name, 'fabricability': 'unknown', 'robustness': 'unknown',
                         'classification_source': None})
            continue
        used.append(dict(assessment))
        for axis, adverse, code in (('fabricability', 'high', 'high-fabricability'),
                                     ('robustness', 'low', 'low-robustness')):
            if assessment[axis] == adverse:
                flags.append({'code': code, 'source_clause': '7.4', 'evidence': name,
                    'observable': assessment['observable'], 'classification_source': assessment['classification_source'],
                    'classification': adverse, 'source_events': [source_event]})
            elif assessment[axis] == 'unknown':
                qualifications.append(qualification('evidence-risk-classification-unknown', '7.4',
                    'The supplied classification leaves this independent risk axis unknown.', evidence=name, axis=axis))
    return {'status': 'flagged' if flags else 'unknown' if qualifications else 'not-flagged-under-declared-scope',
        'flags': flags, 'qualifications': qualifications, 'assessments': used,
        'relied_evidence': scope['evidence'] if scope else [],
        'evidence_scope_complete': scope['complete'] if scope else None,
        'source_sequence': list(map(str, sequence)), 'source_events': [source_event], 'source_clause': '7.4',
        'basis': 'Explicit source-attributed classifications and sequence-scoped evidence reliance; no implicit thresholds or blanket trust verdict.'}


def _one(graph, subject, predicate):
    values = set(graph.objects(subject, predicate))
    if len(values) != 1:
        raise ValueError('reconstruction requires exactly one ' + str(predicate) + ' on ' + str(subject))
    return next(iter(values))


def _scope(graph, node, kind):
    if (node, RDF.type, C.Scope) not in graph:
        raise ValueError('reconstruction scope must be a typed Scope')
    if list(graph.objects(node, C['scope.membership_comprehension'])):
        raise ValueError('reconstruction requires explicit enumerated scope members')
    members = set(graph.objects(node, C['scope.member']))
    if kind == M.Record and not members and node not in getattr(graph, '_explicit_empty_scopes', set()):
        raise ValueError('empty reconstruction library requires an explicit empty enumeration carrier')
    if any((member, RDF.type, kind) not in graph for member in members):
        raise ValueError('reconstruction scope has an incorrectly typed member')
    return members


def _patterns(graph, record, which):
    return sorted({_one(graph, clause, S['clause.pattern'])
                   for clause in graph.objects(record, M['record.' + which + '_clause'])}, key=str)


def _matches(graph, value, spec):
    operator = URIRef(spec['operator'])
    relation = {S['operator.dominates']: S['order.dominates'],
                S['operator.subsumes']: S['order.subsumes']}.get(operator)
    if operator not in (S['operator.equals'], S['operator.dominates'], S['operator.subsumes']):
        raise ValueError('reconstruction has no supplied semantics for this pattern operator')
    held = reachable(graph, value, relation) if relation else {value}
    return bool(held & {URIRef(v) for v in spec['values']})


def _coordinate(spec, roles):
    entities = {roles[r] for r in spec['roles'] if r in roles}
    if len(entities) != 1 or any(r not in roles for r in spec['roles']):
        raise ValueError('each unary pattern requires explicit roles bound to one entity')
    return (next(iter(entities)), spec['variable'])


def _state_rows(graph, facts):
    return sorted(({'fact': str(f), 'entity': str(_one(graph, f, S['condition.entity'])),
        'variable': str(_one(graph, f, S['condition.variable'])),
        'value': str(_one(graph, f, S['condition.value']))} for f in facts),
        key=lambda row: (row['entity'], row['variable'], row['value'], row['fact']))


def _gate(graph, row, prior, context, evaluation_time):
    """Only produced, time-matched health and grounding enable absent evidence."""
    if not GATE_FIELDS <= set(row): return None
    grounding = [r for r in prior if r.get('input_id') == row['grounding_computation']
                 and r.get('kind') == 'grounding_evidence' and r.get('context') == context
                 and r.get('evaluation_time') == evaluation_time]
    health = [r for r in prior if r.get('input_id') == row['health_evaluation']
              and r.get('kind') == 'health_evaluation' and r.get('context') == context
              and r.get('evaluation_time') == evaluation_time
              and timestamp(r['at_time']) == timestamp(row['at_time'])]
    if len(grounding) != 1 or len(health) != 1: return None
    grounding = grounding[0]
    faces = [f for f in health[0]['faces'] if f['face'] == row['face']]
    if len(faces) != 1 or not faces[0]['absence_evidence_eligible']: return None
    gf, hf, observable, face = iri(grounding['grounding']), iri(faces[0]['health_fact']), iri(row['observable']), iri(row['face'])
    if not ((gf, RDF.type, E.Grounding) in graph and (gf, P.kind, P['kind.derived']) in graph
            and (hf, RDF.type, D.HealthFact) in graph and (hf, P.kind, P['kind.derived']) in graph
            and (gf, E['grounding.observable'], observable) in graph
            and (hf, D['health_fact.face'], face) in graph): return None
    if not any((condition, D['condition.keyed_on'], observable) in graph
               for condition in graph.objects(face, D['face.requires_condition'])): return None
    from .grounding import grounding_usable_for_face
    usable_grounding = dict(grounding)
    usable_grounding.setdefault('observables', sorted(map(str,graph.objects(gf,E['grounding.observable']))))
    if not grounding_usable_for_face(graph,face,usable_grounding,
                                    condition_results=faces[0].get('condition_results',[])): return None
    if grounding.get('role') not in ('spanning', 'discriminating'): return None
    return grounding


def _expected(graph, sequence, grounding):
    if grounding is None: return False
    core = iri(grounding['core']) if grounding.get('core') else None
    if core is None: return False
    if grounding['role'] == 'spanning':
        return any((record, M['record.aligns_to_core'], core) in graph for record in sequence)
    component = iri(grounding.get('resolved_component', grounding['component']))
    return any((variation, M['variation.core'], core) in graph
               and (variation, M['variation.record'], record) in graph
               for variation in graph.subjects(M['variation.element'], component) for record in sequence)


def produce(graph, bindings, *, context, evaluation_time, prior_results=()):
    derived, results, all_q = Graph(), [], []
    identity = instance_identity_map(graph)
    node = lambda value: identity.get(iri(value), iri(value))
    source = validation_graph(graph)
    source._precondition_completeness=getattr(graph,'_precondition_completeness',{})
    # The historical start facts are explicit, but their active interval and
    # consumption must still respect the same production lifecycle boundary.
    lifecycles = [{'input': r['input'], 'source_event': r['source_events'][0]}
                  for r in prior_results if r.get('kind') == 'state_lifecycle']
    if lifecycles:
        from .lifecycle import qualify
        current, temporal_q, _ = qualify(source, lifecycles, context=context, evaluation_time=evaluation_time)
    else:
        from .temporal import qualify_state
        current, temporal_q = qualify_state(source, evaluation_time, context=context)
    for binding in bindings:
        item = binding['input']; validate_input(item)
        work = Graph()
        for triple in current: work.add(triple)
        work._precondition_completeness=getattr(graph,'_precondition_completeness',{})
        work._explicit_empty_scopes = {identity.get(scope, scope) for scope in
                                       getattr(graph, '_explicit_empty_scopes', set())}
        library_scope, frame_scope = node(item['library_scope']), node(item['frame_scope'])
        records = _scope(work, library_scope, M.Record)
        frame = _scope(work, frame_scope, S.Variable)
        # Validate against the original identity graph: quotienting the work
        # graph has already collapsed alias names. A contradictory binding
        # cannot be resolved by whichever JSON key was visited last.
        roles = normalize_role_bindings(graph, item['role_bindings'])
        if any((iri(r), RDF.type, S.Role) not in work or (iri(e), RDF.type, W.Entity) not in work for r, e in roles.items()):
            raise ValueError('reconstruction bindings require typed Roles and Entities')
        q = [qualification('declared-sequential-frame-assumption', '6.3',
            'Search persists unchanged coordinates only within the explicit frame scope. General frame and parallel interaction semantics remain unspecified.',
            frame_scope=str(frame_scope), variables=sorted(map(str, frame)))]
        complete = True
        claimed = (library_scope, C['scope.kind'], C['scope.kind.completeness_claim']) in work
        if not claimed:
            q.append(qualification('library-completeness-claim-unstated', '11.3',
                'Enumeration is relative to the named finite library only; its unstated completeness scope should not be relied on.'))
        pre = {r: _patterns(work, r, 'precondition') for r in records}
        post = {r: _patterns(work, r, 'postcondition') for r in records}
        required = [node(p) for p in item['required_end']]
        observations = item['hard_observations']
        diagnostics = item.get('diagnostic_candidates', [])
        patterns = set(required + [node(o['pattern']) for o in observations + diagnostics])
        patterns.update(p for ps in list(pre.values()) + list(post.values()) for p in ps)
        specs = {p: read_pattern(work, p) for p in patterns}
        coordinates = {p: _coordinate(spec, roles) for p, spec in specs.items()}
        if any(iri(coord[1]) not in frame for coord in coordinates.values()):
            raise ValueError('frame_scope must enumerate every reconstructed pattern variable')
        options = {}
        for p, spec in specs.items():
            _matches(work, iri(spec['values'][0]), spec)  # reject unsupported operators even on empty domains
            values = ({iri(v) for v in spec['values']} if iri(spec['operator']) == S['operator.equals'] else
                      set(work.objects(iri(spec['variable']), S['variable.admits_value'])))
            options[p] = sorted((v for v in values if _matches(work, v, spec)), key=str)
        unknown_effects = {r for r in records if any(not options[p] for p in post[r])}
        if unknown_effects:
            complete = False
            q.append(qualification('postcondition-domain-unresolved', '11.1.1',
                'Some yielded patterns have no finitely enumerable value realization; search and forcedness are incomplete.', records=sorted(map(str, unknown_effects))))
        # Regress terminal/intermediate requirements to producers, then their
        # preconditions, to a fixpoint. No plausibility enters this phase.
        residual = set(required + [node(o['pattern']) for o in observations if o['kind'] != 'absent'])
        relevant = set()
        while True:
            found = {r for r in records if any(coordinates[p] == coordinates[w]
                     and any(_matches(work, v, specs[w]) for v in options[p])
                     for p in post[r] for w in residual)} - relevant
            if not found: break
            relevant.update(found)
            residual.update(p for r in found for p in pre[r])
        # Unknown effects cannot safely be treated as irrelevant.
        if unknown_effects: relevant.update(records)
        from .scopes import incomplete_preconditions
        incomplete_records={str(r):incomplete_preconditions(work,r) for r in relevant
                            if incomplete_preconditions(work,r)}
        if incomplete_records:
            complete=False
            q.append(qualification('preconditions-possibly-incomplete','4.3;11.3',
                'Declared preconditions may omit necessary conditions. Enumerated paths are conditional possibilities, not established applicability; forcedness is withheld.',
                records=sorted(incomplete_records),claims={r:[m['claim'] for m in markers]
                    for r,markers in sorted(incomplete_records.items())}))
        active = set()
        for f in item['start_facts']:
            f = node(f)
            if (f, RDF.type, S.ConditionState) not in source:
                raise ValueError('start_facts must name existing typed ConditionStates')
            if not list(work.objects(f, S['condition.variable'])):
                complete = False
                q.append(qualification('start-fact-temporally-unavailable', '3.4.2',
                    'A named start fact is not usable at this evaluation.', fact=str(f)))
            else: active.add(f)
        start_rows = _state_rows(work, active)
        if any(iri(row['variable']) not in frame for row in start_rows):
            raise ValueError('frame_scope must enumerate every reconstructed start variable')
        start_coordinates = {(row['entity'], row['variable']) for row in start_rows}
        if len(start_coordinates) != len(start_rows):
            raise ValueError('reconstruction start has multiple writes to one coordinate')
        touched = {coordinates[p] for r in relevant for p in pre[r] + post[r]} | {coordinates[p] for p in required}
        missing = touched - start_coordinates
        if missing:
            complete = False
            q.append(qualification('partial-start-search-incomplete', '11.1',
                'Unspecified initial coordinates are not filled by a closed-world default; forcedness is withheld.',
                coordinates=[{'entity': e, 'variable': v} for e, v in sorted(missing)]))
        gates = {}
        for observation in observations:
            hard = node(observation['id'])
            if ((hard, RDF.type, E.HardFact) not in work or
                (hard, E['hard_fact.kind'], E['hard_fact.kind.' + ('pinned_position' if observation['kind'] == 'pinned' else observation['kind'])]) not in work):
                raise ValueError('hard observation must reference a typed, matching source HardFact')
        for observation in observations + diagnostics:
            if observation.get('kind') == 'absent' or observation in diagnostics:
                gates[observation['id']] = _gate(source, observation, prior_results, context, evaluation_time)
                if gates[observation['id']] is None:
                    q.append(qualification('absence-observability-unresolved', '11.3',
                        'Absent evidence eliminates nothing without produced, time-matched health, validated observability and a computed grounding relation.', observation=observation['id']))
        canonical = {}
        for record in records:
            representatives = set(work.objects(record, M['record.canonical_representative']))
            if len(representatives) > 1: raise ValueError('record has ambiguous canonical identity')
            canonical[record] = next(iter(representatives), record)
        run = identifier('reconstruction-run', item, context, evaluation_time)
        fan = identifier('fan', item, context, evaluation_time)
        derived.add((run, RDF.type, R.Run)); derived.add((run, P['run.library_revision'], Literal(item['library_revision'], datatype=XSD.string)))
        derived.add((run, R['run.depth_bound'], Literal(item['depth_bound'], datatype=XSD.integer)))
        if claimed: derived.add((run, R['run.completeness_claim'], library_scope))
        fact(derived, fan, R.Fan, run)
        candidates = []
        frontier = [((), frozenset(active), (frozenset(active),))]
        visited_prefixes = 0
        # Breadth-first enumeration retains repeated records/cycles. There is
        # no path-count cap and no visited-state pruning; the declared bound is
        # the sole length limit.
        while frontier:
            following = []
            for sequence, state, states in frontier:
                visited_prefixes += 1
                if all(any(satisfies(work, f, p, roles) for f in state) for p in required):
                    candidates.append((sequence, states))
                if len(sequence) == item['depth_bound']: continue
                for record in sorted(relevant, key=str):
                    if not available(work, record, state, roles,allow_incomplete=True): continue
                    for values in product(*(options[p] for p in post[record])):
                        updates = {}; compatible = True
                        for p, value in zip(post[record], values):
                            coord = coordinates[p]
                            if coord in updates and updates[coord] != value: compatible = False; break
                            updates[coord] = value
                        if not compatible: continue
                        next_state = set()
                        for f in state:
                            coord = (str(_one(work, f, S['condition.entity'])), str(_one(work, f, S['condition.variable'])))
                            consumed = (f, S['condition.consumable'], Literal(True)) in work and any(satisfies(work, f, p, roles) for p in pre[record])
                            if coord not in updates and not consumed: next_state.add(f)
                        for (entity, variable), value in sorted(updates.items()):
                            f = identifier('hypothetical-state', str(fan), list(map(str, sequence + (record,))), entity, variable, str(value))
                            for pred, obj in ((RDF.type, S.ConditionState), (S['condition.entity'], iri(entity)),
                                              (S['condition.variable'], iri(variable)), (S['condition.value'], value)):
                                work.add((f, pred, obj))
                            next_state.add(f)
                        frozen = frozenset(next_state)
                        following.append((sequence + (record,), frozen, states + (frozen,)))
            frontier = following
        assessments, reliance = _evidence_inputs(source, item, node, candidates)
        features = {tuple(r['sequence']): r['features'] for r in item['score_features']}
        survivors, eliminated = [], []
        traces = {}
        def present(observation, states):
            selected = (states[observation['step']],) if 'step' in observation and observation['step'] < len(states) else (() if 'step' in observation else states)
            return any(satisfies(work, f, node(observation['pattern']), roles) for state in selected for f in state)
        def expected(observation, sequence):
            # The JSON step names the state after that many transitions. An
            # absence there cannot testify against a later occurrence. No
            # native integer is converted into a wall-clock observation time.
            prefix = sequence[:observation['step']] if 'step' in observation else sequence
            return _expected(work, prefix, gates.get(observation['id']))
        for sequence, states in candidates:
            canonical_sequence = list(map(str, (canonical[r] for r in sequence)))
            state_rows = [_state_rows(work, state) for state in states]
            explanation = identifier('explanation', str(fan), canonical_sequence, state_rows)
            # Outcomes of a disjunctive yielded pattern can share a record
            # sequence yet differ in the states that satisfy observations.
            traces[str(explanation)] = (sequence, states)
            fact(derived, explanation, R.Explanation, run)
            for record in set(canonical_sequence): derived.add((explanation, R['explanation.posits_maneuver'], iri(record)))
            derived.add((explanation, R['explanation.parsimony'], Literal(len(sequence), datatype=XSD.integer)))
            rejected = [o['id'] for o in observations if
                (expected(o, sequence) if o['kind'] == 'absent' else not present(o, states))]
            row = {'explanation': str(explanation), 'sequence': canonical_sequence,
                   'source_sequence': list(map(str, sequence)), 'states': state_rows, 'parsimony': len(sequence)}
            if rejected:
                row['hard_facts'] = rejected; eliminated.append(row)
                for hard in rejected: derived.add((node(hard), R['elimination.hard_fact_eliminates'], explanation))
                continue
            quantities = features.get(tuple(canonical_sequence)); score = None
            if quantities is not None:
                score = sum(_number(item['score_weights'][name]) * _number(quantities[name]) for name in sorted(QUANTITIES))
                derived.add((explanation, R['explanation.plausibility_score'], Literal(score, datatype=XSD.decimal)))
                derived.add((explanation, R['explanation.observation_consistency'], Literal(_number(quantities['observation_consistency']), datatype=XSD.decimal)))
            row.update(score_features=quantities, plausibility_score=str(score) if score is not None else None)
            row['evidence_risk'] = _chain_risk(sequence, assessments, reliance, binding['source_event'])
            q.extend(dict(reason, explanation=str(explanation), source_sequence=list(map(str, sequence)))
                     for reason in row['evidence_risk']['qualifications'])
            survivors.append(row)
            derived.add((fan, R['fan.explanation'], explanation)); derived.add((explanation, R['explanation.survives_in_fan'], fan))
        if any(row['plausibility_score'] is None for row in survivors):
            q.append(qualification('score-features-unreported', '11.2',
                'Survivors lacking any declared five-quantity feature row remain in the fan without a fabricated score.'))
        survivors.sort(key=lambda row: (row['plausibility_score'] is None,
                       -_number(row['plausibility_score']) if row['plausibility_score'] is not None else 0,
                       row['sequence'], row['explanation']))
        forced = set.intersection(*(set(row['sequence']) for row in survivors)) if survivors and complete else set()
        for record in sorted(forced):
            forced_node = URIRef(str(fan) + '-forced-' + sha256((str(fan) + '|' + record).encode()).hexdigest())
            fact(derived, forced_node, R.ForcedFact, run)
            derived.add((fan, R['fan.forced_fact'], forced_node)); derived.add((forced_node, RDFS.seeAlso, iri(record)))
        diagnostic_results = []
        for observation in diagnostics:
            if 'observable' not in observation:
                raise ValueError('diagnostic candidate requires an explicit observable')
            diagnostic = identifier('diagnostic', str(fan), observation)
            fact(derived, diagnostic, R.DiagnosticObservation, run)
            derived.add((diagnostic, R['diagnostic.candidate_observable'], node(observation['observable'])))
            present_branch, absent_branch = [], []
            # Both branches are read-only and use the same observability gate.
            if gates[observation['id']] is not None:
                for row in survivors:
                    sequence, states = traces[row['explanation']]
                    if not present(observation, states): present_branch.append(row['explanation'])
                    if expected(observation, sequence): absent_branch.append(row['explanation'])
            for key, branch in (('present', present_branch), ('absent', absent_branch)):
                for e in branch: derived.add((diagnostic, R['diagnostic.eliminates_if_' + key], iri(e)))
            valuable = bool(present_branch or absent_branch)
            derived.add((diagnostic, R['diagnostic.value'], Literal(valuable)))
            diagnostic_results.append({'diagnostic': str(diagnostic), 'candidate': observation['id'],
                'eliminates_if_present': present_branch, 'eliminates_if_absent': absent_branch, 'diagnostic_value': valuable})
        status = 'populated' if survivors else 'empty'
        derived.add((fan, R['fan.status'], R['fan.status.' + status]))
        finding = ('surviving-fan' if survivors else 'no-explanation-within-declared-scope') if complete else 'search-incomplete'
        results.append(envelope(binding, context, evaluation_time, fan=str(fan), run=str(run), status=status,
            finding=finding, enumeration_complete=complete, library_scope=str(library_scope),
            library_revision=item['library_revision'], completeness_claim=str(library_scope) if claimed else None,
            frame_scope=str(frame_scope), depth_bound=item['depth_bound'], relevant_records=sorted(map(str, relevant)),
            visited_prefixes=visited_prefixes, survivors=survivors, eliminated=eliminated,
            forced_records=sorted(forced), diagnostics=diagnostic_results, qualifications=q, source_clauses=CLAUSES))
        all_q.extend(q)
    return {'derived': derived, 'results': results, 'qualifications': all_q, 'source_clauses': CLAUSES}
