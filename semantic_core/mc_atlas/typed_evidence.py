"""Evidence for the R4 placement review. No source retrieval or fuzzy joins."""
from hashlib import sha256
import re
from .typed_conditions import require, digest

SIX = frozenset('T1068 T1190 T1203 T1210 T1211 T1212'.split())
WRITES = frozenset(('record-collection','save-audio','retain-incoming-file'))
LIFECYCLE = frozenset(('load-program-memory','launch-received-program'))
CVE = re.compile(r'\bCVE-\d{4}-\d{4,}\b',re.I)


def fingerprint(text):
    return sha256(text.encode('utf-8')).hexdigest()


def prior(row):
    return row['assessment']['before'] if 'assessment' in row else row


def population(row):
    previous = prior(row)
    if len(previous['types']) > 1:
        return 'multi'
    if row.get('review',{}).get('status') == 'hold' or row['technique'] in SIX:
        return 'flagged'
    if row.get('assessment'):
        return 'control'


def verify_catalog(groups, catalog):
    seen = set()
    for g in groups:
        for row in g['procedures']:
            key = row['id']
            require(key in catalog and key not in seen, 'missing or duplicate catalog relationship')
            seen.add(key)
            original = catalog[key]
            require(original.keys()=={'revision','description'} and
                    original['revision']==row['revision'] and
                    fingerprint(original['description'])==row['description_sha256'],
                    'catalog description or revision drift '+key)
    require(seen==catalog.keys(), 'unexpected catalog relationship')


def review_decision(before, types):
    if not before:
        return 'admit' if types else 'hold'
    return ('retain' if set(before)==set(types) else 'revise') if types else 'withdraw'


def supplementary(link, warrants):
    """Only a separately attributed span can extend a compact warrant."""
    extra = set()
    for item in link.get('passages', []):
        wid = item['warrant']
        require(wid in warrants and wid in link['evidence'], 'unbound supporting passage')
        ref = warrants[wid]
        require(item['edition']==ref['edition'] and item['parser']==ref['parser']
                and item['locator'].strip() and item['claim'].strip()
                and 0 <= item['start'] < item['end']
                and all(re.fullmatch('[0-9a-f]{64}',item[k]) for k in ('block_sha256','span_sha256')),
                'invalid supporting passage')
        extra.add(wid)
    return extra


def validate_references(refs, warrants, claim, record, *, catalog=False):
    """Per-target references must resolve in that finding's own witness set."""
    allowed = set(warrants)
    if catalog:
        allowed.add('catalog')
    require(isinstance(refs, list) and refs and len(refs) == len(set(refs))
            and set(refs) <= allowed and claim.strip(), 'invalid record evidence ' + record)


def validate_support(row, source, auth):
    key = row['source_sha256']
    links = row.get('support',{})
    require(isinstance(links,dict) and set(links)==set(row['types']), 'link coverage mismatch')
    warrants = {w['w']:w for w in source['warrants']}
    supported = {k for k,w in warrants.items() if w['support']=='supported' and 'm' in w['elements']}
    assessment = row.get('assessment')
    group = population(row)
    require((assessment is not None)==bool(group) and
            auth['assessment_population'].get(key)==group, 'review membership drift')
    if assessment:
        before = assessment['before']
        require(assessment['population']==group and assessment['source_sha256']==key
                and assessment['decision']==review_decision(before['types'], row['types'])
                and assessment['reason']==row['rationale'] and row['row_specific'] is True
                and assessment['reason'].strip() and sorted(assessment['checked'])==sorted(warrants),
                'review outcome or evidence mismatch')
        require(assessment['support_sha256']==digest(ordered_support(links)),
                'link evidence changed without review')
        require(assessment['prior_sha256']==digest(before),'previous placement drift')
    elif len(links)>1:
        raise ValueError('multi-type links require a review')
    for record,link in links.items():
        refs = link['evidence']
        validate_references(refs, warrants, link['claim'], record, catalog=True)
        expected = 'control' if group=='control' else 'individual' if group else 'inherited'
        require(link['origin']==expected, 'evidence origin mismatch')
        for k in ('actor','object','branch'):
            val = link[k]
            require(val is None or (isinstance(val,str) and val.strip()), 'invalid local role')
        extra=supplementary(link,warrants)
        if source['original']['basis']=='report':
            require('catalog' not in refs, 'report claim lacks mechanism support '+record)
        if 'catalog' not in refs:
            require(bool(set(refs)&(supported|extra)), 'report claim lacks mechanism support '+record)
        require(link.get('attribution','scoped') in ('scoped','disputed'),
                'unknown attribution status')
        if link.get('attribution')=='disputed':
            require(link.get('disagreement') and link['disagreement']['resolution']=='unresolved'
                    and link['disagreement']['alternatives'], 'missing conflict evidence')
    return supported | {s['warrant'] for link in links.values() for s in link.get('passages',[])}


