"""Normal-input witnesses for MC-SPEC 10.5 profile/coverage boundaries.

Every core, variation, profile and coverage result is produced from ordinary
RDF and compiler evidence inputs. No derived ontology object is seeded.
"""
import copy
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from test_ontology_core_producers import (
    DATA as CORE_DATA, PREFIX, M, measured, computation, second_record,
)
from test_ontology_defense_producers import DATA as DEFENSE_DATA, F, TIME, inputs


E = 'https://maneuvercalculus.org/ontology/evidence/'
CELLS = [F + 'cell.' + function + '.' + locus
         for function in ('prevent', 'detect', 'respond')
         for locus in ('precondition', 'mechanism', 'postcondition')]


def placement_fixture(*, reachable_admin_only=False, deployed=False, closed=True):
    data = CORE_DATA.replace('mc:originNeither', 'mc:originDefender') + '''
@prefix f: <https://maneuvercalculus.org/ontology/defense/> .
ex:action a f:Maneuver .
ex:posture a f:DeploymentPosture .
'''
    if reachable_admin_only:
        data += '\nex:access mc:reachableValue ex:admin .'
    if closed:
        data += '''
ex:posture mc:postureCompletenessClaim ex:posture-claim .
ex:posture-claim a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:action .
'''
    if deployed:
        data += '\nex:posture f:posture.deploys ex:action .'
    coverage = {
        'kind': 'coverage_evaluation', 'id': PREFIX + 'profile-coverage',
        'maneuver': PREFIX + 'a', 'posture': PREFIX + 'posture',
        'at_time': TIME, 'core_computation': PREFIX + 'computation',
        'modeled_cells': CELLS,
        'placements': [{'action': PREFIX + 'action', 'function': 'prevent',
                        'locus': 'precondition', 'component': PREFIX + 'a_clause',
                        'evidence': [PREFIX + 'prevent-observation']}],
    }
    return data, {'schema_version': 'mc-ontology-inputs/1', 'items': [
        measured(), measured(primitive=True, reached=True), computation(), coverage,
    ]}


def variation_fixture():
    data = DEFENSE_DATA.replace('d:condition.keyed_on ex:obs',
                                'd:condition.keyed_on ex:privateObs')
    data += second_record() + '''
ex:privatePrimitive a mc:Primitive ; m:primitive.manifests_as ex:privateObs .
ex:privateObs a e:Observable .
ex:a mc:composesPrimitive ex:privatePrimitive .
'''
    carrier = inputs()
    private_test = measured(primitive=True)
    private_test.update(id=PREFIX + 'test_private_primitive', element=PREFIX + 'privatePrimitive')
    private_grounding = {
        'kind': 'grounding_evidence', 'id': PREFIX + 'private-ground-input',
        'observables': [PREFIX + 'privateObs'], 'component': PREFIX + 'privatePrimitive',
        'component_position': 'mechanism', 'core_computation': PREFIX + 'computation',
        'record': PREFIX + 'a', 'evidence': [PREFIX + 'private-manifestation-observation'],
    }
    carrier['items'][2:2] = [private_test, measured('b'), measured('b', primitive=True)]
    carrier['items'].insert(-2, private_grounding)
    return data, carrier


