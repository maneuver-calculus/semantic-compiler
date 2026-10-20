"""Incomplete-P source qualification through admission, queries and history."""
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
import test_ontology_integration as fixture

E='urn:integration:'
M='https://maneuvercalculus.org/ontology/maneuver/'
S='https://maneuvercalculus.org/ontology/state/'


class MaintainedPreconditionCompletenessTests(unittest.TestCase):
    def test_incomplete_preconditions_withhold_exact_core_but_preserve_measured_verdicts(self):
        import test_ontology_core_producers as core
        x=core.PREFIX
        with tempfile.TemporaryDirectory() as directory:
            session=WorldSession(directory,ScriptedExtractor({}))
            before=session.admit_ontology(core.DATA,source_id='measured-declared-elements',context=x+'context',evaluation_time=10,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[core.measured(),core.measured(primitive=True),core.computation()]})
            result=lambda:next(r for r in session.query_ontology()['contexts'][0]['computations'] if r['kind']=='core_computation')
            self.assertIsNotNone(result()['core']);self.assertTrue(result()['required_sets'][0]['complete'])
            original=result()['required_sets'][0]['element_verdicts']
            marker={'kind':'precondition_completeness','id':x+'marker','record':x+'a',
                'claim':x+'population','status':'possibly-incomplete'}
            after=session.admit_ontology('',source_id='possibly-omitted-necessary-condition',context=x+'context',evaluation_time=10,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[marker]})
            self.assertIsNone(result()['core']);self.assertEqual('unresolved',result()['status'])
            self.assertFalse(result()['required_sets'][0]['complete'])
            self.assertEqual(original,result()['required_sets'][0]['element_verdicts'])
            self.assertIn('preconditions-possibly-incomplete',{q['code'] for q in result()['qualifications']})
            self.assertEqual([],session.query_ontology(predicate='<'+M+'record.aligns_to_core>')['triples'])
            for snapshot in (before,after):
                self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_observed_occurrence_evidence_retains_compatibility_and_causal_support_with_marker(self):
        import test_ontology_occurrences as occurrence
        x=occurrence.X
        data=occurrence.DATA+'''@prefix c: <https://maneuvercalculus.org/ontology/context/> .
            x:claim a c:Scope ; c:scope.kind c:scope.kind.completeness_claim ; c:scope.member x:consumer .'''
        marker={'kind':'precondition_completeness','id':x+'marker','record':x+'consumer',
            'claim':x+'claim','status':'possibly-incomplete'}
        with tempfile.TemporaryDirectory() as directory:
            session=WorldSession(directory,ScriptedExtractor({}))
            snapshot=session.admit_ontology(data,source_id='observed-incomplete-type',context=x+'context',evaluation_time=20,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[marker,occurrence.carrier(True)]})
            result=next(r for r in session.query_ontology()['contexts'][0]['computations'] if r['kind']=='occurrence_chain')
            self.assertEqual(1,len(result['compatibilities']));self.assertEqual(1,len(result['enabling']))
            self.assertEqual([x+'evidence'],result['enabling'][0]['evidence'])
            observed=next(r for r in result['occurrences'] if r['occurrence']==x+'b')
            self.assertEqual([x+'marker'],[m['input_id'] for m in observed['possibly_incomplete_preconditions']])
            qualifications=[q for q in result['qualifications'] if q.get('code')=='preconditions-possibly-incomplete']
            self.assertEqual(1,len(qualifications));self.assertEqual(x+'b',qualifications[0]['occurrence'])
            self.assertEqual(1,len(session.query_ontology(predicate='<'+occurrence.O+'occurrence.enables>')['triples']))
            self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_marker_withholds_record_availability_without_erasing_known_clause_or_history(self):
        data=fixture.SATISFACTION_DATA+'''
        ex:clause a mc:Clause ; mc:clausePattern ex:matching ; mc:hasProvenanceKind mc:Asserted .
        ex:record a mc:ManeuverRecord ; mc:hasPreconditionClause ex:clause ; mc:hasProvenanceKind mc:Asserted .
        ex:claim a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:record .
        ex:state <http://www.w3.org/2000/01/rdf-schema#seeAlso> ex:fact .'''
        typing={'kind':'typing_evaluation','id':E+'typing','library_scope':E+'claim','target_scope':E+'claim',
            'state_facts':[E+'fact'],'coverage_evaluations':[],'role_bindings':{E+'role':E+'entity'}}
        marker={'kind':'precondition_completeness','id':E+'marker','record':E+'record',
            'claim':E+'claim','status':'possibly-incomplete'}
        with tempfile.TemporaryDirectory() as directory:
            session=WorldSession(directory,ScriptedExtractor({}))
            first=session.admit_ontology(data,source_id='known-clause',context=E+'context',evaluation_time=10,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[typing]})
            self.assertTrue(session.query_ontology(subject='<'+E+'record>',predicate='<'+M+'record.available_in>')['triples'])
            second=session.admit_ontology('',source_id='incomplete-precondition',context=E+'context',evaluation_time=10,
                inputs={'schema_version':'mc-ontology-inputs/1','items':[marker]})
            self.assertEqual([],session.query_ontology(subject='<'+E+'record>',predicate='<'+M+'record.available_in>')['triples'])
            self.assertTrue(session.query_ontology(subject='<'+E+'fact>',predicate='<'+S+'condition.satisfies>',object='<'+E+'matching>')['triples'])
            computations=session.query_ontology()['contexts'][0]['computations']
            result=next(r for r in computations if r['kind']=='precondition_completeness')
            self.assertEqual('undetermined',result['availability']);self.assertEqual(E+'claim',result['claim'])
            self.assertEqual(marker,result['input']);self.assertTrue(result['proof_triples']);self.assertTrue(result['source_events'])
            row=next(r for r in computations if r['kind']=='typing_evaluation')
            self.assertTrue(row['clauses'][0]['satisfied']);self.assertIsNone(row['clauses'][0]['disposition'])
            self.assertEqual(E+'record',row['completeness']['possibly_incomplete_preconditions'][0]['record'])
            self.assertIn('preconditions-possibly-incomplete',{q['code'] for q in row['qualifications']})
            for snapshot in (first,second):
                self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])


if __name__=='__main__':unittest.main()
