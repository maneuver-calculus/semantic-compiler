import json
import sqlite3
import tempfile
import unittest
from copy import deepcopy
from contextlib import closing
from pathlib import Path

from mc_mvp import Compiler, History, project
from mc_mvp.engine import aggregate, conjunction, display_status
from mc_mvp.fixtures import (atom, record, rule, context, s17_history, correct_s17,
                             remove_s17_attribute, macro_history, test_receipt)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.c = Compiler()

    def small(self, rules, atoms):
        h = History()
        h.append('context', context(rules), record_time=0)
        h.append('record', record('small-input', 'fixture', atoms), record_time=1)
        return h

    def row(self, h, id, tau=100):
        return self.c.compile(h,evaluation_time=tau)['assessments']['shared:'+id]

    def test_atlas_five_steps_all_60_statuses(self):
        golden=json.loads((Path(__file__).parent/'s17_oracle.json').read_text())
        for step in golden['steps']:
            s=step['settings']; h=s17_history()
            if s['corrected']: correct_s17(h)
            world=self.c.compile(h,evaluation_time=300 if s['stale'] else 100)
            rich=project(world,reference_point=s['perspective'])
            self.assertEqual({r['id']:r['status'] for r in rich['rows']},step['statuses'])
            target=project(world,reference_point=s['perspective'],target=s['target'])
            self.assertEqual(bool(target['refusals']),step['blocked'])

    def test_correction_incremental_and_replay(self):
        h=s17_history(); initial=self.c.compile(h,evaluation_time=100)
        key=h.save_snapshot(initial); prefix=len(h.events); original=h.events
        correct_s17(h)
        incremental=self.c.incremental(h,initial)
        full=self.c.compile(h,evaluation_time=100)
        self.assertEqual(incremental['semantic_digest'],full['semantic_digest'])
        self.assertEqual(h.replay(key)['semantic_digest'],initial['semantic_digest'])
        self.assertEqual(h.events[:prefix],original)
        self.assertIn('shared:C1',incremental['execution_stats']['reused'])
        self.assertIn('shared:C2',incremental['execution_stats']['recomputed'])
        self.assertEqual(incremental['assessments']['shared:C1'],initial['assessments']['shared:C1'])

    def test_missing_attribute_propagates(self):
        h=s17_history(); before=self.c.compile(h,evaluation_time=100)
        remove_s17_attribute(h)
        after=self.c.incremental(h,before)
        self.assertEqual(after['semantic_digest'],self.c.compile(h,evaluation_time=100)['semantic_digest'])
        self.assertEqual(display_status(after['assessments']['defender:E1']),'unavailable')
        self.assertEqual(display_status(after['assessments']['defender:C1']),'unknown')
        self.assertFalse(any(v['actually-observed'] for v in after['typed_visibility'] if v['assertion']=='a-repo'))

    def test_developer_view_does_not_reveal_inaccessible_values(self):
        w=self.c.compile(s17_history(),evaluation_time=100)
        p=project(w,reference_point='developer')
        self.assertNotIn('Laptop L',json.dumps(p))
        self.assertEqual(w['assessments']['developer:E3']['value'],[])
        self.assertIn('Laptop L',json.dumps(w['assessments']['shared:E3']))

    def test_change_identity_inputs_changes_join_not_preloaded_status(self):
        h=s17_history()
        h.append('record',record('identity-fix','identity-map',[
            atom('a-identity-new','S17','identity_binding',{'session':'OTHER','account':'A'},key=2,function='identity-map'),
            atom('saw-identity-new','defender','observedBy:identity-fix',True)]),record_time=10)
        self.assertEqual(display_status(self.c.compile(h,evaluation_time=100)['assessments']['defender:C1']),'unknown')

    def test_every_result_has_complete_atomic_receipts(self):
        for h in [s17_history(),correct_s17(s17_history()),macro_history(mode='block-all')]:
            w=self.c.compile(h,evaluation_time=100)
            atom_ids={a['id'] for e in h.events for a in e['payload'].get('assertions',[])}
            for r in w['assessments'].values():
                self.assertTrue(r['receipt']['rule_version'])
                self.assertTrue(r['receipt']['library_revision'])
                for env in r['support_environments']:
                    self.assertLessEqual(set(env['assertions']),atom_ids)
                    self.assertTrue(env['provenance'])
                self.assertEqual(r['receipt']['atomic_assertion_ids'],sorted({a for e in r['support_environments'] for a in e['assertions']}))

    def test_macro_legitimate_allow_block_and_mismatch(self):
        allow=self.c.compile(macro_history(),evaluation_time=100)
        self.assertEqual(allow['assessments']['shared:expected']['value'],['Allow'])
        self.assertEqual(allow['assessments']['shared:comparison']['value'][0]['finding'],'confirmatory')
        for kw in [{'mode':'block-all'},{'signed':False},{'internal':False}]:
            h=macro_history(**kw)
            w=self.c.compile(h,evaluation_time=100)
            self.assertEqual(w['assessments']['shared:expected']['value'],['Block'])
            comp=w['assessments']['shared:comparison']['value'][0]
            self.assertEqual(comp['finding'],'mismatch')
            self.assertEqual(len(comp['diagnostic_frontier']),6)
            self.assertEqual(comp['premises_falsified'],[])
            self.assertEqual(w['assessments']['shared:observed']['provenance'],'measured')
            self.assertTrue(w['assessments']['shared:observed']['test_receipts'])
            for component in ['P-coverage','m-coverage','Q-coverage']:
                self.assertTrue(w['assessments']['shared:'+component]['value'][0])

    def test_macro_no_enforcement_does_not_claim_expected_block(self):
        for kw in [{'runtime':'down'},{'capability':'observe-only'}]:
            self.assertEqual(self.row(macro_history(mode='block-all',**kw),'expected')['value'],['Unknown'])

    def test_macro_execution_visibility_detection_remain_separate(self):
        w=self.c.compile(macro_history(mode='block-all'),evaluation_time=100)
        self.assertEqual(w['assessments']['shared:execution']['value'],['completed'])
        self.assertEqual(w['assessments']['shared:visibility']['value'],['present'])
        self.assertEqual(w['assessments']['shared:detection']['value'],['not-reported'])
        self.assertNotEqual(w['assessments']['shared:expected']['value'],w['assessments']['shared:observed']['value'])

    def test_macro_incremental_observation_and_replay(self):
        h=macro_history(mode='block-all',observed=None); w=self.c.compile(h,evaluation_time=100)
        key=h.save_snapshot(w)
        h.append('record',record('late-run','synthetic-run',[
            atom('late-outcome','macro-run','outcome','Allow',measured=test_receipt('late-test','Allow'))]),record_time=10)
        updated=self.c.incremental(h,w)
        self.assertEqual(updated['semantic_digest'],self.c.compile(h,evaluation_time=100)['semantic_digest'])
        self.assertEqual(h.replay(key)['semantic_digest'],w['semantic_digest'])
        self.assertEqual(updated['assessments']['shared:comparison']['value'][0]['finding'],'mismatch')

    def test_unordered_writes_contested_both_arrival_orders(self):
        rules=[rule('q','query',subject='x',predicate='p')]
        a=atom('a','x','p',True); b=atom('b','x','p',False,domain='other-source')
        for atoms in [[a,b],[b,a]]:
            r=self.row(self.small(rules,atoms),'q')
            self.assertEqual(set(r['value']),{True,False})
            self.assertEqual(r['dimensions']['conflict'],'contested')
            self.assertFalse(r['established'])

    def test_record_time_does_not_supersede_order_key(self):
        h=self.small([rule('q','query',subject='x',predicate='p')],[atom('a','x','p','new',key=5)])
        h.append('record',record('late-old','fixture',[atom('b','x','p','old',key=1)]),record_time=9)
        self.assertEqual(self.row(h,'q')['value'],['new'])

    def test_temporal_intersection_and_union(self):
        rules=[rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),
               rule('c','query',subject='x',predicate='c'),rule('both','all',inputs=['a','b']),rule('alt','any',inputs=['both','c'])]
        h=self.small(rules,[atom('a','x','a',1,start=0,end=200),atom('b','x','b',2,start=50,end=150),atom('c','x','c',3,start=170,end=300)])
        w=self.c.compile(h,evaluation_time=180)
        self.assertEqual(w['assessments']['shared:both']['valid_intervals'],[[50,150]])
        self.assertEqual(w['assessments']['shared:alt']['valid_intervals'],[[50,150],[170,300]])
        self.assertEqual(w['assessments']['shared:both']['dimensions']['freshness'],'stale')
        self.assertEqual(w['assessments']['shared:alt']['dimensions']['freshness'],'fresh')

    def test_disjoint_conjuncts_never_support_claim(self):
        h=self.small([rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),rule('all','all',inputs=['a','b'])],
                     [atom('a','x','a',1,start=0,end=50),atom('b','x','b',2,start=50,end=100)])
        r=self.row(h,'all',75)
        self.assertEqual(r['support_environments'],[])
        self.assertFalse(r['established'])

    def test_a6_complete_alternative_survives(self):
        rules=[rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),
               rule('c','query',subject='x',predicate='c'),rule('ab','all',inputs=['a','b']),rule('choice','any',inputs=['ab','c'])]
        a=atom('a','x','a',1); b=atom('b','x','b',2); c=atom('c','x','c',3)
        b['qualifiers']['trust']='untrusted'; a['qualifiers']['availability']='down'
        h=self.small(rules,[a,b,c]); w=self.c.compile(h,evaluation_time=100)
        self.assertEqual(w['assessments']['shared:ab']['dimensions']['trust'],'untrusted')
        self.assertEqual(w['assessments']['shared:ab']['dimensions']['availability'],'down')
        choice=w['assessments']['shared:choice']
        self.assertEqual(choice['dimensions']['trust'],'trusted')
        self.assertEqual({tuple(e['assertions']) for e in choice['support_environments']},{('a','b'),('c',)})

    def test_no_union_of_partial_alternatives_into_conjunction(self):
        h=self.small([rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),
                      rule('all','all',inputs=['a','b'])],[atom('a','x','a',1)])
        self.assertFalse(self.row(h,'all')['established'])
        self.assertEqual(self.row(h,'all')['support_environments'],[])

    def test_source_record_and_unmapped_proposal_are_not_truth(self):
        h=self.small([rule('q','query',subject='x',predicate='p')],[])
        proposal={'id':'proposal','source_record':'small-input','model':'synthetic-llm','model_version':'1',
                  'prompt':'extract claim','extraction_contract':'extract/1', 'assertions':[atom('p','x','p','claim')]}
        h.append('proposal',proposal,record_time=2)
        self.assertEqual(self.row(h,'q')['value'],[])
        self.assertEqual(len(h.events[-1]['payload']['assertions']),1)
        newer=context([rule('q','query',subject='x',predicate='p',allow_proposals=True)])
        h.append('context',newer,record_time=3)
        r=self.row(h,'q')
        self.assertEqual(r['value'],['claim'])
        self.assertEqual(r['dimensions']['validation'],'provisional')
        self.assertEqual(r['provenance'],'derived')

    def test_measured_requires_test_and_llm_cannot_claim_measurement(self):
        h=self.small([],[])
        bad=atom('bad','x','p',True); bad['provenance']='measured'
        with self.assertRaises(ValueError): h.append('record',record('bad-rec','fixture',[bad]),record_time=2)
        bad['test']=test_receipt('bogus','yes')
        proposal={'id':'proposal','source_record':'small-input','model':'llm','model_version':'1','prompt':'p',
                  'extraction_contract':'v1','assertions':[bad]}
        with self.assertRaises(ValueError): h.append('proposal',proposal,record_time=2)

    def test_absent_unmodeled_unreported_and_not_observable_are_distinct(self):
        rules=[rule('a','absence',subject='x',predicate='a'),rule('u','absence',subject='x',predicate='u'),
               rule('s','absence',subject='x',predicate='s',source_status=True)]
        h=self.small(rules,[atom('scope','scope','completeness',[['x','a']])])
        w=self.c.compile(h,evaluation_time=100)
        self.assertEqual(w['assessments']['shared:a']['value'],['absent'])
        self.assertEqual(w['assessments']['shared:u']['value'],['unmodeled'])
        self.assertEqual(w['assessments']['shared:s']['value'],['unreported'])
        self.assertEqual(self.c.compile(s17_history(),evaluation_time=100)['assessments']['developer:E3']['dimensions']['observability'],'not-observable')

    def test_target_refuses_mandatory_qualifier_loss(self):
        w=self.c.compile(s17_history(),evaluation_time=100)
        p=project(w,target='flat')
        self.assertEqual(p['rows'],[])
        self.assertEqual(len(p['refusals']),12)
        self.assertIn('support_environments',p['refusals'][0]['missing'])
        self.assertIsNone(project(w)['verdict'])

    def test_sqlite_immutable_input_and_snapshot_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'history.db'; h=s17_history(path)
            w=self.c.compile(h,evaluation_time=100); key=h.save_snapshot(w)
            correct_s17(h)
            reopened=History(path)
            self.assertEqual(reopened.replay(key)['semantic_digest'],w['semantic_digest'])
            with closing(sqlite3.connect(path)) as db:
                for statement in ['UPDATE events SET payload=payload','DELETE FROM events','DELETE FROM snapshots']:
                    with self.assertRaises(sqlite3.IntegrityError): db.execute(statement)

    def test_input_copy_identity_and_hash_tamper_rejected(self):
        h=self.small([],[]); before=h.events
        copy=h.events; copy[-1]['payload']['source']='mutated'
        self.assertEqual(h.events,before)
        with self.assertRaises(ValueError): History.verify(copy)
        with self.assertRaises(ValueError): h.append('record',record('small-input','fixture',[]),record_time=2)

    def test_historical_context_version_is_replayed(self):
        h=macro_history(); before=self.c.compile(h,evaluation_time=100); key=h.save_snapshot(before)
        ctx=deepcopy(h.events[0]['payload']); ctx['versions']['policy']='mc-policy-mvp/2.0.0'
        for r in ctx['rules']:
            if r['id']=='expected': r['branches']=[{'when':{},'then':'Block'}]; r['version']='2.0.0'
        h.append('context',ctx,record_time=10)
        after=self.c.incremental(h,before)
        self.assertEqual(after['assessments']['shared:expected']['value'],['Block'])
        self.assertEqual(h.replay(key)['semantic_digest'],before['semantic_digest'])
        self.assertEqual(after['execution_stats']['reused'],[])

    def test_future_assertion_does_not_rewrite_earlier_valid_time(self):
        h=self.small([rule('q','query',subject='x',predicate='p')],[atom('a','x','p','past')])
        h.append('record',record('future','fixture',[atom('b','x','p','future',start=200,key=2)]),record_time=2)
        self.assertEqual(self.row(h,'q',100)['value'],['past'])
        self.assertEqual(self.row(h,'q',200)['value'],['future'])

    def test_expired_successor_does_not_resurrect_superseded_fact(self):
        h=self.small([rule('q','query',subject='x',predicate='p')],[atom('a','x','p','past')])
        h.append('record',record('successor','fixture',[atom('b','x','p','later',start=50,end=90,key=2)]),record_time=2)
        row=self.row(h,'q',100)
        self.assertEqual(row['value'],['later'])
        self.assertEqual(row['dimensions']['freshness'],'stale')
        self.assertFalse(row['established'])

    def test_conflicting_measured_outcomes_do_not_yield_definite_mismatch(self):
        h=macro_history(mode='block-all')
        h.append('record',record('other-measurement','other-source',[
            atom('other-outcome','macro-run','outcome','Block',domain='other-source',measured=test_receipt('other-test','Block'))]),record_time=3)
        self.assertEqual(self.row(h,'comparison')['value'][0]['finding'],'unresolved')

    def test_dependency_cycles_unknown_op_and_version_fail_closed(self):
        for rules in [[rule('a','copy',inputs=['b']),rule('b','copy',inputs=['a'])],[rule('a','arbitrary-code')]]:
            with self.assertRaises(ValueError): self.c.compile(self.small(rules,[]),evaluation_time=100)
        h=self.small([],[]); ctx=context([]); ctx['versions']['core']='unknown'
        h.append('context',ctx,record_time=2)
        with self.assertRaises(ValueError): self.c.compile(h,evaluation_time=100)


if __name__=='__main__': unittest.main()
