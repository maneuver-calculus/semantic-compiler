"""Source-derived nodes cannot be fabricated through evidence envelopes."""
import importlib
import unittest

from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import Graph, Namespace, RDF

P = Namespace('https://maneuvercalculus.org/ontology/provenance/')
R = Namespace('https://maneuvercalculus.org/ontology/reconstruction/')
EX = Namespace('urn:provenance:test:')


class ProvenanceAdmissionTests(unittest.TestCase):
    def validate(self, graph):
        try:
            module = importlib.import_module('mc_ontology.provenance')
        except ModuleNotFoundError:
            self.fail('Derived-node provenance admission guard is not implemented')
        module.validate_authored_provenance(graph)

    def compile(self, data):
        from mc_ontology import compile_records, locked_profile
        event = {'id': 'provenance-test', 'kind': 'record', 'record_time': 1,
                 'payload': {'id': 'source', 'source': 'test', 'ontology': {
                     'data': data, 'format': 'turtle', 'context': 'urn:provenance:context'}}}
        return compile_records([event], evaluation_time=1, profile=locked_profile())

    def test_authored_derived_kind_is_rejected_even_without_a_recognized_type(self):
        graph = Graph()
        graph.add((EX.fabricated, P.kind, P['kind.derived']))
        with self.assertRaisesRegex(ValueError, 'derived.*cannot be authored'):
            self.validate(graph)

    def test_source_defined_derived_nodes_cannot_be_disguised_as_asserted_or_measured(self):
        classes = [
            'maneuver/Core', 'maneuver/core.ElementTiering', 'maneuver/Variation',
            'evidence/Grounding', 'detection/HealthFact', 'reconstruction/Fan',
            'reconstruction/Explanation', 'reconstruction/ForcedFact',
            'reconstruction/DiagnosticObservation', 'coverage/Record', 'defense/DesignProfile',
        ]
        root = Namespace('https://maneuvercalculus.org/ontology/')
        for class_name in classes:
            for kind in [None, P['kind.asserted'], P['kind.measured']]:
                graph = Graph()
                graph.add((EX.fabricated, RDF.type, root[class_name]))
                if kind is not None:
                    graph.add((EX.fabricated, P.kind, kind))
                with self.subTest(class_name=class_name, kind=kind), self.assertRaisesRegex(
                        ValueError, 'derived.*cannot be authored'):
                    self.validate(graph)

    def test_legacy_and_canonical_fabricated_fans_are_rejected_in_production(self):
        variants = [
            '@prefix mc: <https://maneuvercalculus.org/ontology/core#> . '
            '<urn:fan> a mc:ExplanationFan ; mc:hasProvenanceKind mc:Derived .',
            '@prefix r: <https://maneuvercalculus.org/ontology/reconstruction/> . '
            '@prefix p: <https://maneuvercalculus.org/ontology/provenance/> . '
            '<urn:fan> a r:Fan ; p:kind p:kind.derived .',
        ]
        for data in variants:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, 'derived.*cannot be authored'):
                self.compile(data)

    def test_domain_inference_cannot_hide_an_authored_fan(self):
        # fan.status lacks relation_kind Derived in this source registry. Its
        # locked rdfs:domain nevertheless identifies a fabricated Fan.
        data = '''@prefix r: <https://maneuvercalculus.org/ontology/reconstruction/> .
            @prefix p: <https://maneuvercalculus.org/ontology/provenance/> .
            <urn:fan> r:fan.status r:fan.status.empty ; p:kind p:kind.asserted .'''
        with self.assertRaisesRegex(ValueError, 'derived.*cannot be authored'):
            self.compile(data)

    def test_locked_schema_closure_is_not_rejected(self):
        from mc_ontology.package import package
        graph = Graph()
        for triple in package().core:
            graph.add(triple)
        DeductiveClosure(OWLRL_Semantics).expand(graph)
        self.validate(graph)

    def test_asserted_declarations_and_measured_source_readings_remain_allowed(self):
        root = Namespace('https://maneuvercalculus.org/ontology/')
        graph = Graph()
        for class_name in ['world/Entity', 'maneuver/Record', 'detection/FaceCondition',
                           'coverage/DeclaredDimension', 'detection/SourceStatus']:
            graph.add((EX[class_name], RDF.type, root[class_name]))
            graph.add((EX[class_name], P.kind, P['kind.measured'] if
                       class_name == 'detection/SourceStatus' else P['kind.asserted']))
        self.validate(graph)
        result = self.compile('<urn:entity> a <https://maneuvercalculus.org/ontology/world/Entity> .')
        self.assertTrue(result['validation']['conforms'])


if __name__ == '__main__':
    unittest.main()
