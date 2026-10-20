"""Ordinary admission/query/projection/replay for review R4–R7 boundaries."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from test_ontology_defense_producers import DATA, inputs, PREFIX, F, D, TIME
from test_ontology_profile_boundaries import placement_fixture, variation_fixture
from test_ontology_core_producers import computation

M = 'https://maneuvercalculus.org/ontology/maneuver/'
E = 'https://maneuvercalculus.org/ontology/evidence/'
CTX = 'urn:coverage-repair:context'


def joint_fixture(keyed=('obs', 'obs2'), *, observed=True, alternative=False):
    source = DATA + '\nex:obs2 a e:Observable .'
    carrier = inputs(); ground = carrier['items'][-3]; health = carrier['items'][-2]
    ground.update(observables=[PREFIX+'obs', PREFIX+'obs2'], constitution='conjunctive')
    if 'obs' not in keyed:
        source = source.replace(' ; d:face.requires_condition ex:condition', '')
        health['condition_observations'] = []
    if 'obs2' in keyed:
        source += '''
ex:face d:face.requires_condition ex:condition2 .
ex:condition2 a d:FaceCondition ; d:condition.pattern ex:a_p ;
 d:condition.keyed_on ex:obs2 ; p:kind p:kind.asserted .'''
        if observed:
            health['condition_observations'].append({'condition':PREFIX+'condition2','satisfied':True})
    if alternative:
        alt = copy.deepcopy(ground); alt.update(id=PREFIX+'alternative-ground',
            observables=[PREFIX+keyed[0]], constitution='alternative')
        carrier['items'].insert(-2, alt)
    carrier['items'][-1]['projection'] = 'reference'
    return source, carrier


def with_reconstruction(source, carrier, observable='obs'):
    source += '''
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
    gate = {'observable':PREFIX+observable,'face':PREFIX+'face',
        'grounding_computation':PREFIX+'ground-input','health_evaluation':PREFIX+'health-input','at_time':TIME}
    carrier['items'].append({'kind':'reconstruction','id':PREFIX+'reconstruction',
        'library_scope':PREFIX+'reconLibrary','library_revision':'review-joint/1','depth_bound':1,
        'frame_scope':PREFIX+'frame','start_facts':[PREFIX+'start'],'required_end':[PREFIX+'goal'],
        'role_bindings':{PREFIX+'actor':PREFIX+'entity'},
        'hard_observations':[dict(gate,id=PREFIX+'absent',kind='absent',pattern=PREFIX+'goal')],
        'score_weights':{'adversary_cost':-1,'prior_likelihood':1,'parsimony':-1,
                         'observation_consistency':1,'fabricability':-1},'score_features':[]})
    return source, carrier


class MaintainedCoverageReviewRepairTests(unittest.TestCase):
    def admit(self, source, carrier):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        session = WorldSession(temp.name, ScriptedExtractor({}))
        snapshot = session.admit_ontology(source,source_id='coverage-repair-source',
            context=CTX,evaluation_time=12,inputs=carrier)
        query = session.query_ontology(context=CTX)
        self.assertEqual(snapshot['world']['ontology'], History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session, snapshot, query['contexts'][0]['computations']

    def test_joint_grounding_requires_each_constituent_for_coverage_and_absence(self):
        for keyed in (('obs',), ('obs2',), ('obs','obs2')):
            with self.subTest(keyed=keyed):
                source, carrier = with_reconstruction(*joint_fixture(keyed),observable=keyed[0])
                session, snapshot, rows = self.admit(source,carrier)
                coverage = next(r for r in rows if r['kind']=='coverage_evaluation')
                recon = next(r for r in rows if r['kind']=='reconstruction')
                if len(keyed)==2:
                    self.assertEqual('covered',coverage['verdict']['value'])
                    self.assertEqual('spanning',coverage['dimensions']['grounding']['role'])
                    self.assertEqual([[PREFIX+'b']], [r['sequence'] for r in recon['survivors']])
                else:
                    self.assertIsNone(coverage['dimensions']['grounding'])
                    self.assertEqual('not-covered',coverage['verdict']['value'])
                    self.assertEqual({(PREFIX+'a',),(PREFIX+'b',)}, {tuple(r['sequence']) for r in recon['survivors']})
                    self.assertEqual([],recon['eliminated'])
                lens=session.project_ontology({'lens':'incident','context':CTX},snapshot_id=snapshot['snapshot_id'])
                self.assertEqual(coverage,lens['coverage'][0])

    def test_joint_names_need_observation_and_independent_alternative_remains_usable(self):
        for observed, alternative in ((False,False),(True,True)):
            with self.subTest(observed=observed,alternative=alternative):
                source, carrier=joint_fixture(('obs',) if alternative else ('obs','obs2'),
                                               observed=observed,alternative=alternative)
                _,_,rows=self.admit(source,carrier)
                coverage=next(r for r in rows if r['kind']=='coverage_evaluation')
                if alternative:
                    self.assertEqual('covered',coverage['verdict']['value'])
                    self.assertEqual(PREFIX+'alternative-ground',coverage['dimensions']['grounding']['input_id'])
                else:
                    self.assertIsNone(coverage['dimensions']['grounding'])
                    self.assertEqual('not-covered',coverage['verdict']['value'])

    def test_deployed_unreachable_break_retains_conflict_and_environment_design_gap(self):
        for unreachable in (True,False):
            with self.subTest(unreachable=unreachable):
                source,carrier=placement_fixture(reachable_admin_only=unreachable,deployed=True)
                session,snapshot,rows=self.admit(source,carrier)
                coverage=next(r for r in rows if r['kind']=='coverage_evaluation')
                placement=coverage['defenses'][0]['placements'][0]
                lens=session.project_ontology({'lens':'environment','context':CTX,'posture':PREFIX+'posture'})
                query=session.query_ontology(predicate='<'+M+'transfer.result_to>')['triples']
                if unreachable:
                    self.assertIsNone(coverage['dimensions']['break'])
                    self.assertEqual('no-placement-available',coverage['placement_state'])
                    self.assertNotEqual('established',placement['transfer']['status'])
                    self.assertEqual([],query)
                    self.assertIn('placement-reach-conflict',{q['code'] for q in coverage['qualifications']})
                    self.assertIn('unreachable-defeating-values',{r['finding'] for r in lens['design_gaps']})
                else:
                    self.assertTrue(coverage['dimensions']['break'])
                    self.assertEqual('established',placement['transfer']['status'])
                    self.assertTrue(query)
                self.assertTrue(coverage['defenses'][0]['deployed'])
                self.assertTrue(session.query_ontology(subject='<'+PREFIX+'posture>',
                    predicate='<'+F+'posture.deploys>', object='<'+PREFIX+'action>')['triples'])
                if unreachable:
                    self.assertTrue(session.query_ontology(subject='<'+PREFIX+'access>',
                        predicate='<https://maneuvercalculus.org/ontology/state/variable.reachable_value>',
                        object='<'+PREFIX+'admin>')['triples'])
                self.assertEqual(snapshot['snapshot_id'],lens['snapshot_id'])

    def test_tool_population_retains_missing_coverage_and_explicit_subset(self):
        source=DATA+'''@prefix w: <https://maneuvercalculus.org/ontology/world/> .
ex:tool a w:Tool . ex:a m:record.realized_by_tool ex:tool . ex:target m:record.realized_by_tool ex:tool .'''
        carrier=inputs();carrier['items'][-1]['projection']='reference'
        later_health=copy.deepcopy(carrier['items'][-2]);later_health.update(id=PREFIX+'later-health',at_time='2026-10-12T13:00:00Z')
        for row in later_health['source_statuses']:row['availability']='down'
        later_coverage=copy.deepcopy(carrier['items'][-1]);later_coverage.update(id=PREFIX+'later-coverage',at_time=later_health['at_time'])
        carrier['items'].extend([later_health,later_coverage])
        session,snapshot,_=self.admit(source,carrier)
        request={'lens':'tool','context':CTX,'tool':PREFIX+'tool'}
        full=session.project_ontology(request)
        subset=session.project_ontology(dict(request,maneuvers=[PREFIX+'a']))
        self.assertIsNone(full['groups'][0]['gap'])
        self.assertEqual([PREFIX+'target'],full['groups'][0]['missing_coverage'])
        self.assertFalse(subset['groups'][0]['gap'])
        self.assertEqual([],subset['groups'][0]['missing_coverage'])
        self.assertTrue(full['groups'][1]['gap'])
        self.assertEqual([PREFIX+'target'],full['groups'][1]['missing_coverage'])
        self.assertNotEqual(full['groups'],subset['groups'])
        self.assertEqual(snapshot['world']['ontology']['contexts'][0],full['evidence'])
        missing_time=session.project_ontology(dict(request,at_time='2026-10-13T12:00:00Z'))
        self.assertEqual([PREFIX+'a',PREFIX+'target'],missing_time['groups'][0]['missing_coverage'])


    def test_transfer_uses_the_explicit_selected_population_support(self):
        source,carrier=variation_fixture()
        source+='\nex:population_b a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:b .'
        carrier['items'].append(computation(name='computation_b',population='population_b'))
        coverage=next(r for r in carrier['items'] if r['kind']=='coverage_evaluation')
        coverage['placements']=[{'action':PREFIX+'action','function':'prevent','locus':'mechanism',
            'component':PREFIX+'primitive','evidence':[PREFIX+'held-common-primitive']}]
        other=copy.deepcopy(coverage);other.update(id=PREFIX+'coverage_b',
            core_computation=PREFIX+'computation_b',required_set=PREFIX+'computation')
        carrier['items'].append(other)
        session,_,rows=self.admit(source,carrier)
        by_id={r['input_id']:r for r in rows}
        self.assertEqual(by_id[PREFIX+'computation']['core'],by_id[PREFIX+'computation_b']['core'])
        for row_id,computation_id,value in ((coverage['id'],PREFIX+'computation',2),
                (other['id'],PREFIX+'computation_b',1)):
            row=by_id[row_id];transfer=row['defenses'][0]['placements'][0]['transfer']
            self.assertEqual(value,transfer['core_support'])
            self.assertEqual(computation_id,transfer['core_support_basis']['computation'])
            self.assertEqual(by_id[computation_id]['support_basis'],transfer['core_support_basis'])
            self.assertEqual(value==1,transfer['no_transfer_demonstrated'])
        self.assertEqual([],session.query_ontology(predicate='<'+M+'core.support>')['triples'])

    def test_reference_projection_cannot_combine_quality_from_different_faces(self):
        source=DATA.replace('d:selectivity.status.selective','d:selectivity.status.nonselective')
        face_definition=DATA[DATA.index('ex:face a d:Face'):DATA.index('ex:condition a d:FaceCondition')]
        source+='\n'+face_definition.replace('ex:face','ex:otherFace').replace('d:face.falsifiable true','d:face.falsifiable false')
        source+='\nex:action f:maneuver.observes_face ex:otherFace .'
        carrier=inputs();carrier['items'][-2]['faces'].append(PREFIX+'otherFace')
        carrier['items'][-1]['projection']='reference'
        _,_,rows=self.admit(source,carrier)
        result=next(r for r in rows if r['kind']=='coverage_evaluation')
        self.assertEqual(2,len(result['faces']))
        self.assertTrue(result['dimensions']['assurance'])
        self.assertEqual('selective',result['dimensions']['selectivity'])
        self.assertEqual('spanning',result['dimensions']['grounding']['role'])
        self.assertEqual('not-covered',result['verdict']['value'])
        self.assertFalse(any(f['assurance'] is True and f['selectivity']=='selective' for f in result['faces']))


if __name__ == '__main__':unittest.main()
