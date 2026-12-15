"""Installed-resource tests. All reads and revision publication run offline."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import unittest

from mc_atlas import MappingCorpus, MappingProject, read_atlas, render_navigator
from mc_atlas import tagging
from mc_atlas.checks import check
from mc_atlas.cli import main
from mc_atlas.navigator import ASSETS
from mc_atlas.navigator.inputs import SCHEMA

RELEASE = '725baefaebc57f5d25e11d7d13666c4236d1cb8fd8dec6ee8c92c460fe6c861f'


class Enterprise(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = MappingCorpus()

    def test_published_scope_and_counts(self):
        self.assertEqual(self.corpus.verify(), dict(revision=RELEASE, entries=706, populated=619,
            empty=87, procedures=17636, placed=16988, unplaced=648, maneuvers=2345,
            memberships=24506, citation_edges=24145, warrants=13939))
        self.assertEqual(Counter(r["state"] for r in self.corpus.techniques()),
                         dict(complete=433, unresolved=186, empty=87))

    def test_examples_unchanged_including_release_ids(self):
        c = MappingCorpus(examples=True)
        self.assertEqual(len(c.chosen), 619)
        for tid in tagging.inventory.TECHNIQUES:
            base = tagging.DATA / 'examples' / tid / 'releases'
            self.assertEqual(self.corpus.atlas(tid), read_atlas(base))
            self.assertEqual(len(c.versions[tid]), 1)
            self.assertEqual(c.resolve(tid,(base/'CURRENT').read_text().strip()),c.resolve(tid))

    def test_every_map_and_editable_roster(self):
        from mc_atlas.revision import _rows, decisions
        from mc_atlas.tag_map import render
        seen = set()
        for tid, atlas in self.corpus.items():
            g, = atlas['techniques']
            self.assertEqual(g['id'], tid)
            self.assertEqual(self.corpus.atlas(tid), atlas)
            rows = _rows(atlas)
            tagging.validate(decisions(atlas, rows), rows, final=True)
            self.assertIn('class="diagram"',render(atlas))
            self.assertEqual(len(seen.intersection(p['id'] for p in rows)), 0)
            seen.update(p['id'] for p in rows)
        self.assertEqual(len(seen), 17636)

    def test_qualified_references(self):
        refs = list(self.corpus.references("T1614"))
        self.assertEqual(len({(r["relationship"], r["definition"]) for r in refs}), len(refs))
        self.assertTrue(all(r["origins"][0]["corpus"] == RELEASE for r in refs))
        self.assertTrue(any(e["warrant"] == "9117a2750e37b985e932d973" and e["fetch"].startswith("2aaf10")
                            for r in refs for e in r["evidence"]))

    def test_alternate_passages_are_bound_individually(self):
        base = self.corpus.atlas("T1614")
        def bindings(a):
            for row in a["techniques"][0]["procedures"]:
                for e in row["citations"]:
                    for w in e["warrants"]:
                        if "alternate_fetch" in w:
                            alt, = [x for x in e["alternates"] if x.get('w')==w['w']]
                            yield row,e,w,alt,a["fetches"][w["alternate_fetch"]]
        self.assertEqual(len(list(bindings(base))), 11)
        for index,field in [(0,'id'),(0,'revision'),(1,'id'),(2,'alternate_fetch'),(2,'edition'),
                            (2,'parser'),(2,'start'),(2,'end'),(2,'locator'),(2,'block_sha256'),
                            (2,'w'),(3,'id'),(3,'citation_id'),(3,'identity'),(3,'w'),(3,'fetch'),
                            (3,'edition'),(3,'claim'),(4,'edition'),(4,'status'),(4,'url'),(4,'request_url')]:
            with self.subTest(index=index, field=field):
                data = deepcopy(base)
                next(bindings(data))[index][field] = 5 if field in ('start','end') else '0'*64
                with self.assertRaises(ValueError):
                    check(data)
        data = deepcopy(base)
        _,edge,w,alt,_ = next(b for b in bindings(data) if len(b[1]["alternates"])>1)
        w["end"] = alt["end"] = w["end"]+1
        with self.assertRaisesRegex(ValueError,'witness'):
            check(data)

    def test_offline_publication_selection_and_integrity(self):
        with TemporaryDirectory() as tmp:
            p=MappingProject("T1614",tmp)
            p.initialize(installed=True)
            before=self.corpus.atlas(p.technique)
            review=p.review()
            review["maneuvers"][0]["name"]="New local definition"
            p.save_review(review)
            p.preview()
            target=p.publish()
            updated=MappingCorpus(tmp)
            g=updated.atlas("T1614")["techniques"][0]
            self.assertEqual(g["cores"][0]["name"],"New local definition")
            self.assertEqual(g["procedures"],before['techniques'][0]['procedures'])
            self.assertEqual(updated.atlas("T1614",RELEASE[:12]),before)
            self.assertEqual(updated.atlas("T1614",target.name),p.atlas())
            with self.assertRaises(ValueError):
                updated.resolve('T1614','bogus')
            next(row for row in review["procedures"] if row["claims"])["claims"][0]["claim"]="changed"
            p.save_review(review)
            with self.assertRaisesRegex(ValueError,'Frozen evidence'):
                p.publish()
            self.assertEqual(p.release(),target)
            with (p.folder/"base.json").open("ab") as f:
                f.write(b' ')
            with self.assertRaisesRegex(ValueError,'Frozen publication'):
                p.publish()

    def test_cli_list_and_export(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()) as out:
            main(['list','--json','--root',tmp])
            self.assertEqual(len(json.loads(out.getvalue())),706)
            path=Path(tmp)/'out.json'
            main(['export','T1105','--out',str(path),'--root',tmp])
            self.assertEqual(read_atlas(path),self.corpus.atlas('T1105'))
            self.assertEqual(next(self.corpus.search('T1105'))['technique'],'T1105')

    @unittest.skipUnless(shutil.which('node'), 'Requires Node')
    def test_no_cross_platform_join_false_span_or_conflicted_hit(self):
        facts=dict(schema=SCHEMA,implementations=[
            dict(id='win',technique='T1124',maneuver='m',platforms=['Windows']),
            dict(id='both',technique='T1124',maneuver='m')],
            observables=[dict(id='linux',spans=['m'],platforms=['Linux'])],
            telemetry=[dict(id='on',implementation='win',status='available'),
                       dict(id='off',implementation='win',status='unavailable')],
            rules=[dict(id='direct',observables=['linux'],spans=['m'],implementations=['win']),
                   dict(id='incompatible',observables=['linux'],spans=['m'],platforms=['Windows'])],
            validations=[dict(id='v',implementation='both',rule='direct',result='pass',platforms=['Windows'])])
        html=render_navigator(root=None,examples=False,evidence=[facts])
        model=html.split('id="data">')[1].split('</script>')[0]
        subprocess.run(['node','-e',"""
