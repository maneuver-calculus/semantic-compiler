"""§7.4 flags are sourced evidence assessments, never numeric score cutoffs."""
import copy
import unittest
from rdflib import Literal, OWL, RDF
from test_ontology_reconstruction import EX, E, M, C, P, QUANTITIES, graph, item
from mc_ontology.reconstruction import produce


def source():
    result=graph()
    for node in (EX.highEvidence,EX.lowEvidence,EX.clearEvidence,EX.unrelatedEvidence,EX.classification):
        result.add((node,RDF.type,E.Item))
    result.add((EX.observable,RDF.type,E.Observable))
    return result


def assessment(evidence,fabricability='not-high',robustness='not-low'):
    return {'evidence':str(evidence),'observable':str(EX.observable),
            'classification_source':str(EX.classification),'fabricability':fabricability,'robustness':robustness}


def reliance(sequence,evidence,complete=True):
    return {'sequence':list(map(str,sequence)),'evidence':list(map(str,evidence)),'complete':complete}


def evaluate(request=None,g=None):
    return produce(source() if g is None else g,[{'input':item() if request is None else request,'source_event':'risk-source'}],
                   context=str(EX.context),evaluation_time=10)['results'][0]


class ReconstructionRiskTests(unittest.TestCase):
    def test_high_fabricability_or_low_robustness_flags_only_relied_evidence(self):
        request=item()
        request['evidence_assessments']=[assessment(EX.highEvidence,'high'),assessment(EX.lowEvidence,robustness='low'),
            assessment(EX.clearEvidence),assessment(EX.unrelatedEvidence,'high','low')]
        request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence]),
            reliance([EX.begin,EX.finish],[EX.lowEvidence]),reliance([EX.begin,EX.loop,EX.finish],[EX.clearEvidence])]
        result=evaluate(request)
        rows={tuple(row['source_sequence']):row['evidence_risk'] for row in result['survivors']}
        self.assertEqual(['high-fabricability'],[f['code'] for f in rows[(str(EX.direct),)]['flags']])
        self.assertEqual(['low-robustness'],[f['code'] for f in rows[(str(EX.begin),str(EX.finish))]['flags']])
        clear=rows[(str(EX.begin),str(EX.loop),str(EX.finish))]
        self.assertEqual('not-flagged-under-declared-scope',clear['status']);self.assertEqual([],clear['flags'])
        self.assertNotIn(str(EX.unrelatedEvidence),str(rows))
        self.assertEqual([],result['eliminated']);self.assertEqual([],result['forced_records']);self.assertEqual(3,len(rows))

    def test_missing_reliance_assessment_or_unknown_axis_never_certifies_clear(self):
        for variant in ('no-reliance','no-assessment','incomplete','unknown-axis'):
            request=item();request['evidence_assessments']=[assessment(EX.highEvidence)]
            request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence])]
            if variant=='no-reliance':request.pop('evidence_reliance')
            elif variant=='no-assessment':request.pop('evidence_assessments')
            elif variant=='incomplete':request['evidence_reliance'][0]['complete']=False
            else:request['evidence_assessments'][0]['robustness']='unknown'
            with self.subTest(variant=variant):
                risk=next(r for r in evaluate(request)['survivors'] if r['source_sequence']==[str(EX.direct)])['evidence_risk']
                self.assertEqual('unknown',risk['status']);self.assertTrue(risk['qualifications'])

    def test_flag_survives_incomplete_scope_without_hiding_unknown(self):
        request=item();request['evidence_assessments']=[assessment(EX.highEvidence,'high','unknown')]
        request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence],False)]
        risk=next(r for r in evaluate(request)['survivors'] if r['source_sequence']==[str(EX.direct)])['evidence_risk']
        self.assertEqual('flagged',risk['status']);self.assertTrue(risk['qualifications'])
        self.assertEqual(str(EX.classification),risk['flags'][0]['classification_source'])

    def test_numeric_fabricability_is_not_an_implicit_high_risk_threshold(self):
        request=item();features={q:0 for q in QUANTITIES};features.update(parsimony=1,fabricability=1000000)
        request['score_features']=[{'sequence':[str(EX.direct)],'features':features}]
        row=next(r for r in evaluate(request)['survivors'] if r['source_sequence']==[str(EX.direct)])
        self.assertEqual('-1000001',row['plausibility_score']);self.assertEqual('unknown',row['evidence_risk']['status'])
        self.assertEqual([],row['evidence_risk']['flags'])

    def test_invalid_evidence_or_unenumerated_sequence_rejected(self):
        for variant in ('missing-evidence','wrong-type','missing-classification-source','wrong-observable','unknown-sequence'):
            request=item();g=source();request['evidence_assessments']=[assessment(EX.highEvidence,'high')]
            request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence])]
            if variant=='missing-evidence':g.remove((EX.highEvidence,None,None))
            elif variant=='wrong-type':g.remove((EX.highEvidence,None,None));g.add((EX.highEvidence,RDF.type,E.Observable))
            elif variant=='missing-classification-source':g.remove((EX.classification,None,None))
            elif variant=='wrong-observable':g.remove((EX.observable,None,None));g.add((EX.observable,RDF.type,E.Item))
            else:request['evidence_reliance'][0]['sequence']=[str(EX.finish)]
            with self.subTest(variant=variant),self.assertRaises(ValueError):evaluate(request,g)

    def test_valid_candidate_later_eliminated_is_still_a_valid_reliance_binding(self):
        g=source();request=item();g.add((EX.hard,RDF.type,E.HardFact));g.add((EX.hard,E['hard_fact.kind'],E['hard_fact.kind.pinned_position']))
        request['hard_observations']=[{'id':str(EX.hard),'kind':'pinned','pattern':str(EX.middle),'step':1}]
        request['evidence_assessments']=[assessment(EX.highEvidence,'high')]
        request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence])]
        result=evaluate(request,g)
        self.assertEqual(2,len(result['survivors']));self.assertEqual(1,len(result['eliminated']))
        self.assertEqual({str(EX.begin),str(EX.finish)},set(result['forced_records']))
        self.assertFalse(any(row['evidence_risk']['flags'] for row in result['survivors']))

    def test_identity_aliases_resolve_but_conflicting_duplicate_assessments_reject(self):
        g=source();g.add((EX.zzEvidence,OWL.sameAs,EX.highEvidence));g.add((EX.zzDirect,OWL.sameAs,EX.direct))
        request=item();request['evidence_assessments']=[assessment(EX.highEvidence,'high')]
        request['evidence_reliance']=[reliance([EX.zzDirect],[EX.zzEvidence])]
        row=next(r for r in evaluate(request,g)['survivors'] if r['source_sequence']==[str(EX.direct)])
        self.assertEqual('flagged',row['evidence_risk']['status'])
        request['evidence_assessments'].append(assessment(EX.zzEvidence))
        with self.assertRaisesRegex(ValueError,'duplicate|conflict'):evaluate(request,g)

    def test_explicit_empty_evidence_scope_on_enumerated_zero_step_chain(self):
        request=item(0);request['required_end']=[str(EX.initial)]
        request['evidence_reliance']=[reliance([],[])]
        result=evaluate(request)
        self.assertEqual([[]],[row['source_sequence'] for row in result['survivors']])
        self.assertEqual('not-flagged-under-declared-scope',result['survivors'][0]['evidence_risk']['status'])

    def test_carrier_collection_order_does_not_change_risk_outputs(self):
        request=item();request['evidence_assessments']=[assessment(EX.highEvidence,'high'),assessment(EX.lowEvidence,robustness='low')]
        request['evidence_reliance']=[reliance([EX.direct],[EX.lowEvidence,EX.highEvidence])]
        before=[row['evidence_risk'] for row in evaluate(request)['survivors']]
        request['evidence_assessments'].reverse();request['evidence_reliance'][0]['evidence'].reverse()
        after=[row['evidence_risk'] for row in evaluate(request)['survivors']]
        self.assertEqual(before,after)

    def test_distinct_source_sequences_keep_reliance_despite_same_canonical_maneuver(self):
        g=source();request=item()
        g.add((EX.alternative,RDF.type,M.Record));g.add((EX.alternative,P.kind,P['kind.asserted']))
        g.add((EX.library,C['scope.member'],EX.alternative))
        for relation in (M['record.precondition_clause'],M['record.postcondition_clause']):
            for clause in list(g.objects(EX.direct,relation)):g.add((EX.alternative,relation,clause))
        # This is a lower-layer identity premise only. Normal callers cannot
        # author canonical_representative; the core stage supplies that edge.
        g.add((EX.direct,M['record.canonical_representative'],EX.direct))
        g.add((EX.alternative,M['record.canonical_representative'],EX.direct))
        request['evidence_assessments']=[assessment(EX.highEvidence,'high'),assessment(EX.clearEvidence)]
        request['evidence_reliance']=[reliance([EX.direct],[EX.highEvidence]),reliance([EX.alternative],[EX.clearEvidence])]
        rows={tuple(row['source_sequence']):row for row in evaluate(request,g)['survivors']}
        direct,alternative=rows[(str(EX.direct),)],rows[(str(EX.alternative),)]
        self.assertEqual(direct['sequence'],alternative['sequence'])
        self.assertEqual('flagged',direct['evidence_risk']['status'])
        self.assertEqual('not-flagged-under-declared-scope',alternative['evidence_risk']['status'])
        self.assertEqual([],alternative['evidence_risk']['flags'])


if __name__=='__main__':unittest.main()
