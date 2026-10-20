"""§2.5 library custody follows selected producer premises, never ontology version."""
import copy
import unittest
from rdflib import Graph, Namespace, RDF
from mc_ontology import producer_support as ps

P=ps.P
X=Namespace('urn:library-provenance:')


def computation(name='first',scope='library',revision='library/17'):
    item={'kind':'core_computation','id':str(X[name]),'mode':'measured',
        'population_scope':str(X.population),'library_scope':str(X[scope]),'library_revision':revision}
    return {'kind':'core_computation','input_id':item['id'],'input':item,
        'library_scope':item['library_scope'],'library_revision':revision,
        'population_scope':item['population_scope'],'source_event':'event:'+name,'core':str(X.core)}


class LibraryProvenanceTests(unittest.TestCase):
    def output(self,kind='grounding_evidence',**selectors):
        item={'kind':kind,'id':str(X.current),**selectors}
        graph=Graph();run=ps.derivation(graph,item,'urn:context',10)
        ps.fact(graph,X.fact,X.DerivedClass,run)
        result=ps.envelope({'input':item,'source_event':'event:current'},'urn:context',10,qualifications=[])
        return {'derived':graph,'results':[result],'qualifications':[]},run

    def attach(self,output,prior):
        attach=getattr(ps,'attach_library_provenance',None)
        self.assertIsNotNone(attach,'The producer stage must attach the selected library basis')
        attach(output,prior)
        return output['results'][0]['library_basis']

    def test_run_without_library_input_does_not_stamp_ontology_profile(self):
        output,run=self.output()
        self.assertEqual([],list(output['derived'].objects(run,P['run.library_revision'])))

    def test_selected_computation_carries_exact_library_and_source_basis(self):
        prior=computation();before=copy.deepcopy(prior)
        output,run=self.output(core_computation=prior['input_id'])
        basis=self.attach(output,[computation('unrelated','other-library','library/99'),prior])
        self.assertEqual('selected',basis['status']);self.assertEqual('library/17',basis['library_revision'])
        self.assertEqual({'library/17'},{str(x) for x in output['derived'].objects(run,P['run.library_revision'])})
        self.assertEqual(prior['input'],basis['selections'][0]['input'])
        self.assertEqual(['event:first'],basis['selections'][0]['source_events'])
        self.assertEqual(before,prior)

    def test_bare_core_does_not_choose_even_one_candidate_library(self):
        output,run=self.output(core=str(X.core))
        basis=self.attach(output,[computation()])
        self.assertEqual('unselected',basis['status']);self.assertIsNone(basis['library_revision'])
        self.assertEqual([],list(output['derived'].objects(run,P['run.library_revision'])))
        self.assertEqual([str(X.first)],basis['candidate_computations'])
        self.assertIn('maneuver-library-basis-unselected',{q['code'] for q in output['qualifications']})

    def test_distinct_selected_libraries_are_qualified_without_arbitrary_revision(self):
        first=computation();second=computation('second','other-library','library/18')
        output,run=self.output('coverage_evaluation',core_computation=first['input_id'],required_set=second['input_id'])
        basis=self.attach(output,[first,second])
        self.assertEqual('multiple-bases',basis['status']);self.assertIsNone(basis['library_revision'])
        self.assertEqual([],list(output['derived'].objects(run,P['run.library_revision'])))
        self.assertEqual([first['input_id'],second['input_id']],[r['input_id'] for r in basis['selections']])
        reordered,_=self.output('coverage_evaluation',core_computation=first['input_id'],required_set=second['input_id'])
        self.assertEqual(basis,self.attach(reordered,[second,first]))

    def test_nested_used_grounding_cannot_hide_a_different_library(self):
        first=computation();second=computation('second','other-library','library/18')
        ground,_=self.output(core_computation=second['input_id']);self.attach(ground,[second])
        coverage,run=self.output('coverage_evaluation',core_computation=first['input_id'])
        coverage['results'][0]['faces']=[{'grounding':copy.deepcopy(ground['results'][0])}]
        basis=self.attach(coverage,[first,second])
        self.assertEqual('multiple-bases',basis['status'])
        self.assertEqual([],list(coverage['derived'].objects(run,P['run.library_revision'])))

    def test_same_library_multiple_selectors_and_profile_kind_are_supported(self):
        first=computation();second=computation('second')
        for kind in ('coverage_evaluation','design_profile'):
            with self.subTest(kind=kind):
                output,run=self.output(kind,core_computation=first['input_id'],required_set=second['input_id'])
                basis=self.attach(output,[second,first])
                self.assertEqual('selected',basis['status'])
                self.assertEqual({'library/17'},{str(v) for v in output['derived'].objects(run,P['run.library_revision'])})

    def test_health_and_missing_selection_keep_explicit_unreported_unresolved_custody(self):
        for kind,selector,status in [('health_evaluation',{},'unreported'),
            ('grounding_evidence',{'core_computation':str(X.missing)},'unresolved')]:
            with self.subTest(kind=kind):
                output,run=self.output(kind,**selector);basis=self.attach(output,[computation()])
                self.assertEqual(status,basis['status'])
                self.assertEqual([],list(output['derived'].objects(run,P['run.library_revision'])))
                self.assertTrue(output['results'][0]['qualifications'])


if __name__=='__main__':unittest.main()
