"""Reference lenses regroup existing facts without suppressing scope or limits."""
import copy
import importlib
import unittest

M = 'https://maneuvercalculus.org/ontology/maneuver/'
D = 'https://maneuvercalculus.org/ontology/detection/'
W = 'https://maneuvercalculus.org/ontology/world/'
RDF = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'


def triple(s,p,o):
    return ['<'+s+'>','<'+p+'>','<'+o+'>']


def coverage(record,health='live',verdict='covered'):
    result={'kind':'coverage_evaluation','input_id':'urn:cov:'+record,'maneuver':'urn:'+record,
        'posture':'urn:posture','at_time':'2026-10-12T12:00:00Z',
        'dimensions':{'break':False,'liveness':health,'grounding':{'role':'spanning','core_support':1},
                      'assurance':True,'selectivity':'selective'},
        'profile':{'cells':[{'cell':'urn:cell','available':False}], 'id':'urn:profile:'+record},
        'faces':[{'face':'urn:face:'+record,'health':health}],
        'placement_state':'no-placement-available',
        'qualifications':[{'code':'library-relative','detail':'finite model only'}]}
    if verdict is not None:
        result['verdict']={'projection':'reference','value':verdict}
    return result


def fixture():
    return {'profile':{'id':'profile-id','digest':'locked'}, 'status':'qualified-source-graph',
        'limits':['source limits'], 'contexts':[
            {'context':'urn:frame:A','asserted':[triple('urn:a',M+'record.realized_by_tool','urn:tool'),
                triple('urn:b',M+'record.realized_by_tool','urn:tool'),
                triple('urn:face:a',RDF,D+'Face')],
             'derived':[triple('urn:a',M+'record.aligns_to_core','urn:core')],
             'qualifications':[{'code':'scope-limit'}], 'receipts':[{'rule':'derived-example'}],
             'computations':[coverage('a'),coverage('b','blind','not-covered')],
             'validation':{'conforms':True}},
            {'context':'urn:frame:B','asserted':[],'derived':[], 'receipts':[],
             'qualifications':[], 'computations':[coverage('other')], 'validation':{'conforms':True}}]}


class ProjectionTests(unittest.TestCase):
    def project(self,request,ontology=None):
        try:
            module=importlib.import_module('mc_ontology.projections')
        except ModuleNotFoundError:
            self.fail('Ontology reference projections are not implemented')
        return module.project_ontology(fixture() if ontology is None else ontology,request,'snapshot-1')

    def request(self,lens='incident',**extra):
        return {'lens':lens,'context':'urn:frame:A',**extra}

    def test_incident_freezes_exact_snapshot_and_does_not_mutate_input(self):
        ontology=fixture(); before=copy.deepcopy(ontology)
        result=self.project(self.request(),ontology)
        self.assertEqual(ontology,before)
        self.assertEqual('snapshot-1',result['snapshot_id'])
        self.assertEqual(ontology['contexts'][0],result['evidence'])
        self.assertEqual(ontology['contexts'][0]['computations'],result['coverage'])
        self.assertEqual(['urn:frame:B'],result['selection']['excluded_contexts'])

    def test_tool_lists_distinct_records_and_gap_reads_existing_verdict(self):
        result=self.project(self.request('tool'))
        group=result['groups'][0]
        self.assertEqual('urn:tool',group['tool'])
        self.assertEqual(['urn:a','urn:b'],[r['maneuver'] for r in group['coverage']])
        self.assertTrue(group['gap'])
        self.assertEqual(1,group['coverage'][0]['dimensions']['grounding']['core_support'])

    def test_no_implicit_reference_projection_is_introduced(self):
        ontology=fixture(); del ontology['contexts'][0]['computations'][0]['verdict']
        result=self.project(self.request('composite',sequence=['urn:a']),ontology)
        self.assertIsNone(result['intact'])
        self.assertNotIn('verdict',result['coverage'][0])

    def test_composite_cycle_preserves_declared_order_without_chronology(self):
        result=self.project(self.request('composite',sequence=['urn:b','urn:a','urn:b']))
        self.assertEqual(['urn:b','urn:a','urn:b'],[link['maneuver'] for link in result['chain']])
        self.assertFalse(result['intact'])
        self.assertFalse(result['ordering']['claims_chronology'])
        self.assertEqual('request-declared-structural-sequence',result['ordering']['kind'])

    def test_narrowing_names_omitted_coverage_but_preserves_original_facts(self):
        result=self.project(self.request('incident',maneuvers=['urn:a']))
        self.assertEqual(['urn:cov:b'],result['selection']['excluded_coverage_inputs'])
        self.assertEqual(['urn:a'],[r['maneuver'] for r in result['coverage']])
        self.assertEqual(fixture()['contexts'][0]['derived'],result['evidence']['derived'])
        self.assertEqual(fixture()['contexts'][0]['qualifications'],result['evidence']['qualifications'])

    def test_environment_keeps_config_and_design_gaps_separate(self):
        result=self.project(self.request('environment'))
        self.assertEqual('blind',result['configuration_gaps'][0]['health'])
        self.assertEqual('no-breaking-placement',result['design_gaps'][0]['finding'])
        self.assertEqual(2,len(result['design_gaps']))

    def test_multiple_times_are_not_combined_into_one_tool_verdict(self):
        ontology=fixture(); second=coverage('a',verdict='not-covered'); second['at_time']='2026-10-11T12:00:00Z'
        ontology['contexts'][0]['computations'].append(second)
        result=self.project(self.request('tool'),ontology)
        self.assertEqual(2,len(result['groups']))
        self.assertEqual(2,len({g['at_time'] for g in result['groups']}))

    def test_environment_includes_catalog_health_without_a_coverage_record(self):
        ontology=fixture()
        ontology['contexts'][0]['computations'].append({'kind':'health_evaluation',
            'input_id':'urn:health:catalog','at_time':'2026-10-12T12:00:00Z','faces':[
                {'face':'urn:catalog-only','health':'degraded','qualifications':[{'code':'independent-health'}]}]})
        result=self.project(self.request('environment'),ontology)
        self.assertIn('urn:catalog-only',[row['face'] for row in result['configuration_gaps']])

    def test_closed_request_rejects_unknown_fields_or_cross_frame_selection(self):
        with self.assertRaises(ValueError):
            self.project(self.request(default_covered=True))
        with self.assertRaises(ValueError):
            self.project({'lens':'incident','context':'urn:missing'})


if __name__=='__main__':
    unittest.main()
