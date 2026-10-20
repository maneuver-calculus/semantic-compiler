"""Required evidence produces cores through immutable WorldSession admission."""
import copy
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession


PREFIX = 'urn:required-set:test:'
M = 'https://maneuvercalculus.org/ontology/maneuver/'
DATA = '''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
@prefix ex: <urn:required-set:test:> .
ex:access a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originNeither ; mc:admitsValue ex:admin, ex:user, ex:guest .
ex:admin a mc:StateValue ; mc:assertedDominates ex:user . ex:user a mc:StateValue ; mc:assertedDominates ex:guest . ex:guest a mc:StateValue .
ex:actor a mc:Role . ex:primitive a mc:Primitive .
ex:a_p a mc:ConditionPattern ; mc:patternVariable ex:access ; mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:admin .
ex:a_clause a mc:Clause ; mc:clausePattern ex:a_p ; mc:hasProvenanceKind mc:Asserted .
ex:a a mc:ManeuverRecord ; mc:hasPreconditionClause ex:a_clause ; mc:composesPrimitive ex:primitive ; mc:hasProvenanceKind mc:Asserted .
ex:target a mc:ManeuverRecord ; mc:hasProvenanceKind mc:Asserted .
ex:population a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
ex:library a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:target .'''


def measured(record='a', primitive=False, reached=False):
    kind = 'primitive' if primitive else 'precondition'
    return {'kind': 'perturbation_test', 'id': PREFIX + 'test_' + record + '_' + kind,
            'record': PREFIX + record, 'element_kind': kind,
            'element': PREFIX + ('primitive' if primitive else record + '_clause'),
            'alteration': {'mode': 'removed', 'replacement': None},
            'observation': {'postcondition_reached': reached, 'criterion': 'Required effect observation'},
            'population_scope': PREFIX + 'population'}


def computation(mode='measured', name='computation', population='population'):
    return {'kind': 'core_computation', 'id': PREFIX + name, 'mode': mode,
            'population_scope': PREFIX + population, 'library_scope': PREFIX + 'library',
            'library_revision': 'native-core-library/1'}


def second_record():
    return '''ex:b_p a mc:ConditionPattern ; mc:patternVariable ex:access ; mc:patternRole ex:actor ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:admin .
    ex:b_clause a mc:Clause ; mc:clausePattern ex:b_p ; mc:hasProvenanceKind mc:Asserted .
    ex:b a mc:ManeuverRecord ; mc:hasPreconditionClause ex:b_clause ; mc:composesPrimitive ex:primitive ; mc:hasProvenanceKind mc:Asserted .
    ex:population mc:includesMember ex:b .'''


class MaintainedCoreProducerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.session = WorldSession(directory.name, ScriptedExtractor({}))

    def admit(self, data=DATA, items=None):
        return self.session.admit_ontology(data, source_id='core-native-source',
            context='urn:core-native:context', evaluation_time=10,
            inputs={'schema_version': 'mc-ontology-inputs/1', 'items': items or [
                measured(), measured(primitive=True), computation()]})

    def computations(self):
        return [x for x in self.session.query_ontology()['contexts'][0]['computations']
                if x['kind'] == 'core_computation']

    def test_measured_core_is_produced_persisted_queryable_and_replayed(self):
        snapshot = self.admit()
        result = self.computations()[0]
        self.assertEqual('computed', result['status'])
        self.assertEqual('exact-measured-required-sets', result['identity_status'])
        query = self.session.query_ontology(subject='<' + PREFIX + 'a>',
            predicate='<' + M + 'record.aligns_to_core>')
        self.assertEqual([['<' + PREFIX + 'a>', '<' + M + 'record.aligns_to_core>', '<' + result['core'] + '>']],
                         [row['triple'] for row in query['triples']])
        self.assertTrue(all(row['kind'] == 'derived' for row in query['triples']))
        self.assertEqual(snapshot['world']['ontology'], History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_core_enablement_preserves_naming_scope_and_excludes_record_variation(self):
        data = DATA + second_record() + '''
        ex:a mc:hasPostconditionClause ex:a_clause .
        ex:target mc:hasPreconditionClause ex:target_clause .
        ex:target_clause a mc:Clause ; mc:clausePattern ex:a_p ; mc:hasProvenanceKind mc:Asserted .
        ex:pop_a a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
        ex:pop_target a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:target .
        ex:library mc:coreNamingBasis mc:structuralBasis, mc:taskIndexedBasis .'''
        target_test = measured('target'); target_test['population_scope'] = PREFIX+'pop_target'
        snapshot = self.admit(data, [measured(), measured(primitive=True), measured('b'), measured('b', primitive=True),
            target_test, computation(name='ca', population='pop_a'), computation(name='cab'),
            computation(name='ct', population='pop_target')])
        results = {r['input_id']: r for r in self.computations()}
        a, ab, target = (results[PREFIX+k] for k in ('ca', 'cab', 'ct'))
        self.assertEqual([M+'core.naming_basis.structural', M+'core.naming_basis.task_indexed'], a['naming_declaration']['bases'])
        self.assertNotIn('core-naming-basis-not-declared', {q['code'] for q in a['qualifications']})
        core_edges = self.session.query_ontology(predicate='<'+M+'core.can_unlock>')['triples']
        triples = [row['triple'] for row in core_edges]
        self.assertIn(['<'+a['core']+'>', '<'+M+'core.can_unlock>', '<'+target['core']+'>'], triples)
        self.assertNotIn(['<'+ab['core']+'>', '<'+M+'core.can_unlock>', '<'+target['core']+'>'], triples)
        self.assertTrue(all(row['kind'] == 'derived' for row in core_edges))
        record_edges = self.session.query_ontology(subject='<'+PREFIX+'a>',
            predicate='<'+M+'record.can_unlock>', object='<'+PREFIX+'target>')['triples']
        self.assertEqual(1, len(record_edges))
        self.assertTrue(a['core_enablement'])
        self.assertEqual(snapshot['world']['ontology'], History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_incidental_primitive_remains_incidental_through_source_rule_stages(self):
        self.admit(items=[measured(), measured(primitive=True, reached=True), computation()])
        result = self.computations()[0]
        self.assertEqual([], result['components']['m'])
        self.assertTrue(result['computed_components']['m'])
        query = self.session.query_ontology(predicate='<' + M + 'core.element_tiering.tier>')
        self.assertIn('<' + M + 'core.element_tier.incidental>', [r['triple'][2] for r in query['triples']])
        codes = {q['code'] for q in result['qualifications']}
        self.assertTrue({'empty-mechanism-no-spanning-observable', 'empty-effect-no-response-transfer'} <= codes)

    def test_measured_duplicate_records_reconcile_without_duplicate_support(self):
        self.admit(DATA + second_record(), [measured(), measured(primitive=True),
            measured('b'), measured('b', primitive=True), computation()])
        result = self.computations()[0]
        self.assertEqual(1, result['support'])
        self.assertEqual(2, result['counted_record_count'])
        query = self.session.query_ontology(subject='<' + PREFIX + 'b>',
            predicate='<' + M + 'record.canonical_representative>')
        self.assertEqual(['<' + PREFIX + 'a>'], [r['triple'][2] for r in query['triples']])

    def test_estimated_singleton_is_not_reported_as_a_distinct_core(self):
        self.admit(items=[computation('estimated')])
        result = self.computations()[0]
        self.assertEqual('provisional-record', result['status'])
        self.assertIsNone(result['core'])
        self.assertEqual([], self.session.query_ontology(predicate='<' + M + 'record.aligns_to_core>')['triples'])

    def test_explicit_empty_library_computes_empty_required_effect_and_replays(self):
        data = DATA.replace('mc:includesMember ex:target .', '.')
        data += '\nex:a mc:hasPostconditionClause ex:a_clause .'
        snapshot = self.admit(data, [measured(), measured(primitive=True), computation(),
            {'kind': 'scope_enumeration', 'id': PREFIX + 'empty_library',
             'scope': PREFIX + 'library', 'members': []}])
        result = self.computations()[0]
        self.assertEqual('computed', result['status'])
        self.assertTrue(result['computed_components']['Q'])
        self.assertEqual([], result['triple']['Q'])
        self.assertTrue(result['required_sets'][0]['carried_elements']['Q'])
        self.assertIn('empty-effect-no-response-transfer', {q['code'] for q in result['qualifications']})
        self.assertEqual(snapshot['world']['ontology'], History(self.session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_missing_library_members_is_not_an_explicit_empty_declaration(self):
        with self.assertRaisesRegex(ValueError, 'explicit empty enumeration'):
            self.admit(DATA.replace('mc:includesMember ex:target .', '.'))

    def test_measured_negative_recomputes_estimate_without_authored_core(self):
        self.admit(DATA + second_record(), [computation('estimated'), measured(primitive=True, reached=True)])
        result = self.computations()[0]
        self.assertEqual('computed', result['status'])
        self.assertEqual([], result['components']['m'])
        self.assertIn('measured-precedence-recomputed', {q['code'] for q in result['qualifications']})

    def test_hierarchy_and_membership_use_required_not_carried_primitive(self):
        data = DATA + second_record() + '''
        ex:pop_a a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:a .
        ex:pop_b a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:b .'''
        self.admit(data, [measured(), measured(primitive=True), measured('b'), measured('b', primitive=True, reached=True),
                         computation(name='ca', population='pop_a'), computation(name='cb', population='pop_b')])
        results = {x['input_id']: x for x in self.computations()}
        a, b = results[PREFIX + 'ca']['core'], results[PREFIX + 'cb']['core']
        query = self.session.query_ontology(subject='<' + b + '>', predicate='<' + M + 'core.subsumes>', object='<' + a + '>')
        self.assertEqual(1, len(query['triples']))
        query = self.session.query_ontology(subject='<' + PREFIX + 'b>', predicate='<' + M + 'record.aligns_to_core>', object='<' + a + '>')
        self.assertEqual([], query['triples'])

    def test_incomplete_measured_receipt_is_rejected_without_partial_commit(self):
        bad = measured()
        del bad['observation']['criterion']
        with self.assertRaises(ValueError):
            self.admit(items=[bad, computation()])
        self.assertEqual([], History(self.session.path).events)


if __name__ == '__main__':
    unittest.main()
