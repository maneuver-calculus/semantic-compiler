"""Reconstruction §§11.1–11.4 from ordinary maneuver/state inputs.

Helper tests exercise finite search directly; maintained admission is covered
separately without authored Fan, Explanation, Grounding or HealthFact nodes.
"""
import copy
import importlib
import unittest
from rdflib import Graph, Literal, Namespace, OWL, RDF, URIRef

S = Namespace('https://maneuvercalculus.org/ontology/state/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
C = Namespace('https://maneuvercalculus.org/ontology/context/')
R = Namespace('https://maneuvercalculus.org/ontology/reconstruction/')
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')
E = Namespace('https://maneuvercalculus.org/ontology/evidence/')
W = Namespace('https://maneuvercalculus.org/ontology/world/')
EX = Namespace('urn:reconstruction:test:')
QUANTITIES = ('adversary_cost','prior_likelihood','parsimony','observation_consistency','fabricability')


def item(depth=3):
    return {'kind':'reconstruction','id':str(EX.request),'library_scope':str(EX.library),
        'library_revision':'test-library/1','depth_bound':depth,'frame_scope':str(EX.frame),
        'start_facts':[str(EX.start)],'required_end':[str(EX.goal)],
        'role_bindings':{str(EX.actor):str(EX.entity)},'hard_observations':[],
        'score_weights':{q: (-1 if q in ('parsimony','adversary_cost','fabricability') else 1) for q in QUANTITIES},
        'score_features':[]}


def graph():
    g=Graph()
    for node,kind in ((EX.entity,W.Entity),(EX.actor,S.Role),(EX.variable,S.Variable),
                      (EX.library,C.Scope),(EX.frame,C.Scope)):
        g.add((node,RDF.type,kind))
    g.add((EX.library,C['scope.kind'],C['scope.kind.completeness_claim']))
    g.add((EX.frame,C['scope.member'],EX.variable))
    g.add((EX.variable,S['variable.order_kind'],S['order.kind.dominates']))
    g.add((EX.variable,S['variable.origin'],S['origin.neither']))
    for value in (EX.a,EX.b,EX.c,EX.z):
        g.add((value,RDF.type,S.Value));g.add((EX.variable,S['variable.admits_value'],value))
    for pattern,value in ((EX.initial,EX.a),(EX.middle,EX.b),(EX.goal,EX.c),(EX.irrelevant,EX.z)):
        for pred,obj in ((RDF.type,S.ConditionPattern),(S['pattern.variable'],EX.variable),
                        (S['pattern.role'],EX.actor),(S['pattern.operator'],S['operator.equals']),
                        (S['pattern.required_value'],value)):
            g.add((pattern,pred,obj))
    for record,pre,post in ((EX.begin,EX.initial,EX.middle),(EX.finish,EX.middle,EX.goal),
                            (EX.direct,EX.initial,EX.goal),(EX.loop,EX.middle,EX.middle),
                            (EX.unrelated,EX.irrelevant,EX.irrelevant)):
        g.add((record,RDF.type,M.Record));g.add((record,P.kind,P['kind.asserted']))
        g.add((EX.library,C['scope.member'],record))
        for which,pat in (('precondition',pre),('postcondition',post)):
            clause=URIRef(str(record)+':'+which)
            g.add((record,M['record.'+which+'_clause'],clause))
            g.add((clause,RDF.type,S['clause.Clause']));g.add((clause,S['clause.pattern'],pat))
            g.add((clause,P.kind,P['kind.asserted']))
    for pred,obj in ((RDF.type,S.ConditionState),(S['condition.entity'],EX.entity),
                    (S['condition.variable'],EX.variable),(S['condition.value'],EX.a),
                    (S['condition.order_key'],EX.key),(P.kind,P['kind.asserted'])):
        g.add((EX.start,pred,obj))
    g.add((EX.key,RDF.type,S.OrderKey));g.add((EX.key,P.kind,P['kind.asserted']));g.add((EX.key,S['order_key.value'],Literal(1)))
    g.add((EX.key,S['order_key.ordering'],EX.order));g.add((EX.key,S['order_key.source'],EX.source))
    return g


class ReconstructionTests(unittest.TestCase):
    def module(self):
        try: return importlib.import_module('mc_ontology.reconstruction')
        except ModuleNotFoundError: self.fail('bounded reconstruction producer is missing')

    def produce(self, request=None, source=None, prior=()):
        return self.module().produce(graph() if source is None else source,
            [{'input':item() if request is None else request,'source_event':'source-event'}],
            context=str(EX.context),evaluation_time=10,prior_results=prior)

    def test_backward_relevance_then_complete_bounded_forward_search_includes_cycles(self):
        source=graph();before=set(source);out=self.produce(source=source);result=out['results'][0]
        self.assertEqual(before,set(source))
        self.assertEqual({(str(EX.direct),),(str(EX.begin),str(EX.finish)),
                          (str(EX.begin),str(EX.loop),str(EX.finish))},
                         {tuple(e['sequence']) for e in result['survivors']})
        self.assertNotIn(str(EX.unrelated),result['relevant_records'])
        self.assertTrue(result['enumeration_complete'])
        self.assertEqual([],result['forced_records'])
        self.assertEqual(3,len(list(out['derived'].objects(URIRef(result['fan']),R['fan.explanation']))))
        self.assertEqual([],list(out['derived'].subjects(RDF.type,S.ConditionState)))
        self.assertIn('declared-sequential-frame-assumption',{q['code'] for q in result['qualifications']})

    def test_ranking_carries_all_five_quantities_and_never_eliminates(self):
        request=item()
        for seq,fabricability in (([EX.direct],100),([EX.begin,EX.finish],0)):
            quantities={q:0 for q in QUANTITIES};quantities.update(parsimony=len(seq),fabricability=fabricability)
            request['score_features'].append({'sequence':list(map(str,seq)),'features':quantities})
        result=self.produce(request)['results'][0]
        self.assertEqual(3,len(result['survivors']))
        scores={tuple(e['sequence']):e['plausibility_score'] for e in result['survivors']}
        self.assertEqual('-101',scores[(str(EX.direct),)])
        self.assertEqual('-2',scores[(str(EX.begin),str(EX.finish))])
        self.assertIsNone(scores[(str(EX.begin),str(EX.loop),str(EX.finish))])
        self.assertEqual([],result['eliminated'])

    def test_present_and_pinned_evidence_prune_before_canonical_intersection(self):
        source=graph();request=item()
        source.add((EX.observation,RDF.type,E.HardFact))
        source.add((EX.observation,E['hard_fact.kind'],E['hard_fact.kind.pinned_position']))
        request['hard_observations']=[{'id':str(EX.observation),'kind':'pinned',
                                      'pattern':str(EX.middle),'step':1}]
        result=self.produce(request,source)['results'][0]
        self.assertEqual(2,len(result['survivors']))
        self.assertEqual({str(EX.begin),str(EX.finish)},set(result['forced_records']))
        self.assertEqual([str(EX.observation)],result['eliminated'][0]['hard_facts'])

    def test_empty_fan_is_reported_without_relaxing_evidence_or_depth(self):
        request=item(0);result=self.produce(request)['results'][0]
        self.assertEqual('empty',result['status']);self.assertTrue(result['enumeration_complete'])
        self.assertEqual([],result['forced_records']);self.assertEqual(0,result['depth_bound'])
        self.assertEqual('no-explanation-within-declared-scope',result['finding'])

    def test_partial_start_does_not_turn_failure_to_enumerate_into_forced_conclusion(self):
        request=item();request['start_facts']=[];result=self.produce(request)['results'][0]
        self.assertFalse(result['enumeration_complete'])
        self.assertEqual('search-incomplete',result['finding']);self.assertEqual([],result['forced_records'])

    def test_empty_library_retains_zero_step_explanation_if_start_meets_end(self):
        source=graph();source.remove((EX.library,C['scope.member'],None))
        request=item(0);request['required_end']=[str(EX.initial)]
        with self.assertRaisesRegex(ValueError,'explicit empty'):self.produce(request,source)
        source._explicit_empty_scopes={EX.library}
        result=self.produce(request,source)['results'][0]
        self.assertEqual([[]],[r['sequence'] for r in result['survivors']])
        self.assertTrue(result['enumeration_complete']);self.assertEqual([],result['forced_records'])

    def test_undeclared_post_domain_withholds_forcedness(self):
        source=graph();source.remove((EX.variable,S['variable.admits_value'],None))
        source.set((EX.goal,S['pattern.operator'],S['operator.dominates']))
        result=self.produce(source=source)['results'][0]
        self.assertFalse(result['enumeration_complete']);self.assertEqual([],result['forced_records'])
        self.assertIn('postcondition-domain-unresolved',{q['code'] for q in result['qualifications']})

    def test_canonical_identity_is_the_intersection_not_the_authored_record_spelling(self):
        source=graph();source.set((EX.direct,M['record.canonical_representative'],EX.begin))
        # Unit-level identity fixture only: normal admission cannot author this
        # derived predicate; production identity is supplied by the core stage.
        result=self.produce(source=source)['results'][0]
        self.assertEqual([str(EX.begin)],result['forced_records'])

    def test_unbound_role_cannot_make_a_maneuver_available_for_an_arbitrary_entity(self):
        request=item();request['role_bindings']={}
        with self.assertRaisesRegex(ValueError,'role'):self.produce(request)

    def test_conflicting_aliased_role_bindings_reject_regardless_of_name_or_key_order(self):
        for alias in (EX.actorAlias,EX.aliasActor):
            for reverse in (False,True):
                with self.subTest(alias=alias,reverse=reverse):
                    source=graph();source.add((alias,OWL.sameAs,EX.actor))
                    source.add((EX.otherEntity,RDF.type,W.Entity))
                    pairs=[(str(EX.actor),str(EX.entity)),(str(alias),str(EX.otherEntity))]
                    request=item();request['role_bindings']=dict(reversed(pairs) if reverse else pairs)
                    with self.assertRaisesRegex(ValueError,'role.*conflict'):
                        self.produce(request,source)

    def test_aliased_roles_bound_to_the_same_entity_identity_preserve_search(self):
        source=graph();source.add((EX.aliasActor,OWL.sameAs,EX.actor))
        source.add((EX.aliasEntity,OWL.sameAs,EX.entity))
        request=item();request['role_bindings'][str(EX.aliasActor)]=str(EX.aliasEntity)
        result=self.produce(request,source)['results'][0]
        self.assertTrue(result['enumeration_complete'])
        self.assertEqual(3,len(result['survivors']));self.assertEqual([],result['forced_records'])

    def test_boundaries_reject_state_outside_declared_frame(self):
        source=graph();source.add((EX.other,RDF.type,S.ConditionState))
        for pred,obj in ((S['condition.entity'],EX.entity),(S['condition.variable'],EX.outside),
                         (S['condition.value'],EX.a),(S['condition.order_key'],EX.key)):
            source.add((EX.other,pred,obj))
        request=item();request['start_facts'].append(str(EX.other))
        with self.assertRaisesRegex(ValueError,'frame'):self.produce(request,source)

    def test_postcondition_disjunction_enumerates_each_declared_value(self):
        source=graph();source.add((EX.middle,S['pattern.required_value'],EX.c))
        result=self.produce(source=source)['results'][0]
        self.assertIn((str(EX.begin),),{tuple(e['sequence']) for e in result['survivors']})
        states=[e['states'][-1] for e in result['survivors'] if e['sequence']==[str(EX.begin)]]
        self.assertEqual(str(EX.c),states[0][0]['value'])

    def test_absence_without_produced_observability_eliminates_nothing(self):
        source=graph();source.add((EX.absent,RDF.type,E.HardFact))
        source.add((EX.absent,E['hard_fact.kind'],E['hard_fact.kind.absent']))
        request=item();request['hard_observations']=[{'id':str(EX.absent),'kind':'absent','pattern':str(EX.goal)}]
        result=self.produce(request,source)['results'][0]
        self.assertEqual(3,len(result['survivors']));self.assertEqual([],result['eliminated'])
        self.assertIn('absence-observability-unresolved',{q['code'] for q in result['qualifications']})

    def test_absence_pinned_before_a_route_cannot_eliminate_its_future_occurrence(self):
        # Direct helper fixture: the maintained test uses real producer inputs
        # instead of admitting these already derived Grounding/HealthFact nodes.
        from mc_ontology.reconstruction import D
        source=graph();request=item();time='2026-10-12T12:00:00Z'
        for triple in ((EX.absent,RDF.type,E.HardFact),(EX.absent,E['hard_fact.kind'],E['hard_fact.kind.absent']),
            (EX.grounding,RDF.type,E.Grounding),(EX.grounding,P.kind,P['kind.derived']),
            (EX.grounding,E['grounding.observable'],EX.observable),(EX.health,RDF.type,D.HealthFact),
            (EX.health,P.kind,P['kind.derived']),(EX.health,D['health_fact.face'],EX.face),
            (EX.face,D['face.requires_condition'],EX.condition),(EX.condition,D['condition.keyed_on'],EX.observable),
            (EX.begin,M['record.aligns_to_core'],EX.core)):
            source.add(triple)
        request['hard_observations']=[{'id':str(EX.absent),'kind':'absent','pattern':str(EX.middle),
            'step':0,'observable':str(EX.observable),'face':str(EX.face),'at_time':time,
            'grounding_computation':str(EX.grounding_input),'health_evaluation':str(EX.health_input)}]
        common={'context':str(EX.context),'evaluation_time':10}
        prior=[dict(common,kind='grounding_evidence',input_id=str(EX.grounding_input),grounding=str(EX.grounding),
                    role='spanning',core=str(EX.core)),
               dict(common,kind='health_evaluation',input_id=str(EX.health_input),at_time=time,
                    faces=[{'face':str(EX.face),'health_fact':str(EX.health),'absence_evidence_eligible':True}])]
        result=self.produce(request,source,prior)['results'][0]
        self.assertEqual(3,len(result['survivors']));self.assertEqual([],result['eliminated'])

    def test_closed_carrier_rejects_invented_score_term_and_false_parsimony(self):
        for broken in ('unknown','parsimony','depth'):
            request=item()
            if broken=='unknown': request['score_weights']['preferred_explanation']=1
            elif broken=='depth': request['depth_bound']=True
            else: request['score_features']=[{'sequence':[str(EX.direct)],'features':dict.fromkeys(QUANTITIES,0)}]
            with self.subTest(broken=broken),self.assertRaises(ValueError):self.module().validate_input(request)


if __name__=='__main__':unittest.main()
