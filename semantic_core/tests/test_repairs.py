"""Regression tests for WS2's initial independent failure gate."""
import unittest
from copy import deepcopy
from mc_mvp import Compiler,History,project
from mc_mvp.fixtures import atom,record,rule,context,s17_history,macro_history,test_receipt


def clone(h,change):
    result=History()
    for event in h.events:
        payload=deepcopy(event['payload']); change(event['kind'],payload)
        result.append(event['kind'],payload,record_time=event['record_time'])
    return result


def add(h,id,atoms):
    h.append('record',record(id,'repair-regression',atoms),record_time=h.events[-1]['record_time']+1)


def small(rules,atoms):
    h=History(); h.append('context',context(rules),record_time=0); add(h,'input',atoms); return h


def world(h,tau=100): return Compiler().compile(h,evaluation_time=tau)
def row(h,id,scope='shared',tau=100): return world(h,tau)['assessments'][scope+':'+id]


class IndependentFindingRegressions(unittest.TestCase):
    def test_conflicting_access_and_observation_are_contested(self):
        for pred in ['canAccess:repo-audit','observedBy:record-repository']:
            h=s17_history(); add(h,'contradiction',[atom('deny','defender',pred,False,domain='other-source')])
            result=row(h,'E1','defender')
            self.assertFalse(result['established'])
            self.assertEqual(result['dimensions']['conflict'],'contested')
            self.assertEqual({r['id']:r['status'] for r in project(world(h),reference_point='defender')['rows']}['E1'],'undetermined')
            self.assertTrue(any('deny' in e['assertions'] for e in result['support_environments']))

    def test_completeness_correction_invalidates_absence_and_replays(self):
        h=small([rule('missing','absence',subject='x',predicate='p')],[atom('old','scope','completeness',[['x','p']])])
        initial=world(h); key=h.save_snapshot(initial)
        add(h,'correction',[atom('new','scope','completeness',[],key=2)])
        updated=Compiler().incremental(h,initial)
        self.assertEqual(updated['semantic_digest'],world(h)['semantic_digest'])
        self.assertEqual(updated['assessments']['shared:missing']['value'],['unmodeled'])
        self.assertEqual(h.replay(key)['semantic_digest'],initial['semantic_digest'])

    def test_agreeing_policy_inputs_keep_alternative_supports(self):
        h=macro_history(); add(h,'corroboration',[atom('signed2','macro-input','signed',True,domain='other-source')])
        result=row(h,'expected')
        self.assertEqual(result['value'],['Allow'])
        self.assertEqual(len(result['support_environments']),2)
        support_sets=[set(e['assertions']) for e in result['support_environments']]
        self.assertTrue(any('signed2' in s and 'macro-signed' not in s for s in support_sets))
        self.assertTrue(any('macro-signed' in s and 'signed2' not in s for s in support_sets))

    def test_missing_nested_field_differs_from_explicit_null(self):
        h=small([rule('absent','query',subject='x',predicate='data',value_path='missing'),
                 rule('null','query',subject='x',predicate='data',value_path='present')],
                [atom('data','x','data',{'present':None})])
        missing=row(h,'absent'); null=row(h,'null')
        self.assertFalse(missing['established']); self.assertEqual(missing['value'],[])
        self.assertTrue(null['established']); self.assertEqual(null['value'],[None])

    def test_measured_configuration_cannot_measure_outcome(self):
        def mutation(kind,p):
            if kind=='context': next(r for r in p['rules'] if r['id']=='observed')['requires_function']=True
            for a in p.get('assertions',[]):
                if a['id']=='macro-observed':
                    a['provenance']='asserted'; a.pop('test'); a['function']='macro-function'
                if a['id']=='macro-function-instance':
                    a['value']['attributes_exposed'].append('outcome')
                    a['provenance']='measured'; a['test']=test_receipt('configuration-test','configured')
        h=clone(macro_history(),mutation)
        self.assertEqual(row(h,'observed')['provenance'],'derived')
        self.assertEqual(row(h,'comparison')['value'][0]['finding'],'unresolved')

    def test_external_posture_is_a_temporal_support_dependency(self):
        def mutation(kind,p):
            for a in p.get('assertions',[]):
                if a['id']=='f-repository': a['value']['posture_evidence']='posture-receipt'
        h=clone(s17_history(),mutation)
        add(h,'posture-evidence',[atom('posture-receipt','repo-audit','deployed',True,end=120)])
        result=row(h,'E1','defender')
        self.assertEqual(result['valid_intervals'],[[0,120]])
        self.assertTrue(all('posture-receipt' in e['assertions'] for e in result['support_environments']))
        expired=row(h,'E1','defender',120)
        self.assertFalse(expired['established'])

    def test_dimension_summaries_do_not_invent_a_complete_environment(self):
        a=atom('a','x','a',True); b=atom('b','x','b',True)
        a['qualifiers']['observability']='not-observable'; b['qualifiers']['conflict']='contested'
        h=small([rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),rule('either','any',inputs=['a','b'])],[a,b])
        result=row(h,'either')
        self.assertEqual(result['dimensions']['observability'],'observable')
        self.assertEqual(result['dimensions']['conflict'],'clear')
        self.assertFalse(result['established'])
        projected={r['id']:r for r in project(world(h))['rows']}
        self.assertEqual(projected['either']['status'],'unknown')

    def test_required_macro_configuration_gates_expected_outcome(self):
        def mutation(kind,p):
            for a in p.get('assertions',[]):
                if a['id']=='macro-function-instance': a['value']['configuration']['enabled']=False
        h=clone(macro_history(mode='block-all'),mutation)
        self.assertEqual(row(h,'expected')['value'],['Unknown'])
        self.assertFalse(row(h,'mode')['established'])


if __name__=='__main__': unittest.main()
