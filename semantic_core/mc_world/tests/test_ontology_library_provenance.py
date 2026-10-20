"""§2.5 actual maneuver-library revisions and measured evidence remain inspectable."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor
from test_ontology_defense_producers import DATA, PREFIX, inputs
from rdflib import Graph, Namespace, RDF, URIRef
from rdflib.util import from_n3

P=Namespace('https://maneuvercalculus.org/ontology/provenance/')
RDF_TYPES={'grounding_evidence':'https://maneuvercalculus.org/ontology/evidence/Grounding',
           'coverage_evaluation':'https://maneuvercalculus.org/ontology/coverage/Record'}
REVISION='review-library/actual-17'


class MaintainedLibraryProvenanceTests(unittest.TestCase):
    def admit(self,carrier):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        session=WorldSession(directory.name,ScriptedExtractor({}))
        snapshot=session.admit_ontology(DATA,source_id='library-provenance',context='urn:library-provenance:context',
            evaluation_time=12,inputs=carrier)
        query=session.query_ontology();frame=query['contexts'][0]
        graph=Graph()
        for row in snapshot['world']['ontology']['contexts'][0]['derived']:
            graph.add(tuple(from_n3(term) for term in row))
        self.assertEqual(snapshot['world']['ontology']['contexts'][0],
            session.project_ontology({'lens':'incident','context':'urn:library-provenance:context'})['evidence'])
        self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        return session,frame,graph

    def carrier(self):
        carrier=inputs();carrier['items'][2]['library_revision']=REVISION
        return carrier

    def test_core_revision_request_and_measured_evidence_are_retained(self):
        carrier=self.carrier();_,frame,graph=self.admit(carrier)
        result=next(r for r in frame['computations'] if r['kind']=='core_computation')
        self.assertEqual(REVISION,result['library_revision'])
        self.assertEqual(carrier['items'][2],result['input'])
        self.assertTrue(result['source_event'])
        tests=[b for row in result['required_sets'] for verdict in row['element_verdicts'] for b in verdict['tests']]
        self.assertEqual({r['id'] for r in carrier['items'][:2]},{b['input']['id'] for b in tests})
        for binding in tests:
            self.assertTrue(binding['source_event'])
            self.assertIn(binding['input'],carrier['items'][:2])
        runs=set(graph.objects(URIRef(result['core']),P.derived_in_run))
        self.assertTrue(runs)
        self.assertEqual({REVISION},{str(v) for run in runs for v in graph.objects(run,P['run.library_revision'])})

    def test_selected_grounding_and_coverage_runs_carry_actual_library_revision(self):
        carrier=self.carrier();session,frame,graph=self.admit(carrier)
        for kind in RDF_TYPES:
            result=next(r for r in frame['computations'] if r['kind']==kind)
            key='grounding' if kind=='grounding_evidence' else 'rdf_record'
            runs=set(graph.objects(URIRef(result[key]),P.derived_in_run))
            self.assertTrue(runs)
            self.assertEqual({REVISION},{str(v) for run in runs for v in graph.objects(run,P['run.library_revision'])})
            basis=result['library_basis']
            self.assertEqual('selected',basis['status'])
            self.assertEqual(REVISION,basis['library_revision'])
            self.assertEqual([PREFIX+'computation'],[row['input_id'] for row in basis['selections']])
            self.assertEqual(carrier['items'][2],basis['selections'][0]['input'])
        rows=session.query_ontology(predicate='<'+str(P['run.library_revision'])+'>')['triples']
        self.assertTrue(rows)
        self.assertTrue(all('MC-SPEC/' not in r['triple'][2] for r in rows))
        health=next(r for r in frame['computations'] if r['kind']=='health_evaluation')
        self.assertEqual('unreported',health['library_basis']['status'])
        self.assertIsNone(health['library_basis']['library_revision'])

    def test_distinct_selected_coverage_bases_are_qualified_without_a_false_revision(self):
        carrier=self.carrier();second=copy.deepcopy(carrier['items'][2])
        second.update(id=PREFIX+'other-computation',library_revision='review-library/actual-18')
        carrier['items'].insert(3,second)
        carrier['items'][-1]['required_set']=second['id']
        _,frame,graph=self.admit(carrier)
        result=next(r for r in frame['computations'] if r['kind']=='coverage_evaluation')
        self.assertEqual('multiple-bases',result['library_basis']['status'])
        self.assertIsNone(result['library_basis']['library_revision'])
        self.assertEqual({REVISION,'review-library/actual-18'},
            {row['library_revision'] for row in result['library_basis']['selections']})
        for subject in (result['rdf_record'],result['profile']['id']):
            self.assertTrue(subject)
            runs=set(graph.objects(URIRef(subject),P.derived_in_run));self.assertTrue(runs)
            self.assertEqual(set(),{str(v) for run in runs for v in graph.objects(run,P['run.library_revision'])})
        self.assertIn('maneuver-library-basis-multiple-bases',
            {q['code'] for q in result['qualifications']})

    def test_bare_core_preserves_unselected_library_basis_in_query_and_replay(self):
        carrier=self.carrier();_,frame,_=self.admit(carrier)
        core=next(r['core'] for r in frame['computations'] if r['kind']=='core_computation')
        ground=carrier['items'][-3];del ground['core_computation'];ground['core']=core
        _,frame,graph=self.admit(carrier)
        result=next(r for r in frame['computations'] if r['kind']=='grounding_evidence')
        self.assertEqual('unselected',result['library_basis']['status'])
        self.assertIsNone(result['library_basis']['library_revision'])
        runs=set(graph.objects(URIRef(result['grounding']),P.derived_in_run));self.assertTrue(runs)
        self.assertEqual(set(),{str(v) for run in runs for v in graph.objects(run,P['run.library_revision'])})
        self.assertIn('maneuver-library-basis-unselected',{q['code'] for q in result['qualifications']})

    def test_attested_and_constituent_measurement_provenance_is_retained_exactly(self):
        carrier=self.carrier();ground=carrier['items'][-3]
        ground['grade_order']=[PREFIX+'grade-low',PREFIX+'grade-high']
        ground['observable_grades']=[{'observable':PREFIX+'obs','grade':PREFIX+'grade-low',
            'provenance':'measured','test':PREFIX+'constituent-test','evidence':[PREFIX+'grade-observation']}]
        ground['attested_grade']={'grade':PREFIX+'grade-high','provenance':'measured',
            'test':PREFIX+'attestation-test','evidence':[PREFIX+'attested-observation']}
        _,frame,_=self.admit(carrier)
        result=next(r for r in frame['computations'] if r['kind']=='grounding_evidence')
        self.assertEqual(ground,result['input'])
        self.assertEqual(ground['attested_grade'],result['input']['attested_grade'])
        self.assertEqual(ground['observable_grades'],result['grade_premises'])
        self.assertTrue(result['source_events'])
        self.assertEqual(PREFIX+'grade-low',result['derived_grade'])
        self.assertEqual(PREFIX+'grade-high',result['attested_grade'])
        self.assertTrue(result['grade_disagreement'])


if __name__=='__main__':unittest.main()
