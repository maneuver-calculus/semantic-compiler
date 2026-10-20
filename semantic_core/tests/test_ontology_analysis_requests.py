"""Explicit population support and continuation-deletion tests from §4.4."""
import importlib
import unittest

from rdflib import Graph, Literal, Namespace, RDF, XSD


C = Namespace('https://maneuvercalculus.org/ontology/context/')
M = Namespace('https://maneuvercalculus.org/ontology/maneuver/')
S = Namespace('https://maneuvercalculus.org/ontology/state/')
EX = Namespace('urn:analysis:test:')

# A source-admissible baseline fixture. The packaged establishes rule requires
# distinct post/pre pattern identities, even when their semantic content agrees.
REQUIRED_YIELDS_DATA = '''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
@prefix ex: <urn:required-yields:test:> .
ex:variable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ; mc:originDeclaration mc:originDefender .
ex:value a mc:StateValue . ex:role a mc:Role .
ex:yielded a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:value .
ex:required a mc:ConditionPattern ; mc:patternVariable ex:variable ; mc:patternRole ex:role ; mc:patternOperator mc:opEquals ; mc:requiredValue ex:value .
ex:post a mc:Clause ; mc:clausePattern ex:yielded ; mc:hasProvenanceKind mc:Asserted .
ex:pre a mc:Clause ; mc:clausePattern ex:required ; mc:hasProvenanceKind mc:Asserted .
ex:source a mc:ManeuverRecord ; mc:hasPostconditionClause ex:post ; mc:hasProvenanceKind mc:Asserted .
ex:target a mc:ManeuverRecord ; mc:hasPreconditionClause ex:pre ; mc:hasProvenanceKind mc:Asserted .
ex:scope a mc:Scope ; mc:scopeKind mc:completenessClaimKind ; mc:includesMember ex:target .'''
REQUIRED_YIELDS_REQUEST = {
    'operation': 'required_yields', 'record': 'urn:required-yields:test:source',
    'library_scope': 'urn:required-yields:test:scope',
}


