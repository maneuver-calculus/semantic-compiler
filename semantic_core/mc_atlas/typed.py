"""Verified reader, selection, export and native receipt support for Release 4."""
import gzip
from importlib.resources import files
import json
from pathlib import Path

from . import MappingCorpus, typed_conditions as tc
from . import typed_build as build, typed_evidence as evidence
from . import condition_readings as readings
from .typed_conditions import require
from .typed_pin import INTEGRITY_SHA256

PILOT = ('capture-screen','save-screen','rename-file','create-process',
         'create-paused-process','resume-process','suspend-process')


def verified_assets(root=None):
    root = root or files('mc_atlas').joinpath('data','r4')
    raw = root.joinpath('integrity.json').read_bytes()
    require(build.sha(raw) == INTEGRITY_SHA256, 'unrecognized mapping manifest')
    index = json.loads(raw)
    require(index['schema'] == build.SCHEMA and
            set(index['files']) == set(build.INPUTS + build.OUTPUTS), 'unexpected asset set')
    payload = {'integrity.json':raw}
    for name, digest in index['files'].items():
        data = root.joinpath(name).read_bytes()
        require(build.sha(data) == digest, 'mapping asset drift '+name)
        payload[name] = data
    build.check_profile(json.loads(payload['profile.json']))
    return payload


def render(registry, record):
    def condition(p):
        require(p['operator']=='equals','no renderer for threshold tests')
        return registry[p['variable']]['text'][p['value']]
    return dict(P=[condition(p) for p in record['P']],
                m=[x.replace('-',' ').capitalize()+'.' for x in record['m']],
                Q=[condition(p) for p in record['Q']], scope=record['note'])


def pilot(doc):
    """Preserve complete reviewed projections only. Deliberately reduce the library."""
    subset = {k:doc['records'][k] for k in PILOT}
    patterns = [p for r in subset.values() for side in ('P','Q') for p in r[side]]
    return dict(doc, records=subset, revision=doc['revision']+'-pilot',
                bindings=[b for b in doc['bindings'] if set(b['records']) <= set(PILOT)],
                roles=sorted({p['role'] for p in patterns}),
                primitives=sorted({m for r in subset.values() for m in r['m']}),
                variables={p['variable']:doc['variables'][p['variable']] for p in patterns})


