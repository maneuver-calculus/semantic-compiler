"""Build a deterministic Enterprise mapping from human-reviewable decisions.

No text classifier or report fetch is part of generation. The atlas supplies
immutable source content. The authored ledger supplies interpretations only.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from . import MappingCorpus, typed_conditions as tc, typed_evidence as ev
from .condition_readings import library
from .typed_conditions import require

INPUTS = ('authoring.json', 'selection.json', 'profile.json', 'placements.jsonl',
          'origins.json', 'pair-boundaries.json', 'catalog.json')
OUTPUTS = ('overlay.json', 'registry.json', 'readings.json', 'summary.json')
SCHEMA = 'mc-enterprise-typed/4'
FIELD_TYPES = {'read-system-property', 'test-system-property', 'record-system-property',
               'observe-managed-property', 'observe-native-property'}


def encode(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf8')


def pretty(value):
    return (json.dumps(value, indent=1, ensure_ascii=False, sort_keys=True, allow_nan=False)+'\n').encode('utf8')


def lines(rows):
    return b''.join(encode(r)+b'\n' for r in rows)


def read_rows(data):
    import io
    return (json.loads(line) for line in io.BytesIO(data))


def sha(data):
    return sha256(data).hexdigest()


def check_profile(identity):
    """Check the actual bundled source set before interpreting alpha.2 roles."""
    from mc_ontology import locked_profile, ONTOLOGY_CORE_VERSION
    from importlib.resources import files
    require(identity['profile'] == locked_profile() and identity['compiler'] == ONTOLOGY_CORE_VERSION,
            'profile or compiler drift')
    root = files('mc_ontology').joinpath('sources')
    raw = root.joinpath('manifest.json').read_bytes()
    require(sha(raw) == identity['profile']['digest'], 'profile digest mismatch')
    for path, expected in json.loads(raw)['files'].items():
        require(sha(root.joinpath(*path.split('/')).read_bytes()) == expected, 'source drift '+path)
    engine = files('mc_ontology').joinpath('_engine')
    hashes = {x.name:sha(x.read_bytes()) for x in engine.iterdir() if x.name.endswith('.py')}
    require(identity['implementation'] == hashes, 'compiler implementation drift')
    model = json.loads(root.joinpath('alpha2','registry','term-registry.json').read_bytes())
    ids = {x['qualified_name']:x['concept_id'] for x in model['terms']}
    concepts = {'mc.state.CoordinateDefinition':'MC5-000459', 'mc.state.CoordinateFact':'MC5-000461',
                'mc.state.CoordinatePattern':'MC5-000462', 'mc.state.coordinate.ArgumentBinding':'MC5-000463',
                'mc.runtime.occurrence.role_binding':'MC5-000484', 'mc.evidence.Warrant':'MC5-000491'}
    require(concepts.items() <= ids.items(), 'coordinate or evidence grammar drift')
    return concepts


def source_groups(corpus, selection, strict=True):
    groups, changed = [], []
    pinned = None
    if strict:
        require(corpus.revision == selection['release'] and corpus.manifest['catalog'] == selection['catalog']
                and corpus.manifest['published'] == selection['atlas'],
                'atlas revision drift')
        require(set(corpus.chosen) == set(selection['maps']) and
                {x['id'] for x in corpus.techniques()} - set(corpus.chosen) == set(selection['empty']),
                'atlas scope drift')
    for t, pin in sorted(selection['maps'].items()):
        if corpus.chosen.get(t) != pin['key']:
            changed.append(t)
            continue
        atlas = corpus.atlas(t, pin['key'])
        require(sha(encode(atlas)) == pin['key'], 'map content drift '+t)
        source = corpus.versions[t][pin['key']]
        # A local-only copy has no Enterprise publication metadata. Bind the
        # exact content hash above to the independently pinned publication.
        if (not strict and corpus.manifest is None
                and 'review' not in source and 'release' not in source):
            if pinned is None:
                pinned = MappingCorpus()
                require(pinned.revision == selection['release'], 'atlas revision drift')
            source = pinned.versions.get(t, {}).get(pin['key'], {})
        require((source.get('review'), source.get('release')) == (pin['review'], pin['publication']),
                'source provenance drift '+t)
        group, = atlas['techniques']
        require(group['id'] == t, 'map identity mismatch')
        groups.append(group)
    require(not (strict and changed), 'map selection drift')
    return groups, changed


def model(auth, groups, origins):
    defs = {(g['id'], c['id']): c for g in groups for c in g['cores']}
    require(len(defs) == len(auth['sources']) == len(auth['decisions']), 'definition coverage')
    bindings = []
    for d, (scope, records, reason) in sorted(auth['decisions'].items()):
        t, digest, _ = auth['sources'][d]
        require(reason.strip() and tc.source_hash(defs[t,d]) == digest, 'stale definition '+d)
        if records:
            bindings.append(dict(technique=t, definition=d, definition_sha256=digest,
                                 records=records, scope=scope))
        else:
            require(scope in ('umbrella','parameter','component','open','hold','objective'),
                    'invalid unbound scope')
    variables, registry, records = {}, {}, {}
    roles = set()
    def parse(item, k, side):
        parts = item.split(':')
        require(len(parts) in (2,3), 'invalid pattern '+item)
        role, v, value = (parts+['present'])[:3]
        roles.add(role)
        reg = registry.setdefault(v, dict(text={}, uses=[], aliases=auth['aliases'].get(v, [])))
        text = auth['variables'][v if value == 'present' else v+':'+value]
        require(text.strip(), 'missing display text')
        reg['text'][value] = text
        reg['uses'].append([k,side,role,value])
        return dict(role=role, variable=v, value=value, operator='equals')
    for k, (p,m,q,note) in sorted(auth['records'].items()):
        records[k] = dict(P=[parse(x,k,'P') for x in p.split()], m=m.split(),
                          Q=[parse(x,k,'Q') for x in q.split()], note=note)
    for v, reg in registry.items():
        vals = auth['orders'].get(v, ['absent','present'])
        variables[v] = dict(kind='dominates', origin=auth['origin'].get(v,'neither'),
                            values=vals, covers=[[a,b] for a,b in zip(vals[1:],vals)])
        reg['domain'] = variables[v]
        reg['comparison'] = 'Equality only. The declared order does not satisfy a different value.'
    doc = dict(schema=tc.PROFILE, revision=auth['revision'], roles=sorted(roles),
               primitives=sorted({x for r in records.values() for x in r['m']}),
               variables=variables, records=records, bindings=bindings)
    tc.validate(doc, defs)
    required = {p['variable'] for r in records.values() for p in r['P']}
    seen = set()
    for row in origins:
        v = row['variable']
        require(v not in seen and row['reason'].strip() and row['scope'].strip(), 'origin review '+v)
        seen.add(v)
        if row['lifecycle'] == 'retired':
            require(v not in required, 'retired requirement still active')
        else:
            require(v in required and row['origin'] == variables[v]['origin'], 'origin drift '+v)
            require(row['reachable'] is None or set(row['reachable']) <= set(variables[v]['values']),
                    'invalid reachable value')
    require(required <= seen, 'missing origin review')
    return doc, registry, defs


def placements(groups, selection):
    for g in groups:
        t = g['id']
        for p in g['procedures']:
            for m in p['memberships']:
                w = [dict(citation=e['id'], source=selection['source_ids'][e['id']], fetch=x.get('alternate_fetch',e['fetch']), **x)
                     for e in p['citations'] for x in e['warrants'] if x['w'] in m['warrants']]
                require(sorted(x['w'] for x in w) == sorted(m['warrants']) and
                        all(m['core'] in x['cores'] for x in w), 'warrant join failed')
                yield dict(technique=t, definition=m['core'], map_key=selection['maps'][t]['key'],
                           relationship=p['id'], revision=p['revision'], subject=p['subject'],
                           subject_id=p['subject_id'], description_sha256=p['description_sha256'],
                           original=m, warrants=w)


def key(x):
    return tuple(x[k] for k in ('technique','map_key','definition','relationship','revision'))


def validate_row(row, source, auth, doc):
    required = set('technique definition map_key relationship revision types status occurrence method rationale followup row_specific source_sha256'.split())
    require(required <= row.keys() <= required | {'object_kind','fields','coordinates','review','previous_review','assessment','support'},
            'unexpected or missing authoring fields')
    require(row['status'] in ('illustration','row-hold','source-only','context-only','partial-hold','unassigned'),
            'invalid placement disposition')
    d = row['definition']
    types = set(row['types'])
    require(row['source_sha256'] == tc.digest(source), 'stale placement evidence '+d)
    require(types <= set(auth['decisions'][d][1]) and len(types)==len(row['types']), 'unbound link '+d)
    require(bool(types) == (row['status']=='illustration') and row['occurrence']=='unassessed'
            and row['method'].strip() and row['rationale'].strip(), 'placement status '+d)
    ids = {w['w'] for w in source['warrants']}
    supported = ev.validate_support(row,source,auth)
    for record,link in row.get('support',{}).items():
        require(link['claim_kind']=='type-illustration' and link['actions']==doc['records'][record]['m'],
                'link claim differs from maneuver '+record)
    report = source['original']['basis']=='report'
    def evidence(item, current=True):
        refs = set(item['evidence'])
        require(refs and refs <= ids | {'catalog'}, 'warrant identity '+d)
        if current:
            require(refs <= set(row['support'][item['record']]['evidence']),
                    'annotation evidence outside reviewed link '+d)
        if (types if current else ev.prior(row)['types']) and report:
            require(refs & supported, 'report mechanism unsupported '+d)
    if types and report:
        require(supported, 'report lacks a supported mechanism '+d)
    population = auth['review_populations'].get(row['source_sha256'])
    require(('review' in row) == bool(population), 'review population mismatch '+d)
    if population:
        review = row['review']
        historical = ev.prior(row)
        historical_types = set(historical['types'])
        prior = set(review['before']['types'])
        outcome = ev.review_decision(prior, historical_types)
        require(review['population'] == population and review['status'] == outcome, 'invalid review decision')
        require(review['source_sha256'] == row['source_sha256'] and
                review['basis'] == source['original']['basis'] and
                sorted(review['warrants_checked']) == sorted(ids), 'review evidence drift')
        evidence(review,False)
        require(historical['row_specific'] is True and review['reason'] == historical['rationale'] and
                review['method'] == historical['method'], 'review basis')
    fields = row.get('fields', [])
    require({f['record'] for f in fields} == types & FIELD_TYPES, 'missing or extraneous field '+d)
    require(len({(f['record'],f['property'],f['scope']) for f in fields}) == len(fields),
            'duplicate field')
    for f in fields:
        evidence(f)
        tc.name(f['property'])
        require(f['scope'].strip() and all(f[k] is None or f[k].strip() for k in ('unit','precision')),
                'field scope')
    signatures = {
        'create-paused-process': ('process-instance',dict(process='runtime',host='host',interval='interval')),
        'load-program-memory': ('program-component',dict(component='source',process='destination',
                                                        host='host',interval='interval')),
        'begin-higher-authority-execution': ('execution-context',dict(
            subject='principal',component='source',runtime='runtime',reference='initiating-context',
            host='host',domain='authority-domain',interval='interval'))}
    identity = dict(subject='principal',execution='runtime',host='host',
                    domain='authority-domain',interval='interval')
    signatures.update({
        'adopt-execution-identity': ('execution-context',identity),
        'create-process-as-principal': ('process-instance',identity),
        'gain-scoped-authority': ('authority-scope',dict(subject='principal',reference='prior-scope',
            scope='expanded-scope',domain='authority-domain',host='host',interval='interval')),
        'change-session-controller': ('session-control',dict(session='session',subject='controller',
            service='service',domain='authority-domain',interval='interval'))})
    expected = {(k,q['variable']) for k in types & signatures.keys() for q in doc['records'][k]['Q']}
    coordinates = row.get('coordinates',[])
    require(len(coordinates)==len(expected) and {(c['record'],c['property']) for c in coordinates} == expected,
            'coordinate coverage '+d)
    for c in row.get('coordinates', []):
        evidence(c)
        signature = signatures[c['record']]
        if c['record'] == 'create-process-as-principal' and c['property'] == 'process-present':
            signature = signatures['create-paused-process']
        require((row.get('object_kind'),c['arguments']) == signature, 'coordinate signature '+d)
        require(c['record'] in types and c['world'] is None and c['entities'] is None and
                c['arguments'] and all(tc.name(k) and tc.name(v) for k,v in c['arguments'].items()),
                'coordinate roles only')
        require(any((q['variable'],q['value']) == (c['property'],c['value'])
                    for q in doc['records'][c['record']]['Q']), 'unbound coordinate result')
    if 'protect-package' in types:
        require(row.get('object_kind') in ('archive','attachment','document'), 'archive scope')
    if types & {'alter-package','publish-package'}:
        require(row.get('object_kind') in ('software-installer','software-package'), 'software package scope')


def generate(inputs, corpus=None):
    require(set(inputs) == set(INPUTS), 'input inventory mismatch')
    auth, selection, identity = (json.loads(inputs[k]) for k in INPUTS[:3])
    concepts = check_profile(identity)
    groups, _ = source_groups(corpus or MappingCorpus(), selection)
    catalog=json.loads(inputs['catalog.json'])
    ev.verify_catalog(groups,catalog)
    doc, registry, defs = model(auth, groups, json.loads(inputs['origins.json']))
    readings = library(doc)
    boundaries = json.loads(inputs['pair-boundaries.json'])
    restrictions = {(x['earlier'],x['later']):x['restriction'] for x in boundaries}
    audited = {(p['earlier'],p['later']) for p in readings['shared_variable_pairs']
               if p['canUnlock'] and (p['earlier'] in ev.WRITES | {'save-screen','create-paused-process',
                                      'launch-received-program'} or p['later']=='load-program-memory')}
    require(len(restrictions)==len(boundaries) and restrictions.keys()==audited and
            all(reason.strip() for reason in restrictions.values()), 'incomplete pair audit')
    for pair in readings['shared_variable_pairs']:
        pair_key = pair['earlier'],pair['later']
        if pair_key in restrictions:
            pair['restriction'] = restrictions.pop(pair_key)
    require(not restrictions, 'unresolved pair restriction')
    indexed = {key(x):x for x in placements(groups,selection)}
    total = sum(len(p['memberships']) for g in groups for p in g['procedures'])
    require(len(indexed)==total, 'duplicate source placement')
    counts, reviews, changes = Counter(), Counter(), Counter()
    relationships = set()
    unillustrated = {(b['definition'],k) for b in doc['bindings'] for k in b['records']}
    seen_reviews = set()
    assessed, outcomes, delta, identities = set(), Counter(), Counter(), Counter()
    coverage = Counter()
    for i,row in enumerate(read_rows(inputs['placements.jsonl']),1):
        source = indexed.pop(key(row), None)
        require(source, 'duplicate or stale placement')
        validate_row(row, source, auth, doc)
        counts['illustrations'] += bool(row['types'])
        counts['links'] += len(row['types'])
        counts['fields'] += len(row.get('fields',[]))
        counts['coordinates'] += len(row.get('coordinates',[]))
        if row['types']:
            unillustrated.difference_update((row['definition'], k) for k in row['types'])
            relationships.add((row['relationship'],row['revision']))
        identities.update(x['origin'] for x in row.get('support',{}).values())
        if row.get('assessment'):
            case = row['assessment']
            require(case['line']==i,'review line drift')
            context = None
            if row['technique'] in ev.SIX:
                text = catalog[row['relationship']]['description']
                context = dict(catalog_references=sorted({v.upper() for v in ev.CVE.findall(text)}),
                               affected_version='unassessed',exposure='unassessed',
                               remediation='unassessed',ownership='unassessed')
            require(case.get('applicability')==context,'applicability context drift')
            require(row['source_sha256'] not in assessed, 'duplicate reassessment')
            assessed.add(row['source_sha256'])
            outcomes[case['decision']] += 1
            coverage[case['population']] += 1
            prior_set = set(case['before']['types'])
            links = set(row['types'])
            delta['added'] += len(links-prior_set)
            delta['removed'] += len(prior_set-links)
        if row.get('review'):
            review = row['review']
            require(row['source_sha256'] not in seen_reviews, 'duplicate review')
            seen_reviews.add(row['source_sha256'])
            reviews[review['population']+'/'+review['status']] += 1
            old, new = set(review['before']['types']), set(ev.prior(row)['types'])
            changes['links_added'] += len(new-old)
            changes['links_removed'] += len(old-new)
            changes['new_illustrations'] += bool(new and not old)
            changes['withdrawn_illustrations'] += bool(old and not new)
    require(assessed==auth['assessment_population'].keys(), 'incomplete reassessment')
    require(seen_reviews == auth['review_populations'].keys(), 'incomplete review population')
    require(not indexed, 'incomplete placements')
    require(not unillustrated, 'projection lacks supporting placement '+str(unillustrated))
    summary = dict(schema=SCHEMA, revision=doc['revision'], baseline_overlay=auth['baseline'],
                   overlay_sha256=tc.digest(doc), atlas=selection['release'], profile=identity['profile'],
                   concepts=concepts, techniques=len(groups)+len(selection['empty']), populated=len(groups),
                   empty=len(selection['empty']), definitions=len(defs), bindings=len(doc['bindings']),
                   records=len(doc['records']), variables=len(registry), placements=total,
                   unplaced=sum(not p['memberships'] for g in groups for p in g['procedures']),
                   illustrated_relationships=len(relationships), **counts, comparison=readings['summary'],
                   review=reviews, changes=changes, review_parent=auth['review_parent'],
                   assessed=coverage, decisions=outcomes, link_delta=delta, link_origin=identities, occurrence='unassessed', availability='undetermined',
                   computation='Local equality comparison. Verify the matching native receipt separately.')
    files = dict(inputs)
    files.update({k:pretty(v) for k,v in zip(OUTPUTS,(doc,registry,readings,summary),strict=True)})
    files['integrity.json'] = pretty(dict(schema=SCHEMA, files={k:sha(v) for k,v in files.items()}))
    return files


def write_new(out, payload):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    for name, raw in payload.items():
        (out/name).write_bytes(raw)


def rebuild(directory, out):
    files = generate({k:(Path(directory)/k).read_bytes() for k in INPUTS})
    write_new(out, files)
    return json.loads(files['summary.json'])
