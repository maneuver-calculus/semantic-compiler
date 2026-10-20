"""Ordinary, source-attributed §7.4 chain warnings and preserved fan semantics."""
import copy
import tempfile
import unittest
from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_world.tests.test_ontology_reconstruction import DATA as BASE_DATA, X, request as base_request

DATA=BASE_DATA+'''@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
ex:loop a mc:ManeuverRecord ; mc:hasPreconditionClause ex:cb ; mc:hasPostconditionClause ex:cb ; mc:hasProvenanceKind mc:Asserted .
ex:library mc:includesMember ex:loop .
ex:highEvidence a e:Item . ex:lowEvidence a e:Item . ex:clearEvidence a e:Item .
ex:unrelatedEvidence a e:Item . ex:classification a e:Item . ex:observable a e:Observable .
'''


def request():
    item=base_request(3)
    item['evidence_assessments']=[{'evidence':X+name,'observable':X+'observable',
        'classification_source':X+'classification','fabricability':fabricability,'robustness':robustness}
        for name,fabricability,robustness in [('highEvidence','high','not-low'),('lowEvidence','not-high','low'),
            ('clearEvidence','not-high','not-low'),('unrelatedEvidence','high','low')]]
    item['evidence_reliance']=[{'sequence':[X+r for r in seq],'evidence':[X+evidence],'complete':True}
        for seq,evidence in [(['direct'],'highEvidence'),(['begin','finish'],'lowEvidence'),(['begin','loop','finish'],'clearEvidence')]]
    for seq,fabricability in ((['direct'],0),(['begin','finish'],10),(['begin','loop','finish'],1000)):
        item['score_features'].append({'sequence':[X+r for r in seq],'features':{
            'adversary_cost':0,'prior_likelihood':0,'parsimony':len(seq),'observation_consistency':0,'fabricability':fabricability}})
    return item


class MaintainedReconstructionRiskTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        self.session=WorldSession(directory.name,ScriptedExtractor({}))

    def admit(self,item=None,data=DATA):
        return self.session.admit_ontology(data,source_id='risk-evidence',context=X+'context',evaluation_time=10,
            inputs={'schema_version':'mc-ontology-inputs/1','items':[request() if item is None else item]})

    def result(self):
        return next(r for r in self.session.query_ontology()['contexts'][0]['computations'] if r['kind']=='reconstruction')

    def test_high_and_low_flags_preserve_rank_fan_forcedness_projection_and_replay(self):
        snapshot=self.admit();result=self.result()
        self.assertEqual(['-1','-12','-1003'],[r['plausibility_score'] for r in result['survivors']])
        risks=[r['evidence_risk'] for r in result['survivors']]
        self.assertEqual(['flagged','flagged','not-flagged-under-declared-scope'],[r['status'] for r in risks])
        self.assertEqual([['high-fabricability'],['low-robustness'],[]],[[f['code'] for f in r['flags']] for r in risks])
        self.assertNotIn(X+'unrelatedEvidence',str(risks));self.assertEqual([],result['eliminated']);self.assertEqual([],result['forced_records'])
        incident=self.session.project_ontology({'lens':'incident','context':X+'context'})
        projected=next(r for r in incident['evidence']['computations'] if r['kind']=='reconstruction')
        self.assertEqual(result,projected)
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_missing_classification_is_unknown_even_for_a_complete_evidence_scope(self):
        item=request();item['evidence_assessments']=[r for r in item['evidence_assessments'] if r['evidence']!=X+'highEvidence']
        snapshot=self.admit(item);risk=self.result()['survivors'][0]['evidence_risk']
        self.assertEqual('unknown',risk['status']);self.assertEqual([],risk['flags']);self.assertTrue(risk['qualifications'])
        self.assertEqual(snapshot['world']['ontology'],History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_bad_source_references_types_and_unenumerated_sequences_do_not_append(self):
        snapshot=self.admit();before=History(self.session.path).events
        for variant in ('missing-evidence','wrong-evidence-type','missing-classification-source','unenumerated-sequence'):
            item=request()
            if variant=='missing-evidence':item['evidence_reliance'][0]['evidence']=[X+'missing']
            elif variant=='wrong-evidence-type':item['evidence_reliance'][0]['evidence']=[X+'observable']
            elif variant=='missing-classification-source':item['evidence_assessments'][0]['classification_source']=X+'missing'
            else:item['evidence_reliance'][0]['sequence']=[X+'finish']
            with self.subTest(variant=variant),self.assertRaises(ValueError):self.admit(item)
        self.assertEqual(before,History(self.session.path).events);self.assertEqual(snapshot,self.session.current())


if __name__=='__main__':unittest.main()
