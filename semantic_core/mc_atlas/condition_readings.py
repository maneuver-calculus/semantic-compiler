"""Equality-only TYPE readings, scoped local checks and native result verification."""
from collections import Counter, defaultdict
from . import typed_conditions as tc
from .typed_conditions import require

# These are named arguments of this mapping profile. General satisfaction of
# arbitrary coordinates is outside the bundled alpha.2 compiler's contract.
COMMON = ('world', 'context', 'interval')
DIMENSIONS = {
    'context-identity': ('subject', 'execution', 'host', 'domain'),
    'authority-expanded': ('subject', 'reference', 'scope', 'domain', 'host'),
    'session-controller-changed': ('session', 'subject', 'service', 'domain'),
    'share-connected': ('client', 'share'),
    'host-property-known': ('observer', 'host', 'property', 'scope', 'unit', 'precision'),
    'effective-permission': ('subject', 'operation', 'resource', 'domain'),
    'higher-authority-execution': ('subject', 'component', 'host', 'reference', 'domain', 'runtime'),
    'resident-program': ('component', 'host', 'process'),
    'image-held': ('holder', 'surface', 'sample'),
    'file-present': ('file', 'location'),
    'image-file': ('file', 'location'),
    'local-file': ('file', 'location'),
    'audio-file': ('file', 'location'),
    'collection-file': ('file', 'location'),
    'user-file-access': ('user', 'file', 'location'),
    'handler-compatible': ('host', 'file', 'format', 'handler'),
    'process-running': ('host', 'process'),
    'recipient-eligible': ('host', 'process', 'component'),
    'process-present': ('host', 'process'),
    'process-suspended': ('host', 'process'),
    'program-missing': ('supervisor', 'host', 'program', 'monitoring-scope'),
    'program-status-known': ('supervisor', 'host', 'program', 'monitoring-scope'),
}
for _var in ('program-launch-permitted', 'script-evaluation-permitted',
             'process-memory-readable', 'startup-directory-writable',
             'file-writable', 'mirror-control', 'mail-policy-writable',
             'password-readable', 'password-hash-readable', 'account-db-readable',
             'directory-db-readable', 'profile-readable', 'vault-db-readable',
             'enrollment-enabled', 'account-inventory-readable', 'directory-creatable'):
    DIMENSIONS[_var] = DIMENSIONS['effective-permission']


def compare(variable, actual, expected, left, right):
    """Local check on two explicit entity assignments, with exact value tests.

    No missing argument is a wildcard. Values of a single coordinate are exclusive.
    Distinct bindings say nothing about the state of the requested entity.
    """
    dimensions = COMMON + DIMENSIONS.get(variable, ('object',))
    require(isinstance(left, dict) and isinstance(right, dict), 'need named argument maps')
    if variable == 'host-property-known' and (left.get('scope'),right.get('scope')) != ('host','host'):
        dimensions += ('scope-object',)
    def known(value):
        return isinstance(value,str) and value.strip().lower() not in ('','unknown','unresolved','*','?','unbound','unspecified')
    missing = []
    changed = []
    for name in sorted(set(dimensions) | set(left) | set(right)):
        a, b = left.get(name), right.get(name)
        if not all(known(x) for x in (a,b)):
            missing.append(name)
        elif a != b:
            changed.append(name)
    domain = ({'allowed','denied'} if variable == 'effective-permission' else
              {'disabled','manual','automatic'} if variable == 'service-start-mode' else
              {'private','public'} if variable == 'repository-visibility' else {'present','absent'})
    if not all(known(x) and x in domain for x in (actual,expected)):
        missing.append('value')
    status = ('unresolved' if missing or changed else
              'satisfied' if actual == expected else 'contradicted')
    return dict(status=status, missing=missing, different=changed, level='local-binding-check')


def field_check(left, right, left_context, right_context):
    """Compare one field per side. Explicit assumptions may fill unknown units."""
    require(left['record'] in ('read-system-property','observe-native-property','observe-managed-property')
            and right['record'] in ('test-system-property','record-system-property'),
            'expected an observation and a consuming record')
    def bind(field, context):
        binding = dict(context)
        for k in ('property', 'scope', 'unit', 'precision'):
            value = field[k]
            require(not (value and binding.get(k) and value != binding[k]),
                    'cannot override a recorded ' + k)
            if value or k in ('property', 'scope'):
                binding[k] = value
        return binding
    return compare('host-property-known', 'present', 'present',
                   bind(left, left_context), bind(right, right_context))


