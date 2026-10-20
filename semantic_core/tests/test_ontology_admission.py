"""Ordinary-input schema isolation, including review F1's exact alias probe."""
import importlib
import unittest

from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import Graph, Literal, Namespace, RDF

from mc_world.tests.test_ontology_integration import SATISFACTION_DATA


ALIAS_INJECTION = '''
<urn:probe:subproperty> <http://www.w3.org/2002/07/owl#sameAs>
  <http://www.w3.org/2000/01/rdf-schema#subPropertyOf> .
<urn:probe:fake_satisfies> <urn:probe:subproperty>
  <https://maneuvercalculus.org/ontology/state/condition.satisfies> .
<urn:integration:fact> <urn:probe:fake_satisfies> <urn:integration:different> .
'''

ALPHA_PREFIXES = '''
@prefix x: <urn:alpha-contract:> .
@prefix s: <https://maneuvercalculus.org/ontology/state/> .
@prefix w: <https://maneuvercalculus.org/ontology/world/> .
@prefix c: <https://maneuvercalculus.org/ontology/context/> .
@prefix e: <https://maneuvercalculus.org/ontology/evidence/> .
@prefix p: <https://maneuvercalculus.org/ontology/provenance/> .
@prefix ev: <https://maneuvercalculus.org/ontology/evaluation/> .
@prefix pr: <https://maneuvercalculus.org/ontology/projection/> .
@prefix ext: <https://maneuvercalculus.org/ontology/extension/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
'''

# New compiler acceptance fixture, not a repair of the preserved alpha.2
# examples. All nodes here are admissible source declarations or evidence.
ALPHA_DATA = ALPHA_PREFIXES + '''
x:world a c:World ; c:world.kind c:world.kind.actual .
x:clock a c:EvaluationContext ; c:evaluation.time "2026-10-12T08:00:00Z"^^xsd:dateTime .
x:ctx a c:StateContext ; c:state.world x:world ; c:state.evaluation_context x:clock ;
    c:state.knowledge_cutoff "2026-10-12T09:00:00Z"^^xsd:dateTime .
x:alice a w:Entity . x:bob a w:Entity . x:source a w:Entity .
x:r1 a s:Role . x:r2 a s:Role . x:value a s:Value .
x:a a s:coordinate.Argument ; s:coordinate.argument.position 0 .
x:b a s:coordinate.Argument ; s:coordinate.argument.position 0 .
x:coordinate a s:CoordinateDefinition ; s:coordinate.argument x:a, x:b .
x:fb1 a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.entity x:alice .
x:fb2 a s:coordinate.ArgumentBinding ; s:binding.argument x:b ; s:binding.entity x:bob .
x:pb1 a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.role x:r1 .
x:pb2 a s:coordinate.ArgumentBinding ; s:binding.argument x:b ; s:binding.role x:r2 .
x:fact a s:CoordinateFact ; s:fact.coordinate x:coordinate ; s:fact.binding x:fb1, x:fb2 ;
    s:fact.value x:value ; s:fact.context x:ctx .
x:pattern a s:CoordinatePattern ; s:pattern.coordinate x:coordinate ;
    s:pattern.binding x:pb1, x:pb2 ; s:pattern.operator s:operator.equals ;
    s:pattern.required_value x:value .
x:roleBinding a s:RoleBinding ; s:role_binding.role x:r1 ; s:role_binding.entity x:alice .
x:evidence a e:Item ; e:item.source x:source ; e:item.locator "entry 17" ;
    e:item.observed_at "2026-10-12T07:59:00Z"^^xsd:dateTime .
x:refuter a e:Item . x:warrant a e:Warrant .
x:claim a e:Claim ; e:claim.proposition x:fact ; e:claim.context x:ctx ;
    e:claim.basis e:claim.basis.reported ; p:kind p:kind.asserted ;
    e:claim.supported_by x:evidence ; e:claim.refuted_by x:refuter ; e:claim.warrant x:warrant .
x:result a ev:Result ; ev:result.subject x:claim ; ev:result.context x:ctx ;
    ev:result.status ev:status.conflicting ; ev:result.verdict x:effect_not_observed ;
    ev:result.evidence x:evidence ; ev:result.unresolved x:dependency .
x:effect_not_observed a x:DomainVerdict .
x:view a pr:StateView ; pr:state_view.context x:ctx ;
    pr:state_view.coordinate x:coordinate ; pr:state_view.entity x:alice ;
    pr:named.name "Selected state" ; pr:named.rule "select declared coordinates" ;
    pr:named.collapses_states "declares-none" .
x:requirement a ext:operation.Requirement ; ext:requirement.condition x:pattern ;
    ext:requirement.mandatory true ; ext:requirement.acceptance_warrant x:warrant .
x:scenario a ext:capability.ScenarioContract ; ext:contract.context x:ctx ;
    ext:contract.requirement x:requirement ; ext:contract.revision "17" .
x:mapping a ext:integration.MappingContract ; ext:mapping.source x:source ;
    ext:mapping.target x:scenario ; ext:mapping.kind ext:integration.mapping_kind.partial .
x:deployment a ext:operation.Deployment ; ext:deployment.capability x:scenario ;
    ext:deployment.context x:ctx ; ext:deployment.revision "17" .
x:plan a ext:operation.Plan ; ext:plan.context x:ctx ; ext:plan.step x:scenario .
x:mission a ext:operation.MissionRun ; ext:mission.plan x:plan ; ext:mission.context x:ctx ;
    ext:mission.status "completed" ; ext:mission.result x:result .
'''
for _window_status in ['complete', 'partial', 'failed', 'not_collected', 'pending']:
    ALPHA_DATA += f'''
    x:window_{_window_status} a e:ObservationWindow ; e:window.target x:claim ;
        e:window.context x:ctx ; e:window.status e:window.status.{_window_status} ;
        e:window.starts_at "2026-10-12T07:00:00Z"^^xsd:dateTime ;
        e:window.ends_at "2026-10-12T08:00:00Z"^^xsd:dateTime .
    '''


