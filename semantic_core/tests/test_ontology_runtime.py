"""Compiler behavior grounded in the locked MC baseline and alpha.2 sources."""
import unittest


class OntologyRuntimeTests(unittest.TestCase):
    def compile(self, data, *, context='urn:world:actual', more=()):
        from mc_ontology import compile_records, locked_profile
        event = {'id': 'event-1', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'source-1', 'source': 'authored-test',
                             'ontology': {'data': data, 'format': 'turtle', 'context': context}}}
        return compile_records([event, *more], evaluation_time=1, profile=locked_profile())

    def test_source_graph_is_reachable_and_qualified(self):
        result = self.compile('<urn:alice> a <https://maneuvercalculus.org/ontology/world/Entity> .')
        self.assertTrue(result['validation']['conforms'])
        self.assertIn(['<urn:alice>', '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',
                       '<https://maneuvercalculus.org/ontology/world/Entity>'], result['contexts'][0]['asserted'])
        self.assertTrue(result['limits'])
        self.assertTrue(result['contexts'][0]['receipts'])

    def test_derived_verdict_cannot_be_authored(self):
        # MC-SPEC §2.3 and r-c3-1: satisfaction is computed, never asserted.
        with self.assertRaisesRegex(ValueError, 'derived'):
            self.compile('<urn:fact> <https://maneuvercalculus.org/ontology/core#satisfies> <urn:pattern> .')

    def test_final_baseline_clause_cardinality_is_retained(self):
        # Final foundation ClausePatternCardinalityShape, absent from alpha rc2.
        with self.assertRaisesRegex(ValueError, 'validation|conform'):
            self.compile('<urn:clause> a <https://maneuvercalculus.org/ontology/core#Clause> .')

    def test_same_blank_labels_do_not_merge_sources(self):
        more = [{'id': 'event-2', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'source-2', 'source': 'authored-test', 'ontology': {
                     'data': '_:x <urn:domain:value> "second" .', 'format': 'turtle', 'context': 'urn:world:actual'}}}]
        result = self.compile('_:x <urn:domain:value> "first" .', more=more)
        rows = result['contexts'][0]['asserted']
        self.assertEqual(2, len({r[0] for r in rows if r[1] == '<urn:domain:value>'}))

    def test_replay_is_deterministic_and_contexts_remain_separate(self):
        more = [{'id': 'event-2', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'source-2', 'source': 'authored-test', 'ontology': {
                     'data': '<urn:alice> <urn:domain:value> "lab" .', 'format': 'turtle', 'context': 'urn:world:lab'}}}]
        first = self.compile('<urn:alice> <urn:domain:value> "actual" .', more=more)
        second = self.compile('<urn:alice> <urn:domain:value> "actual" .', more=more)
        self.assertEqual(first, second)
        self.assertEqual(2, len(first['contexts']))
        self.assertNotIn('"lab"', str(first['contexts'][0]['asserted']))

    def test_tampered_profile_is_rejected(self):
        from mc_ontology import compile_records, locked_profile
        profile = dict(locked_profile(), digest='0' * 64)
        with self.assertRaisesRegex(ValueError, 'profile|lock'):
            compile_records([], evaluation_time=1, profile=profile)

    def test_owl_disjoint_classes_are_rejected(self):
        # Locked formal axioms: Tool disjointWith Objective. Neither assertion
        # alone violates SHACL; the OWL inconsistency must affect admission.
        with self.assertRaisesRegex(ValueError, 'validation|inconsisten'):
            self.compile('''<urn:confused> a
                <https://maneuvercalculus.org/ontology/world/Tool>,
                <https://maneuvercalculus.org/ontology/maneuver/Objective> .''')

    def test_embedded_context_cannot_bypass_frame_isolation(self):
        with self.assertRaisesRegex(ValueError, 'context'):
            self.compile('''<urn:fact>
                <https://maneuvercalculus.org/ontology/state/fact.context> <urn:world:lab> .''')

    def test_source_schema_cannot_author_a_false_derived_verdict(self):
        from mc_world.tests.test_ontology_integration import SATISFACTION_DATA
        attack = SATISFACTION_DATA + '''
            <urn:evil:satisfies> <http://www.w3.org/2002/07/owl#equivalentProperty>
                <https://maneuvercalculus.org/ontology/state/condition.satisfies> .
            <urn:integration:fact> <urn:evil:satisfies> <urn:integration:different> .'''
        with self.assertRaisesRegex(ValueError, 'schema|locked'):
            self.compile(attack)

    def test_source_identity_cannot_redefine_a_core_symbol_indirectly(self):
        with self.assertRaisesRegex(ValueError, 'identity|locked'):
            self.compile('''<urn:alias> <http://www.w3.org/2002/07/owl#sameAs>
                <https://maneuvercalculus.org/ontology/world/Entity> .
                <urn:alias> <urn:custom:label> "changed" .''')

    def test_invalid_boolean_is_not_silently_rewritten_as_false(self):
        with self.assertRaisesRegex(ValueError, 'literal|datatype'):
            self.compile('''<urn:value>
                <https://maneuvercalculus.org/ontology/state/value.degrades_telemetry>
                "NOT_A_BOOLEAN"^^<http://www.w3.org/2001/XMLSchema#boolean> .''')

    def test_undefined_core_name_is_rejected_but_domain_data_is_allowed(self):
        with self.assertRaisesRegex(ValueError, 'unknown|unregistered'):
            self.compile('<urn:x> <https://maneuvercalculus.org/ontology/state/inventedVerdict> true .')
        self.compile('<urn:x> <urn:domain:custom> true .')


if __name__ == '__main__':
    unittest.main()