def explain(doc, earlier, later, bindings=None):
    """Without bindings, assume role alignment for each candidate comparison.

    With bindings, keys are Q0, Q1, ... of earlier and P0, P1, ... of later.
    canUnlock remains the existential unary TYPE result even with a conflict.
    """
    a, b = (doc['records'][k] for k in (earlier, later))
    conditions = []
    unlock = False
    if bindings is not None:
        allowed = {s+str(i) for s, r in [('Q', a), ('P', b)] for i in range(len(r[s]))}
        require(isinstance(bindings, dict) and bindings.keys() <= allowed, 'unknown clause binding')
        for side, record in [('Q',a),('P',b)]:
            seen = {}
            for i, clause in enumerate(record[side]):
                supplied = bindings.get(side+str(i), {})
                require(isinstance(supplied,dict), 'named arguments required')
                for argument, value in supplied.items():
                    if value is None:
                        continue
                    # A declared role identifies one entity within the maneuver.
                    token = (None if argument in COMMON else clause['role'], argument)
                    if (side == 'Q' and earlier == 'create-process-as-principal'
                            and argument in ('process', 'execution')):
                        token = ('runtime', 'process')
                    require(seen.setdefault(token,value) == value,
                            'inconsistent bindings within ' + side + ' for ' + argument)
    for i, p in enumerate(b['P']):
        pid = 'P' + str(i)
        matches = []
        for j, q in enumerate(a['Q']):
            if q['variable'] != p['variable']:
                continue
            require(q['operator'] == p['operator'] == 'equals', 'equality profile required')
            qid = 'Q' + str(j)
            same = q['value'] == p['value']
            unlock |= same
            detail = dict(status='satisfied' if same else 'contradicted')
            if bindings is not None:
                detail = compare(p['variable'], q['value'], p['value'],
                                 bindings.get(qid, {}), bindings.get(pid, {}))
            matches.append(dict(clause=qid, effect=q, type_witness=same, **detail))
        decisive = {m['status'] for m in matches} - {'unresolved'}
        # Different roles may refer to different entities in an unbound type.
        require(bindings is None or len(decisive) <= 1, 'inconsistent effects on one bound coordinate')
        status = next(iter(decisive)) if len(decisive) == 1 else 'unresolved'
        conditions.append(dict(clause=pid, requirement=p, status=status, comparisons=matches))
    from copy import deepcopy
    return dict(earlier=earlier, later=later, canUnlock=unlock, conditions=deepcopy(conditions),
                level='TYPE under assumed identical bindings' if bindings is None else 'local-binding-check',
                remaining=[c['clause'] for c in conditions if c['status'] != 'satisfied'],
                conflicts=[c['clause'] for c in conditions if c['status'] == 'contradicted'],
                availability='undetermined', occurrence='unassessed', causation='not-evaluated')


def clause_class(supplied, origin, satisfied=None):
    """Library-relative projection of the four readings in _engine/typing.py."""
    reading = { (True, False): 'composable', (False, True): 'hardening-absence',
                (True, True): 'contested', (False, False): 'ambient'}[supplied, origin == 'defender']
    disposition = 'undetermined'
    if satisfied is False and reading == 'ambient':
        disposition = 'excluded'
    elif satisfied is False and reading == 'composable':
        disposition = 'precondition-unmet'
    return dict(reading=reading, disposition=disposition)


