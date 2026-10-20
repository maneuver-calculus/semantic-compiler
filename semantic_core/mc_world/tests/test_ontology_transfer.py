"""§4.7 actual-placement transfer through ordinary immutable multi-carrier input."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.pipeline import WorldSession
from mc_world.extraction import ScriptedExtractor
from test_ontology_core_producers import PREFIX, measured, computation, second_record
from test_ontology_defense_producers import DATA, inputs, F

M='https://maneuvercalculus.org/ontology/maneuver/'


def fixture():
    data=DATA+second_record()+'''
    ex:a mc:hasPostconditionClause ex:a_clause ; mc:hasPreconditionClause ex:variationClause .
    ex:b mc:hasPostconditionClause ex:b_clause .
    ex:target mc:hasPreconditionClause ex:targetClause .
    ex:targetClause a mc:Clause ; mc:clausePattern ex:a_p ; mc:hasProvenanceKind mc:Asserted .
    ex:feature a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ;
      mc:originDeclaration mc:originDefender ; mc:admitsValue ex:admin, ex:user, ex:guest .
    ex:variationPattern a mc:ConditionPattern ; mc:patternVariable ex:feature ; mc:patternRole ex:actor ;
      mc:patternOperator mc:opEquals ; mc:requiredValue ex:admin .
    ex:variationClause a mc:Clause ; mc:clausePattern ex:variationPattern ; mc:hasProvenanceKind mc:Asserted .
    ex:prevent a f:Maneuver . ex:respond a f:Maneuver .
    ex:detect a f:Maneuver ; f:maneuver.observes_face ex:face .
    ex:unsupported a f:Maneuver .
    ex:posture f:posture.deploys ex:prevent, ex:respond, ex:detect, ex:unsupported .
    ex:face d:face.watches_maneuver ex:b .
    '''
    carrier=inputs();ground,health,coverage=copy.deepcopy(carrier['items'][-3:])
    variation=measured();variation['id']=PREFIX+'test_variation';variation['element']=PREFIX+'variationClause'
    coverage['id']=PREFIX+'coverageA'
    coverage['placements']=[{'action':PREFIX+action,'function':function,'locus':locus,
        'component':PREFIX+component,'evidence':[PREFIX+action+'Observed']}
        for action,function,locus,component in (
          ('prevent','prevent','precondition','a_clause'),('respond','respond','effect','a_p'),
          ('detect','detect','mechanism','obs'),('prevent','prevent','precondition','variationClause'),
          ('unsupported','respond','effect','unmodeledComponent'))]
    sibling=copy.deepcopy(coverage);sibling['id']=PREFIX+'coverageB';sibling['maneuver']=PREFIX+'b'
    carrier['items']=[measured(),measured(primitive=True),variation,measured('b'),measured('b',primitive=True),
                      computation(),ground,health,coverage,sibling]
    return data,carrier


class MaintainedPlacementTransferTests(unittest.TestCase):
    def test_three_instances_and_variation_are_core_scoped_queryable_and_replay(self):
        with tempfile.TemporaryDirectory() as path:
            session=WorldSession(path,ScriptedExtractor({}));data,carrier=fixture()
            snapshot=session.admit_ontology(data,source_id='transfer-source',context=PREFIX+'transfer-context',
                evaluation_time=12,inputs=carrier)
            results={r['input_id']:r for r in session.query_ontology()['contexts'][0]['computations']}
            core=results[PREFIX+'computation']['core']
            placements={p['component']:p for d in results[PREFIX+'coverageA']['defenses'] for p in d['placements']}
            for component in ('a_clause','a_p','obs'):
                placement=placements[PREFIX+component];transfer=placement['transfer']
                self.assertEqual('class-wide',transfer['scope'])
                self.assertEqual('established',transfer['status'])
                self.assertEqual(core,transfer['core'])
                self.assertEqual([PREFIX+'a',PREFIX+'b'],transfer['result_records'])
                rows=session.query_ontology(subject='<'+placement['occupancy']+'>',predicate='<'+M+'transfer.result_to>')['triples']
                self.assertEqual({'<'+PREFIX+'a>','<'+PREFIX+'b>'},{r['triple'][2] for r in rows})
            variation=placements[PREFIX+'variationClause']['transfer']
            self.assertEqual('record',variation['scope']);self.assertEqual([PREFIX+'a'],variation['result_records'])
            self.assertIsNone(placements[PREFIX+'unmodeledComponent']['transfer']['scope'])
            sibling=[p for d in results[PREFIX+'coverageB']['defenses'] for p in d['placements']
                     if p['component']==PREFIX+'variationClause'][0]
            self.assertIsNone(sibling['transfer']['scope'])
            self.assertEqual([],session.query_ontology(subject='<'+PREFIX+'prevent>',predicate='<'+M+'transfer.scope>')['triples'])
            self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])


if __name__=='__main__':unittest.main()