class SchemaAdmissionTests(unittest.TestCase):
    def compile(self, data):
        from mc_ontology import compile_records, locked_profile
        event = {'id': 'admission-test', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'source', 'source': 'test', 'ontology': {
                     'data': data, 'format': 'turtle', 'context': 'urn:integration:context'}}}
        return compile_records([event], evaluation_time=1, profile=locked_profile())

    def validate(self, data):
        from mc_ontology.package import package
        try:
            module = importlib.import_module('mc_ontology.admission')
        except ModuleNotFoundError:
            self.fail('Locked-schema closure admission is not implemented')
        pkg = package()
        authored = pkg.migrate(Graph().parse(data=data, format='turtle'))
        closed = Graph()
        for triple in [*pkg.core, *authored]:
            closed.add(triple)
        DeductiveClosure(OWLRL_Semantics).expand(closed)
        module.validate_source_closure(authored, closed, pkg)

    def satisfaction(self, result):
        return [row for row in result['contexts'][0]['derived'] if row[1] ==
                '<https://maneuvercalculus.org/ontology/state/condition.satisfies>']

    def test_review_control_matches_only_held_value_and_alias_change_is_rejected(self):
        result = self.compile(SATISFACTION_DATA)
        self.assertEqual(['<urn:integration:matching>'], [row[2] for row in self.satisfaction(result)])
        with self.assertRaisesRegex(ValueError, 'schema|locked'):
            self.compile(SATISFACTION_DATA + ALIAS_INJECTION)

    def test_closure_gate_rejects_schema_aliases_beyond_the_exact_probe(self):
        variants = [
            ALIAS_INJECTION,
            '<urn:alias> <http://www.w3.org/2002/07/owl#sameAs> '
            '<http://www.w3.org/2000/01/rdf-schema#domain> . '
            '<urn:property> <urn:alias> <urn:Class> .',
            '<urn:alias> <http://www.w3.org/2002/07/owl#sameAs> '
            '<http://www.w3.org/2002/07/owl#equivalentProperty> . '
            '<urn:property> <urn:alias> '
            '<https://maneuvercalculus.org/ontology/state/condition.satisfies> .',
        ]
        for data in variants:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, 'schema|locked'):
                self.validate(data)

    def test_legitimate_value_identity_changes_equality_without_changing_schema(self):
        same_value = SATISFACTION_DATA + '''
            ex:held <http://www.w3.org/2002/07/owl#sameAs> ex:other .'''
        result = self.compile(same_value)
        self.assertEqual({'<urn:integration:matching>', '<urn:integration:different>'},
                         {row[2] for row in self.satisfaction(result)})

    def test_entity_and_record_identity_remain_ordinary_source_assertions(self):
        data = SATISFACTION_DATA + '''
            ex:entity <http://www.w3.org/2002/07/owl#sameAs> ex:entity_alias .
            ex:record a mc:ManeuverRecord ; mc:hasProvenanceKind mc:Asserted ;
                <http://www.w3.org/2002/07/owl#sameAs> ex:record_alias .'''
        result = self.compile(data)
        self.assertTrue(result['validation']['conforms'])
        self.assertIn(['<urn:integration:record_alias>',
                       '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',
                       '<https://maneuvercalculus.org/ontology/maneuver/Record>'],
                      result['contexts'][0]['derived'])

    def test_domain_data_and_custom_instance_types_do_not_become_schema_mutations(self):
        self.validate('<urn:item> a <urn:domain:Device> ; <urn:domain:state> "ready" .')

    def test_equality_validation_view_preserves_original_and_distinct_values(self):
        from mc_ontology.admission import validation_graph
        from rdflib import Namespace, OWL
        ex = Namespace('urn:quotient:')
        graph = Graph()
        graph.add((ex.node, ex.value, ex.a))
        graph.add((ex.node, ex.value, ex.b))
        graph.add((ex.node, ex.value, ex.distinct))
        graph.add((ex.a, OWL.sameAs, ex.b))
        before = set(graph)
        quotient = validation_graph(graph)
        self.assertEqual({ex.a, ex.distinct}, set(quotient.objects(ex.node, ex.value)))
        self.assertEqual(before, set(graph))

    def test_genuinely_distinct_values_still_fail_cardinality(self):
        with self.assertRaisesRegex(ValueError, 'validation|conform'):
            self.compile(SATISFACTION_DATA + 'ex:fact mc:atValue ex:other .')

    def test_entity_alias_cannot_hide_conflicting_writes_and_fact_alias_is_not_a_new_write(self):
        data = SATISFACTION_DATA + '''
            ex:entity <http://www.w3.org/2002/07/owl#sameAs> ex:entity_alias .
            ex:fact <http://www.w3.org/2002/07/owl#sameAs> ex:fact_alias .
            ex:key2 a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
            ex:second a mc:ConditionState ; mc:onEntity ex:entity_alias ;
                mc:onVariable ex:variable ; mc:atValue ex:other ; mc:orderKey ex:key2 ;
                mc:hasProvenanceKind mc:Asserted .'''
        result = self.compile(data)
        self.assertEqual([], self.satisfaction(result))
        qualifications = result['contexts'][0]['qualifications']
        self.assertEqual({'urn:integration:fact', 'urn:integration:fact_alias', 'urn:integration:second'},
                         {row['fact'] for row in qualifications})
        self.assertTrue(all(row['reason'] == 'write-order-policy-unresolved' for row in qualifications))

        single = self.compile(SATISFACTION_DATA + '''
            ex:fact <http://www.w3.org/2002/07/owl#sameAs> ex:fact_alias .''')
        self.assertEqual([], single['contexts'][0]['qualifications'])
        self.assertEqual({'<urn:integration:fact>', '<urn:integration:fact_alias>'},
                         {row[0] for row in self.satisfaction(single)})