def ordered_support(links):
    """Evidence sets do not encode order. The surrounding record key owns the evidence."""
    ordered = {}
    for k,v in links.items():
        item = dict(v,evidence=sorted(v['evidence']))
        if 'passages' in v:
            item['passages'] = sorted(v['passages'],key=digest)
        ordered[k] = item
    return ordered


def same_participant(left, right):
    """Roles are local to a claim. Equality requires explicit, complete scoped IDs."""
    names=('world','context','actor','object','branch','interval')
    def known(x):
        return isinstance(x,str) and x.strip().lower() not in ('','?','*','unknown','unresolved','unspecified','unbound')
    if any(not known(row.get(key)) for row in (left,right) for key in names):
        return 'unresolved'
    return 'same' if all(left[k]==right[k] for k in names) else 'different'


POLICY_SHA256 = '1f90924b72bded4e0bcf343bd865023a782acfe9274d24b2f564d59a7b08a77b'


def qualification(reader, path=None):
    """Verify the exact exception against the immutable selection before filtering."""
    import json
    from importlib.resources import files
    from . import typed_build as build
    path = path or files('mc_atlas').joinpath('data', 'reports', 'qualification.json')
    raw = path.read_bytes()
    require(build.sha(raw) == POLICY_SHA256, 'missing or invalid R4-E01 policy')
    policy = json.loads(raw)
    require(policy['integrity'] == build.sha(reader._assets['integrity.json'])
            and policy['mapping'] == reader._doc['revision'], 'R4-E01 selection mismatch')
    key = policy['membership']
    hits = [row for row in build.read_rows(reader._assets['placements.jsonl'])
            if row['source_sha256'] == key['source_sha256']]
    require(len(hits) == 1 and key.items() <= hits[0].items()
            and hits[0]['types'].count(policy['record']) == 1
            and hits[0]['support'][policy['record']]['evidence'] == ['catalog'],
            'R4-E01 link mismatch')
    return policy


def active_bindings(active):
    return {(b['technique'], b['definition']): set(b['records'])
            for b in active['bindings']} if active else {}


def illustrated(row, allowed):
    return bool(row['types']) and set(row['types']) <= allowed.get(
        (row['technique'], row['definition']), set())


