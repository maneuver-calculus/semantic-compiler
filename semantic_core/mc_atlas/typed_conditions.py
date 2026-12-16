"""Small authoring adapter from a reviewed overlay to the existing MC compiler.

This profile admits only unary TYPE patterns. It never infers a state fact, an
occurrence or a condition from narrative text. Output keys identify proposals,
not a new canonical-ID format. All order semantics come from mc_ontology.
"""
import hashlib
import json
import re

NS = 'urn:mc:atlas:conditions:1:'
MC = 'https://maneuvercalculus.org/ontology/'
PROFILE = 'mc-atlas-conditions/1'
SOURCE_FIELDS = ('id', 'name', 'P', 'm', 'Q', 'boundary', 'unknowns')


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(raw.encode('utf8')).hexdigest()


def source_hash(core):
    return digest({k: core[k] for k in SOURCE_FIELDS})


def require(ok, why):
    if not ok:
        raise ValueError(why)


def name(v):
    require(isinstance(v, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]*', v),
            'invalid local key: ' + repr(v))
    return v


def fields(obj, *keys):
    require(isinstance(obj, dict) and set(obj) == set(keys), 'fields must be ' + str(keys))


def keys(items):
    require(isinstance(items, list) and items and len(set(map(name, items))) == len(items),
            'need distinct, nonempty list of keys')
    return items


def _order(spec):
    """Check the proposed partial order before emitting its asserted cover edges."""
    fields(spec, 'origin', 'kind', 'values', 'covers')
    require(spec['origin'] in ('platform', 'defender', 'neither'), 'unknown origin')
    require(spec['kind'] in ('dominates', 'subsumes'), 'unknown order')
    values = set(keys(spec['values']))
    down = {v: {v} for v in values}
    require(isinstance(spec['covers'], list), 'order edges must be a list')
    for pair in spec['covers']:
        require(isinstance(pair, list) and len(pair) == 2 and set(keys(pair)) <= values,
                'invalid ordered pair')
        a, b = pair
        require(b not in down[a], 'repeated order edge')
        down[a].add(b)
    for v in values:
        for u in values:
            if v in down[u]:
                down[u].update(down[v])
    for x, y in spec['covers']:
        require(x not in down[y], 'cycle in value order')
        require(not any(y in down[z] for z in down[x] - {x, y}), 'redundant order edge')
    up = {v: {u for u in values if v in down[u]} for v in values}
    for a in values:
        for b in values:
            if spec['kind'] == 'dominates':
                require(b in down[a] or a in down[b], 'dominance must be total')
            else:
                for order in (down, up):
                    common = order[a] & order[b]
                    require(sum(common <= order[c] for c in common) == 1,
                            'subsumption must form a lattice')


def validate(doc, definitions):
    """definitions is a mapping (technique, local_id) -> source definition."""
    fields(doc, 'schema', 'revision', 'roles', 'variables', 'primitives', 'records', 'bindings')
    require(doc['schema'] == PROFILE, 'overlay schema mismatch')
    name(doc['revision'])
    keys(doc['roles'])
    keys(doc['primitives'])
    for group in ('records', 'variables'):
        require(isinstance(doc[group], dict) and doc[group], 'empty ' + group)
    for var, v in doc['variables'].items():
        name(var)
        _order(v)
    for key, rec in doc['records'].items():
        name(key)
        fields(rec, 'P', 'm', 'Q', 'note')
        require(isinstance(rec['note'], str) and rec['note'].strip(), 'missing scope note')
        require(set(keys(rec['m'])) <= set(doc['primitives']), 'unknown primitive')
        for side in ('P', 'Q'):
            require(isinstance(rec[side], list) and rec[side], 'empty ' + side)
            slots = set()
            for p in rec[side]:
                fields(p, 'role', 'variable', 'operator', 'value')
                role, var = name(p['role']), name(p['variable'])
                require((role, var) not in slots, 'repeated slot in one conjunction')
                slots.add((role, var))
                require(role in doc['roles'] and var in doc['variables'], 'unknown role or variable')
                spec = doc['variables'][var]
                require(p['value'] in spec['values'], 'unknown value')
                require(p['operator'] == 'equals' or (side == 'P' and p['operator'] == spec['kind']),
                        'invalid operator on ' + side)
    refs, seen = set(), set()
    require(isinstance(doc['bindings'], list), 'bindings must be a list')
    for b in doc['bindings']:
        fields(b, 'technique', 'definition', 'definition_sha256', 'records', 'scope')
        pair = name(b['technique']), name(b['definition'])
        require(pair not in seen and pair in definitions, 'missing or repeated source: ' + str(pair))
        seen.add(pair)
        core = definitions[pair]
        require(core['id'] == pair[1] and source_hash(core) == b['definition_sha256'],
                'stale source: ' + str(pair))
        require(b['scope'] in ('projection', 'narrower', 'alternatives'), 'unknown binding scope')
        rr = keys(b['records'])
        require((len(rr) > 1) == (b['scope'] == 'alternatives'), 'split needs alternatives')
        refs.update(rr)
    require(refs == set(doc['records']), 'unresolved or orphaned record')