const assert=require('node:assert/strict'), {project,measure}=require(process.argv[1]);
const d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const projectOn=os=>project(d,d.chosen,os,'','').cells.get('T1124');
const p=projectOn(''), win=p.groups.get('win')[0], both=p.groups.get('both')[0];
assert.deepEqual(win.rules.map(r=>r.id),['direct']);
assert.equal(win.spans.length,0);
assert.deepEqual(both.spans.map(r=>r.id),['direct']);
assert.equal(p.band,1);
assert.equal(measure(p,'validate').n,0);
assert.equal(measure(p,'observe').n,0);
assert.equal(measure(p,'observe').conflicts,1);
assert.equal(projectOn('Windows').band,0);
assert.equal(projectOn('Linux').groups.size,1);
""", str(ASSETS/'engine.js')],input=model,text=True,check=True)

    @unittest.skipUnless(shutil.which('node'), 'Requires Node')
    def test_full_matrix_identity_union(self):
        html=render_navigator(root=None)
        model=html.split('id="data">')[1].split('</script>')[0]
        subprocess.run(['node','-e',"""
const assert=require('node:assert/strict'), {project}=require(process.argv[1]);
const d=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const g=project(d,d.chosen,'','','');
const pooled=g.pool([...g.headers.values()].flatMap(p=>p.ids));
assert.equal(pooled.entries.length,706);assert.equal(pooled.procedures,17636);
assert.equal(pooled.cores,2345);assert.equal(pooled.memberships,24506);
assert.equal(pooled.groups.size,0);
""", str(ASSETS/'engine.js')],input=model,text=True,check=True)

    def test_import_coordinates_and_summary(self):
        from hashlib import sha256
        for tid in ("T1124", "T1614"):
            data = self.corpus.atlas(tid)
            group, = data["techniques"]
            proof = next(ev for ref in self.corpus.references(tid) for ev in ref["evidence"])
            basis = [proof[k] for k in ("citation", "edition", "parser", "locator", "start", "end")]
            self.assertEqual(sha256(json.dumps(basis).encode()).hexdigest()[:24], proof["warrant"])
            w = next(w for p in group["procedures"] for e in p["citations"]
                     for w in e["warrants"] if "alternate_fetch" not in w)
            w["end"] += 1
            with self.assertRaisesRegex(ValueError, "witness"):
                check(data)
            w["end"] -= 1
            check(data)
            group["counts"]["warrants"] = 0
            with self.assertRaisesRegex(ValueError, "warrants"):
                check(data)

    def test_partial_map_publication_and_cache(self):
        from mc_atlas import render_html, render_md
        data = self.corpus.atlas("T1614")
        group, = data["techniques"]
        row, = [p for p in group["procedures"] if not p["memberships"]]
        group["procedures"].remove(row)
        citation, = row["citations"]
        for receipt in [citation, *citation["alternate_attempts"]]:
            del data["fetches"][receipt["fetch"]]
        counts = group["counts"]
        del counts["edge_statuses"]["unavailable"]
        for name in ("source_urls", "citation_edges", "procedures", "unplaced"):
            counts[name] -= 1
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"partial.json"
            path.write_text(json.dumps(data))
            local = MappingCorpus(atlases=[path])
            project = MappingProject("T1614", tmp)
            project.initialize(corpus=local)
            project.publish()
            project.verify()
            for lib in (local, MappingCorpus(tmp)):
                row = next(t for t in lib.techniques() if t["id"] == "T1614")
                self.assertEqual((row["state"], row["roster_complete"]), ("partial", False))
                self.assertEqual(row["counts"]["placed"], 27)
                row["counts"]["edge_statuses"].clear()
            reread = MappingCorpus(atlases=[path])
            self.assertEqual(next(t for t in reread.techniques() if t["id"]=="T1614")["counts"], counts)
            for render in (render_html.render, render_md.render):
                self.assertIn("Partial roster", render(project.atlas()))
                self.assertNotIn(data["method"]["scope"], render(project.atlas()))
