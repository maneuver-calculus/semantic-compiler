"""Review R2/R3/R7/R9: evidence conflicts, time and computation-scoped support."""
import copy
import unittest
from rdflib import Literal, RDF, URIRef, XSD, OWL
import test_ontology_health_producer as health_fixture
import test_ontology_grounding_producer as ground_fixture
import test_ontology_required_sets as core_fixture
from mc_ontology import health, grounding, cores


class ReviewEvidenceRepairTests(unittest.TestCase):
    def health_case(self):
        fixture=health_fixture.HealthProducerTests();g=fixture.graph();item=fixture.item()
        ex,d=health_fixture.EX,health_fixture.D
        for p,o in ((d['face.validation_status'],d['validation.status.validated']),
                    (d['face.validation_test'],Literal('observed-test')),
                    (d['face.validation_date'],Literal('2026-10-11',datatype=XSD.date)),
                    (d['face.requires_condition'],ex.condition)):
            g.add((ex.face,p,o))
        return fixture,g,item

    def test_conflicting_condition_rows_preserve_both_and_ignore_array_order(self):
        fixture,g,item=self.health_case();seen=[]
        for outcomes in ((False,True),(True,False)):
            item['condition_observations']=[{'condition':str(health_fixture.EX.condition),'satisfied':v} for v in outcomes]
            result=fixture.result(item,g);condition=result['condition_results'][0]
            self.assertIsNone(condition['satisfied']);self.assertFalse(result['absence_evidence_eligible'])
            self.assertIsNone(result['health']);self.assertEqual('live',result['telemetry_health'])
            self.assertEqual(2,len(condition['observations']))
            self.assertIn('condition-observation-conflict',{q['code'] for q in result['qualifications']})
            seen.append(condition)
        self.assertEqual(seen[0],seen[1])

    def test_condition_aliases_and_identical_repeated_observations_are_consistent(self):
        fixture,g,item=self.health_case();ex=health_fixture.EX
        g.add((ex.zzCondition,OWL.sameAs,ex.condition))
        item['condition_observations']=[{'condition':str(ex.zzCondition),'satisfied':True},{'condition':str(ex.condition),'satisfied':True}]
        result=fixture.result(item,g)
        self.assertTrue(result['condition_results'][0]['satisfied']);self.assertTrue(result['absence_evidence_eligible'])
        self.assertEqual(2,len(result['condition_results'][0].get('observations',[])))

    def test_firing_must_be_available_at_health_time_and_before_deadline(self):
        fixture,g,item=self.health_case();ex,d=health_fixture.EX,health_fixture.D
        g.add((ex.condition,d['condition.fires_within'],Literal('2026-10-13T12:00:00Z',datatype=XSD.dateTime)))
        for fired,expected in [('2026-10-13T11:00:00Z',False),('2026-10-12T11:00:00Z',True),(None,False)]:
            item['condition_observations']=[{'condition':str(ex.condition),'satisfied':True}]
            if fired:item['condition_observations'][0]['fired_at']=fired
            with self.subTest(fired=fired):
                result=fixture.result(item,g)
                self.assertEqual(expected,result['absence_evidence_eligible'])
                if not expected:self.assertIsNone(result['condition_results'][0]['satisfied']);self.assertTrue(result['qualifications'])

    def test_selected_scoped_support_wins_over_other_computation_and_rdf_scalar(self):
        fixture=ground_fixture.GroundingProducerTests();g=fixture.graph();item=fixture.item('varied')
        ex=ground_fixture.EX
        bases=[]
        for suffix,value in [('selected',2),('other',1)]:
            basis={'value':value,'core':str(ex.core),'computation':str(ex[suffix]),
                'population_scope':str(ex['population_'+suffix]),'population':[str(ex.record)],
                'library_scope':str(ex.library),'library_revision':suffix,'required_sets_complete':True,
                'completeness_basis':{'population_claim':str(ex['population_'+suffix]),'library_claim':str(ex.library)}}
            bases.append({'kind':'core_computation','input_id':str(ex[suffix]),'core':str(ex.core),'support':value,'support_basis':basis})
        item['core_computation']=str(ex.selected)
        result=grounding.produce(g,[{'input':item,'source_event':'s'}],context='urn:test:context',evaluation_time=3,prior_results=bases)['results'][0]
        self.assertEqual(2,result['core_support']);self.assertEqual(bases[0]['support_basis'],result['core_support_basis'])
        self.assertFalse(result['no_transfer_demonstrated'])
        item['core_computation']=str(ex.other)
        result=grounding.produce(g,[{'input':item,'source_event':'s'}],context='urn:test:context',evaluation_time=3,prior_results=bases)['results'][0]
        self.assertEqual(1,result['core_support']);self.assertTrue(result['no_transfer_demonstrated'])
        item.pop('core_computation');item['core']=str(ex.core)
        result=grounding.produce(g,[{'input':item,'source_event':'s'}],context='urn:test:context',evaluation_time=3,prior_results=bases)['results'][0]
        self.assertIsNone(result['core_support']);self.assertIsNone(result['core_support_basis'])

    def test_joint_grounding_remains_complete_and_does_not_become_singleton_alternative(self):
        fixture=ground_fixture.GroundingProducerTests();g=fixture.graph();item=fixture.grades(fixture.item())
        ex,d=ground_fixture.EX,ground_fixture.D
        g.add((ex.face,d['face.requires_condition'],ex.conditionA));g.add((ex.conditionA,d['condition.keyed_on'],ex.a))
        out=fixture.produce([item],g)['results'][0]
        self.assertIsNone(out['observable_aggregates'][0]['role']);self.assertIsNone(out['face_aggregates'][0]['role'])
        g.add((ex.face,d['face.requires_condition'],ex.conditionB));g.add((ex.conditionB,d['condition.keyed_on'],ex.b))
        out=fixture.produce([item],g)['results'][0]
        self.assertEqual('spanning',out['face_aggregates'][0]['role'])
        satisfied=[{'condition':str(ex.conditionA),'satisfied':True},{'condition':str(ex.conditionB),'satisfied':True}]
        self.assertTrue(grounding.grounding_usable_for_face(g,ex.face,out,satisfied))
        self.assertFalse(grounding.grounding_usable_for_face(g,ex.face,out,satisfied[:1]))

    def test_nonempty_extent_survives_canonical_name_outside_requested_population(self):
        f=core_fixture;g=f.fixture(('a','b'));items=[]
        for record in ('a','b'):
            scope=f.E['population_'+record]
            g.add((scope,RDF.type,f.C.Scope));g.add((scope,f.C['scope.kind'],f.C['scope.kind.completeness_claim']))
            g.add((scope,f.C['scope.member'],f.E[record]))
            request=f.computation(suffix=record);request['population_scope']=str(scope);items.append(request)
            items += [f.test_input(record),f.test_input(record,element_kind='primitive')]
        rows=cores.produce(g,f.bindings(*items),context='urn:test:context',evaluation_time=1)['results']
        self.assertEqual(rows[0]['core'],rows[1]['core'])
        for row in rows:
            self.assertEqual(1,row['support']);self.assertEqual({'numerator':1,'denominator':1},row['nonempty_subset_stability'])

    def test_mixed_measured_and_estimated_singletons_keep_distinct_identity_status(self):
        f=core_fixture
        rows=cores.produce(f.fixture(),f.bindings(f.computation(),f.computation('estimated',suffix='estimate'),
            f.test_input(),f.test_input(element_kind='primitive')),context='urn:test:context',evaluation_time=1)['results']
        measured,estimated=rows
        self.assertEqual('computed',measured['status']);self.assertEqual(1,measured['support'])
        self.assertEqual('provisional-record',estimated['status']);self.assertIsNone(estimated['core'])
        self.assertNotIn('support_basis',estimated)


if __name__=='__main__':unittest.main()
