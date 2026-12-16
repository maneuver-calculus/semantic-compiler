"""Release 4 revision 2. Regressions on exact evidence and claim boundaries."""
from copy import deepcopy
from collections import Counter
import unittest
from mc_atlas import typed, typed_build as build, typed_evidence as ev, typed_conditions as tc
from mc_atlas.condition_readings import compare, explain


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reader = typed.Reader()
        cls.doc = reader.data('overlay.json')
        cls.auth = reader.data('authoring.json')
        cls.rows = list(build.read_rows(reader._assets['placements.jsonl']))
        cls.catalog = reader.data('catalog.json')
        needed = {build.key(cls.rows[i-1]) for i in (16444, 10437, 16507, 16323, 16451)}
        cls.sources = {build.key(r): r for r in build.placements(reader._sources(),
                       reader.data('selection.json')) if build.key(r) in needed}

    def check(self, row):
        build.validate_row(row, self.sources[build.key(row)], self.auth, self.doc)

    def test_reconciled_populations(self):
        cases = [x['assessment'] for x in self.rows if 'assessment' in x]
        self.assertEqual(len({c['source_sha256'] for c in cases}), 1813)
        self.assertEqual(Counter(c['population'] for c in cases), dict(multi=274,flagged=1221,control=318))
        self.assertEqual(Counter(c['decision'] for c in cases),
                         dict(admit=166,withdraw=2,hold=1178,retain=467))
        multi = [x for x in self.rows if len(ev.prior(x)['types'])>1]
        self.assertEqual(sum(len(r['support']) for r in multi),554)
        for r in multi:
            self.assertEqual(set(r['types']),set(r['support']))
            self.assertEqual(r['assessment']['population'],'multi')
        self.assertEqual(sum(bool(x['types']) for x in self.rows),8755)
        self.assertFalse(self.auth['decisions']['T1074-record'][1])
        self.assertEqual({i for i,r in enumerate(self.rows,1)
                         if r.get('assessment',{}).get('decision')=='withdraw'},{10203,13216})

    def test_historical_lifecycle_screen(self):
        cases = [r for r in self.rows if 'lifecycle' in r.get('assessment',{}).get('flags',[])]
        self.assertEqual(Counter(r['definition'] for r in cases),
                         {'T1055-host':65,'T1055.001-place':49,'T1620-load':25})
        self.assertTrue(all(r['assessment']['before']['status']=='row-hold' for r in cases))
        self.assertEqual(Counter(t for r in cases for t in r['types']),{'load-program-memory':92})
        self.assertTrue(all(r['assessment']['population']=='control' for r in cases))

    def test_catalog_text_bound_to_revision(self):
        row = self.rows[16443]
        source = self.sources[build.key(row)]
        key = row['relationship']
        pinned = self.catalog[key]
        groups = [dict(procedures=[dict(id=key,revision=row['revision'],
                                         description_sha256=source['description_sha256'])])]
        ev.verify_catalog(groups,{key:pinned})
        for k in ('revision','description'):
            with self.assertRaisesRegex(ValueError,'drift'):
                ev.verify_catalog(groups,{key:dict(pinned,**{k:pinned[k]+' '})})

    def test_evidence_is_keyed_by_record(self):
        row = deepcopy(self.rows[16443])
        links = row['support']
        self.assertEqual(links['offer-download']['evidence'], ['21bee666cd9c351cc3d1de6a'])
        self.assertEqual(links['retrieve-program']['evidence'], ['c705dea68ac43f33cc57dcf2'])
        row['types'].reverse()
        row['assessment']['checked'].reverse()
        row['support'] = dict(reversed(links.items()))
        self.check(row)
        a,b = links.values()
        a['evidence'],b['evidence'] = b['evidence'],a['evidence']
        with self.assertRaisesRegex(ValueError,'changed without review'):
            self.check(row)
        row['support'].pop('retrieve-program')
        with self.assertRaisesRegex(ValueError,'coverage'):
            self.check(row)
        row = deepcopy(self.rows[16506])
        row['support']['select-shortcut']['evidence'].reverse()
        self.check(row)

    def test_claim_dispute_and_independent_branches(self):
        opening = self.rows[16322]['support']['open-file']
        dispute = opening['disagreement']
        self.assertEqual((opening['attribution'],dispute['resolution']),('disputed','unresolved'))
        self.assertEqual(dispute['related_placement'],self.rows[16535]['source_sha256'])
        self.assertEqual(self.rows[16535]['types'],['request-launch'])
        self.assertEqual([x['locator'] for x in dispute['alternatives']],
                         ['page 8, paragraph 3','page 19, paragraph 3'])
        links = self.rows[16450]['support']
        self.assertEqual((len(links),len({tuple(x['evidence']) for x in links.values()})),(3,1))
        self.assertEqual(len({x['object'] for x in links.values()}),3)
        self.assertTrue(self.rows[16457]['support']['receive-file']['passages'])
        a,b = self.rows[16476]['support'].values()
        self.assertEqual(a['evidence'],b['evidence'])
        self.assertNotEqual(a['branch'],b['branch'])
        self.assertEqual(ev.same_participant(a,b),'unresolved')
        scope = dict(world='w',context='c',branch='b',interval='t',object='o',actor='a')
        self.assertEqual(ev.same_participant(scope,scope),'same')
        for k in scope:
            self.assertEqual(ev.same_participant(scope,dict(scope,**{k:'unknown'})),'unresolved')
            self.assertEqual(ev.same_participant(scope,dict(scope,**{k:'other'})),'different')

    def test_partial_warrant_requires_independent_support(self):
        for edit in ('missing','wrong-edition','empty'):
            row = deepcopy(self.rows[10436])
            link = row['support']['record-system-property']
            if edit=='missing':
                del link['passages']
            elif edit=='wrong-edition':
                link['passages'][0]['edition']='0'*64
            else:
                link['passages'][0]['end']=link['passages'][0]['start']
            row['assessment']['support_sha256']=tc.digest(ev.ordered_support(row['support']))
            with self.assertRaises(ValueError):
                self.check(row)

    def test_trigger_and_result_are_distinct(self):
        for i in (16297, 16330, 16384, 16428):
            self.assertIn('select-link',self.rows[i-1]['types'])
        for i in (16302,16324,16436,16545,16561,16689):
            self.assertFalse(self.rows[i-1]['types'])
        self.assertEqual(self.rows[16689]['types'], ['approve-content'])
        self.assertEqual(self.rows[16690]['types'], ['open-file'])
        records=self.doc['records']
        self.assertEqual(records['select-shortcut']['m'],['invoke-shortcut'])
        self.assertEqual({x['variable'] for x in records['open-file']['P']},
                         {'user-file-access','handler-compatible'})
        self.assertFalse(explain(self.doc,'offer-download','receive-file')['canUnlock'])

    def test_references_do_not_resolve_applicability(self):
        cases = [r for r in self.rows if r['technique'] in ev.SIX]
        refs = [x for x in cases if x['assessment']['applicability']['catalog_references']]
        self.assertEqual((len(cases),len(refs),len({x['relationship'] for x in refs})),(245,150,121))
        self.assertEqual(sum(bool(r['types']) for r in refs),8)
        for r in cases:
            ctx=r['assessment']['applicability']
            for k in ('affected_version','exposure','ownership','remediation'):
                self.assertEqual(ctx[k],'unassessed')

    def test_completed_write_same_file_only(self):
        record=self.doc['records']
        writes = {k for k,v in record.items() if v['m']==['write-file']}
        self.assertEqual(writes,ev.WRITES|{'save-screen'})
        for name in writes:
            self.assertEqual(len(record[name]['Q']),2)
            self.assertIn(('file-present','present'),{(q['variable'],q['value']) for q in record[name]['Q']})
        for name in ('receive-file','offer-download'):
            self.assertNotIn('file-present',{q['variable'] for q in record[name]['Q']})
        loc = dict(file='f',location='l',context='c',world='w',interval='t')
        for var in ('file-present','image-file','audio-file','collection-file','local-file'):
            self.assertEqual(compare(var,'present','present',loc,loc)['status'],'satisfied')
            for key in loc:
                for value in ('unbound',None,'other'):
                    self.assertEqual(compare(var,'present','present',loc,dict(loc,**{key:value}))['status'],
                                     'unresolved')
        for name in ev.WRITES:
            target='rename-file'
            conditions=record[name]['Q']
            q=next('Q'+str(i) for i,c in enumerate(conditions) if c['variable']=='file-present')
            p=next('P'+str(i) for i,c in enumerate(record[target]['P']) if c['variable']=='file-present')
            for other,want in ((loc,'satisfied'), (dict(loc,file='another'),'unresolved'),({},'unresolved')):
                result=explain(self.doc,name,target,{p:other,q:loc})
                self.assertEqual(next(c for c in result['conditions'] if c['clause']==p)['status'],want)

    def test_lifecycle_eligibility_and_authority(self):
        for earlier in ('create-process','create-paused-process','launch-received-program'):
            r=explain(self.doc,earlier,'load-program-memory')
            statuses = {c['requirement']['variable']:c['status'] for c in r['conditions']}
            self.assertEqual(statuses['process-present'],'satisfied')
            self.assertEqual(statuses['recipient-eligible'],'unresolved')
        for k in ('file-writable','script-evaluation-permitted','program-launch-permitted'):
            args = dict(subject='s',operation='o',resource='r',world='w',context='c',interval='t',domain='d')
            self.assertEqual(compare(k,'present','present',args,args)['status'],'satisfied')
            self.assertEqual(compare(k,'present','present',args,dict(args,domain='other'))['status'],'unresolved')
            self.assertEqual(compare(k,'higher','present',args,args)['status'],'unresolved')
