"""R1/R8/R10 through ordinary admission, query/projection, and persisted replay."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor
from mc_world.tests.test_ontology_lifecycle import BASE, SECOND, E, S, lifecycle
from mc_world.tests.test_ontology_core_producers import DATA, PREFIX

M='https://maneuvercalculus.org/ontology/maneuver/'
INTERVAL='''ex:world_state <http://www.w3.org/2000/01/rdf-schema#seeAlso> ex:fact .
ex:fact mc:consumable true ;
 mc:validFrom "2026-10-12T09:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> ;
 mc:validUntil "2026-10-12T12:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .'''
USE={'id':E+'first-use','at':5,'record':E+'record','fact':E+'fact',
     'pattern':E+'matching','role_bindings':{E+'role':E+'entity'}}


class MaintainedTemporalReviewRepairTests(unittest.TestCase):
    def session(self):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        return WorldSession(directory.name,ScriptedExtractor({}))

    def check_custody(self,session,snapshot,context):
        frame=session.query_ontology()['contexts'][0]
        evidence=session.project_ontology({'lens':'incident','context':context})['evidence']
        self.assertEqual(frame['computations'],evidence['computations'])
        self.assertEqual(frame['qualifications'],evidence['qualifications'])
        self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_unknown_valid_and_invalid_prior_use_have_distinct_current_outputs(self):
        for name,time,status,positive in [('unknown',None,'qualification-unresolved',False),
                ('valid','10:00:00','qualifying',False),('invalid','08:00:00','not-qualifying',True)]:
            with self.subTest(case=name):
                session=self.session()
                clock=[{'native_time':10,'at_time':'2026-10-12T11:30:00Z'}]
                if time:clock.append({'native_time':5,'at_time':'2026-10-12T'+time+'Z'})
                snapshot=session.admit_ontology(BASE+INTERVAL,source_id=name,context=E+'context',evaluation_time=10,
                    inputs=lifecycle(uses=[USE],clock=clock))
                frame=session.query_ontology()['contexts'][0]
                row=next(r for r in frame['computations'] if r['kind']=='state_lifecycle')
                self.assertEqual(status,row['uses'][0]['status'])
                for predicate in (S+'condition.satisfies',M+'record.available_in'):
                    self.assertEqual(positive,bool(session.query_ontology(predicate='<'+predicate+'>')['triples']))
                reasons={q['reason'] for q in frame['qualifications']}
                self.assertEqual(name=='unknown','consumption-qualification-unresolved' in reasons)
                if name=='unknown':self.assertIn('evaluation-context-unresolved',str(frame['qualifications']))
                self.check_custody(session,snapshot,E+'context')

    def test_ordering_source_and_key_aliases_preserve_order_and_replay(self):
        for name in ('ordering','source','key'):
            with self.subTest(alias=name):
                session=self.session()
                extra='ex:'+name+' <http://www.w3.org/2002/07/owl#sameAs> ex:'+name+'Alias .'
                order={'ordering':E+'ordering','source':E+'source','before':[[E+'key2',E+'key']]}
                if name=='key':order['before'][0][1]=E+'keyAlias'
                else:order[name]=E+name+'Alias'
                snapshot=session.admit_ontology(BASE+SECOND+extra,source_id=name,context=E+'context',evaluation_time=10,
                    inputs=lifecycle(orders=[order]))
                triples=session.query_ontology(predicate='<'+S+'condition.satisfies>')['triples']
                self.assertEqual(['<'+E+'fact>'],[r['triple'][0] for r in triples])
                self.check_custody(session,snapshot,E+'context')

    def test_incompatible_order_source_and_alias_cycle_reject_without_appending(self):
        session=self.session()
        session.admit_ontology(BASE+SECOND,source_id='initial',context=E+'context',evaluation_time=10)
        original=History(session.path).events
        for field in ('ordering','source'):
            order={'ordering':E+'ordering','source':E+'source','before':[[E+'key2',E+'key']]}
            order[field]=E+'incompatible'
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'ordering and source'):
                session.admit_ontology('',source_id='bad-'+field,context=E+'context',evaluation_time=10,
                    inputs=lifecycle(orders=[order]))
            self.assertEqual(original,History(session.path).events)
        with self.assertRaisesRegex(ValueError,'cycle'):
            session.admit_ontology('@prefix ex: <'+E+'> . ex:key <http://www.w3.org/2002/07/owl#sameAs> ex:keyAlias .',
                source_id='cycle',context=E+'context',evaluation_time=10,inputs=lifecycle(orders=[{
                    'ordering':E+'ordering','source':E+'source','before':[[E+'key',E+'keyAlias']]}]))
        self.assertEqual(original,History(session.path).events)

    def test_unreachable_hardening_is_excluded_with_reason_and_diagnostic(self):
        state='''ex:entity a <https://maneuvercalculus.org/ontology/world/Entity> .
ex:key a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
ex:fact a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:access ; mc:atValue ex:user ;
 mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .'''
        for name,data in [('ambient',DATA+state),('unreachable',
                (DATA+state).replace('mc:originNeither','mc:originDefender')+'ex:access mc:reachableValue ex:user .')]:
            with self.subTest(case=name):
                session=self.session()
                item={'kind':'typing_evaluation','id':PREFIX+'typing','library_scope':PREFIX+'library',
                    'target_scope':PREFIX+'population','state_facts':[PREFIX+'fact'],'coverage_evaluations':[],
                    'role_bindings':{PREFIX+'actor':PREFIX+'entity'}}
                snapshot=session.admit_ontology(data,source_id=name,context=PREFIX+'context',evaluation_time=1,
                    inputs={'schema_version':'mc-ontology-inputs/1','items':[item]})
                row=next(r for r in session.query_ontology()['contexts'][0]['computations'] if r['kind']=='typing_evaluation')
                self.assertEqual([PREFIX+'a'],row['excluded_records'])
                clause=row['clauses'][0]
                self.assertEqual('excluded-before-attribution',clause['attribution'])
                self.assertFalse(clause['satisfied'])
                if name=='unreachable':
                    self.assertEqual('unreachable-by-defender',clause['disposition'])
                    self.assertIn('unreachable',row['completeness']['exclusions'][0]['reason'])
                else:self.assertIsNone(clause['disposition'])
                self.check_custody(session,snapshot,PREFIX+'context')


if __name__=='__main__':unittest.main()
