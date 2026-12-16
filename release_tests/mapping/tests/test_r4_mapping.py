"""Release 4 reader, admission and binding regressions. No graph dependency."""
from collections import Counter
from copy import deepcopy
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mc_atlas import MappingCorpus, typed, typed_build as build, typed_conditions as tc
from mc_atlas.condition_readings import compare, field_check, library, explain

HERE = Path(__file__).parent


class TypedMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = typed.Reader()
        cls.doc = cls.reader.data('overlay.json')
        cls.auth = cls.reader.data('authoring.json')
        cls.rows = list(build.read_rows(cls.reader._assets['placements.jsonl']))

    def test_vocabulary(self):
        registry = self.reader.data('registry.json')
        def clause(d,k,slot):
            self.assertIn(k,self.auth['decisions'][d][1])
            val = self.doc['records'][k][slot[0]][int(slot[1:])]
            return ((val['variable'],val['value'],val['operator']),
                    registry[val['variable']]['text'][val['value']])
        with (HERE/'r4-substitution.tsv').open(encoding='utf8') as f:
            panel = list(csv.reader(f,delimiter='\t'))
        self.assertEqual(len(panel),47)
        for d,k,s,e,j,t,a,why in panel:
            lhs,left = clause(d,k,s)
            rhs,right = clause(e,j,t)
            self.assertEqual(lhs==rhs,bool(int(a)),why)
            self.assertEqual(left==right,lhs==rhs,why)

    def test_all_pair_fixtures(self):
        with (HERE/'r4-pairs.tsv').open(encoding='utf8') as f:
            panel = list(csv.reader(f,delimiter='\t'))
        self.assertEqual(len(panel),62)
        for a,b,answer,why in panel:
            self.assertEqual(explain(self.doc,a,b)['canUnlock'],bool(int(answer)),why)

    def test_coverage_and_population(self):
        self.assertEqual(len(self.rows),24506)
        history = [x['previous_review'] for x in self.rows if 'previous_review' in x]
        self.assertEqual(len(history),3091)
        targeted = [x for x in history if x['population'] in ('authority','residency','exclusions')]
        self.assertEqual(len(targeted),1427)
        self.assertEqual(sum(bool(x.get('supported_mechanism')) for x in targeted),494)
        self.assertEqual(sum(bool(x.get('uncleared')) for x in targeted),983)
        self.assertEqual(sum(bool(x.get('uncleared') and x.get('supported_mechanism'))
                             for x in targeted),262)
        self.assertEqual({(x['definition'],k) for x in self.rows for k in x['types']},
                         {(b['definition'],k) for b in self.doc['bindings'] for k in b['records']})
        self.assertTrue(all(r['occurrence']=='unassessed' for r in self.rows))
        self.assertEqual(sum(x['population']=='actor-screen' for x in history),1249)
        self.assertFalse(any(x['method']=='family exclusion' for x in self.rows))

    def test_r4_review_population_and_history(self):
        summary = self.reader.data('summary.json')
        self.assertEqual(summary['schema'],'mc-enterprise-typed/4')
        self.assertEqual(self.auth['distribution'],'0.1.3a4')
        self.assertEqual(self.auth['previous_revision'],'r3-20261215-3')
        self.assertEqual(summary['baseline_overlay'],
                         '4c054b69d4fe9a097953fc7b861859a76607d44c1698af14b0ea117a2d75fbb9')
        groups = self.auth['review_populations']
        self.assertEqual(tc.digest(groups),
                         '049867baa687b728e37ed2a839a96b08c43dde05791ce827550f851c75d89b6b')
        self.assertEqual(Counter(groups.values()),
                         dict(useraction=439,service=407,authority=403,exclusions=366))
        reviewed = [(i,x) for i,x in enumerate(self.rows,1) if 'review' in x]
        self.assertEqual(len(reviewed),1615)
        self.assertEqual({x['source_sha256']:x['review']['population'] for _,x in reviewed},groups)
        totals, decisions, preserved = Counter(), Counter(), Counter()
        for i,x in reviewed:
            r = x['review']
            x = {**x,**x.get('assessment',{}).get('before',{})}
            self.assertEqual((r['previous_line'],r['source_sha256']),(i,x['source_sha256']))
            self.assertTrue(x['row_specific'] and r['reason'].strip() and r['evidence'])
            self.assertEqual((r['method'],r['reason']),(x['method'],x['rationale']))
            if r['population']=='exclusions':
                self.assertEqual(r['before']['method'],'family exclusion')
            else:
                self.assertEqual(x['previous_review']['population'],'actor-screen')
            old,new = set(r['before']['types']),set(x['types'])
            if r['before']['status'] in ('partial-hold','context-only'):
                self.assertEqual(x['status'],r['before']['status'])
                self.assertFalse(new)
                preserved[x['status']] += 1
            if old and new:
                expected = 'retain' if old==new else 'revise'
            elif new:
                expected = 'admit'
            else:
                expected = 'withdraw' if old else 'hold'
            self.assertEqual(r['status'],expected)
            decisions[expected] += 1
            totals[r['population']+'/'+expected] += 1
        self.assertEqual(preserved,{'partial-hold':112,'context-only':29})
        self.assertEqual(decisions,dict(admit=367,retain=67,revise=2,withdraw=1,hold=1178))
        self.assertEqual(summary['review'],totals)
        self.assertEqual(summary['changes'],dict(links_added=407,links_removed=3,
                                                new_illustrations=367,withdrawn_illustrations=1))

    def test_r4_separate_user_actions_and_scope_changes(self):
        def expect(line,definition,*types):
            row = self.rows[line-1]
            row = {**row,**row.get('assessment',{}).get('before',{})}
            self.assertEqual((row['definition'],set(row['types'])),(definition,set(types)))
        expect(16478,'T1204.002-allow','present-action-request')
        expect(16469,'T1204.002-allow','present-action-request','approve-content')
        expect(16510,'T1204.002-shortcut')
        expect(16719,'T1204-authorize','approve-authentication')
        expect(1911,'T1021.002-access','connect-share','map-shared-resource')
        expect(1976,'T1021.004-session','open-service-connection')
        expect(1983,'T1021.004-session')
        expect(2028,'T1021-work','register-task')
        expect(10833,'T1082-test-condition','test-language')
        expect(16436,'T1204.001-follow')
        expect(16413,'T1204.001-retrieve','receive-file')
        expect(15170,'T1134.002-launch')
        expect(15205,'T1134-adopt')
        expect(5777,'T1055.012-spawn','create-process')
        expect(5649,'T1055.001-new','create-paused-process')
        expect(5671,'T1055.002-new')
        expect(16094,'T1190-authority','gain-scoped-authority')
        expect(16113,'T1190-session','change-session-controller')
        for a,b in [('present-action-request','approve-content'),('select-link','receive-file'),
                    ('approve-authentication','grant-access'),('request-launch','resume-process'),
                    ('open-service-connection','start-display-session'),
                    ('gain-scoped-authority','begin-higher-authority-execution')]:
            result = self.reader.explain(a,b)
            self.assertFalse(result['canUnlock'],(a,b))
            self.assertTrue(all(c['status']=='unresolved' for c in result['conditions']))
        self.assertEqual(self.reader.explain('create-process-as-principal','resume-process')['remaining'],['P1'])

    def test_pair_union_and_conflict(self):
        a = 'create-paused-process'
        resume = self.reader.explain(a,'resume-process')
        self.assertEqual(resume['remaining'],[])
        self.assertEqual(resume['availability'],'undetermined')
        conflict = self.reader.explain(a,'suspend-process')
        self.assertTrue(conflict['canUnlock'])
        self.assertEqual(conflict['remaining'],conflict['conflicts'])
        self.assertEqual(conflict['conflicts'],['P1'])
        self.assertEqual(self.reader.explain('create-process','resume-process')['conditions'][1]['status'],
                         'unresolved')
        removed = self.reader.explain('delete-file','delete-file')
        self.assertFalse(removed['canUnlock'])
        self.assertEqual(removed['conflicts'],['P0'])
        self.assertFalse(self.reader.explain('capture-screen','rename-file')['canUnlock'])
        self.assertTrue(self.reader.explain('save-screen','rename-file')['canUnlock'])
        self.assertFalse(self.reader.explain('inspect-program-status','recover-program')['canUnlock'])
        self.assertTrue(self.reader.explain('inspect-program-missing','recover-program')['canUnlock'])
        self.assertEqual(library(typed.pilot(self.doc))['summary']['witnesses'],9)
        self.assertEqual(library(self.doc)['summary']['mixed_pairs'],1)

    def test_bound_results_require_one_identity(self):
        context = dict(host='h',process='p',world='w',context='c',interval='t')
        bindings = dict.fromkeys(('Q0','Q1','P0','P1'),context)
        def pair(b):
            return self.reader.explain('create-paused-process','suspend-process',b)
        self.assertEqual(pair(bindings)['conflicts'],['P1'])
        self.assertFalse(pair({})['conflicts'])
        other = dict(context,process='different')
        self.assertEqual(pair(dict(bindings,P0=other,P1=other))['remaining'],['P0','P1'])
        with self.assertRaises(ValueError):
            pair(dict(bindings,Q0=other,P1=other))
        with self.assertRaisesRegex(ValueError,'inconsistent bindings'):
            self.reader.explain('create-process-as-principal','resume-process',
                                {'Q0': context, 'Q1': {'execution':'other'}})
        f = dict(file='f',location='l',world='w',context='c',interval='t')
        with self.assertRaises(ValueError):
            self.reader.explain('save-screen','rename-file',dict(Q0=f,Q1=dict(f,file='b'),P0=f))
        self.assertEqual(self.reader.explain('save-screen','rename-file',
                                             dict(Q0=f,Q1=f,P0=dict(f,location='new')))['remaining'],['P0'])

    def test_permission_is_relational(self):
        args = dict(subject='s',operation='o',resource='r',world='w',context='c',interval='t',domain='d')
        def check(right,actual='allowed'):
            return compare('effective-permission',actual,'allowed',args,right)['status']
        self.assertEqual(check(args),'satisfied')
        self.assertEqual(check(args,'denied'),'contradicted')
        for v in ('role-assigned','offered','unknown',None):
            self.assertEqual(check(args,v),'unresolved')
        for k in args:
            for v in (None,'other','*'):
                self.assertEqual(check(dict(args,**{k:v})),'unresolved')
        self.assertEqual(len([p for p in library(self.doc)['requirements'] if p.get('pattern')]),5)

    def test_scoped_origin(self):
        whole = library(self.doc)
        self.assertEqual(whole['summary']['readings'],
                         dict(ambient=270,contested=3,composable=96,**{'hardening-absence':61}))
        chosen = next(c for c in whole['requirements'] if c['reading']=='contested')
        single = library(self.doc,[],[chosen['record']])
        self.assertEqual(next(c['reading'] for c in single['requirements']
                              if c['clause']==chosen['clause']),'hardening-absence')
        self.assertTrue(all(c['disposition']=='undetermined' for c in whole['requirements']))

    def test_fields(self):
        # Immutable placement identities in the pinned selection. Check names too.
        review = {r['subject']+':'+r['definition']:r for r in self.reader._joined(self.reader._sources())
                  if r['technique']=='T1082' and r['subject'] in
                  ('Operation Honeybee','SplatCloak','CaddyWiper','DarkGate','Dyre','EnvyScout')}
        base = dict(host='host-A',observer='observer-A',world='W',context='C',interval='t',
                    unit='identifier',precision='exact')
        def fields(name,suffix):
            return review[name+':T1082-'+suffix].get('fields',[])
        for name,prop in [('SplatCloak','os-build-number'),('CaddyWiper','machine-role'),
                          ('Operation Honeybee','os-identity')]:
            left, = fields(name,'inventory-properties')
            right, = fields(name,'retain-report' if name=='Operation Honeybee' else 'test-condition')
            self.assertEqual(left['property'],prop)
            base = dict(base,precision=left['precision'] or 'exact')
            self.assertEqual(field_check(left,right,base,base)['status'],'satisfied')
            self.assertEqual(field_check(left,right,base,dict(base,observer='B'))['status'],'unresolved')
        left, = fields('Dyre','inventory-properties')
        right, = fields('Dyre','test-condition')
        self.assertIn('property',field_check(left,right,base,dict(base,unit='count',precision='integer'))['different'])
        self.assertFalse(fields('EnvyScout','test-condition'))
        for prop in ('physical-memory-size','disk-size'):
            def select(suffix):
                return next(f for f in fields('DarkGate',suffix) if f['property']==prop)
            left,right = select('inventory-properties'),select('test-condition')
            self.assertEqual(field_check(left,right,{}, {})['status'],'unresolved')
            args = dict(base,unit='GB')
            if prop=='disk-size':
                self.assertEqual(field_check(left,right,args,args)['status'],'unresolved')
                args['scope-object']='disk-A'
            self.assertEqual(field_check(left,right,args,args)['status'],'satisfied')
        with self.assertRaises(ValueError):
            field_check(right,right,args,args)

    def test_immutable_reader(self):
        self.reader.record('save-screen')['patterns']['Q'].clear()
        self.reader.explain('save-screen','rename-file')['conditions'][0]['requirement'].clear()
        self.assertEqual(len(self.reader.record('save-screen')['patterns']['Q']),2)
        self.assertTrue(self.reader.explain('save-screen','rename-file')['canUnlock'])

    def test_unsupported_admission_and_coordinate_loss(self):
        groups = self.reader._sources()
        src = {build.key(x):x for x in build.placements(groups,self.reader.data('selection.json'))}
        def check(row):
            build.validate_row(row,src[build.key(row)],self.auth,self.doc)
        x = next(x for x in self.rows if x.get('coordinates'))
        for changed in (dict(x,coordinates=[]),dict(x,original={}),dict(x,occurrence='observed'),
                        dict(x,source_sha256='stale')):
            with self.assertRaises(ValueError):
                check(changed)
        held = next(x for x in self.rows if x['status']=='partial-hold' and
                    self.auth['decisions'][x['definition']][1])
        with self.assertRaisesRegex(ValueError,'report lacks|link coverage mismatch'):
            check(dict(held,status='illustration',types=self.auth['decisions'][held['definition']][1][:1]))

    def test_reject_r4_review_and_coordinate_drift(self):
        chosen = [self.rows[i-1] for i in (15147,16094,16113,16469,16510)]
        keys = {build.key(x) for x in chosen}
        sources = {build.key(x):x for x in build.placements(self.reader._sources(),
                   self.reader.data('selection.json')) if build.key(x) in keys}
        def check(x):
            build.validate_row(x,sources[build.key(x)],self.auth,self.doc)
        for x in chosen:
            check(x)
        process,authority,controller,action,partial = chosen
        removed = dict(action)
        del removed['review']
        with self.assertRaises(ValueError):
            check(removed)
        for mutation in [dict(population='authority'),dict(status='defer'),dict(status='retain'),
                         dict(evidence=['unknown']),dict(source_sha256='changed'),
                         dict(warrants_checked=[]),dict(basis='catalog'),dict(reason='changed')]:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                check(dict(action,review=dict(action['review'],**mutation)))
        with self.assertRaises(ValueError):
            check(dict(partial,status='illustration',types=['select-shortcut'],
                       review=dict(partial['review'],status='admit')))
        self.assertEqual({c['property'] for c in process['coordinates']},
                         {'process-present','context-identity'})
        for row,key in [(process,'domain'),(authority,'reference'),(controller,'session')]:
            changed = deepcopy(row)
            coord = next(c for c in changed['coordinates'] if key in c['arguments'])
            del coord['arguments'][key]
            with self.assertRaises(ValueError):
                check(changed)
            with self.assertRaises(ValueError):
                check(dict(row,coordinates=row['coordinates'][:-1]))

    def test_selective_drift(self):
        corpus = MappingCorpus()
        affected = 'T1047'
        corpus.chosen[affected]='changed'
        doc,defs,report = self.reader.select(corpus)
        self.assertEqual(report['map_drift'],[affected])
        self.assertIn('read-host-name',doc['records'])
        self.assertTrue(all(k[0]!=affected for k in defs))
        self.assertFalse(any(r['technique']==affected for r in self.reader.illustrations(corpus)))
        self.assertTrue(MappingCorpus().atlas(affected)['techniques'])

    def test_missing_or_altered_registry_fails_before_export(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for k,v in self.reader._assets.items():
                if k!='registry.json':
                    (root/k).write_bytes(v)
            for suffix in (None,b' '):
                if suffix:
                    (root/'registry.json').write_bytes(self.reader._assets['registry.json']+suffix)
                with self.assertRaises((ValueError,FileNotFoundError)):
                    typed.Reader(root).export(root/'should-not-exist')
                self.assertFalse((root/'should-not-exist').exists())
            (root/'registry.json').write_bytes(self.reader._assets['registry.json'])
            self.assertEqual(typed.Reader(root).record('save-screen'),self.reader.record('save-screen'))


if __name__ == '__main__':
    unittest.main()
