"""Focused R4/R5/R6/R7 regressions from the independently reviewed build."""
import copy
import unittest
from rdflib import Literal, RDF, Namespace
from mc_ontology import coverage, projections
import test_ontology_coverage_producer as fixture
import test_ontology_projections as lenses

EX, S, M, D, F = fixture.EX, fixture.S, fixture.M, fixture.D, fixture.F


class CoverageReviewRepairTests(unittest.TestCase):
    def setUp(self):
        self.base = fixture.CoverageProducerTests()

    def joint(self, missing=None, alternative=False, observed=True):
        graph, prior, item = self.base.graph(), self.base.prior(), self.base.item()
        item['projection'] = 'reference'
        prior[-1].update(observables=[str(EX.obs), str(EX.obs2)], constitution='conjunctive')
        graph.add((EX.face, D['face.requires_condition'], EX.condition2))
        graph.add((EX.condition2, D['condition.keyed_on'], EX.obs2))
        if missing:
            graph.remove((EX.face, D['face.requires_condition'], EX[missing]))
        prior[1]['faces'][0]['condition_results'] = [
            {'condition': str(EX.condition), 'satisfied': True},
            {'condition': str(EX.condition2), 'satisfied': True if observed else None},
        ]
        if alternative:
            row = copy.deepcopy(prior[-1]); row.update(grounding=str(EX.alternative),
                observables=[str(EX.obs)], constitution='alternative')
            prior.append(row)
        return graph, prior, item

    def test_joint_grounding_does_not_survive_either_missing_constituent(self):
        for missing in ('condition', 'condition2'):
            with self.subTest(missing=missing):
                graph, prior, item = self.joint(missing)
                result = self.base.produce(item, graph, prior)['results'][0]
                self.assertIsNone(result['dimensions']['grounding'])
                self.assertEqual('not-covered', result['verdict']['value'])


    def test_reconstruction_absence_gate_cannot_use_only_one_joint_constituent(self):
        from mc_ontology.reconstruction import _gate
        graph, prior, _ = self.joint('condition2')
        provenance=Namespace('https://maneuvercalculus.org/ontology/provenance/')
        evidence=Namespace('https://maneuvercalculus.org/ontology/evidence/')
        for triple in ((EX.grounding,RDF.type,evidence.Grounding),
            (EX.grounding,provenance.kind,provenance['kind.derived']),
            (EX.grounding,evidence['grounding.observable'],EX.obs),
            (EX.grounding,evidence['grounding.observable'],EX.obs2),
            (EX.health,RDF.type,D.HealthFact),(EX.health,provenance.kind,provenance['kind.derived']),
            (EX.health,D['health_fact.face'],EX.face)):
            graph.add(triple)
        prior[-1].update(input_id=str(EX.grounding_input),context=str(EX.context),evaluation_time=12)
        prior[1].update(input_id=str(EX.health_input),context=str(EX.context),evaluation_time=12)
        prior[1]['faces'][0]['health_fact']=str(EX.health)
        request=dict(observable=str(EX.obs),face=str(EX.face),grounding_computation=str(EX.grounding_input),
                     health_evaluation=str(EX.health_input),at_time=fixture.TIME)
        self.assertIsNone(_gate(graph,request,prior,str(EX.context),12))
        graph.add((EX.face,D['face.requires_condition'],EX.condition2))
        self.assertIsNotNone(_gate(graph,request,prior,str(EX.context),12))

    def test_joint_names_without_contributing_observation_are_not_sufficient(self):
        graph, prior, item = self.joint(observed=False)
        self.assertIsNone(self.base.produce(item, graph, prior)['results'][0]['dimensions']['grounding'])

    def test_complete_joint_and_independent_alternative_are_usable(self):
        for missing, alternative in ((None, False), ('condition2', True)):
            with self.subTest(missing=missing, alternative=alternative):
                graph, prior, item = self.joint(missing, alternative)
                result = self.base.produce(item, graph, prior)['results'][0]
                self.assertEqual('spanning', result['dimensions']['grounding']['role'])
                self.assertEqual('covered', result['verdict']['value'])
                if alternative:
                    self.assertEqual(str(EX.alternative), result['dimensions']['grounding']['grounding'])

    def test_known_unreachable_break_is_withheld_and_unknown_primitive_reach_is_not_false(self):
        graph, prior, item = self.base.transfer_case()
        graph.add((EX.preVariable, S['variable.origin'], S['origin.defender']))
        graph.add((EX.preVariable, S['variable.admits_value'], EX.preValue))
        graph.add((EX.preVariable, S['variable.reachable_value'], EX.preValue))
        item['placements'] = [dict(action=str(EX.action), function='prevent', locus='precondition',
            component=str(EX.pre), evidence=[str(EX.held)])]
        result = self.base.produce(item, graph, prior)['results'][0]
        self.assertIsNone(result['dimensions']['break'])
        placement = result['defenses'][0]['placements'][0]
        self.assertNotEqual('established', placement['transfer']['status'])
        self.assertFalse(placement['transfer']['result_records'])
        self.assertIn('placement-reach-conflict', {q['code'] for q in result['qualifications']})
        self.assertNotEqual('placement-deployed', result['placement_state'])
        item['placements'][0].update(locus='mechanism', component=str(EX.primitive))
        result = self.base.produce(item, graph, prior)['results'][0]
        self.assertTrue(result['dimensions']['break'])

    def test_selected_computation_support_stays_attached_to_transfer(self):
        graph, prior, item = self.base.transfer_case()
        graph.remove((EX.core, M['core.support'], None))
        basis = dict(value=1, core=str(EX.core), computation=str(EX.compute),
            population_scope=str(EX.population), population=[str(EX.record)],
            library_scope=str(EX.library), library_revision='review/1', mode='measured',
            required_sets_complete=True, completeness_basis={'population_claim': {}, 'library_claim': {}},
            counted_records=[str(EX.record)], canonical_counted_maneuvers=[str(EX.record)],
            identity_status='exact-measured-required-sets', source_event='event-1')
        prior[0]['support_basis'] = basis
        other = copy.deepcopy(prior[0]); other['input_id'] = str(EX.other_computation)
        other['support_basis'] = dict(basis, value=2, computation=str(EX.other_computation),
                                      population_scope=str(EX.other_population))
        prior.append(other)
        item['placements'] = [dict(action=str(EX.action), function='prevent', locus='mechanism',
            component=str(EX.primitive), evidence=[str(EX.held)])]
        transfer = self.base.produce(item, graph, prior)['results'][0]['defenses'][0]['placements'][0]['transfer']
        self.assertEqual(1, transfer['core_support'])
        self.assertEqual(basis, transfer['core_support_basis'])
        self.assertTrue(transfer['no_transfer_demonstrated'])

    def test_tool_known_missing_member_is_unknown_but_known_negative_remains_a_gap(self):
        ontology = lenses.fixture(); ontology['contexts'][0]['computations'].pop()
        request = {'lens': 'tool', 'context': 'urn:frame:A', 'tool': 'urn:tool'}
        full = projections.project_ontology(ontology, request, 'snapshot')
        self.assertIsNone(full['groups'][0]['gap'])
        self.assertEqual(['urn:b'], full['groups'][0]['missing_coverage'])
        narrowed = projections.project_ontology(ontology, dict(request, maneuvers=['urn:a']), 'snapshot')
        self.assertFalse(narrowed['groups'][0]['gap'])
        self.assertEqual([], narrowed['groups'][0]['missing_coverage'])
        ontology['contexts'][0]['computations'][0]['verdict']['value'] = 'not-covered'
        self.assertTrue(projections.project_ontology(ontology, request, 'snapshot')['groups'][0]['gap'])

    def test_tool_requested_time_without_readouts_retains_known_population(self):
        request = {'lens': 'tool', 'context': 'urn:frame:A', 'tool': 'urn:tool',
                   'at_time': '2026-10-13T12:00:00Z'}
        result = projections.project_ontology(lenses.fixture(), request, 'snapshot')
        self.assertTrue(result['groups'])
        self.assertEqual(['urn:a', 'urn:b'], result['groups'][0]['missing_coverage'])
        self.assertIsNone(result['groups'][0]['gap'])

    def test_environment_reports_decisively_unreachable_candidates_not_unknown(self):
        ontology = lenses.fixture(); record = ontology['contexts'][0]['computations'][0]
        record['profile']['cells'] = [{'cell': 'urn:unreachable', 'available': True,
            'candidates': [{'component':'urn:p','reachable':False,'qualifications':[]}]},
            {'cell': 'urn:primitive-unknown', 'available':True,
             'candidates':[{'component':'urn:primitive','reachable':None,'qualifications':[]}]}]
        result = projections.project_ontology(ontology, {'lens':'environment', 'context':'urn:frame:A'}, 'snapshot')
        self.assertIn('urn:unreachable', {r['cell'] for r in result['design_gaps']})
        self.assertNotIn('urn:primitive-unknown', {r['cell'] for r in result['design_gaps']})


if __name__ == '__main__': unittest.main()
