"""Direct source-clause witnesses missing from the earlier family-level map.

All cases enter WorldSession with authored RDF/evidence, then query computed
results and replay the complete saved ontology. No derived Core is authored.
"""
import tempfile
import unittest
import copy
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
import test_ontology_core_producers as core
import test_ontology_integration as state

M='https://maneuvercalculus.org/ontology/maneuver/'
S='https://maneuvercalculus.org/ontology/state/'


class CoreRequirementBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        self.session=WorldSession(directory.name,ScriptedExtractor({}))

    def admit(self,data,items=(),source='requirement-input'):
        return self.session.admit_ontology(data,source_id=source,context='urn:requirements:context',
            evaluation_time=10,inputs={'schema_version':'mc-ontology-inputs/1','items':list(items)})

    def results(self):
        return {r['input_id']:r for r in self.session.query_ontology()['contexts'][0]['computations']
                if r['kind']=='core_computation'}

    def triples(self,predicate,subject=None):
        return [r['triple'] for r in self.session.query_ontology(
            predicate='<'+predicate+'>',subject=None if subject is None else '<'+subject+'>')['triples']]

    def replay(self,*snapshots):
        for snapshot in snapshots:
            self.assertEqual(snapshot['world']['ontology'],
                History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_incomparable_required_alternatives_do_not_require_their_join(self):
        data=state.SATISFACTION_DATA.replace('mc:dominatesOrder','mc:subsumesOrder').replace('mc:opEquals','mc:opSubsumes')
        data+='''ex:ancestor a mc:StateValue ; mc:assertedSubsumes ex:held,ex:other .
        ex:leaf a mc:StateValue . ex:held mc:assertedSubsumes ex:leaf .
        ex:different mc:requiredValue ex:held .
        ex:join a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opSubsumes ; mc:requiredValue ex:ancestor .
        ex:lower a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opSubsumes ; mc:requiredValue ex:leaf .
        ex:otherVariable a mc:StateVariable ; mc:valueOrderKind mc:subsumesOrder ; mc:originDeclaration mc:originNeither .
        ex:wrongVariable a mc:ConditionPattern ; mc:patternVariable ex:otherVariable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opSubsumes ; mc:requiredValue ex:leaf .'''
        snapshot=self.admit(data)
        satisfied={t[2] for t in self.triples(S+'condition.satisfies','urn:integration:fact')}
        self.assertEqual({'<urn:integration:matching>','<urn:integration:different>','<urn:integration:lower>'},satisfied)
        self.assertNotIn('<urn:integration:join>',satisfied)
        established={t[2] for t in self.triples(S+'pattern.establishes','urn:integration:matching')}
        self.assertIn('<urn:integration:lower>',established)
        self.assertNotIn('<urn:integration:join>',established)
        self.assertNotIn('<urn:integration:wrongVariable>',established)
        self.replay(snapshot)

    def test_library_extension_changes_hardening_to_contested_without_erasing_history(self):
        import test_ontology_typing as fixture
        request=fixture.request()
        before=self.admit((core.DATA+fixture.STATE).replace('mc:originNeither','mc:originDefender'),[request])
        result=lambda:next(r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='typing_evaluation')
        self.assertEqual('hardening-absence',result()['clauses'][0]['reading'])
        self.assertFalse(result()['clauses'][0]['adversary_establishable'])
        after=self.admit('''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
            @prefix ex: <urn:required-set:test:> . ex:target mc:hasPostconditionClause ex:a_clause .''',source='library-enabler')
        self.assertEqual('contested',result()['clauses'][0]['reading'])
        self.assertTrue(result()['clauses'][0]['adversary_establishable'])
        self.assertTrue(result()['clauses'][0]['defender_settable'])
        self.assertEqual('undetermined',result()['clauses'][0]['disposition'])
        self.replay(before,after)

    def test_dominance_establishment_uses_downward_value_order_and_same_variable(self):
        data=state.SATISFACTION_DATA+'''
        ex:held mc:assertedDominates ex:other .
        ex:lower a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opDominates ; mc:requiredValue ex:other .
        ex:higher a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opDominates ; mc:requiredValue ex:held .
        ex:otherVariable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originNeither .
        ex:wrongVariable a mc:ConditionPattern ; mc:patternVariable ex:otherVariable ; mc:patternRole ex:role ;
          mc:patternOperator mc:opDominates ; mc:requiredValue ex:other .'''
        snapshot=self.admit(data)
        edges={(t[0],t[2]) for t in self.triples(S+'pattern.establishes')}
        n=lambda name:'<urn:integration:'+name+'>'
        self.assertIn((n('matching'),n('lower')),edges)
        self.assertNotIn((n('different'),n('higher')),edges)
        self.assertNotIn((n('matching'),n('wrongVariable')),edges)
        self.replay(snapshot)

    def test_withdrawing_population_member_recomputes_estimate_and_preserves_history(self):
        request=core.computation('estimated')
        base=core.DATA+core.second_record()+'''
        ex:c_p a mc:ConditionPattern ; mc:patternVariable ex:access ; mc:patternRole ex:actor ;
          mc:patternOperator mc:opEquals ; mc:requiredValue ex:user .
        ex:c_clause a mc:Clause ; mc:clausePattern ex:c_p ; mc:hasProvenanceKind mc:Asserted .
        ex:c a mc:ManeuverRecord ; mc:hasPreconditionClause ex:c_clause ; mc:hasProvenanceKind mc:Asserted .'''
        first=self.admit(base,[request])
        original=self.results()[request['id']]
        expanded=self.admit('''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
            @prefix ex: <urn:required-set:test:> . ex:population mc:includesMember ex:c .''',source='population-c-member')
        self.assertEqual([core.PREFIX+'user'],self.results()[request['id']]['triple']['P'][0]['values'])
        self.assertEqual([],self.results()[request['id']]['triple']['m'])
        withdrawal={'kind':'state_lifecycle','id':core.PREFIX+'withdraw-member','orders':[],'clock':[],
            'threadings':[],'uses':[],'consumption_history_complete':True,
            'withdrawals':[{'source_id':'population-c-member','at':10,'reason':'Candidate removed from declared estimation population'}]}
        reduced=self.admit('',[withdrawal],source='withdraw-population-member')
        current=self.results()[request['id']]
        self.assertEqual([core.PREFIX+'a',core.PREFIX+'b'],current['population'])
        self.assertEqual(original['core'],current['core']);self.assertEqual(original['triple'],current['triple'])
        self.assertNotIn(core.PREFIX+'c',current['aligned_records'])
        self.assertEqual(1,len(self.session.query_ontology()['contexts'][0]['withdrawals']))
        self.assertTrue(any(e['kind']=='record' and e['payload']['source']=='population-c-member'
                            for e in History(self.session.path).events))
        self.replay(first,expanded,reduced)

    def test_nonempty_required_effect_rejects_member_with_same_precondition_and_mechanism(self):
        data=core.DATA+core.second_record()+'''
        ex:output a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originNeither ; mc:admitsValue ex:done .
        ex:done a mc:StateValue .
        ex:yielded a mc:ConditionPattern ; mc:patternVariable ex:output ; mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:done .
        ex:yieldClause a mc:Clause ; mc:clausePattern ex:yielded ; mc:hasProvenanceKind mc:Asserted .
        ex:a mc:hasPostconditionClause ex:yieldClause . ex:target mc:hasPreconditionClause ex:yieldClause .
        ex:pop_a a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
        ex:pop_b a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:b .'''
        ca=core.computation(name='with-effect',population='pop_a');cb=core.computation(name='without-effect',population='pop_b')
        snapshot=self.admit(data,[core.measured(),core.measured(primitive=True),core.measured('b'),core.measured('b',primitive=True),ca,cb])
        a,b=(self.results()[request['id']] for request in (ca,cb))
        self.assertEqual(a['triple']['P'],b['triple']['P']);self.assertEqual(a['triple']['m'],b['triple']['m'])
        self.assertTrue(a['triple']['Q']);self.assertEqual([],b['triple']['Q'])
        self.assertEqual([core.PREFIX+'a'],a['aligned_records'])
        self.assertEqual([core.PREFIX+'a',core.PREFIX+'b'],b['aligned_records'])
        membership={(t[0],t[2]) for t in self.triples(M+'record.aligns_to_core')}
        self.assertIn(('<'+core.PREFIX+'a>','<'+a['core']+'>'),membership)
        self.assertNotIn(('<'+core.PREFIX+'b>','<'+a['core']+'>'),membership)
        self.assertIn(('<'+core.PREFIX+'b>','<'+b['core']+'>'),membership)
        self.replay(snapshot)

    def test_replacement_receipt_is_retained_and_invalid_alterations_are_atomic(self):
        changed=core.measured();changed['alteration']={'mode':'replaced','replacement':core.PREFIX+'replacement'}
        snapshot=self.admit(core.DATA,[changed,core.measured(primitive=True),core.computation()])
        required=self.results()[core.PREFIX+'computation']['required_sets'][0]
        verdict=next(row for row in required['element_verdicts'] if row['component']=='P')
        self.assertTrue(verdict['required']);self.assertEqual('measured',verdict['path'])
        self.assertEqual(changed['alteration'],verdict['tests'][0]['input']['alteration'])
        events=History(self.session.path).events
        for alteration in ({'mode':'replaced','replacement':None},
                           {'mode':'removed','replacement':core.PREFIX+'replacement'},
                           {'mode':'removed'}):
            invalid=copy.deepcopy(changed);invalid['id']=core.PREFIX+'invalid-test';invalid['alteration']=alteration
            with self.subTest(alteration=alteration),self.assertRaises(ValueError):
                self.admit('',[invalid],source='invalid-alteration')
            self.assertEqual(events,History(self.session.path).events)
            self.assertEqual(snapshot,self.session.current())
        self.replay(snapshot)

    def test_tiers_are_core_relative_and_empty_effect_does_not_transfer_response(self):
        data=core.DATA+core.second_record()+'''
        @prefix f: <https://maneuvercalculus.org/ontology/defense/> .
        ex:feature a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originDefender ; mc:admitsValue ex:on,ex:off .
        ex:on a mc:StateValue . ex:off a mc:StateValue .
        ex:extraPattern a mc:ConditionPattern ; mc:patternVariable ex:feature ; mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:on .
        ex:extraClause a mc:Clause ; mc:clausePattern ex:extraPattern ; mc:hasProvenanceKind mc:Asserted .
        ex:output a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originDefender ; mc:admitsValue ex:done,ex:undone .
        ex:done a mc:StateValue . ex:undone a mc:StateValue .
        ex:yielded a mc:ConditionPattern ; mc:patternVariable ex:output ; mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:done .
        ex:yieldClause a mc:Clause ; mc:clausePattern ex:yielded ; mc:hasProvenanceKind mc:Asserted .
        ex:extraPrimitive a mc:Primitive . ex:incidental a mc:Primitive .
        ex:a mc:hasPreconditionClause ex:extraClause ; mc:composesPrimitive ex:extraPrimitive,ex:incidental ; mc:hasPostconditionClause ex:yieldClause .
        ex:target mc:hasPreconditionClause ex:yieldClause .
        ex:single a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
        ex:response a f:Maneuver . ex:posture a f:DeploymentPosture ; f:posture.deploys ex:response .'''
        items=[core.measured(),core.measured(primitive=True),core.measured('b'),core.measured('b',primitive=True)]
        for element,primitive,incidental in [('extraClause',False,False),('extraPrimitive',True,False),('incidental',True,True)]:
            test=core.measured(primitive=primitive,reached=incidental)
            test.update(id=core.PREFIX+'test-'+element,element=core.PREFIX+element)
            items.append(test)
        whole=core.computation(name='whole',population='single');shared=core.computation(name='shared')
        coverage={'kind':'coverage_evaluation','id':core.PREFIX+'coverage','maneuver':core.PREFIX+'a',
            'posture':core.PREFIX+'posture','at_time':'2026-10-13T12:00:00Z',
            'modeled_cells':['https://maneuvercalculus.org/ontology/defense/cell.respond.postcondition'],
            'core_computation':shared['id'],'placements':[{'action':core.PREFIX+'response','function':'respond',
                'locus':'effect','component':core.PREFIX+'yielded','evidence':[core.PREFIX+'response-observed']}]}
        snapshot=self.admit(data,items+[whole,shared,coverage])
        results=self.results();one=results[whole['id']];both=results[shared['id']]
        all_triples=[r['triple'] for r in self.session.query_ontology()['triples']]
        def tier(element,core_id):
            nodes={s for s,p,o in all_triples if p=='<'+M+'core.element_tiering.element>' and o=='<'+core.PREFIX+element+'>'}
            nodes &= {s for s,p,o in all_triples if p=='<'+M+'core.element_tiering.core>' and o=='<'+core_id+'>'}
            return {o for s,p,o in all_triples if s in nodes and p=='<'+M+'core.element_tiering.tier>'}
        for element in ('extraClause','extraPrimitive','yielded'):
            self.assertEqual({'<'+M+'core.element_tier.core>'},tier(element,one['core']))
            self.assertEqual({'<'+M+'core.element_tier.variation>'},tier(element,both['core']))
        for current in (one,both):
            self.assertEqual({'<'+M+'core.element_tier.incidental>'},tier('incidental',current['core']))
            self.assertNotIn(core.PREFIX+'incidental',current['triple']['m'])
        self.assertEqual([],both['triple']['Q'])
        self.assertEqual([core.PREFIX+'a',core.PREFIX+'b'],both['aligned_records'])
        self.assertEqual([],next(r for r in both['required_sets'] if r['record']==core.PREFIX+'b')['Q'])
        self.assertTrue(next(r for r in both['required_sets'] if r['record']==core.PREFIX+'a')['Q'])
        self.assertIn('empty-effect-no-response-transfer',{q['code'] for q in both['qualifications']})
        row=next(r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='coverage_evaluation')
        placement=next(p for d in row['defenses'] for p in d['placements'])
        self.assertEqual('record',placement['transfer']['scope'])
        self.assertEqual([core.PREFIX+'a'],placement['transfer']['result_records'])
        self.assertNotIn(core.PREFIX+'b',placement['transfer']['result_records'])
        self.replay(snapshot)

    def test_estimation_population_expansion_retains_weaker_candidate_and_only_weakens(self):
        request=core.computation('estimated')
        before=self.admit(core.DATA+core.second_record(),[request])
        first=self.results()[request['id']]
        self.assertEqual([core.PREFIX+'primitive'],first['triple']['m'])
        self.assertEqual([core.PREFIX+'admin'],first['triple']['P'][0]['values'])
        self.assertIn('small-estimation-population',{q['code'] for q in first['qualifications']})
        data='''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
        @prefix ex: <urn:required-set:test:> .
        ex:c_p a mc:ConditionPattern ; mc:patternVariable ex:access ; mc:patternRole ex:actor ;
          mc:patternOperator mc:opEquals ; mc:requiredValue ex:user .
        ex:c_clause a mc:Clause ; mc:clausePattern ex:c_p ; mc:hasProvenanceKind mc:Asserted .
        ex:c a mc:ManeuverRecord ; mc:hasPreconditionClause ex:c_clause ; mc:hasProvenanceKind mc:Asserted .
        ex:population mc:includesMember ex:c .'''
        after=self.admit(data,source='weaker-population-member')
        second=self.results()[request['id']]
        self.assertEqual([core.PREFIX+x for x in ('a','b','c')],second['population'])
        self.assertIn(core.PREFIX+'c',second['aligned_records'])
        self.assertEqual([],second['triple']['m'])
        self.assertEqual([],second['triple']['Q'])
        self.assertEqual(S+'operator.dominates',second['triple']['P'][0]['operator'])
        self.assertEqual([core.PREFIX+'user'],second['triple']['P'][0]['values'])
        self.assertNotEqual(first['core'],second['core'])
        self.assertEqual('provisional-estimated',second['identity_status'])
        self.assertNotIn('small-estimation-population',{q['code'] for q in second['qualifications']})
        self.replay(before,after)

    def test_small_estimate_caution_does_not_discount_measured_singleton(self):
        data=core.DATA+core.second_record()+'''
        ex:single a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .'''
        measured=core.computation(name='measured-single',population='single')
        estimated=core.computation('estimated',name='estimated-pair')
        snapshot=self.admit(data,[core.measured(),core.measured(primitive=True),measured,estimated])
        exact=self.results()[measured['id']];estimate=self.results()[estimated['id']]
        self.assertEqual('exact-measured-required-sets',exact['identity_status'])
        self.assertEqual(1,exact['support'])
        self.assertNotIn('small-estimation-population',{q['code'] for q in exact['qualifications']})
        self.assertEqual('provisional-estimated',estimate['identity_status'])
        self.assertIn('small-estimation-population',{q['code'] for q in estimate['qualifications']})
        self.assertIsNotNone(exact['core']);self.assertIsNotNone(estimate['core'])
        self.replay(snapshot)

    def test_multiple_objectives_preserve_core_record_identity_membership_and_history(self):
        request=core.computation()
        items=[core.measured(),core.measured(primitive=True),core.measured('b'),core.measured('b',primitive=True),request]
        before=self.admit(core.DATA+core.second_record(),items)
        original=self.results()[request['id']]
        identity=self.triples(M+'record.same_maneuver_as')
        membership=self.triples(M+'record.aligns_to_core')
        data='''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
        @prefix ex: <urn:required-set:test:> .
        ex:firstPurpose a mc:Objective . ex:secondPurpose a mc:Objective . ex:otherPurpose a mc:Objective .
        ex:a mc:serves ex:firstPurpose,ex:secondPurpose . ex:b mc:serves ex:otherPurpose .'''
        after=self.admit(data,source='objective-ascriptions')
        current=self.results()[request['id']]
        self.assertEqual(original['core'],current['core'])
        self.assertEqual(original['triple'],current['triple'])
        self.assertEqual(1,current['support'])
        self.assertEqual(identity,self.triples(M+'record.same_maneuver_as'))
        self.assertEqual(membership,self.triples(M+'record.aligns_to_core'))
        self.assertEqual({'<'+core.PREFIX+'firstPurpose>','<'+core.PREFIX+'secondPurpose>'},
            {t[2] for t in self.triples(M+'record.serves_objective',core.PREFIX+'a')})
        self.assertEqual(3,len(self.triples(M+'record.serves_objective')))
        self.replay(before,after)

    def test_cyclic_and_self_enablement_do_not_imply_whole_precondition_availability(self):
        data=state.SATISFACTION_DATA+'''
        ex:heldClause a mc:Clause ; mc:clausePattern ex:matching ; mc:hasProvenanceKind mc:Asserted .
        ex:otherClause a mc:Clause ; mc:clausePattern ex:different ; mc:hasProvenanceKind mc:Asserted .
        ex:a a mc:ManeuverRecord ; mc:hasPreconditionClause ex:heldClause ; mc:hasPostconditionClause ex:otherClause ; mc:hasProvenanceKind mc:Asserted .
        ex:b a mc:ManeuverRecord ; mc:hasPreconditionClause ex:otherClause ; mc:hasPostconditionClause ex:heldClause ; mc:hasProvenanceKind mc:Asserted .
        ex:self a mc:ManeuverRecord ; mc:hasPreconditionClause ex:heldClause ; mc:hasPostconditionClause ex:heldClause ; mc:hasProvenanceKind mc:Asserted .
        ex:two a mc:ManeuverRecord ; mc:hasPreconditionClause ex:heldClause,ex:otherClause ; mc:hasProvenanceKind mc:Asserted .
        ex:state <http://www.w3.org/2000/01/rdf-schema#seeAlso> ex:fact .'''
        snapshot=self.admit(data)
        edges={(t[0],t[2]) for t in self.triples(M+'record.can_unlock')}
        n=lambda value:'<urn:integration:'+value+'>'
        self.assertIn((n('a'),n('b')),edges);self.assertIn((n('b'),n('a')),edges)
        self.assertIn((n('self'),n('self')),edges);self.assertIn((n('self'),n('two')),edges)
        available={t[0] for t in self.triples(M+'record.available_in')}
        self.assertIn(n('self'),available);self.assertNotIn(n('two'),available)
        self.assertNotIn(n('b'),available)
        self.replay(snapshot)


if __name__=='__main__':unittest.main()
