"""Source §4.6 readings, reachability attribution and monotone library extension."""
import unittest
import importlib
from rdflib import Graph, Namespace, RDF, Literal, OWL
from test_ontology_required_sets import fixture, E, M, S, C

class ClauseTypingTests(unittest.TestCase):
    def produce(self,g,**changes):
        prior_results=changes.pop('prior_results',())
        item={'kind':'typing_evaluation','id':str(E.typing),'library_scope':str(E.library),
              'target_scope':str(E.population),'state_facts':[], 'coverage_evaluations':[], 'role_bindings':{str(E.actor):str(E.entity)}}
        item['state_facts']=[str(E.fact)]
        for triple in [(E.fact,RDF.type,S.ConditionState),(E.fact,S['condition.entity'],E.entity),
                       (E.fact,S['condition.variable'],E.access),(E.fact,S['condition.value'],E.user)]:g.add(triple)
        item.update(changes)
        try:m=importlib.import_module('mc_ontology.typing')
        except ModuleNotFoundError:self.fail('clause typing producer missing')
        return m.produce(g,[{'input':item,'source_event':'typing-input'}],context=str(E.context),evaluation_time=1,
                         prior_results=prior_results)
    def test_ambient_is_excluded_before_attribution(self):
        g=fixture();g.add((E.access,S['variable.origin'],S['origin.neither']))
        out=self.produce(g)
        row=out['results'][0]['clauses'][0]
        self.assertEqual('ambient',row['reading']);self.assertIsNone(row['disposition'])
        self.assertEqual([str(E.a)],out['results'][0]['excluded_records'])
    def test_adding_enabler_only_migrates_ambient_to_composable(self):
        g=fixture();g.add((E.access,S['variable.origin'],S['origin.neither']))
        before=self.produce(g)['results'][0]['clauses'][0]
        g.add((E.target,M['record.postcondition_clause'],E.a_clause))
        g.add((E.a_p,S['pattern.establishes'],E.a_p))
        after=self.produce(g)['results'][0]['clauses'][0]
        self.assertFalse(before['adversary_establishable']);self.assertTrue(after['adversary_establishable'])
        self.assertEqual('precondition-unmet',after['disposition'])
    def test_unknown_origin_never_defended(self):
        out=self.produce(fixture())['results'][0]
        self.assertIsNone(out['clauses'][0]['reading'])
        self.assertEqual('undetermined',out['clauses'][0]['disposition'])
        self.assertTrue(out['qualifications'])

    def placement(self, at='2026-10-12T12:00:00Z'):
        return {'input_id':str(E.coverage),'kind':'coverage_evaluation','maneuver':str(E.a),
                'at_time':at,'posture':str(E.posture),'evaluation_time':1,
                'defenses':[{'deployed':True,'placements':[{'function':'prevent',
                    'locus':'precondition','component':str(E.a_p),'structurally_breaks':True}]}]}

    def defended(self, **changes):
        g=fixture();g.add((E.access,S['variable.origin'],S['origin.defender']))
        return self.produce(g,coverage_evaluations=[str(E.coverage)],
                            prior_results=[self.placement()],**changes)['results'][0]

    def test_placement_at_explicit_matching_time_can_support_defended(self):
        row=self.defended(at_time='2026-10-12T08:00:00-04:00')
        self.assertEqual('defended',row['clauses'][0]['disposition'])

    def test_missing_time_does_not_make_dated_placement_current(self):
        row=self.defended()
        self.assertEqual('undetermined',row['clauses'][0]['disposition'])
        self.assertFalse(row['clauses'][0]['held_prevention'])
        self.assertIn('attribution-time-unreported',{q['code'] for q in row['qualifications']})

    def test_placement_at_another_time_cannot_support_defended(self):
        row=self.defended(at_time='2026-10-13T12:00:00Z')
        self.assertEqual('undetermined',row['clauses'][0]['disposition'])
        self.assertFalse(row['clauses'][0]['held_prevention'])

    def test_pattern_aliases_do_not_create_multiple_preconditions(self):
        g=fixture();g.add((E.access,S['variable.origin'],S['origin.neither']))
        g.add((E.a_p,OWL.sameAs,E.patternAlias))
        for p,o in list(g.predicate_objects(E.a_p)):
            if p!=OWL.sameAs:g.add((E.patternAlias,p,o))
        g.add((E.a_clause,S['clause.pattern'],E.patternAlias))
        self.assertEqual('ambient',self.produce(g)['results'][0]['clauses'][0]['reading'])

    def test_variable_and_role_aliases_preserve_reachability_and_binding(self):
        g=fixture();g.add((E.access,S['variable.origin'],S['origin.defender']))
        g.add((E.access,OWL.sameAs,E.variableAlias))
        for p,o in list(g.predicate_objects(E.access)):
            if p!=OWL.sameAs:g.add((E.variableAlias,p,o))
        g.add((E.a_p,S['pattern.variable'],E.variableAlias))
        g.add((E.actor,OWL.sameAs,E.roleAlias));g.add((E.a_p,S['pattern.role'],E.roleAlias))
        result=self.produce(g,coverage_evaluations=[str(E.coverage)],prior_results=[self.placement()],
                            at_time='2026-10-12T12:00:00Z')['results'][0]
        self.assertEqual('defended',result['clauses'][0]['disposition'])

if __name__=='__main__':unittest.main()