class ActiveSelection:
    """Resolve active projections once. Never carry a historical warrant into a report."""
    def __init__(self, reader, corpus, *, join=False):
        from . import MappingCorpus
        self.policy = qualification(reader)
        selection = reader.data('selection.json')
        self.pins = selection['maps']
        self.identity = 'packaged'
        self.omit = set()
        if corpus is None and not join:
            # Reports need bindings, not the text of historical sources. Check the
            # complete approved source archive without decompressing all 619 maps.
            packaged = MappingCorpus()
            require(sha256(packaged.archive.read_bytes()).hexdigest() ==
                    'a8e5e8c0e4191f34d20271b4d96f771713ad41d5a26c56ca34932945df89725b'
                    and packaged.revision == selection['release']
                    and packaged.manifest['published'] == selection['atlas']
                    and packaged.manifest['catalog'] == selection['catalog']
                    and packaged.chosen == {k: v['key'] for k, v in self.pins.items()},
                    'Enterprise selection drift')
            for tid, pin in self.pins.items():
                source = packaged.versions[tid][pin['key']]
                require((source.get('review'), source.get('release')) ==
                        (pin['review'], pin['publication']), 'Enterprise provenance drift')
            active = reader._doc
        else:
            groups, active, _, report = reader._selection(corpus if corpus is not None else MappingCorpus())
            self.groups, self.omit = groups, set(report['map_drift'])
            if corpus is not None:
                from .typed_conditions import source_hash
                # Include untyped definitions. Replacements affect identity but
                # cannot transfer membership support or reviewed projections.
                pairs = [[self.pins[g['id']]['key'], source_hash(core)]
                         for g in groups for core in g['cores']]
                for tid in sorted(self.omit | (corpus.chosen.keys() - self.pins.keys())):
                    key = corpus.chosen.get(tid)
                    if key is None:
                        continue
                    cores = (corpus.atlas(tid)['techniques'][0]['cores']
                             if key in corpus.versions.get(tid, {}) else [])
                    # A locally unavailable key has no resolvable definition digest.
                    pairs.extend([[key, source_hash(core)] for core in cores] or [[key, None]])
                self.identity = digest(sorted(pairs))
            else:
                require(not self.omit, 'Enterprise selection drift')
        self.allowed = active_bindings(active)


class EvidenceIndex:
    """Membership and record lookups share one relation keyed by exact source and target."""
    def __init__(self, reader, corpus=None):
        from collections import Counter, defaultdict
        from copy import deepcopy
        selection = ActiveSelection(reader, corpus, join=True)
        self.identity = selection.identity
        self.policy = selection.policy
        self._forward, self._reverse = defaultdict(list), defaultdict(list)
        self.memberships = {}
        self.unplaced = [
            dict(technique=g['id'], map_key=selection.pins[g['id']]['key'],
                 relationship=p['id'], revision=p['revision'], reason=p['catalog_open'],
                 alternatives=p['alternatives'])
            for g in selection.groups for p in g['procedures'] if not p['memberships']]
        auth = reader.data('authoring.json')
        counts = Counter()
        for row in reader._joined(selection.groups, omit=selection.omit):
            source = row['source_sha256']
            require(source not in self.memberships, 'duplicate membership')
            self.memberships[source] = row
            if not row['types']:
                continue
            require(illustrated(row, selection.allowed), 'inactive link')
            validate_support(row, row, auth)
            witnesses = {w['w']: w for w in row['warrants']}
            for record, support in row['support'].items():
                excluded = (source == self.policy['membership']['source_sha256']
                            and record == self.policy['record'])
                link = {k: row[k] for k in self.policy['membership']}
                refs = support['evidence']
                basis = 'report' if 'catalog' not in refs else 'mixed' if len(refs) > 1 else 'catalog'
                link.update(technique=row['technique'], record=record, support=support,
                            definition_sha256=auth['sources'][row['definition']][1],
                            warrants=[witnesses[k] for k in refs if k != 'catalog'],
                            basis=basis, occurrence=row['occurrence'],
                            qualification=self.policy['id'] if excluded else None)
                # Both directions share a validated snapshot, isolated from public rows.
                snapshot = deepcopy(link)
                self._forward[source].append(snapshot)
                self._reverse[record].append(snapshot)
                counts[basis] += 1
                counts['links'] += 1
                counts['eligible'] += int(not excluded)
        self.summary = dict({k: counts[k] for k in ('links', 'eligible', 'report', 'mixed', 'catalog')},
                            memberships=len(self.memberships),
                            illustrations=len(self._forward), unplaced=len(self.unplaced))

    @staticmethod
    def _read(rows, include_excluded):
        from copy import deepcopy
        return [deepcopy(r) for r in rows if include_excluded or not r['qualification']]

    def by_source(self, source_sha256, *, include_excluded=False):
        return self._read(self._forward.get(source_sha256, ()), include_excluded)

    def by_record(self, record, *, include_excluded=False):
        return self._read(self._reverse.get(record, ()), include_excluded)