class MaintainedProfileBoundaryTests(unittest.TestCase):
    def admit(self, data, carrier):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        session = WorldSession(directory.name, ScriptedExtractor({}))
        snapshot = session.admit_ontology(
            data, source_id='profile-boundary-source', context='urn:profile-boundary:context',
            evaluation_time=12, inputs=carrier,
        )
        results = session.query_ontology()['contexts'][0]['computations']
        self.assertEqual(snapshot['world']['ontology'],
                         History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session, snapshot, results

    def test_placement_states_preserve_posture_independent_profile_and_reach_qualifications(self):
        profiles = {}
        cases = (
            ('no-reachable-placement', {'reachable_admin_only': True},
             'no-placement-available', False, False),
            ('available-unplaced', {}, 'placement-unplaced', False, True),
            ('available-deployed', {'deployed': True}, 'placement-deployed', True, True),
            ('deployment-unreported', {'closed': False}, 'undetermined', None, True),
        )
        for name, options, expected_state, expected_break, reachable in cases:
            with self.subTest(name=name):
                session, _, results = self.admit(*placement_fixture(**options))
                core = next(row for row in results if row['kind'] == 'core_computation')
                coverage = next(row for row in results if row['kind'] == 'coverage_evaluation')
                profile = coverage['profile']
                profiles[name] = copy.deepcopy(profile)
                self.assertEqual([], core['components']['m'])
                self.assertEqual([], core['components']['Q'])
                self.assertTrue(profile['required_sets_complete'])
                self.assertEqual(set(CELLS), {cell['cell'] for cell in profile['cells']})
                self.assertEqual(expected_state, coverage['placement_state'])
                self.assertIs(expected_break, coverage['dimensions']['break'])
                candidates = [candidate for cell in profile['cells'] for candidate in cell['candidates']]
                self.assertTrue(candidates)
                self.assertEqual({reachable}, {candidate['reachable'] for candidate in candidates})
                profile_codes = {q['code'] for q in profile['qualifications']}
                coverage_codes = {q['code'] for q in coverage['qualifications']}
                self.assertEqual(reachable, 'default-open-reachable-range' in profile_codes)
                self.assertEqual(reachable, 'default-open-reachable-range' in coverage_codes)
                self.assertFalse({'posture', 'liveness', 'assurance', 'selectivity'} & profile.keys())
                if name == 'deployment-unreported':
                    self.assertIn('posture-deployment-unmodeled', coverage_codes)
                    self.assertIsNone(coverage['defenses'][0]['deployed'])
                else:
                    self.assertTrue(coverage['posture_completeness']['closed'])
                    self.assertIs(options.get('deployed', False), coverage['defenses'][0]['deployed'])
                query = session.query_ontology(subject='<' + profile['id'] + '>',
                                               predicate='<' + F + 'profile.subject>')
                self.assertEqual([['<' + profile['id'] + '>', '<' + F + 'profile.subject>',
                                   '<' + PREFIX + 'a>']], [row['triple'] for row in query['triples']])
                self.assertEqual(['derived'], [row['kind'] for row in query['triples']])
        self.assertEqual(profiles['available-unplaced'], profiles['available-deployed'])
        self.assertEqual(profiles['available-unplaced'], profiles['deployment-unreported'])
        self.assertNotEqual(profiles['no-reachable-placement']['id'], profiles['available-unplaced']['id'])

    def test_variation_observable_stays_discriminating_in_profile_and_coverage(self):
        session, _, results = self.admit(*variation_fixture())
        core = next(row for row in results if row['kind'] == 'core_computation')
        grounding = next(row for row in results if row['kind'] == 'grounding_evidence'
                         and row['input_id'] == PREFIX + 'private-ground-input')
        coverage = next(row for row in results if row['kind'] == 'coverage_evaluation')
        self.assertEqual('computed', core['status'])
        self.assertNotIn(PREFIX + 'privatePrimitive', core['components']['m'])
        self.assertEqual('discriminating', grounding['role'])
        profile_rows = [row for row in coverage['profile']['groundings']
                        if PREFIX + 'privateObs' in row['observables']]
        self.assertEqual(['discriminating'], [row['role'] for row in profile_rows])
        self.assertEqual('discriminating', coverage['dimensions']['grounding']['role'])
        self.assertEqual(grounding['grounding'], coverage['dimensions']['grounding']['grounding'])
        self.assertIn(PREFIX + 'privateObs', coverage['profile']['observable_surface'])
        self.assertEqual('live', coverage['dimensions']['liveness'])
        self.assertTrue(coverage['dimensions']['assurance'])
        self.assertIsNotNone(coverage['rdf_record'])
        role_query = session.query_ontology(subject='<' + grounding['grounding'] + '>',
                                            predicate='<' + E + 'grounding.role>')
        self.assertEqual(['<' + E + 'observable.role.discriminating>'],
                         [row['triple'][2] for row in role_query['triples']])
        self.assertEqual(['derived'], [row['kind'] for row in role_query['triples']])
        variation = session.query_ontology(predicate='<' + M + 'variation.element>',
                                           object='<' + PREFIX + 'privatePrimitive>')
        self.assertTrue(variation['triples'])
        self.assertTrue(all(row['kind'] == 'derived' for row in variation['triples']))
        self.assertEqual([], session.query_ontology(subject='<' + core['core'] + '>',
            predicate='<' + M + 'core.composes>', object='<' + PREFIX + 'privatePrimitive>')['triples'])


if __name__ == '__main__':
    unittest.main()
