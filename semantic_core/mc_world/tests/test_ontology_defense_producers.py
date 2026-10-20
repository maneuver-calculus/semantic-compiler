"""Ordinary RDF + evidence carriers produce health/grounding/coverage in History."""
import copy
import tempfile
import unittest
from pathlib import Path

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from test_ontology_core_producers import DATA as CORE_DATA, PREFIX, measured, computation


TIME = '2026-10-12T12:00:00Z'
F = 'https://maneuvercalculus.org/ontology/defense/'
D = 'https://maneuvercalculus.org/ontology/detection/'
DATA = CORE_DATA + '''
@prefix d: <https://maneuvercalculus.org/ontology/detection/> .
@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
@prefix f: <https://maneuvercalculus.org/ontology/defense/> .
@prefix m: <https://maneuvercalculus.org/ontology/maneuver/> .
@prefix p: <https://maneuvercalculus.org/ontology/provenance/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:obs a e:Observable .
ex:primitive m:primitive.manifests_as ex:obs .
ex:sourceA a d:Source . ex:sourceB a d:Source .
ex:face a d:Face ; d:face.watches_maneuver ex:a ;
 d:face.combinator d:combinator.redundant ; d:face.combinator_threshold 1 ;
 d:face.trigger_source ex:sourceA, ex:sourceB ; d:face.requires_condition ex:condition ;
 d:face.falsifiable true ; d:face.falsification_method "Independent reference observation" ;
 d:face.validation_status d:validation.status.validated ;
 d:face.validation_test "validation-run-1" ; d:face.validation_date "2026-10-11"^^xsd:date ;
 d:face.selectivity d:selectivity.status.selective ; d:face.selectivity_test "benign-run-1" ;
 d:face.selectivity_population "authorized control population" ; p:kind p:kind.measured .
ex:condition a d:FaceCondition ; d:condition.pattern ex:a_p ; d:condition.keyed_on ex:obs ; p:kind p:kind.asserted .
ex:action a f:Maneuver ; f:maneuver.observes_face ex:face ;
 f:placement.function f:function.detect ; f:placement.locus f:locus.mechanism .
ex:posture a f:DeploymentPosture ; f:posture.deploys ex:action ; mc:postureCompletenessClaim ex:posture-claim .
ex:posture-claim a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:action .
'''


def inputs():
    ground = {'kind': 'grounding_evidence', 'id': PREFIX + 'ground-input',
        'observables': [PREFIX+'obs'], 'component': PREFIX+'primitive',
        'component_position': 'mechanism', 'core_computation': PREFIX+'computation',
        'record': PREFIX+'a', 'evidence': [PREFIX+'manifestation-observation']}
    health = {'kind': 'health_evaluation', 'id': PREFIX+'health-input', 'faces': [PREFIX+'face'],
        'at_time': TIME, 'source_statuses': [
            {'source': PREFIX+'sourceA', 'availability':'up', 'trust':'trusted'},
            {'source': PREFIX+'sourceB', 'availability':'up', 'trust':'trusted'}],
        'shared_dependency_scope':'Both declared channels reviewed; shared collector dependence remains outside this fixture.',
        'condition_observations': [{'condition':PREFIX+'condition','satisfied':True}]}
    coverage = {'kind':'coverage_evaluation','id':PREFIX+'coverage-input','maneuver':PREFIX+'a',
        'posture':PREFIX+'posture','at_time':TIME,'core_computation':PREFIX+'computation',
        'modeled_cells':[F+'cell.'+fn+'.'+loc for fn in ('prevent','detect','respond')
                         for loc in ('precondition','mechanism','postcondition')]}
    return {'schema_version':'mc-ontology-inputs/1',
            'items':[measured(),measured(primitive=True),computation(),ground,health,coverage]}


class MaintainedDefenseProducerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.session = WorldSession(temp.name, ScriptedExtractor({}))

    def admit(self, carrier=None, data=DATA):
        return self.session.admit_ontology(data,source_id='defense-source',context='urn:defense-native:context',
            evaluation_time=12,inputs=inputs() if carrier is None else carrier)

    def results(self):
        return {r['kind']:r for r in self.session.query_ontology()['contexts'][0]['computations']}

    def test_ordinary_inputs_produce_all_three_objects_and_replay(self):
        snapshot = self.admit(); result = self.results()
        self.assertEqual('spanning',result['grounding_evidence']['role'])
        self.assertEqual('live',result['health_evaluation']['faces'][0]['health'])
        coverage = result['coverage_evaluation']
        self.assertEqual({'break','liveness','grounding','assurance','selectivity'},set(coverage['dimensions']))
        self.assertEqual('spanning',coverage['dimensions']['grounding']['role'])
        self.assertTrue(coverage['dimensions']['assurance'])
        self.assertIsNotNone(coverage['rdf_record'])
        self.assertNotIn('verdict',coverage)
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])
        query = self.session.query_ontology(predicate='<'+D+'health_fact.value>')
        self.assertEqual(['derived'],[r['kind'] for r in query['triples']])

    def test_unreported_source_is_retained_as_gap_in_maintained_coverage(self):
        carrier = inputs(); carrier['items'][-2]['source_statuses'].pop()
        self.admit(carrier)
        result = self.results()
        self.assertIsNone(result['health_evaluation']['faces'][0]['health'])
        self.assertIsNone(result['coverage_evaluation']['dimensions']['liveness'])
        self.assertTrue(result['coverage_evaluation']['escalations'])
        self.assertIsNone(result['coverage_evaluation']['rdf_record'])

    def test_posture_claim_controls_negative_deployment_without_overriding_positive_break(self):
        data = DATA.replace(' ; mc:postureCompletenessClaim ex:posture-claim', '')
        snapshot = self.admit(data=data)
        result = self.results()['coverage_evaluation']
        self.assertIsNone(result['dimensions']['break'])
        self.assertIsNone(result['rdf_record'])
        self.assertFalse(result['posture_completeness']['closed'])
        self.assertEqual(snapshot['world']['ontology'], History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])
        carrier = inputs()
        carrier['items'][-1]['placements'] = [{'action': PREFIX+'action', 'function': 'prevent',
            'locus': 'mechanism', 'component': PREFIX+'primitive', 'evidence': [PREFIX+'blocked-primitive']}]
        self.setUp()
        self.admit(carrier, data=data)
        self.assertTrue(self.results()['coverage_evaluation']['dimensions']['break'])
        self.setUp()
        self.admit(data=DATA.replace(' ; f:posture.deploys ex:action', ''))
        result = self.results()['coverage_evaluation']
        self.assertFalse(result['dimensions']['break'])
        self.assertTrue(result['posture_completeness']['closed'])
        self.assertEqual([PREFIX+'posture-claim'], result['posture_completeness']['claims'])

    def test_primitive_prevention_break_remains_separate_from_blind_faces(self):
        carrier = inputs()
        for row in carrier['items'][-2]['source_statuses']:
            row['availability'] = 'down'
        carrier['items'][-1]['placements'] = [{'action':PREFIX+'action','function':'prevent',
            'locus':'mechanism','component':PREFIX+'primitive','evidence':[PREFIX+'blocked-primitive']}]
        self.admit(carrier)
        result = self.results()['coverage_evaluation']
        self.assertTrue(result['dimensions']['break'])
        self.assertEqual('blind',result['dimensions']['liveness'])
        self.assertEqual('placement-deployed',result['placement_state'])

    def test_validation_failure_overrides_telemetry_without_two_health_values(self):
        data = DATA.replace('d:validation.status.validated','d:validation.status.failed')
        self.admit(data=data)
        result = self.results()
        self.assertEqual('live',result['health_evaluation']['faces'][0]['telemetry_health'])
        self.assertEqual('blind',result['health_evaluation']['faces'][0]['health'])
        query = self.session.query_ontology(predicate='<'+D+'health_fact.value>')
        self.assertEqual(['<'+D+'health.blind>'],[r['triple'][2] for r in query['triples']])

    def test_future_validation_preserves_live_telemetry_without_absence_assurance(self):
        data=DATA.replace('"2026-10-11"^^xsd:date','"2026-10-13"^^xsd:date')
        snapshot=self.admit(data=data);result=self.results()
        face=result['health_evaluation']['faces'][0]
        self.assertEqual('live',face['health'])
        self.assertFalse(face['absence_evidence_eligible'])
        self.assertIsNone(result['coverage_evaluation']['dimensions']['assurance'])
        self.assertIn('validation-not-established-at-time',{q['code'] for q in face['qualifications']})
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_declared_grade_aggregation_preserves_measured_attestation_and_disagreement(self):
        carrier = inputs(); ground=carrier['items'][-3]
        ground['grade_order']=[PREFIX+'grade-low',PREFIX+'grade-high']
        ground['observable_grades']=[{'observable':PREFIX+'obs','grade':PREFIX+'grade-low',
            'provenance':'measured','test':PREFIX+'constituent-test','evidence':[PREFIX+'grade-observation']}]
        ground['attested_grade']={'grade':PREFIX+'grade-high','provenance':'measured',
            'test':PREFIX+'attestation-test','evidence':[PREFIX+'attested-observation']}
        self.admit(carrier)
        result=self.results()['grounding_evidence']
        self.assertEqual(PREFIX+'grade-low',result['derived_grade'])
        self.assertEqual(PREFIX+'grade-high',result['attested_grade'])
        self.assertTrue(result['grade_disagreement'])
        self.assertIn('robustness-crosswalk-unavailable',{q['code'] for q in result['qualifications']})

    def test_reference_lenses_read_persisted_snapshot_and_declare_narrowing(self):
        snapshot=self.admit()
        request={'lens':'incident','context':'urn:defense-native:context','maneuvers':[PREFIX+'a']}
        projection=self.session.project_ontology(request)
        self.assertEqual(snapshot['snapshot_id'],projection['snapshot_id'])
        self.assertEqual(snapshot['world']['ontology']['contexts'][0],projection['evidence'])
        self.assertEqual([PREFIX+'a'],projection['selection']['narrowing']['maneuvers'])
        self.assertEqual({'break','liveness','grounding','assurance','selectivity'},
                         set(projection['coverage'][0]['dimensions']))
        self.session.advance([],evaluation_time=13,checkpoint='later')
        frozen=self.session.project_ontology(request,snapshot_id=snapshot['snapshot_id'])
        self.assertEqual(projection,frozen)
        chain=self.session.project_ontology({'lens':'composite','context':'urn:defense-native:context',
            'sequence':[PREFIX+'a',PREFIX+'a']},snapshot_id=snapshot['snapshot_id'])
        self.assertFalse(chain['ordering']['claims_chronology'])
        self.assertIsNone(chain['intact'])


if __name__ == '__main__':
    unittest.main()
