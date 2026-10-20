"""Possibly-incomplete P cannot become complete by entering another consumer.

MC-SPEC 4.3, 3.4.2 and 11.3: preserve potential prior use and conditional
search paths, but do not establish threading/forcedness from an incomplete P.
"""
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_world.tests.test_ontology_lifecycle import BASE, SECOND, E, lifecycle
from mc_world.tests.test_ontology_reconstruction import DATA, X, R, request


def marker(record, claim):
    return {'kind': 'precondition_completeness', 'id': record + '-incomplete-P',
            'record': record, 'claim': claim, 'status': 'possibly-incomplete'}


CLAIM = '''ex:claim a mc:Scope ; mc:scopeKind mc:completenessClaimKind ;
    mc:includesMember ex:record .'''


class IncompletePreconditionConsumerTests(unittest.TestCase):
    def admit(self, data, items, context):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        session = WorldSession(temporary.name, ScriptedExtractor({}))
        snapshot = session.admit_ontology(data, source_id='incomplete-P-consumer',
            context=context, evaluation_time=10,
            inputs={'schema_version': 'mc-ontology-inputs/1', 'items': items})
        self.assertEqual(snapshot['world']['ontology'],
                         History(session.path).replay(snapshot['snapshot_id'])['ontology'])
        self.assertEqual(snapshot['world']['ontology']['contexts'][0],
                         session.project_ontology({'lens': 'incident', 'context': context})['evidence'])
        return session, session.query_ontology()['contexts'][0]['computations']

    def test_possible_prior_use_remains_uncertain_instead_of_definitely_nonqualifying(self):
        use = {'id': E+'use', 'record': E+'record', 'fact': E+'fact',
               'pattern': E+'matching', 'at': 5, 'role_bindings': {E+'role': E+'entity'}}
        for incomplete in [False, True]:
            with self.subTest(incomplete=incomplete):
                items = lifecycle(uses=[use])['items']
                if incomplete:
                    items.append(marker(E+'record', E+'claim'))
                session, results = self.admit(BASE+CLAIM+'ex:fact mc:consumable true .', items, E+'context')
                result = next(r for r in results if r['kind']=='state_lifecycle')
                self.assertEqual('qualification-unresolved' if incomplete else 'qualifying', result['uses'][0]['status'])
                self.assertEqual([], session.query_ontology(
                    predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')['triples'])
                if incomplete:
                    self.assertIn('preconditions-possibly-incomplete',
                        {q['code'] for q in result['uses'][0]['qualifications']})
                    self.assertNotIn(E+'fact', result['consumed'])
                else:
                    self.assertIn(E+'fact', result['consumed'])

    def test_incomplete_preconditions_withhold_threaded_effect_but_preserve_event(self):
        data = BASE+SECOND+CLAIM+'''ex:out a mc:Clause ; mc:clausePattern ex:different ;
            mc:hasProvenanceKind mc:Asserted . ex:record mc:hasPostconditionClause ex:out .'''
        items = lifecycle(
            orders=[{'ordering':E+'ordering','source':E+'source','before':[[E+'key', E+'key2']]}],
            threadings=[{'id':E+'event','record':E+'record','at':8,
                'role_bindings':{E+'role':E+'entity'},
                'effects':[{'pattern':E+'different','fact':E+'fact2'}]}])['items']
        items.append(marker(E+'record', E+'claim'))
        session, results = self.admit(data, items, E+'context')
        result = next(r for r in results if r['kind']=='state_lifecycle')
        self.assertEqual('qualification-unresolved', result['threadings'][0]['status'])
        self.assertEqual(E+'event', result['threadings'][0]['id'])
        self.assertNotIn(E+'fact2', result['active_facts'])
        self.assertTrue(session.query_ontology(subject='<'+E+'fact2>')['triples'])
        self.assertEqual([], session.query_ontology(subject='<'+E+'fact2>',
            predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')['triples'])

    def test_reconstruction_retains_conditional_paths_and_withholds_forcedness(self):
        data = DATA+'''ex:hard a mc:HardFact ; mc:hardFactKind mc:pinnedPosition ;
            mc:hasProvenanceKind mc:Asserted .'''
        item = request()
        item['hard_observations']=[{'id':X+'hard','kind':'pinned','pattern':X+'middle','step':1}]
        for incomplete in [False, True]:
            with self.subTest(incomplete=incomplete):
                items=[item]
                if incomplete:items.append(marker(X+'begin', X+'library'))
                session, results = self.admit(data, items, X+'context')
                result=next(r for r in results if r['kind']=='reconstruction')
                self.assertEqual([[X+'begin', X+'finish']], [r['sequence'] for r in result['survivors']])
                self.assertEqual(not incomplete, result['enumeration_complete'])
                self.assertEqual([] if incomplete else [X+'begin',X+'finish'], result['forced_records'])
                if incomplete:
                    self.assertEqual('search-incomplete', result['finding'])
                    self.assertIn('preconditions-possibly-incomplete', {q['code'] for q in result['qualifications']})
                    self.assertEqual([], session.query_ontology(predicate='<'+R+'fan.forced_fact>')['triples'])

    def test_possible_threading_preserves_consumption_uncertainty_without_separate_use(self):
        # An effect on another variable must not supersede F and hide the
        # consumption boundary. Both rows preserve the same uncertain event.
        extra = '''
        ex:outputVariable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ;
            mc:originDeclaration mc:originDefender .
        ex:outputPattern a mc:ConditionPattern ; mc:patternVariable ex:outputVariable ;
            mc:patternOperator mc:opEquals ; mc:patternRole ex:role ; mc:requiredValue ex:held .
        ex:outputKey a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
        ex:outputFact a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:outputVariable ;
            mc:atValue ex:held ; mc:orderKey ex:outputKey ; mc:hasProvenanceKind mc:Asserted .
        ex:out a mc:Clause ; mc:clausePattern ex:outputPattern ; mc:hasProvenanceKind mc:Asserted .
        ex:record mc:hasPostconditionClause ex:out .
        ex:laterClause a mc:Clause ; mc:clausePattern ex:matching ; mc:hasProvenanceKind mc:Asserted .
        ex:laterRecord a mc:ManeuverRecord ; mc:hasPreconditionClause ex:laterClause ;
            mc:hasProvenanceKind mc:Asserted .
        ex:library a mc:Scope ; mc:scopeKind mc:completenessClaimKind ;
            mc:includesMember ex:record, ex:laterRecord .
        ex:target a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:laterRecord .
        '''
        for consumable in (True, False):
            with self.subTest(consumable=consumable):
                data = BASE + CLAIM + extra + ('ex:fact mc:consumable true .' if consumable else '')
                items = lifecycle(threadings=[{'id': E+'potential-event', 'record': E+'record', 'at': 5,
                    'role_bindings': {E+'role': E+'entity'},
                    'effects': [{'pattern': E+'outputPattern', 'fact': E+'outputFact'}]}])['items']
                items += [marker(E+'record', E+'claim'),
                    {'kind': 'typing_evaluation', 'id': E+'later-typing',
                     'library_scope': E+'library', 'target_scope': E+'target',
                     'state_facts': [E+'fact'], 'coverage_evaluations': [],
                     'role_bindings': {E+'role': E+'entity'}}]
                session, results = self.admit(data, items, E+'context')
                history = next(r for r in results if r['kind']=='state_lifecycle')
                typing = next(r for r in results if r['kind']=='typing_evaluation')
                self.assertEqual('qualification-unresolved', history['threadings'][0]['status'])
                self.assertEqual(E+'potential-event', history['threadings'][0]['id'])
                self.assertNotIn(E+'outputFact', history['active_facts'])
                self.assertNotIn(E+'fact', history['consumed'])
                self.assertEqual(not consumable, E+'fact' in history['active_facts'])
                self.assertEqual(None if consumable else True, typing['clauses'][0]['satisfied'])
                if consumable:
                    self.assertEqual('undetermined', typing['clauses'][0]['disposition'])
                satisfaction = session.query_ontology(subject='<'+E+'fact>',
                    predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')['triples']
                self.assertEqual(not consumable, bool(satisfaction))
                self.assertTrue(session.query_ontology(subject='<'+E+'outputFact>')['triples'])
                self.assertEqual([], session.query_ontology(subject='<'+E+'outputFact>',
                    predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')['triples'])


if __name__ == '__main__':
    unittest.main()
