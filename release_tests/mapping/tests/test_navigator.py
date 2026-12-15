"""Portable acceptance fixtures, with optional Node checks of the actual lens engine."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from mc_atlas import MappingProject, render_navigator, write_navigator
from mc_atlas.navigator import ASSETS
from mc_atlas.navigator.inputs import SCHEMA
from mc_atlas.navigator.matrix import matrix
from mc_atlas.navigator.sources import _snapshot
from mc_corpus import catalog


def model(**options):
    html = render_navigator(root=None, enterprise=False, **options)
    return json.loads(html.split('id="data">')[1].split('</script>')[0])


def fixture(ids, size=1):
    """Synthetic partial rosters on arbitrary catalog entries, independent of examples."""
    groups = []
    for tid in ids:
        cid = tid + '-sample'
        rows = [dict(id=f'{tid}-{i}', subject=f'Example {i}', technique=tid,
                     memberships=[dict(core=cid, variant='same', rationale='sample',
                                       basis='catalog', warrants=[])],
                     catalog_open=None, catalog_cores=[cid], status='placed',
                     evidence='catalog only', citations=[]) for i in range(size)]
        groups.append(dict(id=tid, name=tid, procedures=rows,
            cores=[dict(id=cid, name='Sample', P='context', m='read', Q='value',
                        procedures=[p['id'] for p in rows])],
            counts=dict(procedures=size, memberships=size, placed=size, unplaced=0,
                        multi=0, citation_edges=0, report_procedures=0)))
    return dict(schema='mc-tag-atlas/1', date='2026-12-14', fetches={}, techniques=groups,
                catalog=dict(commit=catalog.COMMIT, sha256=catalog.BUNDLE_SHA256,
                             collection=catalog.COLLECTION, release=catalog.RELEASE))


class Navigator(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def save(self, data, name='atlas.json'):
        target = self.root / name
        target.write_text(json.dumps(data))
        return target

    def test_empty_and_pinned_structure(self):
        d = model(examples=False)
        self.assertFalse(d['chosen'])
        self.assertEqual(len(d['index']['tactics']), 15)
        self.assertEqual(len(d['index']['rows']), 706)
        with self.assertRaisesRegex(ValueError, 'digest'):
            model(bundle=self.save({}))

    def test_examples_and_historical_release(self):
        d = model()
        self.assertEqual(set(d['chosen']), {'T1124', 'T1082', 'T1614.001'})
        self.assertTrue(all(d['versions'][t][k]['reviewed'] for t, k in d['chosen'].items()))
        older = Path(__file__).resolve().parents[1] / 'atlas'
        d = model(examples=False, atlases=[older])
        self.assertEqual(len(d['chosen']), 3)
        self.assertFalse(d['facts']['identities'])

    def test_current_add_duplicate_revise_remove_and_cache(self):
        # Simulate a fourth published project using the real manifest identity scheme.
        import hashlib
        project = MappingProject('T1614', self.root)
        releases = project.folder / 'releases'
        releases.mkdir(parents=True)
        def publish(size):
            data = fixture(['T1614'], size)
            files = {'atlas.json': json.dumps(data).encode(), 'atlas.md': b'',
                     'atlas.html': b'', 'map.html': b''}
            meta = dict(schema=data['schema'], techniques=['T1614'],
                        files={k: hashlib.sha256(v).hexdigest() for k, v in files.items()})
            key = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()
            dest = releases / key
            dest.mkdir()
            for k, v in files.items():
                (dest / k).write_bytes(v)
            (dest / 'manifest.json').write_text(json.dumps(dict(meta, release_id=key)))
            (releases / 'CURRENT').write_text(key)
            return dest
        def read(**options):
            html = render_navigator(root=self.root, enterprise=False, **options)
            d = json.loads(html.split('id="data">')[1].split('</script>')[0])
            return [d['versions'][t][key] for t, key in d['chosen'].items()]
        old = publish(2)
        a = read(atlases=[old, old])
        self.assertEqual(len(a), 4)
        hits = _snapshot.cache_info().hits
        publish(5)
        b = read()
        self.assertGreaterEqual(_snapshot.cache_info().hits - hits, 3)
        self.assertEqual(sum(v['variants'] for v in b)-sum(v['variants'] for v in a), 3)
        self.assertEqual(read(atlases=[old], select={'T1614':'Workspace'}), b)
        (releases / 'CURRENT').unlink()
        self.assertNotIn('T1614', [v['id'] for v in read()])

    def test_scaling_and_no_identity_inference(self):
        ids = list(matrix()['rows'])[:400]
        path = self.save(fixture(ids, 12))
        d = model(examples=False, atlases=[path, path])
        self.assertEqual(len(d['chosen']), 400)
        self.assertFalse(d['facts']['identities'])
        self.assertEqual(sum(d['versions'][t][k]['variants'] for t,k in d['chosen'].items()),4800)

    def test_demo_isolation_and_html(self):
        self.assertNotIn('lab-sequence', render_navigator(enterprise=False))
        self.assertEqual(model(demo=True), model(demo=True))
        with self.assertRaises(ValueError):
            model(demo=True, evidence=[{}])
        with self.assertRaises(ValueError):
            model(evidence=[dict(schema=SCHEMA, synthetic=True)])
        dest = self.root / 'test.html'
        bad = '</script><img src=x>'
        write_navigator(dest, enterprise=False, evidence=[dict(schema=SCHEMA, implementations=[
            dict(id=bad, technique='T1124')])])
        self.assertNotIn(bad, dest.read_text())
        before = dest.read_bytes()
        with self.assertRaises(ValueError):
            write_navigator(dest, platform='unknown')
        self.assertEqual(dest.read_bytes(), before)

    def test_workspace_evidence_discovery_and_demo_isolation(self):
        (self.root / "evidence").mkdir()
        self.save(dict(schema=SCHEMA, implementations=[
            dict(id="workspace-only", technique="T1124")]), "evidence/site.json")
        self.assertIn("workspace-only", render_navigator(root=self.root, enterprise=False))
        self.assertNotIn("workspace-only", render_navigator(root=self.root, demo=True))

    def test_invalid_references_and_conflicts(self):
        for records in [
            dict(implementations=[dict(id='a', technique='T1124'),dict(id='a', technique='T1082')]),
            dict(rules=[dict(id='r', implementations=['ghost'])]),
            dict(validations=[dict(id='v', implementation='a', rule='r', result='pass')]),
            dict(implementations=[dict(id='a', technique='T1124', equivalent_to='a')]),
        ]:
            with self.assertRaises(ValueError):
                model(evidence=[dict(schema=SCHEMA, **records)])

    @unittest.skipUnless(shutil.which('node'), 'Node required for JS unit test')
    def test_scoped_lenses_and_unions(self):
        records = dict(schema=SCHEMA, implementations=[
            dict(id='p', technique='T1614', maneuver='A'),
            dict(id='s', technique='T1614.001', maneuver='A', equivalent_to='p'),
            dict(id='b', technique='T1614.001', maneuver='B'),
            dict(id='c', technique='T1082', maneuver='C', environment='Remote')],
            observables=[dict(id='o',spans=['A','B'])],
            rules=[dict(id='r',observables=['o'],spans=['A'], robustness=4)],
            validations=[dict(id='v',rule='r',implementation='s',result='fail')],
            groundings=[dict(grounding='g', observables=['o'],core='A',role='spanning')],
            telemetry=[dict(id='t',observable='o',status='available',environment='Lab')],
            chains=[dict(id='x',steps=['B','A'])])
        data = model(atlases=[self.save(fixture(['T1614']))], evidence=[records, records])
        subprocess.run(['node','-e',r"""