class AnalysisRequestTests(unittest.TestCase):
    def run_analysis(self, graph, request):
        try:
            module = importlib.import_module('mc_ontology.analysis_requests')
        except ModuleNotFoundError:
            self.fail('Explicit ontology analysis requests are not implemented')
        return module.run_analysis(graph, request)

    def scope(self, members):
        g = Graph()
        g.add((EX.scope, RDF.type, C.Scope))
        g.add((EX.scope, C['scope.kind'], C['scope.kind.completeness_claim']))
        for record in members:
            g.add((EX.scope, C['scope.member'], record))
            g.add((record, RDF.type, M.Record))
        return g

    def support_request(self):
        return {'operation': 'core_support', 'core': str(EX.core), 'population_scope': str(EX.scope)}

    def yields_request(self):
        return {'operation': 'required_yields', 'record': str(EX.record), 'library_scope': str(EX.scope)}

    def clause(self, g, record, clause, pattern, direction):
        g.add((record, RDF.type, M.Record))
        g.add((record, M['record.' + direction + '_clause'], clause))
        g.add((clause, RDF.type, S['clause.Clause']))
        g.add((clause, S['clause.pattern'], pattern))
        g.add((pattern, RDF.type, S.ConditionPattern))

    def yields_graph(self):
        g = self.scope([EX.target, EX.other_target])
        self.clause(g, EX.record, EX.yc1, EX.y1, 'postcondition')
        self.clause(g, EX.record, EX.yc2, EX.y2, 'postcondition')
        self.clause(g, EX.target, EX.rc1, EX.r1, 'precondition')
        self.clause(g, EX.other_target, EX.rc2, EX.r2, 'precondition')
        g.add((EX.y1, S['pattern.establishes'], EX.r1))
        g.add((EX.y2, S['pattern.establishes'], EX.r2))
        return g

    def test_support_counts_only_explicit_population_members(self):
        g = self.scope([EX.a, EX.b, EX.c])
        g.add((EX.core, RDF.type, M.Core))
        for record in [EX.a, EX.b, EX.outside]:
            g.add((record, RDF.type, M.Record))
            g.add((record, M['record.aligns_to_core'], EX.core))
        before = set(g)
        request = self.support_request()
        output = self.run_analysis(g, request)
        self.assertEqual(2, output['result']['support'])
        self.assertEqual([str(EX.a), str(EX.b)], output['result']['counted_records'])
        self.assertIn((EX.core, M['core.support'], Literal(2, datatype=XSD.integer)), output['derived'])
        self.assertEqual(request, output['result']['request'])
        self.assertEqual(before, set(g))
        self.assertIn('4.4.5.4', output['source_clauses'])

    def test_support_one_reports_no_demonstrated_transfer_without_discounting_core(self):
        g = self.scope([EX.a, EX.b])
        g.add((EX.core, RDF.type, M.Core))
        g.add((EX.a, M['record.aligns_to_core'], EX.core))
        output = self.run_analysis(g, self.support_request())
        self.assertEqual(1, output['result']['support'])
        self.assertTrue(any(x['code'] == 'no-transfer-demonstrated' for x in output['result']['qualifications']))
        self.assertEqual(1, len(output['derived']))

    def test_support_counts_reconciled_maneuvers_and_preserves_authored_members(self):
        g = self.scope([EX.a, EX.b])
        g.add((EX.core, RDF.type, M.Core))
        for record in [EX.a, EX.b]:
            g.add((record, M['record.aligns_to_core'], EX.core))
            g.add((record, M['record.canonical_representative'], EX.a))
        output = self.run_analysis(g, self.support_request())
        result = output['result']
        self.assertEqual(1, result['support'])
        self.assertEqual(2, result['counted_record_count'])
        self.assertEqual([str(EX.a), str(EX.b)], result['counted_records'])
        self.assertEqual([str(EX.a)], result['canonical_counted_maneuvers'])
        self.assertEqual({str(EX.a): str(EX.a), str(EX.b): str(EX.a)}, result['record_canonical_mapping'])
        self.assertIn([EX.b.n3(), M['record.canonical_representative'].n3(), EX.a.n3()], result['proof_triples'])
        self.assertTrue(any(x['code'] == 'no-transfer-demonstrated' for x in result['qualifications']))

    def test_support_rejects_ambiguous_canonical_identity(self):
        g = self.scope([EX.a])
        g.add((EX.core, RDF.type, M.Core))
        g.add((EX.a, M['record.aligns_to_core'], EX.core))
        g.add((EX.a, M['record.canonical_representative'], EX.a))
        g.add((EX.a, M['record.canonical_representative'], EX.b))
        with self.assertRaisesRegex(ValueError, 'canonical'):
            self.run_analysis(g, self.support_request())

    def test_explicit_population_can_have_zero_support(self):
        g = self.scope([EX.a])
        g.add((EX.core, RDF.type, M.Core))
        output = self.run_analysis(g, self.support_request())
        self.assertEqual(0, output['result']['support'])
        self.assertEqual([], output['result']['counted_records'])

    def test_unclaimed_or_empty_or_untyped_populations_are_rejected(self):
        for defect in ['claim', 'empty', 'record-type', 'scope-type', 'comprehension']:
            with self.subTest(defect=defect):
                g = self.scope([EX.a])
                g.add((EX.core, RDF.type, M.Core))
                if defect == 'claim':
                    g.remove((EX.scope, C['scope.kind'], None))
                elif defect == 'empty':
                    g.remove((EX.scope, C['scope.member'], None))
                elif defect == 'record-type':
                    g.remove((EX.a, RDF.type, M.Record))
                elif defect == 'scope-type':
                    g.remove((EX.scope, RDF.type, C.Scope))
                else:
                    g.add((EX.scope, C['scope.membership_comprehension'], Literal('all records')))
                with self.assertRaises(ValueError):
                    self.run_analysis(g, self.support_request())

    def test_required_yields_include_each_lost_continuation_and_exact_proof(self):
        g = self.yields_graph()
        before = set(g)
        output = self.run_analysis(g, self.yields_request())
        rows = {r['pattern']: r for r in output['result']['patterns']}
        self.assertTrue(rows[str(EX.y1)]['required'])
        self.assertEqual([str(EX.target)], rows[str(EX.y1)]['lost_continuations'])
        self.assertEqual([str(EX.other_target)], rows[str(EX.y2)]['lost_continuations'])
        proof = output['result']['proof_triples']
        self.assertIn([EX.y1.n3(), S['pattern.establishes'].n3(), EX.r1.n3()], proof)
        self.assertIn([EX.scope.n3(), C['scope.member'].n3(), EX.target.n3()], proof)
        self.assertEqual(before, set(g))
        self.assertEqual(0, len(output['derived']), 'No unregistered record-required-yield predicate may be invented')

    def test_alternative_yield_means_removing_either_does_not_lose_target(self):
        g = self.yields_graph()
        g.add((EX.y2, S['pattern.establishes'], EX.r1))
        output = self.run_analysis(g, self.yields_request())
        rows = {r['pattern']: r for r in output['result']['patterns']}
        self.assertFalse(rows[str(EX.y1)]['required'])
        self.assertEqual([], rows[str(EX.y1)]['lost_continuations'])
        self.assertTrue(rows[str(EX.y2)]['required'])
        self.assertEqual([str(EX.other_target)], rows[str(EX.y2)]['lost_continuations'])

    def test_duplicate_clause_does_not_survive_removal_of_the_same_yielded_pattern(self):
        g = self.yields_graph()
        self.clause(g, EX.record, EX.duplicate, EX.y1, 'postcondition')
        output = self.run_analysis(g, self.yields_request())
        rows = {r['pattern']: r for r in output['result']['patterns']}
        self.assertEqual(2, len(rows))
        self.assertEqual([str(EX.target)], rows[str(EX.y1)]['lost_continuations'])

    def test_continuations_outside_library_do_not_make_yield_required(self):
        g = self.yields_graph()
        g.remove((EX.scope, C['scope.member'], EX.target))
        output = self.run_analysis(g, self.yields_request())
        rows = {r['pattern']: r for r in output['result']['patterns']}
        self.assertFalse(rows[str(EX.y1)]['required'])
        self.assertEqual([str(EX.other_target)], output['result']['unlocked_continuations'])

    def test_self_continuation_is_legal(self):
        g = self.scope([EX.record])
        self.clause(g, EX.record, EX.yc, EX.yielded, 'postcondition')
        self.clause(g, EX.record, EX.rc, EX.required, 'precondition')
        g.add((EX.yielded, S['pattern.establishes'], EX.required))
        output = self.run_analysis(g, self.yields_request())
        self.assertEqual([str(EX.record)], output['result']['patterns'][0]['lost_continuations'])

    def test_empty_required_effects_are_qualified_as_library_relative(self):
        g = self.scope([EX.target])
        g.add((EX.record, RDF.type, M.Record))
        output = self.run_analysis(g, self.yields_request())
        self.assertEqual([], output['result']['patterns'])
        self.assertEqual([], output['result']['required_patterns'])
        self.assertTrue(any(x['code'] == 'empty-required-yields-library-relative'
                            for x in output['result']['qualifications']))

    def test_missing_or_ambiguous_clause_pattern_does_not_become_an_empty_effect(self):
        for extra in [False, True]:
            with self.subTest(extra=extra):
                g = self.yields_graph()
                if extra:
                    g.add((EX.yc1, S['clause.pattern'], EX.y2))
                else:
                    g.remove((EX.yc1, S['clause.pattern'], None))
                with self.assertRaises(ValueError):
                    self.run_analysis(g, self.yields_request())

    def test_explicit_request_keys_and_subject_type_are_enforced(self):
        g = self.scope([EX.a])
        cases = [self.support_request(), {'operation': 'unknown'},
                 {'operation': 'core_support', 'core': 'relative', 'population_scope': str(EX.scope)}]
        for request in cases:
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.run_analysis(g, request)

    def test_required_yields_runs_from_native_assertions_with_source_prerequisites(self):
        from mc_ontology import compile_records, locked_profile

        event = {
            'id': 'required-yields-native', 'kind': 'record', 'record_time': 1,
            'payload': {'id': 'source', 'source': 'test', 'ontology': {
                'format': 'turtle', 'data': REQUIRED_YIELDS_DATA,
                'context': 'urn:required-yields:context',
                'requests': [REQUIRED_YIELDS_REQUEST],
            }},
        }
        compiled = compile_records([event], evaluation_time=1, profile=locked_profile())
        analysis = compiled['contexts'][0]['analyses'][0]
        self.assertEqual(REQUIRED_YIELDS_REQUEST, analysis['request'])
        self.assertEqual(['urn:required-yields:test:yielded'], analysis['result']['required_patterns'])
        self.assertEqual(['urn:required-yields:test:target'],
                         analysis['result']['patterns'][0]['lost_continuations'])
        self.assertEqual(['required-yields-native'], analysis['source_events'])
        self.assertIn(['<urn:required-yields:test:yielded>',
                       S['pattern.establishes'].n3(), '<urn:required-yields:test:required>'],
                      analysis['result']['proof_triples'])


if __name__ == '__main__':
    unittest.main()