class Reader:
    """One verified byte snapshot. Instantiate again to pick up a new installation."""
    def __init__(self, root=None):
        self._assets = verified_assets(root)
        self._doc = self.data('overlay.json')
        self._registry = self.data('registry.json')
        self._identity = self.data('profile.json')

    def data(self, name):
        return json.loads(self._assets[name])

    def verify(self):
        corpus = MappingCorpus()
        corpus.verify()
        generated = build.generate({k:self._assets[k] for k in build.INPUTS}, corpus)
        require(generated == self._assets, 'regeneration differed from installed mapping')
        return self.data('summary.json')

    def select(self, corpus):
        """Allow custom map choices to remove their own support, never transfer it."""
        return self._selection(corpus)[1:]

    def _selection(self, corpus):
        groups, changed = build.source_groups(corpus, self.data('selection.json'), strict=False)
        active, defs, report = tc.select_sources(self._doc, groups)
        report['map_drift'] = changed
        return groups, active, defs, report

    def evidence(self, corpus=None):
        """Build both directions of the qualified historical evidence index."""
        return evidence.EvidenceIndex(self, corpus)

    def illustrations(self, corpus):
        active, _, _ = self.select(corpus)
        allowed = evidence.active_bindings(active)
        for m in build.read_rows(self._assets['placements.jsonl']):
            if evidence.illustrated(m, allowed):
                yield m

    def _sources(self):
        return build.source_groups(MappingCorpus(), self.data('selection.json'))[0]

    def record(self, key):
        doc = self.data('overlay.json')
        record = doc['records'][key]
        return dict(record=key, rendered=render(self._registry,record),
                    patterns=record, projections=[b for b in doc['bindings'] if key in b['records']],
                    occurrence='unassessed', availability='undetermined')

    def explain(self, earlier, later, bindings=None):
        result = readings.explain(self._doc, earlier, later, bindings)
        result['overlay_sha256'] = tc.digest(self._doc)
        result['computation'] = 'Local equality on TYPE patterns. Entity comparisons are local checks.'
        for x in self.data('pair-boundaries.json'):
            if (earlier,later) == (x['earlier'],x['later']):
                result['restriction'] = x['restriction']
        for c in result['conditions']:
            p = c['requirement']
            c['text'] = self._registry[p['variable']]['text'][p['value']]
        return result

    def _joined(self, groups, *, omit=()):
        lookup = {build.key(x):x for x in build.placements(groups,self.data('selection.json'))}
        catalog = self.data('catalog.json')
        for x in build.read_rows(self._assets['placements.jsonl']):
            if x['technique'] in omit:
                continue
            source = lookup.pop(build.key(x))
            require(tc.digest(source)==x['source_sha256'], 'stale placement')
            yield {**x, **source, 'catalog_description':catalog[x['relationship']]['description']}
        require(not lookup, 'source coverage drift')

    def find(self, query):
        q = query.casefold()
        for row in self._joined(self._sources()):
            if any(q in k.casefold() for k in (row['subject'],row['relationship'],row['definition'],
                                                row['source_sha256'],row['catalog_description'],*row['types'])):
                yield row

    def export(self, out):
        """Export the exact reviewed inputs and generated views, including unplaced evidence."""
        groups = self._sources()
        auth = self.data('authoring.json')
        pins = self.data('selection.json')['maps']
        def crosswalk():
            for g in groups:
                for core in g['cores']:
                    d = core['id']
                    scope, rr, reason = auth['decisions'][d]
                    yield dict(technique=g['id'],map_key=pins[g['id']]['key'],definition=d,
                               definition_sha256=tc.source_hash(core),original=core,
                               decision=scope,records=rr,reason=reason,batch=auth['sources'][d][2])
        def unplaced():
            for g in groups:
                for p in g['procedures']:
                    if not p['memberships']:
                        yield dict(technique=g['id'], map_key=pins[g['id']]['key'], relationship=p['id'],
                                   revision=p['revision'], subject=p['subject'], reason=p['catalog_open'],
                                   alternatives=p['alternatives'])
        views = {k:render(self._registry,v) for k,v in self._doc['records'].items()}
        payload = {**self._assets, 'rendered.json':build.pretty(views),
                   'crosswalk.jsonl':build.lines(crosswalk()), 'unplaced.jsonl':build.lines(unplaced()),
                   'memberships.jsonl':build.lines(self._joined(groups))}
        payload['export-hashes.json'] = build.pretty({k:build.sha(v) for k,v in payload.items()})
        build.write_new(out, payload)
        return dict(folder=str(out), files=len(payload), revision=self._doc['revision'])

    def native(self, path, *, small=False, verify=False):
        doc = pilot(self._doc) if small else self._doc
        path = Path(path)
        if verify:
            with gzip.open(path,'rb') as stream:
                result = json.load(stream)
        else:
            from mc_ontology import require_ontology, OntologyDependencyError
            try:
                require_ontology()
            except OntologyDependencyError as exc:
                raise ValueError(str(exc)) from exc
            require(not path.exists(), 'receipt already exists')
            active, defs, report = tc.select_sources(doc,self._sources())
            require(active == doc and not report['stale'], 'source drift')
            result = tc.compile_overlay(doc, defs)
        summary = readings.check_native(doc,result,self._identity)
        if not verify:
            with path.open('xb') as stream:
                stream.write(gzip.compress(build.encode(result),mtime=0))
        return summary


def parser(sub):
    main = sub.add_parser('typed', help='Release 4 reviewed maneuver records and placements')
    actions = main.add_subparsers(dest='action',required=True)
    actions.add_parser('summary', help='show the verified packaged selection')
    actions.add_parser('verify', help='rebuild and compare against the installed atlas')
    actions.add_parser('show', help='render one maneuver record').add_argument('record')
    actions.add_parser('find', help='find placements and their evidence').add_argument('query')
    pair = actions.add_parser('explain', help='compare conditions under assumed or explicit bindings')
    pair.add_argument('earlier')
    pair.add_argument('later')
    pair.add_argument('--bindings', type=Path, help='JSON file keyed by Q0, P0, etc.')
    actions.add_parser('export', help='create the authoring and reading snapshot').add_argument('out',type=Path)
    regen = actions.add_parser('rebuild', help='build from exported decisions into a new folder')
    regen.add_argument('inputs',type=Path)
    regen.add_argument('out',type=Path)
    for command in ('compile','check-receipt'):
        p = actions.add_parser(command, help=command+' a native .json.gz receipt')
        p.add_argument('path',type=Path)
        p.add_argument('--pilot',action='store_true',help='use the seven-record regression library')


def dispatch(args):
    reader = Reader()
    a = args.action
    if a == 'summary':
        answer = reader.data('summary.json')
    elif a == 'verify':
        answer = reader.verify()
    elif a == 'show':
        answer = reader.record(args.record)
    elif a == 'find':
        answer = list(reader.find(args.query))
    elif a == 'explain':
        bindings = json.loads(args.bindings.read_bytes()) if args.bindings else None
        answer = reader.explain(args.earlier,args.later,bindings)
    elif a == 'export':
        answer = reader.export(args.out)
    elif a == 'rebuild':
        answer = build.rebuild(args.inputs,args.out)
    else:
        answer = reader.native(args.path,small=args.pilot,verify=a=='check-receipt')
    print(json.dumps(answer,indent=2,ensure_ascii=False))