const assert=require('node:assert/strict');
const {project,measure}=require(process.argv[1]);
const d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const g=project(d,d.chosen,'','Lab','');
const parent=g.cells.get('T1614'), sub=g.cells.get('T1614.001');
assert.equal(parent.mapped.length,2);
assert.equal(parent.groups.size,2);
assert.equal(g.headers.get('discovery').groups.size,2);
assert.equal(g.cells.get('T1082').entries.length,0);
assert.equal(parent.band,1);
assert.equal(measure(parent,'observe').n,2);
assert.equal(measure(parent,'detect').n,1);
assert.equal(measure(parent,'robust').n,1);
assert.equal(measure(parent,'validate').n,1);
assert.equal(measure(g.pool(['T1614']),'validate').n,0);
assert.equal(measure(sub,'detect').segments.find(s=>s.id==='b').state,'unknown');
assert.equal(measure(parent,'chain').n,2);
assert.equal(g.related.get('oo').size,2);
assert.equal(sub.groups.get('b')[0].groundings[0].grounding,'g');
const remote=project(d,d.chosen,'','Remote','');
assert.equal(remote.all.groups.size,3);
assert.equal(measure(remote.all,'observe').known,0);
assert.equal(measure(remote.cells.get('T1082'),'chain').n,0);
""", str(ASSETS / 'engine.js')],input=json.dumps(data),text=True,check=True)

    @unittest.skipUnless(shutil.which('node'), 'Node required for JS unit test')
    def test_platform_scoped_gaps_and_sequence(self):
        records = dict(schema=SCHEMA, implementations=[
            dict(id='a',technique='T1124',platforms=['Windows','Linux']),
            dict(id='b',technique='T1124',platforms=['Linux'],maneuver='first'),
            dict(id='c',technique='T1614',platforms=['Windows'],maneuver='last')],
            rules=[dict(id='r',implementations=['a'],platforms=['Windows'])],
            gaps=[dict(id='g',kind='rule',implementation='a',platforms=['Linux'],basis='fixture')],
            chains=[dict(id='path',steps=['first','last'],platforms=['Windows'])])
        data = model(examples=False, evidence=[records])
        subprocess.run(['node','-e',r"""
const assert=require('node:assert/strict'), {project,measure}=require(process.argv[1]);
const d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const scoped=os=>project(d,d.chosen,os,'','');
const g=scoped('');
assert.equal(measure(g.all,'detect').n,1);
assert.equal(measure(g.all,'detect').conflicts,0);
assert.equal(measure(scoped('Linux').all,'detect').segments[0].state,'gap');
assert.equal(measure(scoped('Windows').all,'detect').n,1);
assert.equal(measure(g.all,'chain').n,1);
assert.deepEqual(g.chainSteps(d.facts.records.chains.path),[[],['T1614']]);
d.facts.records.gaps.g.platforms=['Windows'];
assert.equal(measure(scoped('').all,'detect').conflicts,1);
assert.equal(measure(scoped('').all,'detect').n,0);
""", str(ASSETS/'engine.js')], input=json.dumps(data), text=True, check=True)