def library(doc, selected=None, targets=None):
    """Index only shared variables. Retain conflicts even for pairs without edges."""
    records = doc['records']
    sources = sorted(records if selected is None else set(selected))
    targets = sorted(records if targets is None else set(targets))
    by_var = defaultdict(set)
    by_value = defaultdict(set)
    for k in sources:
        for q in records[k]['Q']:
            by_var[q['variable']].add(k)
            by_value[q['variable'], q['value']].add(k)
    clauses, pairs = [], []
    for k in targets:
        candidates = set()
        for i, p in enumerate(records[k]['P']):
            v = p['variable']
            candidates.update(by_var[v])
            suppliers = sorted(by_value[v, p['value']])
            origin = doc['variables'][v]['origin']
            clauses.append(dict(record=k, clause='P'+str(i), condition=p, origin=origin,
                                suppliers=suppliers, other_values_only=bool(by_var[v] and not suppliers),
                                **clause_class(bool(suppliers), origin)))
        pairs.extend(explain(doc, source, k) for source in sorted(candidates))
    summary = dict(ordered_pairs=len(targets)*len(sources), requirements=len(clauses),
                   supplied=sum(bool(c['suppliers']) for c in clauses),
                   other_values_only=sum(c['other_values_only'] for c in clauses),
                   readings=dict(Counter(c['reading'] for c in clauses)),
                   contributions=sum(p['canUnlock'] for p in pairs),
                   witnesses=sum(m['type_witness'] for p in pairs for c in p['conditions']
                                 for m in c['comparisons']),
                   conflicting_pairs=sum(bool(p['conflicts']) for p in pairs),
                   mixed_pairs=sum(bool(p['conflicts']) and p['canUnlock'] for p in pairs))
    permissions = {'program-launch-permitted':('principal','launch','executable'),
                   'script-evaluation-permitted':('principal','evaluate','script'),
                   'process-memory-readable':('reader','read','process-range'),
                   'startup-directory-writable':('writer','create-entry','startup-directory')}
    for clause in clauses:
        v = clause['condition']['variable']
        if v in permissions:
            subject, operation, resource = permissions[v]
            clause['pattern'] = dict(coordinate='effective-permission', value='allowed',
                                     arguments=dict(subject=subject, operation=operation, resource=resource),
                                     concept='MC5-000462', level='schematic roles only')
    return dict(summary=summary, library=sources, targets=targets, requirements=clauses,
                shared_variable_pairs=pairs, omitted='No shared variable. All requirements unresolved.')


def check_native(doc, compiled, identity):
    """Reconcile every compiler edge and witness, including non-edges, by exact IDs."""
    require(compiled['profile'] == identity['profile'] and compiled['compiler'] == identity['compiler']
            and compiled['implementation_sha256'] == identity['implementation'], 'compiler identity mismatch')
    context, = compiled['contexts']
    require(context['context'] == tc.node('overlay', tc.digest(doc)), 'stale compiler receipt')
    require(compiled['validation']['conforms'] is True and context['validation']['conforms'] is True,
            'nonconforming receipt')
    markers = {x['record'] for x in context['computations']
               if x.get('kind') == 'precondition_completeness' and x['availability'] == 'undetermined'}
    records = doc['records']
    require(markers == {tc.node('record', k) for k in records}, 'incomplete marker coverage')
    def term(x):
        return '<'+x+'>'
    def record(x):
        return term(tc.node('record', x))
    def pattern(k, side, p):
        return term(tc.pattern_key(k, side, p))
    edges, witnesses = set(), set()
    outputs = {pattern(k,'Q',q) for k,r in records.items() for q in r['Q']}
    inputs = {pattern(k,'P',p) for k,r in records.items() for p in r['P']}
    for s, predicate, t in context['derived']:
        if predicate == term(tc.MC+'maneuver/record.can_unlock'):
            edges.add((s, t))
        if predicate == term(tc.MC+'state/pattern.establishes') and s in outputs and t in inputs:
            witnesses.add((s, t))
    expected, proofs = set(), set()
    for a, source in records.items():
        for b, target in records.items():
            for q in source['Q']:
                for p in target['P']:
                    if q['variable'] == p['variable'] and q['value'] == p['value']:
                        expected.add((record(a), record(b)))
                        proofs.add((pattern(a,'Q',q), pattern(b,'P',p)))
    require(edges == expected and witnesses == proofs, 'native contribution or witness mismatch')
    result = library(doc)['summary']
    require(len(edges) == result['contributions'] and len(witnesses) == result['witnesses'],
            'reader disagrees with native result')
    return dict(**result, overlay_sha256=tc.digest(doc), profile=compiled['profile'],
                compiler=compiled['compiler'], undetermined=len(markers),
                status=compiled['status'], full_ontology_verified=compiled['full_ontology_verified'],
                conforms=True, limits=compiled['limits'])