class OrdinaryAlphaContractTests(unittest.TestCase):
    """SD-002–008 declarative semantics through the normal compiler boundary.

    These tests prove validation and distinctions, not a domain-warrant,
    negative-observation, n-ary satisfaction, or workflow execution algorithm.
    """
    X = Namespace('urn:alpha-contract:')
    ROOT = Namespace('https://maneuvercalculus.org/ontology/')

    @staticmethod
    def compile(data):
        from mc_ontology import compile_records, locked_profile
        event = {'id': 'alpha-contracts', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'alpha-contracts', 'source': 'source-contract-test', 'ontology': {
                     'data': data, 'format': 'turtle', 'context': 'urn:alpha-contract:ctx'}}}
        return compile_records([event], evaluation_time=1, profile=locked_profile())

    @classmethod
    def setUpClass(cls):
        cls.result = cls.compile(ALPHA_DATA)
        frame = cls.result['contexts'][0]
        cls.asserted = {tuple(row) for row in frame['asserted']}
        cls.derived = {tuple(row) for row in frame['derived']}
        cls.all_rows = cls.asserted | cls.derived

    def edge(self, subject, predicate, obj):
        return (subject.n3(), predicate.n3(), obj.n3())

    def mutated(self, subject, predicate, replacement=None):
        graph = Graph().parse(data=ALPHA_DATA, format='turtle')
        graph.remove((self.X[subject], self.ROOT[predicate], None))
        if replacement is not None:
            graph.add((self.X[subject], self.ROOT[predicate], replacement))
        return graph.serialize(format='turtle')

    def test_sd002_named_slots_role_bindings_and_no_reverse_unary_retyping(self):
        self.assertTrue(self.result['validation']['conforms'])
        for binding, argument in [('fb1', 'a'), ('fb2', 'b')]:
            self.assertIn(self.edge(self.X[binding], self.ROOT['state/binding.argument'], self.X[argument]), self.asserted)
        self.assertNotIn(self.edge(self.X.fact, RDF.type, self.ROOT['state/ConditionState']), self.all_rows)
        self.assertNotIn(self.edge(self.X.pattern, RDF.type, self.ROOT['state/ConditionPattern']), self.all_rows)
        self.assertFalse(any(row[1] == self.ROOT['state/condition.satisfies'].n3() for row in self.derived))

    def test_sd002_unrelated_same_position_argument_cannot_replace_named_slot(self):
        data = self.mutated('fb1', 'state/binding.argument', self.X.unrelated)
        data += ALPHA_PREFIXES + 'x:unrelated a s:coordinate.Argument ; s:coordinate.argument.position 0 .'
        with self.assertRaisesRegex(ValueError, 'argument.*coordinate'):
            self.compile(data)

    def test_sd002_role_cannot_ground_fact_and_entity_cannot_ground_pattern(self):
        for binding, old, new, value in [('fb1', 'entity', 'role', 'r1'), ('pb1', 'role', 'entity', 'alice')]:
            graph = Graph().parse(data=ALPHA_DATA, format='turtle')
            graph.remove((self.X[binding], self.ROOT['state/binding.' + old], None))
            graph.add((self.X[binding], self.ROOT['state/binding.' + new], self.X[value]))
            with self.subTest(binding=binding), self.assertRaisesRegex(ValueError, 'fact.*entity|pattern.*role'):
                self.compile(graph.serialize(format='turtle'))

    def test_sd003_support_refutation_and_warrant_remain_separate_from_proposition(self):
        for predicate, target in [('supported_by', 'evidence'), ('refuted_by', 'refuter'), ('warrant', 'warrant')]:
            self.assertIn(self.edge(self.X.claim, self.ROOT['evidence/claim.' + predicate], self.X[target]), self.asserted)
        self.assertIn(self.edge(self.X.claim, self.ROOT['provenance/kind'], self.ROOT['provenance/kind.asserted']), self.asserted)
        self.assertIn(self.edge(self.X.claim, self.ROOT['evidence/claim.basis'], self.ROOT['evidence/claim.basis.reported']), self.asserted)
        self.assertNotIn(self.edge(self.X.claim, RDF.type, self.ROOT['state/CoordinateFact']), self.all_rows)
        self.assertNotIn(self.edge(self.X.evidence, RDF.type, self.ROOT['evidence/Claim']), self.all_rows)

    def test_sd003_claim_requires_proposition_and_basis(self):
        for predicate in ['evidence/claim.proposition', 'evidence/claim.basis']:
            with self.subTest(predicate=predicate), self.assertRaisesRegex(ValueError, 'validation|conform'):
                self.compile(self.mutated('claim', predicate))

    def test_sd004_window_statuses_are_retained_and_do_not_prove_absent_behavior(self):
        for status in ['complete', 'partial', 'failed', 'not_collected', 'pending']:
            self.assertIn(self.edge(self.X['window_' + status], self.ROOT['evidence/window.status'],
                                    self.ROOT['evidence/window.status.' + status]), self.asserted)
        self.assertFalse(any(row[2] == self.ROOT['reconstruction/ForcedFact'].n3() for row in self.derived))
        self.assertFalse(any(row[1] == self.ROOT['evidence/claim.refuted_by'].n3() for row in self.derived))

    def test_sd004_window_requires_both_times_context_and_status(self):
        for predicate in ['window.starts_at', 'window.ends_at', 'window.context', 'window.status']:
            with self.subTest(predicate=predicate), self.assertRaisesRegex(ValueError, 'validation|conform'):
                self.compile(self.mutated('window_partial', 'evidence/' + predicate))

    def test_sd005_world_evaluation_evidence_and_cutoff_times_are_distinct(self):
        fields = [('clock', 'context/evaluation.time', '2026-10-12T08:00:00+00:00'),
                  ('evidence', 'evidence/item.observed_at', '2026-10-12T07:59:00+00:00'),
                  ('ctx', 'context/state.knowledge_cutoff', '2026-10-12T09:00:00+00:00')]
        for subject, predicate, value in fields:
            rows = [row for row in self.asserted if row[:2] == (self.X[subject].n3(), self.ROOT[predicate].n3())]
            self.assertEqual(1, len(rows))
            self.assertIn(value, rows[0][2])
        data = self.mutated('fact', 'state/fact.context', self.X.other_context)
        with self.assertRaisesRegex(ValueError, 'context'):
            self.compile(data)

    def test_sd006_generic_status_does_not_replace_typed_verdict_or_runtime_status(self):
        self.assertIn(self.edge(self.X.result, self.ROOT['evaluation/result.status'], self.ROOT['evaluation/status.conflicting']), self.asserted)
        self.assertIn(self.edge(self.X.result, self.ROOT['evaluation/result.verdict'], self.X.effect_not_observed), self.asserted)
        self.assertIn(self.edge(self.X.mission, self.ROOT['extension/mission.status'], Literal('completed')), self.asserted)
        self.assertNotIn(self.edge(self.X.result, self.ROOT['evaluation/result.status'], self.ROOT['evaluation/status.supported']), self.all_rows)

    def test_sd006_evaluation_requires_subject_context_and_status(self):
        for predicate in ['result.subject', 'result.context', 'result.status']:
            with self.subTest(predicate=predicate), self.assertRaisesRegex(ValueError, 'validation|conform'):
                self.compile(self.mutated('result', 'evaluation/' + predicate))

    def test_sd007_state_view_is_a_declared_projection_not_a_state_store(self):
        self.assertIn(self.edge(self.X.view, RDF.type, self.ROOT['projection/NamedProjection']), self.derived)
        self.assertNotIn(self.edge(self.X.view, RDF.type, self.ROOT['state/CoordinateFact']), self.all_rows)
        self.assertIn(self.edge(self.X.fact, self.ROOT['state/fact.value'], self.X.value), self.asserted)
        self.assertFalse(any(row[0] == self.X.view.n3() and row[1] == self.ROOT['state/fact.value'].n3()
                             for row in self.all_rows))

    def test_sd007_view_must_declare_projection_policy(self):
        with self.assertRaisesRegex(ValueError, 'validation|conform'):
            self.compile(self.mutated('view', 'projection/named.rule'))

    def test_sd008_catalog_plan_mapping_and_deployment_keep_their_distinctions(self):
        from rdflib import OWL
        self.assertIn(self.edge(self.X.scenario, RDF.type, self.ROOT['extension/capability.CapabilityContract']), self.derived)
        self.assertNotIn(self.edge(self.X.scenario, RDF.type, self.ROOT['maneuver/Record']), self.all_rows)
        self.assertNotIn(self.edge(self.X.plan, RDF.type, self.ROOT['runtime/ManeuverOccurrence']), self.all_rows)
        self.assertNotIn(self.edge(self.X.scenario, RDF.type, self.ROOT['extension/operation.Deployment']), self.all_rows)
        self.assertNotIn(self.edge(self.X.source, OWL.sameAs, self.X.scenario), self.all_rows)
        self.assertIn(self.edge(self.X.mapping, self.ROOT['extension/mapping.kind'], self.ROOT['extension/integration.mapping_kind.partial']), self.asserted)

    def test_sd008_mapping_requirement_and_deployment_fields_are_required(self):
        for subject, predicate in [('mapping', 'mapping.kind'), ('requirement', 'requirement.condition'),
                                   ('requirement', 'requirement.mandatory'), ('deployment', 'deployment.capability')]:
            with self.subTest(predicate=predicate), self.assertRaisesRegex(ValueError, 'validation|conform'):
                self.compile(self.mutated(subject, 'extension/' + predicate))


if __name__ == '__main__':
    unittest.main()
