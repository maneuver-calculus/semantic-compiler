"""Normal-input core production and source-required downstream distinctions."""
import copy
import importlib
import unittest

from rdflib import RDF, URIRef

from test_ontology_required_sets import C, E, M, S, bindings, computation, fixture, pattern, test_input


# Root integration tests may reuse these ordinary RDF/JSON inputs. No Core,
# derived provenance, required-set verdict or membership is authored in DATA.
CORE_DATA = '''@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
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
CORE_INPUTS = {'schema_version': 'mc-ontology-inputs/1',
               'items': [test_input(), test_input(element_kind='primitive'), computation()]}


class CoreTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('mc_ontology.cores')
        except ModuleNotFoundError:
            self.fail('Core producer is missing')

    def produce(self, g, *items):
        return self.module().produce(g, bindings(*items), context='urn:test:context', evaluation_time=1)

    def measured(self, g=None, **changes):
        c = computation()
        c.update(changes)
        return self.produce(fixture() if g is None else g, c, test_input(), test_input(element_kind='primitive'))

    def test_single_measured_record_constructs_exact_nontrivial_core(self):
        out = self.measured()
        result = out['results'][0]
        core = URIRef(result['core'])
        self.assertEqual('computed', result['status'])
        self.assertEqual('exact-measured-required-sets', result['identity_status'])
        self.assertIn((core, RDF.type, M.Core), out['derived'])
        self.assertIn((core, M['core.composes'], E.primitive), out['derived'])
        self.assertIn((E.a, M['record.aligns_to_core'], core), out['derived'])
        self.assertEqual(1, result['support'])
        self.assertIn('no-transfer-demonstrated', {q['code'] for q in result['qualifications']})

    def test_declared_composed_naming_basis_is_preserved_on_library_claim(self):
        g = fixture()
        bases = [M['core.naming_basis.structural'], M['core.naming_basis.task_indexed']]
        for basis in bases:
            g.add((E.library, C['scope.core_naming_basis'], basis))
        result = self.measured(g)['results'][0]
        self.assertEqual(sorted(map(str, bases)), result['naming_declaration']['bases'])
        self.assertEqual(str(E.library), result['naming_declaration']['scope'])
        self.assertNotIn('core-naming-basis-not-declared', {q['code'] for q in result['qualifications']})
        self.assertEqual(2, len(result['naming_declaration']['basis_proof']))

    def test_core_enablement_is_computed_separately_from_record_variation(self):
        g = fixture(('a', 'b'))
        g.add((E.a, M['record.postcondition_clause'], E.a_clause))
        g.add((E.target, M['record.precondition_clause'], E.target_clause))
        g.add((E.target_clause, S['clause.pattern'], E.a_p))
        g.add((E.a_p, S['pattern.establishes'], E.a_p))
        for scope, member in [(E.pop_a, E.a), (E.pop_target, E.target)]:
            g.add((scope, RDF.type, C.Scope))
            g.add((scope, C['scope.kind'], C['scope.kind.completeness_claim']))
            g.add((scope, C['scope.member'], member))
        ca, cab, ct = computation(suffix='a'), computation(suffix='ab'), computation(suffix='target')
        ca['population_scope'], ct['population_scope'] = str(E.pop_a), str(E.pop_target)
        target_test = test_input('target'); target_test['population_scope'] = str(E.pop_target)
        out = self.produce(g, ca, cab, ct, test_input(), test_input(element_kind='primitive'),
                           test_input('b'), test_input('b', element_kind='primitive'), target_test)
        results = {r['input_id']: r for r in out['results']}
        a, ab, target = (URIRef(results[c['id']]['core']) for c in (ca, cab, ct))
        self.assertIn((a, M['core.can_unlock'], target), out['derived'])
        self.assertNotIn((ab, M['core.can_unlock'], target), out['derived'])
        self.assertNotIn((a, M['record.can_unlock'], target), out['derived'])
        evidence = [e for e in results[ca['id']]['core_enablement'] if e['target_core'] == str(target)]
        self.assertEqual(['6.1', '6.2.2'], evidence[0]['source_clauses'])
        self.assertTrue(evidence[0]['establishing_pairs'])

    def test_estimated_singleton_is_record_relative_not_a_distinct_rdf_core(self):
        out = self.produce(fixture(), computation('estimated'))
        result = out['results'][0]
        self.assertEqual('provisional-record', result['status'])
        self.assertIsNone(result['core'])
        self.assertEqual(str(E.a), result['provisional_record'])
        self.assertEqual([], list(out['derived'].subjects(RDF.type, M.Core)))

    def test_missing_measured_test_is_unresolved_not_an_empty_computation(self):
        out = self.produce(fixture(), computation(), test_input())
        self.assertEqual('unresolved', out['results'][0]['status'])
        self.assertIsNone(out['results'][0]['core'])

    def test_computed_empty_mechanism_and_effect_have_explicit_consequences(self):
        out = self.produce(fixture(), computation(), test_input(),
                           test_input(element_kind='primitive', reached=True))
        result = out['results'][0]
        self.assertEqual('computed', result['status'])
        self.assertTrue(result['computed_components']['m'])
        self.assertTrue(result['computed_components']['Q'])
        self.assertEqual([], result['components']['m'])
        self.assertEqual([], result['components']['Q'])
        codes = {q['code'] for q in result['qualifications']}
        self.assertTrue({'empty-mechanism-no-spanning-observable', 'empty-effect-no-response-transfer',
                         'empty-effect-membership-unconstrained', 'empty-effect-library-relative'} <= codes)

    def test_all_empty_is_computed_trivial_but_never_a_named_membership(self):
        g = fixture()
        g.remove((E.a, M['record.precondition_clause'], None))
        g.remove((E.a, M['record.composes_primitive'], None))
        out = self.produce(g, computation())
        self.assertEqual('trivial', out['results'][0]['status'])
        self.assertIsNone(out['results'][0]['core'])
        self.assertEqual([], list(out['derived'].triples((None, M['record.aligns_to_core'], None))))

    def test_core_identity_depends_on_triple_not_population_or_computation_id(self):
        a = self.measured()['results'][0]['core']
        b = self.measured(id=str(E.other_computation), library_revision='test-library/2')['results'][0]['core']
        self.assertEqual(a, b)

    def test_measured_incidental_primitive_does_not_satisfy_another_core(self):
        g = fixture(('a', 'b'))
        # Separate computed populations preserve the same candidate primitive,
        # but measurement says only a structurally needs it.
        for scope, record in [(E.pop_a, E.a), (E.pop_b, E.b)]:
            g.add((scope, RDF.type, C.Scope))
            g.add((scope, C['scope.kind'], C['scope.kind.completeness_claim']))
            g.add((scope, C['scope.member'], record))
        ca, cb = computation(suffix='a'), computation(suffix='b')
        ca['population_scope'], cb['population_scope'] = str(E.pop_a), str(E.pop_b)
        out = self.produce(g, ca, cb, test_input(), test_input(element_kind='primitive'),
                           test_input('b'), test_input('b', element_kind='primitive', reached=True))
        cores = {r['input_id']: URIRef(r['core']) for r in out['results']}
        self.assertNotIn((E.b, M['record.aligns_to_core'], cores[ca['id']]), out['derived'])
        self.assertIn((E.a, M['record.aligns_to_core'], cores[cb['id']]), out['derived'])
        self.assertIn((cores[cb['id']], M['core.subsumes'], cores[ca['id']]), out['derived'])

    def test_ambiguous_bound_withholds_only_affected_computation(self):
        g = fixture(('a', 'b'))
        g.remove((None, S['order.dominates'], None))
        g.set((E.a_p, S['pattern.required_value'], E.high_a))
        g.set((E.b_p, S['pattern.required_value'], E.high_b))
        for high in [E.high_a, E.high_b]:
            for low in [E.low_a, E.low_b]:
                g.add((high, S['order.dominates'], low))
        out = self.produce(g, computation('estimated'))
        self.assertEqual('unresolved', out['results'][0]['status'])
        self.assertIn('common-bound-ambiguous', {q['code'] for q in out['qualifications']})

    def test_stability_empty_subset_is_qualified_without_invented_scalar(self):
        result = self.measured()['results'][0]
        self.assertIsNone(result['stability'])
        self.assertEqual({'numerator': 1, 'denominator': 1}, result['nonempty_subset_stability'])
        self.assertIn('stability-empty-subset-unresolved', {q['code'] for q in result['qualifications']})

    def test_estimated_subsets_recompute_original_candidates(self):
        g = fixture(('a', 'b', 'c'))
        for record in ('a', 'b', 'c'):
            primitive = E[record + '_extra']
            g.add((primitive, RDF.type, M.Primitive))
            g.add((E[record], M['record.composes_primitive'], primitive))
        result = self.produce(g, computation('estimated'))['results'][0]
        # Three pairs and the full population retain the shared mechanism;
        # each singleton recomputes an additional private primitive.
        self.assertEqual({'numerator': 4, 'denominator': 7}, result['nonempty_subset_stability'])
        self.assertIsNone(result['stability'])

    def test_library_relative_required_effects_do_not_depend_on_request_order(self):
        g = fixture()
        y, wanted = pattern(g, 'yield'), pattern(g, 'required')
        g.add((E.a, M['record.postcondition_clause'], E.post))
        g.add((E.post, S['clause.pattern'], y))
        g.add((E.target, M['record.precondition_clause'], E.pre))
        g.add((E.pre, S['clause.pattern'], wanted))
        g.add((y, S['pattern.establishes'], wanted))
        g.add((E.empty_library, RDF.type, C.Scope))
        g.add((E.empty_library, C['scope.kind'], C['scope.kind.completeness_claim']))
        g.add((E.empty_library, C['scope.member'], E.no_continuation))
        g.add((E.no_continuation, RDF.type, M.Record))
        terminal, continuing = computation(suffix='terminal'), computation(suffix='continuing')
        terminal['library_scope'] = str(E.empty_library)
        for first, second in [(terminal, continuing), (continuing, terminal)]:
            with self.subTest(first=first['id']):
                out = self.produce(g, first, second, test_input(), test_input(element_kind='primitive'))
                self.assertEqual([1, 1], [r['support'] for r in out['results']])
                distinct = {r['core'] for r in out['results']}
                self.assertEqual(2, len(distinct))


if __name__ == '__main__':
    unittest.main()
