"""Source-prose constraints supplement the unchanged alpha.2 SHACL shapes.

Authorities: alpha.2 docs/STATE_MODEL.md §§1–3,7; SD-002; SD-005; registry
MC5-000460 (argument identity) and MC5-000463 (exclusive grounding modes).
"""
from pathlib import Path
import unittest

from rdflib import Graph, Namespace


STATE = Namespace("https://maneuvercalculus.org/ontology/state/")
EX = Namespace("urn:coordinate-test:")
SOURCES = Path(__file__).resolve().parents[1] / "mc_ontology" / "sources" / "alpha2"
PREFIXES = """
@prefix s: <https://maneuvercalculus.org/ontology/state/> .
@prefix e: <https://maneuvercalculus.org/ontology/world/> .
@prefix c: <https://maneuvercalculus.org/ontology/context/> .
@prefix x: <urn:coordinate-test:> .
"""


def parsed(body):
    return Graph().parse(data=PREFIXES + body, format="turtle")


class CoordinateValidationTests(unittest.TestCase):
    def validate(self, graph):
        from mc_ontology.coordinates import validate_coordinates
        return validate_coordinates(graph)

    def test_packaged_generalized_fact_is_accepted_without_modification(self):
        graph = Graph().parse(SOURCES / "tests/fixtures/generalized-positive.ttl")
        before = set(graph)
        self.validate(graph)
        self.assertEqual(before, set(graph))

    def test_unary_compatibility_and_explicit_promotion_are_preserved(self):
        for fixture in ("legacy-unary.ttl", "legacy-promoted.ttl"):
            with self.subTest(fixture=fixture):
                graph = Graph().parse(SOURCES / "tests/fixtures" / fixture)
                before = set(graph)
                self.validate(graph)
                self.assertEqual(before, set(graph))

    def test_fact_and_pattern_bindings_use_declared_argument_identity(self):
        # SD-002: position is only display metadata. Repeated positions do not
        # collapse the two distinct named slots or invalidate their identity.
        graph = parsed("""
        x:coordinate a s:CoordinateDefinition ; s:coordinate.argument x:a, x:b .
        x:a a s:coordinate.Argument ; s:coordinate.argument.position 0 .
        x:b a s:coordinate.Argument ; s:coordinate.argument.position 0 .
        x:alice a e:Entity . x:role a s:Role . x:value a s:Value .
        x:fact a s:CoordinateFact ; s:fact.coordinate x:coordinate ;
            s:fact.binding x:fb1, x:fb2 ; s:fact.value x:value .
        x:fb1 a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.entity x:alice .
        x:fb2 a s:coordinate.ArgumentBinding ; s:binding.argument x:b ; s:binding.entity x:alice .
        x:pattern a s:CoordinatePattern ; s:pattern.coordinate x:coordinate ;
            s:pattern.binding x:pb1, x:pb2 ; s:pattern.operator s:operator.equals ;
            s:pattern.required_value x:value .
        x:pb1 a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.role x:role .
        x:pb2 a s:coordinate.ArgumentBinding ; s:binding.argument x:b ; s:binding.role x:role .
        """)
        self.validate(graph)

    def test_equal_position_cannot_substitute_an_unrelated_argument(self):
        for kind, mode in (("fact", "entity"), ("pattern", "role")):
            with self.subTest(kind=kind):
                graph = parsed(f"""
                x:coordinate a s:CoordinateDefinition ; s:coordinate.argument x:a .
                x:a a s:coordinate.Argument ; s:coordinate.argument.position 0 .
                x:unrelated a s:coordinate.Argument ; s:coordinate.argument.position 0 .
                x:node a s:Coordinate{kind.title()} ; s:{kind}.coordinate x:coordinate ;
                    s:{kind}.binding x:binding .
                x:binding a s:coordinate.ArgumentBinding ;
                    s:binding.argument x:unrelated ; s:binding.{mode} x:grounding .
                """)
                with self.assertRaisesRegex(ValueError, "argument.*coordinate"):
                    self.validate(graph)

    def test_mixed_grounding_modes_are_rejected_even_with_unequal_cardinalities(self):
        # The source's standalone sh:xone may pass the one-entity alternative
        # when two roles make the role alternative fail. STATE_MODEL §1 still
        # says exactly one grounding mode, independent of cardinality.
        graph = parsed("""
        x:binding a s:coordinate.ArgumentBinding ; s:binding.argument x:a ;
            s:binding.entity x:alice ; s:binding.role x:r1, x:r2 .
        x:a a s:coordinate.Argument . x:alice a e:Entity .
        x:r1 a s:Role . x:r2 a s:Role .
        """)
        with self.assertRaisesRegex(ValueError, "grounding mode"):
            self.validate(graph)

    def test_legacy_fact_alternative_does_not_hide_role_grounded_fact_binding(self):
        graph = parsed("""
        x:variable a s:Variable, s:CoordinateDefinition ; s:coordinate.argument x:a .
        x:a a s:coordinate.Argument . x:alice a e:Entity . x:role a s:Role .
        x:fact a s:ConditionState, s:CoordinateFact ;
            s:condition.variable x:variable ; s:condition.entity x:alice ; s:condition.value x:value ;
            s:fact.coordinate x:variable ; s:fact.value x:value ; s:fact.binding x:binding .
        x:binding a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.role x:role .
        """)
        with self.assertRaisesRegex(ValueError, "fact.*entity"):
            self.validate(graph)

    def test_legacy_pattern_alternative_does_not_hide_entity_grounded_pattern_binding(self):
        graph = parsed("""
        x:variable a s:Variable, s:CoordinateDefinition ; s:coordinate.argument x:a .
        x:a a s:coordinate.Argument . x:alice a e:Entity . x:role a s:Role .
        x:pattern a s:ConditionPattern, s:CoordinatePattern ;
            s:pattern.variable x:variable ; s:pattern.role x:role ;
            s:pattern.operator s:operator.equals ; s:pattern.required_value x:value ;
            s:pattern.coordinate x:variable ; s:pattern.binding x:binding .
        x:binding a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.entity x:alice .
        """)
        with self.assertRaisesRegex(ValueError, "pattern.*role"):
            self.validate(graph)

    def test_actual_and_counterfactual_values_coexist_without_copying_or_reconciliation(self):
        # SD-005: a branch/counterfactual label never updates actual-world state.
        graph = parsed("""
        x:coordinate a s:CoordinateDefinition ; s:coordinate.argument x:a .
        x:a a s:coordinate.Argument . x:alice a e:Entity .
        x:binding a s:coordinate.ArgumentBinding ; s:binding.argument x:a ; s:binding.entity x:alice .
        x:actualFact a s:CoordinateFact ; s:fact.coordinate x:coordinate ;
            s:fact.binding x:binding ; s:fact.value x:denied ; s:fact.context x:actualContext .
        x:counterfactualFact a s:CoordinateFact ; s:fact.coordinate x:coordinate ;
            s:fact.binding x:binding ; s:fact.value x:allowed ; s:fact.context x:counterfactualContext .
        x:actualContext a c:StateContext ; c:state.world x:actualWorld .
        x:counterfactualContext a c:StateContext ; c:state.world x:counterfactualWorld ;
            c:state.branch "control-enabled" .
        x:actualWorld a c:World ; c:world.kind c:world.kind.actual .
        x:counterfactualWorld a c:World ; c:world.kind c:world.kind.counterfactual .
        """)
        before = set(graph)
        self.validate(graph)
        self.assertEqual(before, set(graph))
        self.assertNotIn((EX.actualFact, STATE["fact.value"], EX.allowed), graph)

    def test_schema_axioms_are_not_mistaken_for_instance_bindings(self):
        graph = Graph().parse(SOURCES / "registry/formal-axioms.nt", format="nt")
        before = set(graph)
        self.validate(graph)
        self.assertEqual(before, set(graph))


if __name__ == "__main__":
    unittest.main()