def node(kind, key):
    return NS + kind + ':' + key


def pattern_key(record, side, pattern):
    return node('pattern', record + ':' + side + ':' + digest(pattern))


def as_event(doc, definitions):
    """Emit only asserted RDF plus native incomplete-P markers. No availability claim."""
    validate(doc, definitions)
    lines = ['@prefix mc: <' + MC + 'core#> .']
    markers = []
    scope = node('review', digest(doc))

    def iri(kind, key):
        return '<' + node(kind, key) + '>'

    def emit(subject, statement):
        lines.append(subject + ' ' + statement + ' .')

    emit('<' + scope + '>', 'a mc:Scope ; mc:scopeKind mc:completenessClaimKind')
    for role in sorted(doc['roles']):
        emit(iri('role', role), 'a mc:Role')
    for action in sorted(doc['primitives']):
        emit(iri('primitive', action), 'a mc:Primitive')
    for var, v in sorted(doc['variables'].items()):
        subject = iri('variable', var)
        emit(subject, 'a mc:StateVariable ; mc:valueOrderKind mc:' + v['kind'] +
             'Order ; mc:originDeclaration mc:origin' + v['origin'].capitalize())
        values = {x: iri('value', var + ':' + x) for x in v['values']}
        for val in sorted(values.values()):
            emit(val, 'a mc:StateValue')
            emit(subject, 'mc:admitsValue ' + val)
        for x, y in sorted(v['covers']):
            emit(values[x], 'mc:asserted' + v['kind'].capitalize() + ' ' + values[y])
    for key, rec in sorted(doc['records'].items()):
        subject = iri('record', key)
        emit(subject, 'a mc:ManeuverRecord ; mc:hasProvenanceKind mc:Asserted')
        emit('<' + scope + '>', 'mc:includesMember ' + subject)
        markers.append(dict(kind='precondition_completeness', id=node('incomplete', key),
                            record=node('record', key), claim=scope, status='possibly-incomplete'))
        for action in sorted(rec['m']):
            emit(subject, 'mc:composesPrimitive ' + iri('primitive', action))
        for side, predicate in [('P', 'hasPreconditionClause'), ('Q', 'hasPostconditionClause')]:
            for p in sorted(rec[side], key=digest):
                pattern = '<' + pattern_key(key, side, p) + '>'
                clause = iri('clause', key + ':' + side + ':' + digest(p))
                emit(pattern, 'a mc:ConditionPattern ; mc:patternRole ' + iri('role', p['role']) +
                     ' ; mc:patternVariable ' + iri('variable', p['variable']) +
                     ' ; mc:patternOperator mc:op' + p['operator'].capitalize() +
                     ' ; mc:requiredValue ' + iri('value', p['variable'] + ':' + p['value']))
                emit(clause, 'a mc:Clause ; mc:clausePattern ' + pattern +
                     ' ; mc:hasProvenanceKind mc:Asserted')
                emit(subject, 'mc:' + predicate + ' ' + clause)
    receipt = node('overlay', digest(doc))
    ontology = dict(format='turtle', data='\n'.join(lines) + '\n', context=receipt,
                    inputs=dict(schema_version='mc-ontology-inputs/1', items=markers))
    return dict(id=receipt, kind='record', record_time=1,
                payload=dict(id=receipt, source=receipt, ontology=ontology))


