"""Ordinary-input witnesses for the requirement-level defense evidence map.

These cases assert source-defined table, quality, and response boundaries.
They author no derived grounding, health, core, profile, or coverage object.
"""
import copy
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from test_ontology_defense_producers import DATA, D, F, PREFIX, inputs
from test_ontology_core_producers import DATA as CORE_DATA, measured, computation, second_record


M = 'https://maneuvercalculus.org/ontology/maneuver/'
CONTEXT = 'urn:requirements-defense:context'


class MaintainedDefenseRequirementBoundaryTests(unittest.TestCase):
    def admit(self, data, carrier):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        session = WorldSession(directory.name, ScriptedExtractor({}))
        snapshot = session.admit_ontology(
            data, source_id='requirements-defense-source', context=CONTEXT,
            evaluation_time=12, inputs=carrier,
        )
        results = {row['input_id']: row for row in
                   session.query_ontology()['contexts'][0]['computations']}
        self.assertEqual(snapshot['world']['ontology'],
                         History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session, snapshot, results

    def test_ordered_health_table_is_time_indexed_and_preserves_surviving_quality(self):
        data = DATA + '''
ex:enrichment a d:Source .
ex:face d:face.enrichment_source ex:enrichment .
'''
        carrier = inputs()
        base_health, base_coverage = copy.deepcopy(carrier['items'][-2:])
        carrier['items'] = carrier['items'][:-2]
        expected = ('blind', 'degraded', 'uncertain', 'live')
        for index, status in enumerate(expected):
            health = copy.deepcopy(base_health)
            coverage = copy.deepcopy(base_coverage)
            moment = f'2026-10-12T{12 + index}:00:00Z'
            health.update(id=PREFIX + 'health-' + status, at_time=moment)
            health['source_statuses'][0]['availability'] = 'down' if status == 'blind' else 'up'
            health['source_statuses'][1]['availability'] = 'up' if status == 'live' else 'down'
            health['source_statuses'].append({'source': PREFIX + 'enrichment',
                'availability': 'down' if status in ('blind', 'degraded') else 'up',
                'trust': 'trusted'})
            coverage.update(id=PREFIX + 'coverage-' + status, at_time=moment)
            carrier['items'].extend((health, coverage))
        session, snapshot, results = self.admit(data, carrier)
        for status in expected:
            face = results[PREFIX + 'health-' + status]['faces'][0]
            coverage = results[PREFIX + 'coverage-' + status]
            self.assertEqual(status, face['health'])
            self.assertEqual(status, coverage['dimensions']['liveness'])
            self.assertEqual(face['health'] != 'blind', coverage['faces'][0]['surviving'])
            self.assertEqual(results[PREFIX + 'health-' + status]['at_time'], coverage['at_time'])
            if status != 'blind':
                self.assertTrue(coverage['dimensions']['assurance'])
                self.assertEqual('selective', coverage['dimensions']['selectivity'])
                self.assertEqual('spanning', coverage['dimensions']['grounding']['role'])
        query = session.query_ontology(predicate='<' + D + 'health_fact.value>')
        self.assertEqual({'<' + D + 'health.' + value + '>' for value in expected},
                         {row['triple'][2] for row in query['triples']})
        self.assertTrue(all(row['kind'] == 'derived' for row in query['triples']))
        view = session.project_ontology({'lens': 'incident', 'context': CONTEXT},
                                        snapshot_id=snapshot['snapshot_id'])
        self.assertEqual(set(expected), {row['dimensions']['liveness'] for row in view['coverage']})

    def test_face_quality_dimensions_do_not_promote_nonselective_untested_or_unfalsifiable_faces(self):
        start = DATA.index('ex:face a d:Face')
        end = DATA.index('\nex:condition', start)
        definition = DATA[start:end]
        cases = (
            ('nonselective', 'd:selectivity.status.selective', 'd:selectivity.status.nonselective', True, 'nonselective'),
            ('untested', 'd:selectivity.status.selective', 'd:selectivity.status.untested', True, 'untested'),
            ('unfalsifiable', 'd:face.falsifiable true', 'd:face.falsifiable false', False, 'selective'),
            ('never-validated', 'd:validation.status.validated', 'd:validation.status.never_tested', False, 'selective'),
        )
        data = DATA
        carrier = inputs()
        health, coverage = copy.deepcopy(carrier['items'][-2:])
        health['faces'] = []
        carrier['items'] = carrier['items'][:-2]
        action_names = ['ex:action'] + ['ex:action-' + name for name, *_ in cases]
        for name, old, new, _, _ in cases:
            data += '\n' + definition.replace('ex:face', 'ex:face-' + name).replace(old, new)
            data += f'''
ex:action-{name} a f:Maneuver ; f:maneuver.observes_face ex:face-{name} ;
 f:placement.function f:function.detect ; f:placement.locus f:locus.mechanism .
ex:posture-{name} a f:DeploymentPosture ; f:posture.deploys ex:action-{name} ;
 mc:postureCompletenessClaim ex:quality-scope .
'''
            health['faces'].append(PREFIX + 'face-' + name)
            row = copy.deepcopy(coverage)
            row.update(id=PREFIX + 'quality-' + name, posture=PREFIX + 'posture-' + name,
                       projection='reference')
            carrier['items'].append(row)
        data += '\nex:quality-scope a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ' + ', '.join(action_names) + ' .'
        carrier['items'].append(health)
        session, _, results = self.admit(data, carrier)
        for name, _, _, assurance, selectivity in cases:
            result = results[PREFIX + 'quality-' + name]
            self.assertEqual('live', result['dimensions']['liveness'])
            self.assertEqual('spanning', result['dimensions']['grounding']['role'])
            self.assertIs(assurance, result['dimensions']['assurance'])
            self.assertEqual(selectivity, result['dimensions']['selectivity'])
            self.assertEqual('not-covered', result['verdict']['value'])
            self.assertEqual([PREFIX + 'face-' + name], [row['face'] for row in result['faces']])
        self.assertEqual(4, len(session.project_ontology({'lens': 'incident', 'context': CONTEXT})['coverage']))

    def test_containment_and_recovery_use_required_continuation_effects(self):
        data = DATA.replace('mc:originNeither', 'mc:originDefender') + '''
ex:a mc:hasPostconditionClause ex:a_clause, ex:unused_clause .
ex:target mc:hasPreconditionClause ex:target_clause .
ex:target_clause a mc:Clause ; mc:clausePattern ex:a_p ; mc:hasProvenanceKind mc:Asserted .
ex:unused_variable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ;
 mc:originDeclaration mc:originDefender ; mc:admitsValue ex:admin, ex:user, ex:guest .
ex:unused_pattern a mc:ConditionPattern ; mc:patternVariable ex:unused_variable ;
 mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:admin .
ex:unused_clause a mc:Clause ; mc:clausePattern ex:unused_pattern ; mc:hasProvenanceKind mc:Asserted .
ex:contain a f:Maneuver . ex:recover a f:Maneuver . ex:restore-unused a f:Maneuver .
ex:posture f:posture.deploys ex:contain, ex:recover, ex:restore-unused .
ex:posture-claim mc:includesMember ex:contain, ex:recover, ex:restore-unused .
'''
        carrier = inputs()
        coverage = carrier['items'][-1]
        coverage['placements'] = [
            {'action': PREFIX + action, 'function': 'respond', 'locus': 'effect',
             'component': PREFIX + component, 'mode': mode, 'evidence': [PREFIX + action + '-observed']}
            for action, component, mode in (
                ('contain', 'a_p', 'containment'), ('recover', 'a_p', 'recovery'),
                ('restore-unused', 'unused_pattern', 'recovery'))]
        session, _, results = self.admit(data, carrier)
        result = results[coverage['id']]
        placements = {row['action']: row for defense in result['defenses'] for row in defense['placements']}
        for action, expected in (('contain', False), ('recover', True), ('restore-unused', False)):
            row = placements[PREFIX + action]
            self.assertIs(expected, row['structurally_breaks'])
            self.assertEqual('established' if expected else 'potential' if action == 'contain' else 'unresolved',
                             row['transfer']['status'])
            query = session.query_ontology(subject='<' + PREFIX + action + '>',
                predicate='<' + F + 'maneuver.breaks_maneuver>')
            self.assertEqual(expected, bool(query['triples']))
        self.assertTrue(result['dimensions']['break'])
        self.assertIn('containment-effects-require-state-evidence',
                      {row['code'] for row in result['qualifications']})
        # Placement alone changes no state or type-level enabling relationship.
        self.assertTrue(session.query_ontology(subject='<' + PREFIX + 'a>',
            predicate='<' + M + 'record.can_unlock>', object='<' + PREFIX + 'target>')['triples'])
        self.assertTrue(any(spec['variable'] == PREFIX + 'access'
                            for spec in results[PREFIX + 'computation']['triple']['Q']))
        self.assertFalse(any(spec['variable'] == PREFIX + 'unused_variable'
                             for spec in results[PREFIX + 'computation']['triple']['Q']))

    def test_incidental_key_prediction_uses_derived_tiering_without_changing_current_health(self):
        data = DATA + '''
ex:incidental a mc:Primitive ; m:primitive.manifests_as ex:incidental-observable .
ex:incidental-observable a e:Observable . ex:unmodeled a mc:Primitive .
ex:a mc:composesPrimitive ex:incidental .
'''
        carrier = inputs()
        perturbation = measured(primitive=True, reached=True)
        perturbation.update(id=PREFIX + 'incidental-test', element=PREFIX + 'incidental')
        carrier['items'].insert(2, perturbation)
        ground = copy.deepcopy(next(row for row in carrier['items'] if row['kind'] == 'grounding_evidence'))
        ground.update(id=PREFIX + 'incidental-grounding', component=PREFIX + 'incidental',
                      observables=[PREFIX + 'incidental-observable'])
        unknown = copy.deepcopy(ground)
        unknown.update(id=PREFIX + 'unmodeled-grounding', component=PREFIX + 'unmodeled')
        carrier['items'].extend((ground, unknown))
        session, snapshot, results = self.admit(data, carrier)
        prediction = results[ground['id']]['swap_prediction']
        self.assertEqual('named-incidental-component-changes', prediction['condition'])
        self.assertEqual('keyed-detection-expected-dark', prediction['expectation'])
        self.assertEqual(PREFIX + 'incidental', prediction['component'])
        self.assertTrue(prediction['basis']['tierings'])
        self.assertEqual(['7.3'], prediction['source_clauses'])
        self.assertTrue(prediction['does_not_assert_current_health'])
        self.assertIsNone(results[ground['id']]['role'])
        self.assertIsNone(results[ground['id']]['derived_grade'])
        self.assertIsNone(results[unknown['id']]['swap_prediction'])
        self.assertEqual('grounding-survives-incidental-swaps',
                         results[PREFIX + 'ground-input']['swap_prediction']['expectation'])
        self.assertEqual('live', results[PREFIX + 'health-input']['faces'][0]['health'])
        self.assertEqual('spanning', results[PREFIX + 'coverage-input']['dimensions']['grounding']['role'])
        for tiering in prediction['basis']['tierings']:
            rows = session.query_ontology(subject='<' + tiering + '>',
                predicate='<' + M + 'core.element_tiering.tier>')['triples']
            self.assertEqual(['<' + M + 'core.element_tier.incidental>'], [row['triple'][2] for row in rows])
        view = session.project_ontology({'lens': 'incident', 'context': CONTEXT},
                                        snapshot_id=snapshot['snapshot_id'])
        projected = next(row for row in view['evidence']['computations'] if row['input_id'] == ground['id'])
        self.assertEqual(prediction, projected['swap_prediction'])

    def test_core_and_record_design_profiles_need_no_posture_and_preserve_subject_scope(self):
        data = CORE_DATA.replace('mc:originNeither', 'mc:originDefender') + second_record() + '''
@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
@prefix m: <https://maneuvercalculus.org/ontology/maneuver/> .
ex:primitive m:primitive.manifests_as ex:common-observable .
ex:common-observable a e:Observable . ex:private-observable a e:Observable .
ex:private a mc:Primitive ; m:primitive.manifests_as ex:private-observable .
ex:a mc:composesPrimitive ex:private .
ex:single a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
'''
        private = measured(primitive=True)
        private.update(id=PREFIX + 'test-private', element=PREFIX + 'private')
        core_request = {'kind': 'design_profile', 'id': PREFIX + 'core-profile',
                        'subject_kind': 'core', 'core_computation': PREFIX + 'computation'}
        record_request = dict(core_request, id=PREFIX + 'record-profile', subject_kind='record', record=PREFIX + 'a')
        provisional_request = dict(core_request, id=PREFIX + 'provisional-profile', core_computation=PREFIX + 'provisional')
        carrier = {'schema_version': 'mc-ontology-inputs/1', 'items': [
            measured(), measured(primitive=True), private, measured('b'), measured('b', primitive=True),
            computation(), computation('estimated', name='provisional', population='single'),
            core_request, record_request, provisional_request]}
        session, snapshot, results = self.admit(data, carrier)
        core = results[PREFIX + 'computation']['core']
        profile = results[core_request['id']]['profile']
        self.assertEqual(core, profile['subject'])
        self.assertEqual(9, len(profile['cells']))
        self.assertEqual([PREFIX + 'common-observable'], profile['observable_surface'])
        self.assertEqual({'spanning'}, {row['role'] for row in profile['groundings']})
        self.assertNotIn(PREFIX + 'private', {candidate['component'] for cell in profile['cells'] for candidate in cell['candidates']})
        self.assertEqual([PREFIX + 'common-observable', PREFIX + 'private-observable'],
                         results[record_request['id']]['profile']['observable_surface'])
        self.assertEqual({PREFIX + 'primitive': 'spanning', PREFIX + 'private': 'discriminating'},
            {row['component']: row['role'] for row in results[record_request['id']]['profile']['groundings']})
        self.assertEqual('record', results[record_request['id']]['subject_kind'])
        self.assertIsNone(results[provisional_request['id']]['profile'])
        self.assertIn('core-computation-unresolved',
                      {row['code'] for row in results[provisional_request['id']]['qualifications']})
        self.assertFalse({'posture', 'at_time', 'liveness', 'assurance', 'selectivity'} & profile.keys())
        self.assertEqual([], session.query_ontology(predicate='<' + 'https://maneuvercalculus.org/ontology/coverage/record.maneuver>')['triples'])
        self.assertEqual(['<' + core + '>'], [row['triple'][2] for row in
            session.query_ontology(subject='<' + profile['id'] + '>', predicate='<' + F + 'profile.subject>')['triples']])
        view = session.project_ontology({'lens': 'incident', 'context': CONTEXT})
        self.assertEqual([], view['coverage'])
        self.assertTrue(any(row['input_id'] == core_request['id'] for row in view['evidence']['computations']))
        changed = session.admit_ontology('''
@prefix f: <https://maneuvercalculus.org/ontology/defense/> .
<urn:requirements-defense:unrelated-posture> a f:DeploymentPosture .
''', source_id='independent-posture', context=CONTEXT, evaluation_time=12)
        later = {row['input_id']: row for row in session.query_ontology()['contexts'][0]['computations']}
        self.assertEqual(profile, later[core_request['id']]['profile'])
        self.assertEqual(changed['world']['ontology'], History(session.path).replay(changed['snapshot_id'])['ontology'])
        self.assertEqual(snapshot['world']['ontology'], History(session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_absence_spans_core_siblings_but_private_variation_eliminates_only_its_route(self):
        from test_ontology_profile_boundaries import variation_fixture
        from test_ontology_reconstruction import request
        source, base_carrier = variation_fixture()
        source += '''
@prefix w: <https://maneuvercalculus.org/ontology/world/> .
ex:entity a w:Entity .
ex:start a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:access ; mc:atValue ex:admin ;
 mc:orderKey ex:write-key ; mc:hasProvenanceKind mc:Asserted .
ex:write-key a mc:OrderKey ; mc:drawnFromOrdering ex:order ; mc:writeSource ex:sourceA ;
 mc:keyValue 1 ; mc:hasProvenanceKind mc:Asserted .
ex:goal a mc:ConditionPattern ; mc:patternRole ex:actor ; mc:patternVariable ex:access ;
 mc:patternOperator mc:opEquals ; mc:requiredValue ex:user .
ex:post a mc:Clause ; mc:clausePattern ex:goal ; mc:hasProvenanceKind mc:Asserted .
ex:a mc:hasPostconditionClause ex:post . ex:b mc:hasPostconditionClause ex:post .
ex:reconstruction-library a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a, ex:b .
ex:frame a mc:Scope ; mc:includesMember ex:access .
ex:absent a mc:HardFact ; mc:hardFactKind mc:factAbsent ; mc:hasProvenanceKind mc:Asserted .
'''
        for role, observable, grounding in (('spanning', 'obs', 'ground-input'),
                                             ('discriminating', 'privateObs', 'private-ground-input'),
                                             ('posture-only', 'obs', 'ground-input')):
            with self.subTest(role=role):
                carrier = copy.deepcopy(base_carrier)
                carrier['items'] = [row for row in carrier['items'] if row['kind'] != 'coverage_evaluation']
                if role == 'posture-only':
                    carrier['items'] = [row for row in carrier['items'] if row['kind'] != 'health_evaluation']
                req = request(1)
                req.update(id=PREFIX + 'fan-' + role, library_scope=PREFIX + 'reconstruction-library',
                    frame_scope=PREFIX + 'frame', start_facts=[PREFIX + 'start'], required_end=[PREFIX + 'goal'],
                    role_bindings={PREFIX + 'actor': PREFIX + 'entity'}, hard_observations=[{
                        'id': PREFIX + 'absent', 'kind': 'absent', 'pattern': PREFIX + 'goal',
                        'observable': PREFIX + observable, 'face': PREFIX + 'face',
                        'grounding_computation': PREFIX + grounding,
                        'health_evaluation': PREFIX + 'health-input', 'at_time': '2026-10-12T12:00:00Z'}])
                carrier['items'].append(req)
                data = source.replace('d:condition.keyed_on ex:privateObs', 'd:condition.keyed_on ex:' + observable)
                session, _, results = self.admit(data, carrier)
                fan = results[req['id']]
                self.assertEqual('spanning' if role == 'posture-only' else role, results[PREFIX + grounding]['role'])
                self.assertEqual({PREFIX + 'a', PREFIX + 'b'}, set(results[PREFIX + 'computation']['aligned_records']))
                self.assertEqual({PREFIX + 'a', PREFIX + 'b'} if role == 'spanning' else {PREFIX + 'a'} if role == 'discriminating' else set(),
                                 {row['sequence'][0] for row in fan['eliminated']})
                self.assertEqual([] if role == 'spanning' else [[PREFIX + 'b']] if role == 'discriminating' else [[PREFIX + 'a'], [PREFIX + 'b']],
                                 [row['sequence'] for row in fan['survivors']])
                self.assertTrue(fan['enumeration_complete'])
                eliminated = session.query_ontology(predicate='<' +
                    'https://maneuvercalculus.org/ontology/reconstruction/elimination.hard_fact_eliminates>')['triples']
                self.assertEqual(2 if role == 'spanning' else 1 if role == 'discriminating' else 0, len(eliminated))
                self.assertTrue(all(row['kind'] == 'derived' for row in eliminated))
                if role == 'posture-only':
                    self.assertIn('absence-observability-unresolved', {row['code'] for row in fan['qualifications']})
                    self.assertTrue(session.query_ontology(subject='<' + PREFIX + 'posture>',
                        predicate='<https://maneuvercalculus.org/ontology/core#postureCompletenessClaim>')['triples'])

    def test_reference_discriminating_limb_reads_selected_population_not_grounding_order(self):
        from test_ontology_profile_boundaries import variation_fixture
        data, carrier = variation_fixture()
        data += '\nex:population-b a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:b .'
        carrier['items'].append(computation(name='computation-b', population='population-b'))
        private = next(row for row in carrier['items'] if row['id'] == PREFIX + 'private-ground-input')
        private_b = copy.deepcopy(private)
        private_b.update(id=PREFIX + 'private-ground-b', core_computation=PREFIX + 'computation-b')
        # Put support-one first: relation-array order must not select the
        # population used for the support-sensitive reference projection.
        carrier['items'].insert(carrier['items'].index(private), private_b)
        coverage = next(row for row in carrier['items'] if row['kind'] == 'coverage_evaluation')
        coverage['projection'] = 'reference'
        coverage_b = copy.deepcopy(coverage)
        coverage_b.update(id=PREFIX + 'coverage-b', core_computation=PREFIX + 'computation-b',
                          required_set=PREFIX + 'computation')
        carrier['items'].append(coverage_b)
        session, snapshot, rows = self.admit(data, carrier)
        self.assertEqual(rows[PREFIX + 'computation']['core'], rows[PREFIX + 'computation-b']['core'])
        self.assertEqual(2, rows[private['id']]['core_support'])
        self.assertEqual(1, rows[private_b['id']]['core_support'])
        for request, support, verdict in ((coverage, 2, 'not-covered'), (coverage_b, 1, 'covered')):
            result = rows[request['id']]
            self.assertEqual('discriminating', result['dimensions']['grounding']['role'])
            self.assertEqual(verdict, result['verdict']['value'])
            self.assertEqual(support, result['verdict']['core_support_basis']['value'])
            self.assertEqual(request['core_computation'], result['verdict']['core_support_basis']['computation'])
        view = session.project_ontology({'lens': 'incident', 'context': CONTEXT}, snapshot_id=snapshot['snapshot_id'])
        self.assertEqual({'covered', 'not-covered'}, {row['verdict']['value'] for row in view['coverage']})


if __name__ == '__main__':
    unittest.main()
