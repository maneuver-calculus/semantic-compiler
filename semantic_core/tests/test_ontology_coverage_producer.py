"""§§9–10 derive deployed defenses and independent coverage from producer state."""
import importlib
import unittest
from rdflib import Graph, Literal, Namespace, RDF, XSD, URIRef, RDFS

M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
D = Namespace('https://maneuvercalculus.org/ontology/detection/')
F = Namespace('https://maneuvercalculus.org/ontology/defense/')
E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
V = Namespace('https://maneuvercalculus.org/ontology/coverage/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')
BASE = Namespace('https://maneuvercalculus.org/ontology/core#')
EX = Namespace('urn:coverage:test:')
TIME = '2026-10-12T12:00:00Z'


class CoverageProducerTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('mc_ontology.coverage')
        except ModuleNotFoundError:
            self.fail('The ordinary-input defense and coverage producer is missing')

    def graph(self):
        g = Graph()
        for node, kind in ((EX.record, M.Record), (EX.posture, F.DeploymentPosture),
                           (EX.action, F.Maneuver), (EX.face, D.Face), (EX.core, M.Core),
                           (EX.obs, E.Observable)):
            g.add((node, RDF.type, kind))
        g.add((EX.posture, F['posture.deploys'], EX.action))
        g.add((EX.posture, BASE.postureCompletenessClaim, EX.posture_claim))
        g.add((EX.posture_claim, RDF.type, C.Scope))
        g.add((EX.posture_claim, C['scope.kind'], C['scope.kind.completeness_claim']))
        g.add((EX.posture_claim, C['scope.member'], EX.action))
        g.add((EX.action, F['maneuver.observes_face'], EX.face))
        g.add((EX.face, D['face.watches_maneuver'], EX.record))
        g.add((EX.face, D['face.requires_condition'], EX.condition))
        g.add((EX.condition, D['condition.keyed_on'], EX.obs))
        g.add((EX.face, D['face.falsifiable'], Literal(True)))
        g.add((EX.face, D['face.falsification_method'], Literal('independent ground truth')))
        g.add((EX.face, D['face.validation_status'], D['validation.status.validated']))
        g.add((EX.face, D['face.validation_test'], Literal('test-validation')))
        g.add((EX.face, D['face.validation_date'], Literal('2026-10-11', datatype=XSD.date)))
        g.add((EX.face, D['face.selectivity'], D['selectivity.status.selective']))
        g.add((EX.face, D['face.selectivity_test'], Literal('test-benign')))
        g.add((EX.face, D['face.selectivity_population'], Literal('authorized fleet')))
        return g

    def item(self):
        return {'kind': 'coverage_evaluation', 'id': str(EX.request), 'maneuver': str(EX.record),
                'posture': str(EX.posture), 'at_time': TIME, 'core_computation': str(EX.compute),
                'modeled_cells': [str(F['cell.' + fn + '.' + loc]) for fn in ('prevent','detect','respond')
                                  for loc in ('precondition','mechanism','postcondition')]}

    def prior(self, health='live'):
        return [{'kind': 'core_computation', 'input_id': str(EX.compute), 'core': str(EX.core),
                 'required_sets': [{'record': str(EX.record), 'P': [], 'm': [str(EX.primitive)],
                    'Q': [], 'complete': True, 'provenance': 'measured',
                    'carried_elements': {'P': {}, 'm': {str(EX.primitive): str(EX.primitive)}, 'Q': {}}}]},
                {'kind': 'health_evaluation', 'at_time': TIME, 'faces': [
                    {'face': str(EX.face), 'health': health, 'qualifications': [], 'sources': [],
                     'absence_evidence_eligible': True}]},
                {'kind': 'grounding_evidence', 'grounding': str(EX.grounding), 'core': str(EX.core),
                 'record': str(EX.record), 'component': str(EX.primitive), 'component_position': 'mechanism',
                 'observables': [str(EX.obs)], 'role': 'spanning', 'core_support': 2,
                 'qualifications': [], 'derived_grade': None}]

    def produce(self, item=None, graph=None, prior=None):
        return self.module().produce(self.graph() if graph is None else graph,
            [{'input': self.item() if item is None else item, 'source_event': 'coverage-event'}],
            context='urn:coverage:context', evaluation_time=12,
            prior_results=self.prior() if prior is None else prior)

    def test_all_five_dimensions_are_independent_and_time_posture_are_retained(self):
        result = self.produce()['results'][0]
        self.assertEqual({'break','liveness','grounding','assurance','selectivity'}, set(result['dimensions']))
        self.assertEqual(False, result['dimensions']['break'])
        self.assertEqual('live', result['dimensions']['liveness'])
        self.assertEqual('spanning', result['dimensions']['grounding']['role'])
        self.assertEqual(True, result['dimensions']['assurance'])
        self.assertEqual('selective', result['dimensions']['selectivity'])
        self.assertEqual(TIME, result['at_time'])
        self.assertEqual(str(EX.posture), result['posture'])
        self.assertNotIn('verdict', result)

    def test_prevention_at_required_primitive_breaks_even_when_all_faces_blind(self):
        item = self.item()
        item['placements'] = [{'action': str(EX.action), 'function': 'prevent', 'locus': 'mechanism',
                               'component': str(EX.primitive), 'evidence': [str(EX.observation)]}]
        result = self.produce(item, prior=self.prior('blind'))['results'][0]
        self.assertTrue(result['dimensions']['break'])
        self.assertEqual('blind', result['dimensions']['liveness'])
        self.assertEqual('placement-deployed', result['placement_state'])

    def test_unclaimed_posture_does_not_turn_missing_break_into_false(self):
        graph = self.graph(); graph.remove((EX.posture, BASE.postureCompletenessClaim, None))
        result = self.produce(graph=graph)['results'][0]
        self.assertIsNone(result['dimensions']['break'])
        self.assertIsNone(result['rdf_record'])
        self.assertIn('posture-deployment-unmodeled', {q['code'] for q in result['qualifications']})
        item = self.item(); item['placements'] = [{'action':str(EX.action), 'function':'prevent',
            'locus':'mechanism', 'component':str(EX.primitive), 'evidence':[str(EX.observation)]}]
        self.assertTrue(self.produce(item, graph=graph)['results'][0]['dimensions']['break'])

    def test_unrelated_claim_cannot_close_an_unclaimed_defender_action(self):
        graph = self.graph(); graph.set((EX.posture_claim, C['scope.member'], EX.unrelated))
        result = self.produce(graph=graph)['results'][0]
        self.assertIsNone(result['dimensions']['break'])
        self.assertIn(str(EX.action), result['posture_completeness']['unclaimed_actions'])

    def test_explicit_action_scope_closes_empty_deployment_and_retains_claim(self):
        graph = self.graph(); graph.remove((EX.posture, F['posture.deploys'], None))
        result = self.produce(graph=graph)['results'][0]
        self.assertFalse(result['dimensions']['break'])
        self.assertTrue(result['posture_completeness']['closed'])
        self.assertEqual([str(EX.posture_claim)], result['posture_completeness']['claims'])

    def test_explicit_empty_scope_does_not_close_known_actions_outside_its_members(self):
        graph = self.graph(); graph.remove((EX.posture_claim, C['scope.member'], None))
        graph._explicit_empty_scopes = {EX.posture_claim}
        result = self.produce(graph=graph)['results'][0]
        self.assertIsNone(result['dimensions']['break'])
        self.assertEqual([str(EX.action)], result['posture_completeness']['unclaimed_actions'])
        graph.remove((EX.action, None, None))
        graph.remove((EX.posture, F['posture.deploys'], None))
        result = self.produce(graph=graph)['results'][0]
        self.assertFalse(result['dimensions']['break'])
        self.assertTrue(result['posture_completeness']['closed'])

    def test_cell_scope_does_not_implicitly_close_deployment_membership(self):
        graph = self.graph(); graph.set((EX.posture_claim, C['scope.member'], F['cell.prevent.mechanism']))
        result = self.produce(graph=graph)['results'][0]
        self.assertIsNone(result['dimensions']['break'])
        self.assertEqual([str(EX.posture_claim)], result['posture_completeness']['unsupported_claims'])

    def test_detect_never_structurally_breaks(self):
        item = self.item()
        item['placements'] = [{'action': str(EX.action), 'function': 'detect', 'locus': 'mechanism',
                               'component': str(EX.primitive), 'evidence': [str(EX.observation)]}]
        self.assertFalse(self.produce(item)['results'][0]['dimensions']['break'])

    def test_unused_or_disabled_action_does_not_supply_deployed_break(self):
        item = self.item()
        item['placements'] = [{'action': str(EX.action), 'function': 'prevent', 'locus': 'mechanism',
                               'component': str(EX.primitive), 'evidence': [str(EX.observation)]}]
        item['disabled_actions'] = [str(EX.action)]
        self.assertFalse(self.produce(item)['results'][0]['dimensions']['break'])

    def test_joint_pairs_do_not_form_cartesian_occupancy(self):
        item = self.item()
        item['placements'] = [
            {'action': str(EX.action), 'function': 'prevent', 'locus': 'mechanism',
             'component': str(EX.primitive), 'evidence': [str(EX.observation)]},
            {'action': str(EX.action), 'function': 'detect', 'locus': 'precondition',
             'component': str(EX.face), 'evidence': [str(EX.observation)]}]
        result = self.produce(item)['results'][0]
        self.assertEqual({str(F['cell.prevent.mechanism']), str(F['cell.detect.precondition'])},
                         set(result['defenses'][0]['cells']))

    def test_variation_shared_by_several_aligned_records_has_record_set_scope(self):
        graph = self.graph()
        graph.add((EX.core,M['core.composes'],EX.core_primitive))
        prior = self.prior()
        for record in (EX.record,EX.sibling):
            graph.add((record,M['record.aligns_to_core'],EX.core))
        sibling = dict(prior[0]['required_sets'][0]); sibling['record']=str(EX.sibling)
        prior[0]['required_sets'].append(sibling)
        profile = self.produce(graph=graph,prior=prior)['results'][0]['profile']
        candidate = next(c for row in profile['cells'] for c in row['candidates']
                         if c['component']==str(EX.primitive))
        self.assertEqual('record-set',candidate['transfer'])
        self.assertEqual([str(EX.record),str(EX.sibling)],candidate['transfer_records'])

    def test_containment_has_no_break_and_requires_lifecycle_evidence_for_continuation_changes(self):
        item = self.item(); prior = self.prior()
        item['placements']=[{'action':str(EX.action),'function':'respond','locus':'effect',
            'component':str(EX.post),'mode':'containment','evidence':[str(EX.observation)]}]
        result = self.produce(item,prior=prior)['results'][0]
        self.assertFalse(result['dimensions']['break'])
        self.assertIn('containment-effects-require-state-evidence',{q['code'] for q in result['qualifications']})

    def test_cell_breaks_is_bound_to_reified_action_cell_occupancy_not_global_cell(self):
        item = self.item(); item['placements']=[{'action':str(EX.action),'function':'prevent',
            'locus':'mechanism','component':str(EX.primitive),'evidence':[str(EX.observation)]}]
        output = self.produce(item)
        occupancies = list(output['derived'].subjects(F['cell.breaks'],Literal(True,datatype=XSD.boolean)))
        self.assertEqual(1,len(occupancies))
        self.assertIn((occupancies[0],RDF.subject,EX.action),output['derived'])
        self.assertIn((occupancies[0],RDF.object,F['cell.prevent.mechanism']),output['derived'])

    def test_unknown_source_health_escalates_and_does_not_become_live(self):
        prior = self.prior(None)
        result = self.produce(prior=prior)['results'][0]
        self.assertIsNone(result['dimensions']['liveness'])
        self.assertTrue(result['escalations'])
        self.assertIsNone(result['rdf_record'])

    def test_unmodeled_maneuver_or_cells_are_not_assumed_covered(self):
        g = self.graph(); g.remove((EX.record, RDF.type, M.Record))
        result = self.produce(graph=g)['results'][0]
        self.assertTrue(result['escalations'])
        self.assertIsNone(result['rdf_record'])
        item = self.item(); item['modeled_cells'] = []
        result = self.produce(item)['results'][0]
        self.assertEqual(9, len(result['unmodeled_cells']))
        self.assertIsNone(result['dimensions']['break'])

    def test_nonselectivity_does_not_erase_good_health_or_assurance(self):
        g = self.graph(); g.set((EX.face, D['face.selectivity'], D['selectivity.status.nonselective']))
        result = self.produce(graph=g)['results'][0]
        self.assertEqual('live', result['dimensions']['liveness'])
        self.assertTrue(result['dimensions']['assurance'])
        self.assertEqual('nonselective', result['dimensions']['selectivity'])

    def test_reference_projection_is_opt_in_and_requires_same_face(self):
        item = self.item(); item['projection'] = 'reference'
        self.assertEqual('covered', self.produce(item)['results'][0]['verdict']['value'])
        g = self.graph(); g.set((EX.face, D['face.falsifiable'], Literal(False)))
        self.assertEqual('not-covered', self.produce(item, graph=g)['results'][0]['verdict']['value'])

    def test_profile_is_independent_of_posture_and_has_nine_cells(self):
        one = self.produce()['results'][0]['profile']
        g = self.graph(); g.remove((EX.posture, F['posture.deploys'], None))
        two = self.produce(graph=g)['results'][0]['profile']
        self.assertEqual(one, two)
        self.assertEqual(9, len(one['cells']))
        self.assertNotIn('liveness', one)
        self.assertNotIn('assurance', one)
        self.assertNotIn('selectivity', one)

    def test_missing_test_provenance_is_not_validation(self):
        g = self.graph(); g.remove((EX.face, D['face.validation_test'], None))
        self.assertIsNone(self.produce(graph=g)['results'][0]['dimensions']['assurance'])

    def test_health_at_another_time_cannot_supply_current_coverage(self):
        prior = self.prior(); prior[1]['at_time'] = '2026-10-11T12:00:00Z'
        self.assertIsNone(self.produce(prior=prior)['results'][0]['dimensions']['liveness'])

    def transfer_case(self):
        graph=self.graph();prior=self.prior();item=self.item()
        row=prior[0]['required_sets'][0]
        for part,name,locus in (('P','pre','precondition'),('Q','post','effect')):
            pattern=EX[name];spec={'variable':str(EX[name+'Variable']),'roles':[str(EX.actor)],
                'operator':str(S['operator.equals']),'values':[str(EX[name+'Value'])]}
            for p,o in ((RDF.type,S.ConditionPattern),(S['pattern.variable'],URIRef(spec['variable'])),
                        (S['pattern.role'],EX.actor),(S['pattern.operator'],S['operator.equals']),
                        (S['pattern.required_value'],URIRef(spec['values'][0]))):
                graph.add((pattern,p,o))
            row[part]=[spec];row['carried_elements'][part]={str(EX[name+'Clause']):{'pattern':str(pattern),'spec':spec}}
            graph.add((EX.core,M['core.requires_state' if part=='P' else 'core.requires_effect'],pattern))
        graph.add((EX.core,M['core.composes'],EX.primitive));graph.add((EX.core,M['core.support'],Literal(2)))
        for record in (EX.record,EX.sibling):
            graph.add((record,RDF.type,M.Record));graph.add((record,M['record.aligns_to_core'],EX.core))
        import copy
        sibling=copy.deepcopy(row);sibling['record']=str(EX.sibling);prior[0]['required_sets'].append(sibling)
        item['placements']=[]
        for action,function,locus,component in ((EX.prevent,'prevent','precondition',EX.pre),
            (EX.respond,'respond','effect',EX.post),(EX.detect,'detect','mechanism',EX.obs)):
            graph.add((action,RDF.type,F.Maneuver));graph.add((EX.posture,F['posture.deploys'],action))
            item['placements'].append({'action':str(action),'function':function,'locus':locus,
                'component':str(component),'evidence':[str(EX[function+'Observed'])]})
        graph.add((EX.detect,F['maneuver.observes_face'],EX.face))
        return graph,prior,item

    def test_actual_three_function_transfer_is_scoped_to_placement_and_core(self):
        graph,prior,item=self.transfer_case();out=self.produce(item,graph,prior)
        placements=[p for d in out['results'][0]['defenses'] for p in d['placements']
                    if d['action'] in {str(EX.prevent),str(EX.respond),str(EX.detect)}]
        self.assertEqual(3,len(placements))
        for p in placements:
            with self.subTest(function=p['function']):
                transfer=p['transfer'];self.assertEqual('class-wide',transfer['scope'])
                self.assertEqual('established',transfer['status'])
                self.assertEqual([str(EX.record),str(EX.sibling)],transfer['result_records'])
                self.assertEqual(str(EX.core),transfer['core'])
                subject=URIRef(p['occupancy'])
                self.assertIn((subject,M['transfer.scope'],C['scope.level.class_wide']),out['derived'])
                self.assertIn((subject,M['transfer.result_to'],EX.sibling),out['derived'])
                self.assertIn((subject,RDFS.seeAlso,EX.core),out['derived'])
                self.assertFalse(list(out['derived'].objects(URIRef(p['action']),M['transfer.scope'])))

    def test_undeployed_scope_is_potential_and_unsupported_component_has_no_scope(self):
        graph,prior,item=self.transfer_case();item['disabled_actions']=[str(EX.prevent)]
        item['placements'][1]['component']=str(EX.unmodeled)
        out=self.produce(item,graph,prior)['results'][0]
        actual={p['function']:p['transfer'] for d in out['defenses'] for p in d['placements']
                if d['action'] in {str(EX.prevent),str(EX.respond),str(EX.detect)}}
        self.assertEqual('class-wide',actual['prevent']['scope'])
        self.assertEqual('potential',actual['prevent']['status'])
        self.assertEqual([],actual['prevent']['result_records'])
        self.assertIsNone(actual['respond']['scope']);self.assertTrue(actual['respond']['qualifications'])

    def test_actual_variation_transfer_remains_record_scoped(self):
        graph,prior,item=self.transfer_case()
        graph.remove((EX.core,M['core.requires_state'],EX.pre))
        prior[0]['required_sets'][1]['P']=[]
        out=self.produce(item,graph,prior)['results'][0]
        placement=next(p for d in out['defenses'] for p in d['placements'] if p['action']==str(EX.prevent))
        self.assertEqual('record',placement['transfer']['scope'])
        self.assertEqual([str(EX.record)],placement['transfer']['result_records'])

    def test_blind_detection_retains_potential_scope_without_result_transfer(self):
        graph,prior,item=self.transfer_case();prior[1]['faces'][0]['health']='blind'
        out=self.produce(item,graph,prior)['results'][0]
        placement=next(p for d in out['defenses'] for p in d['placements'] if p['action']==str(EX.detect))
        self.assertEqual('class-wide',placement['transfer']['scope'])
        self.assertEqual('potential',placement['transfer']['status'])
        self.assertEqual([],placement['transfer']['result_records'])

    def test_structural_edge_without_result_evidence_retains_only_potential_scope(self):
        graph,prior,item=self.transfer_case()
        item['placements']=[p for p in item['placements'] if p['action']!=str(EX.prevent)]
        graph.add((EX.prevent,F['maneuver.invalidates_condition'],EX.pre))
        out=self.produce(item,graph,prior)
        placement=next(p for d in out['results'][0]['defenses'] for p in d['placements'] if p['action']==str(EX.prevent))
        self.assertEqual('class-wide',placement['transfer']['scope'])
        self.assertEqual('potential',placement['transfer']['status'])
        self.assertEqual([],placement['transfer']['result_records'])
        self.assertIn('placement-result-transfer-unestablished',
                      {q['code'] for q in placement['transfer']['qualifications']})
        subject=URIRef(placement['occupancy'])
        self.assertIn((subject,M['transfer.scope'],C['scope.level.class_wide']),out['derived'])
        self.assertFalse(list(out['derived'].objects(subject,M['transfer.result_to'])))


if __name__ == '__main__':
    unittest.main()