def compile_overlay(doc, definitions):
    """Use the installed MC runtime. No custom matching or text similarity."""
    from mc_ontology import compile_records, locked_profile
    event = as_event(doc, definitions)
    return compile_records([event], evaluation_time=1, profile=locked_profile())


def explain(doc, compiled, earlier, later):
    """Inspect one proposed TYPE relation. Does not evaluate events or availability."""
    require(compiled['validation']['conforms'] is True, 'failed validation')
    context, = compiled['contexts']
    require(context['context'] == node('overlay', digest(doc)), 'stale compiler receipt')
    def term(iri):
        return '<' + iri + '>'
    witness = term(MC + 'state/pattern.establishes')
    unlock = term(MC + 'maneuver/record.can_unlock')
    relevant = {(s, p, o) for s, p, o in context['derived'] if p in (witness, unlock)}
    edge = (term(node('record', earlier)), unlock, term(node('record', later))) in relevant
    matches, rest = [], []
    for req in doc['records'][later]['P']:
        rid = pattern_key(later, 'P', req)
        found = False
        for out in doc['records'][earlier]['Q']:
            yid = pattern_key(earlier, 'Q', out)
            if (term(yid), witness, term(rid)) in relevant:
                matches.append(dict(yielded=out, required=req, yield_pattern=yid, requirement=rid))
                found = True
        if not found:
            rest.append(req)
    require(edge == bool(matches), 'compiler did not agree on pattern and record results')
    return dict(level='TYPE', overlay_sha256=digest(doc), earlier=earlier, later=later,
                canUnlock=edge, witnesses=matches, not_supplied_by_this_record=rest,
                source_effects=doc['records'][earlier]['Q'],
                gaps=[dict(requirement=r, reason=(
                    'no-shared-variable' if not any(q['variable'] == r['variable']
                        for q in doc['records'][earlier]['Q']) else 'value-test-not-met'))
                      for r in rest],
                availability='undetermined', occurrence='not-evaluated', causation='not-evaluated')


def select_sources(doc, groups):
    """Project a reviewed overlay onto the explicitly selected map versions.

    A missing or changed definition is a review item. A second map may still
    supply a sound source for a shared proposal. No fuzzy substitution.
    """
    from copy import deepcopy
    selected = deepcopy(doc)
    selected['bindings'] = []
    seen, usable, missing, stale = set(), {}, [], []
    for group in groups:
        tid = group['id']
        require(tid not in seen, 'select one version per technique')
        seen.add(tid)
        for core in group['cores']:
            pair = tid, core['id']
            require(pair not in usable, 'duplicate definition')
            usable[pair] = core
    covered = set()
    for b in doc['bindings']:
        pair = b['technique'], b['definition']
        if pair not in usable:
            missing.append(pair)
        elif source_hash(usable[pair]) != b['definition_sha256']:
            stale.append(pair)
        else:
            selected['bindings'].append(deepcopy(b))
            covered.add(pair)
    active = {r for b in selected['bindings'] for r in b['records']}
    selected['records'] = {k:v for k,v in selected['records'].items() if k in active}
    report = dict(outside_selection_or_missing=sorted(missing), stale=sorted(stale),
                  untyped=sorted(usable.keys()-covered))
    if not active:
        return None, {}, report
    defs = {k:usable[k] for k in covered}
    validate(selected, defs)
    return selected, defs, report
