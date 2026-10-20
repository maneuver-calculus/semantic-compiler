"""Bounded reconstruction through ordinary admission, query and replay."""
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession

X='urn:reconstruction:native:'
R='https://maneuvercalculus.org/ontology/reconstruction/'
DATA='''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
@prefix ex: <urn:reconstruction:native:> .
@prefix w: <https://maneuvercalculus.org/ontology/world/> .
ex:entity a w:Entity . ex:role a mc:Role .
ex:variable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originNeither ; mc:admitsValue ex:a,ex:b,ex:c .
ex:a a mc:StateValue . ex:b a mc:StateValue . ex:c a mc:StateValue .
ex:start a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:variable ; mc:atValue ex:a ; mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .
ex:key a mc:OrderKey ; mc:keyValue 1 ; mc:drawnFromOrdering ex:ordering ; mc:writeSource ex:source ; mc:hasProvenanceKind mc:Asserted .
ex:initial a mc:ConditionPattern ; mc:patternRole ex:role ; mc:patternVariable ex:variable ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:a .
ex:middle a mc:ConditionPattern ; mc:patternRole ex:role ; mc:patternVariable ex:variable ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:b .
ex:goal a mc:ConditionPattern ; mc:patternRole ex:role ; mc:patternVariable ex:variable ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:c .
ex:ca a mc:Clause ; mc:clausePattern ex:initial ; mc:hasProvenanceKind mc:Asserted .
ex:cb a mc:Clause ; mc:clausePattern ex:middle ; mc:hasProvenanceKind mc:Asserted .
ex:cc a mc:Clause ; mc:clausePattern ex:goal ; mc:hasProvenanceKind mc:Asserted .
ex:begin a mc:ManeuverRecord ; mc:hasPreconditionClause ex:ca ; mc:hasPostconditionClause ex:cb ; mc:hasProvenanceKind mc:Asserted .
ex:finish a mc:ManeuverRecord ; mc:hasPreconditionClause ex:cb ; mc:hasPostconditionClause ex:cc ; mc:hasProvenanceKind mc:Asserted .
ex:direct a mc:ManeuverRecord ; mc:hasPreconditionClause ex:ca ; mc:hasPostconditionClause ex:cc ; mc:hasProvenanceKind mc:Asserted .
ex:library a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:begin,ex:finish,ex:direct .
ex:frame a mc:Scope ; mc:includesMember ex:variable .
'''


def request(depth=2):
    return {'kind':'reconstruction','id':X+'request','library_scope':X+'library','library_revision':'native-library/1',
        'depth_bound':depth,'start_facts':[X+'start'],'required_end':[X+'goal'],'frame_scope':X+'frame',
        'role_bindings':{X+'role':X+'entity'},'hard_observations':[],
        'score_weights':{'adversary_cost':-1,'prior_likelihood':1,'parsimony':-1,'observation_consistency':1,'fabricability':-1},
        'score_features':[]}


class MaintainedReconstructionTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        self.session=WorldSession(directory.name,ScriptedExtractor({}))

    def admit(self,data=DATA,item=None):
        return self.session.admit_ontology(data,source_id='ordinary-reconstruction',context=X+'context',evaluation_time=10,
            inputs={'schema_version':'mc-ontology-inputs/1','items':[request() if item is None else item]})

    def result(self):
        return next(r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='reconstruction')

    def test_ordinary_library_produces_fan_without_authored_derived_nodes_and_replays(self):
        data=DATA+'''ex:loop a mc:ManeuverRecord ; mc:hasPreconditionClause ex:cb ; mc:hasPostconditionClause ex:cb ; mc:hasProvenanceKind mc:Asserted .
        ex:library mc:includesMember ex:loop .'''
        item=request(3)
        for seq,fabricability in ((['direct'],10),(['begin','finish'],0),(['begin','loop','finish'],0)):
            item['score_features'].append({'sequence':[X+r for r in seq],
                'features':{'adversary_cost':3,'prior_likelihood':2,'parsimony':len(seq),
                            'observation_consistency':1,'fabricability':fabricability}})
        snapshot=self.admit(data,item);result=self.result()
        self.assertEqual({(X+'direct',),(X+'begin',X+'finish'),(X+'begin',X+'loop',X+'finish')},
                         {tuple(r['sequence']) for r in result['survivors']})
        self.assertEqual(['-2','-3','-11'],[r['plausibility_score'] for r in result['survivors']])
        self.assertEqual([],result['eliminated'])
        self.assertTrue(all(len(r['score_features'])==5 for r in result['survivors']))
        self.assertTrue(result['enumeration_complete']);self.assertEqual([],result['forced_records'])
        triples=self.session.query_ontology(predicate='<'+R+'fan.explanation>')['triples']
        self.assertEqual(3,len(triples));self.assertTrue(all(t['kind']=='derived' for t in triples))
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_ordinary_pinned_evidence_produces_scoped_forced_records(self):
        data=DATA+'ex:hard a mc:HardFact ; mc:hardFactKind mc:pinnedPosition ; mc:hasProvenanceKind mc:Asserted .'
        item=request();item['hard_observations']=[{'id':X+'hard','kind':'pinned','pattern':X+'middle','step':1}]
        snapshot=self.admit(data,item);result=self.result()
        self.assertEqual([X+'begin',X+'finish'],result['forced_records'])
        query=self.session.query_ontology(predicate='<'+R+'fan.forced_fact>')['triples']
        self.assertEqual(2,len(query));self.assertEqual('native-library/1',result['library_revision'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_empty_fan_and_failed_fabrication_preserve_admitted_snapshot(self):
        snapshot=self.admit(item=request(0));before=History(self.session.path).events
        self.assertEqual('empty',self.result()['status']);self.assertEqual([],self.result()['forced_records'])
        with self.assertRaises(ValueError):
            self.session.admit_ontology('''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
                <urn:fake:fan> a mc:ExplanationFan ; mc:hasProvenanceKind mc:Derived .''',
                source_id='fabricated',context=X+'context',evaluation_time=10)
        self.assertEqual(before,History(self.session.path).events);self.assertEqual(snapshot,self.session.current())

    def test_conflicting_role_aliases_reject_without_changing_snapshot_query_or_replay(self):
        snapshot=self.admit();before=History(self.session.path).events
        query=self.session.query_ontology(predicate='<'+R+'fan.explanation>')
        for alias in ('role-alias','alias-role'):
            with self.subTest(alias=alias):
                data=DATA+f'''@prefix owl: <http://www.w3.org/2002/07/owl#> .
                    ex:{alias} a mc:Role ; owl:sameAs ex:role . ex:other-entity a w:Entity .'''
                item=request(1);item['id']=X+'conflict-'+alias
                item['role_bindings']={X+'role':X+'entity',X+alias:X+'other-entity'}
                with self.assertRaisesRegex(ValueError,'role.*conflict'):
                    self.session.admit_ontology(data,source_id='conflict-'+alias,context=X+'context',evaluation_time=10,
                        inputs={'schema_version':'mc-ontology-inputs/1','items':[item]})
                self.assertEqual(before,History(self.session.path).events)
                self.assertEqual(snapshot,self.session.current())
                self.assertEqual(query,self.session.query_ontology(predicate='<'+R+'fan.explanation>'))
                self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_compatible_role_and_entity_aliases_admit_and_replay(self):
        data=DATA+'''@prefix owl: <http://www.w3.org/2002/07/owl#> .
            ex:alias-role a mc:Role ; owl:sameAs ex:role .
            ex:alias-entity a w:Entity ; owl:sameAs ex:entity .'''
        item=request();item['role_bindings'][X+'alias-role']=X+'alias-entity'
        snapshot=self.admit(data,item);result=self.result()
        self.assertTrue(result['enumeration_complete']);self.assertEqual(2,len(result['survivors']))
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_explicit_empty_library_admits_zero_step_fan_but_unmarked_empty_does_not(self):
        data=DATA.replace(' ; mc:includesMember ex:begin,ex:finish,ex:direct','')
        item=request(0);item['required_end']=[X+'initial']
        with self.assertRaises(ValueError):self.admit(data,item)
        self.assertEqual([],History(self.session.path).events)
        carrier={'schema_version':'mc-ontology-inputs/1','items':[
            {'kind':'scope_enumeration','id':X+'empty-enumeration','scope':X+'library','members':[]},item]}
        snapshot=self.session.admit_ontology(data,source_id='explicit-empty-reconstruction',context=X+'context',evaluation_time=10,inputs=carrier)
        result=self.result();self.assertEqual([[]],[r['sequence'] for r in result['survivors']])
        self.assertTrue(result['enumeration_complete'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_absence_eliminates_only_under_produced_time_matched_health_and_grounding(self):
        from test_ontology_defense_producers import DATA as DEFENSE, inputs as defense_inputs, PREFIX, TIME
        data=DEFENSE+'''
        @prefix w: <https://maneuvercalculus.org/ontology/world/> .
        ex:entity a w:Entity .
        ex:start a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:access ; mc:atValue ex:admin ; mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .
        ex:key a mc:OrderKey ; mc:drawnFromOrdering ex:order ; mc:writeSource ex:sourceA ; mc:keyValue 1 ; mc:hasProvenanceKind mc:Asserted .
        ex:goal a mc:ConditionPattern ; mc:patternRole ex:actor ; mc:patternVariable ex:access ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:user .
        ex:post a mc:Clause ; mc:clausePattern ex:goal ; mc:hasProvenanceKind mc:Asserted .
        ex:a mc:hasPostconditionClause ex:post .
        ex:b a mc:ManeuverRecord ; mc:hasPreconditionClause ex:a_clause ; mc:hasPostconditionClause ex:post ; mc:hasProvenanceKind mc:Asserted .
        ex:reconLibrary a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a,ex:b .
        ex:frame a mc:Scope ; mc:includesMember ex:access .
        ex:absent a mc:HardFact ; mc:hardFactKind mc:factAbsent ; mc:hasProvenanceKind mc:Asserted .'''
        gate={'observable':PREFIX+'obs','face':PREFIX+'face','grounding_computation':PREFIX+'ground-input',
              'health_evaluation':PREFIX+'health-input','at_time':TIME}
        req=request(1)
        req.update(id=PREFIX+'reconstruction',library_scope=PREFIX+'reconLibrary',frame_scope=PREFIX+'frame',
                   start_facts=[PREFIX+'start'],required_end=[PREFIX+'goal'],
                   role_bindings={PREFIX+'actor':PREFIX+'entity'},
                   hard_observations=[dict(gate,id=PREFIX+'absent',kind='absent',pattern=PREFIX+'goal')],
                   diagnostic_candidates=[dict(gate,id=PREFIX+'diagnostic',pattern=PREFIX+'goal')])
        for condition in ('healthy','blind','unreported','wrong-time','never-validated'):
            with self.subTest(condition=condition),tempfile.TemporaryDirectory() as directory:
                session=WorldSession(directory,ScriptedExtractor({}));carrier=defense_inputs()
                carrier['items']=carrier['items'][:-1]
                health=next(i for i in carrier['items'] if i['kind']=='health_evaluation')
                import copy
                reconstruction=copy.deepcopy(req);source=data
                if condition=='blind':
                    for status in health['source_statuses']:status['availability']='down'
                elif condition=='unreported': health['source_statuses'].pop()
                elif condition=='wrong-time': reconstruction['hard_observations'][0]['at_time']='2026-10-11T12:00:00Z'
                elif condition=='never-validated': source=source.replace('d:validation.status.validated','d:validation.status.never_tested')
                carrier['items'].append(reconstruction)
                snapshot=session.admit_ontology(source,source_id='observable-reconstruction',context=X+'context',evaluation_time=10,inputs=carrier)
                result=next(r for r in session.query_ontology()['contexts'][0]['computations'] if r['kind']=='reconstruction')
                expected=1 if condition=='healthy' else 2
                self.assertEqual(expected,len(result['survivors']))
                if condition=='healthy':
                    self.assertEqual([PREFIX+'b'],result['forced_records'])
                    self.assertEqual([PREFIX+'a'],result['eliminated'][0]['sequence'])
                else:self.assertEqual([],result['eliminated'])
                diagnostic=result['diagnostics'][0]
                if condition=='wrong-time':
                    # Hard absence is at the wrong time, but this diagnostic
                    # explicitly asks the healthy-time counterfactual. It
                    # reports one useful branch without pruning either route.
                    self.assertTrue(diagnostic['diagnostic_value'])
                    self.assertEqual(1,len(diagnostic['eliminates_if_absent']))
                    self.assertEqual([],diagnostic['eliminates_if_present'])
                else:self.assertFalse(diagnostic['diagnostic_value'])
                self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])


if __name__=='__main__':unittest.main()
