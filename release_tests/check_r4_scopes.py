"""Installed R4 coordinates and scoped typing. Run in the locked ontology environment.

The coordinate test checks all R4 annotations and submits each distinct schema
once to the bundled compiler. Separate checks exercise local binding comparisons
and scoped typing on a synthetic fixture with an explicit establishes witness.
No test infers a concrete occurrence or generalized satisfaction.
"""
from collections import Counter
from importlib import resources
import json
import unittest

PROCESS = dict(process="runtime", host="host", interval="interval")
IDENTITY = dict(subject="principal", execution="runtime", host="host",
                domain="authority-domain", interval="interval")
SIGNATURES = {
    ("create-paused-process", "process-present"): PROCESS,
    ("create-paused-process", "process-suspended"): PROCESS,
    ("create-process-as-principal", "process-present"): PROCESS,
    ("create-process-as-principal", "context-identity"): IDENTITY,
    ("adopt-execution-identity", "context-identity"): IDENTITY,
    ("load-program-memory", "resident-program"): dict(
        component="source", process="destination", host="host", interval="interval"),
    ("begin-higher-authority-execution", "higher-authority-execution"): dict(
        subject="principal", component="source", runtime="runtime",
        reference="initiating-context", host="host", domain="authority-domain",
        interval="interval"),
    ("gain-scoped-authority", "authority-expanded"): dict(
        subject="principal", reference="prior-scope", scope="expanded-scope",
        domain="authority-domain", host="host", interval="interval"),
    ("change-session-controller", "session-controller-changed"): dict(
        session="session", subject="controller", service="service",
        domain="authority-domain", interval="interval"),
}


def placements():
    asset = resources.files("mc_atlas").joinpath("data", "r4", "placements.jsonl")
    with asset.open("r", encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def require_roles(key, roles):
    # A mapping-specific totality check. SD-002 alone supplies no such rule.
    if roles != SIGNATURES[key]:
        raise ValueError("R4 requires the exact named roles of the reviewed pattern")


class ReleaseScopeTests(unittest.TestCase):
    def test_installed_coordinate_patterns(self):
        from rdflib import Graph, Literal, Namespace, RDF
        from mc_ontology import compile_records, locked_profile
        from mc_ontology.coordinates import validate_coordinates

        counts = Counter()
        by_property = {}
        for row in placements():
            local = set()
            for coordinate in row.get("coordinates", []):
                key = coordinate["record"], coordinate["property"]
                self.assertIn(key, SIGNATURES)
                self.assertNotIn(key, local)
                local.add(key)
                self.assertEqual("present", coordinate["value"])
                self.assertTrue(coordinate["evidence"])
                self.assertIsNone(coordinate["entities"])
                self.assertIsNone(coordinate["world"])
                arguments = coordinate["arguments"]
                require_roles(key, arguments)
                # Repeated properties share a schema even across different records.
                self.assertEqual(by_property.setdefault(key[1], arguments), arguments)
                counts[key] += 1
            expected = {key for key in SIGNATURES if key[0] in row["types"]}
            self.assertEqual(expected, local)
        self.assertEqual(counts, {
            ("create-paused-process", "process-present"): 14,
            ("create-paused-process", "process-suspended"): 14,
            ("create-process-as-principal", "process-present"): 6,
            ("create-process-as-principal", "context-identity"): 6,
            ("adopt-execution-identity", "context-identity"): 12,
            ("load-program-memory", "resident-program"): 145,
            ("begin-higher-authority-execution", "higher-authority-execution"): 21,
            ("gain-scoped-authority", "authority-expanded"): 2,
            ("change-session-controller", "session-controller-changed"): 1,
        })
        self.assertEqual(len(by_property), 7)
        for key, arguments in SIGNATURES.items():
            for slot in arguments:
                with self.subTest(key=key, slot=slot):
                    missing = arguments.copy()
                    del missing[slot]
                    with self.assertRaisesRegex(ValueError, "named roles"):
                        require_roles(key, missing)
                    with self.assertRaisesRegex(ValueError, "named roles"):
                        require_roles(key, dict(missing, **{slot: "different-role"}))

        g = Graph()
        x = Namespace("urn:r4:coordinate:")
        s = Namespace("https://maneuvercalculus.org/ontology/state/")
        g.add((x.present, RDF.type, s.Value))
        for prop, roles in sorted(by_property.items()):
            definition = x[prop]
            pattern = x[prop + ":pattern"]
            g.add((definition, RDF.type, s.CoordinateDefinition))
            g.add((definition, s["coordinate.admits_value"], x.present))
            g.add((pattern, RDF.type, s.CoordinatePattern))
            g.add((pattern, s["pattern.coordinate"], definition))
            g.add((pattern, s["pattern.operator"], s["operator.equals"]))
            g.add((pattern, s["pattern.required_value"], x.present))
            for position, (slot, role) in enumerate(sorted(roles.items())):
                argument = x[prop + ":slot:" + slot]
                binding = x[prop + ":binding:" + slot]
                role_id = x[prop + ":role:" + role]
                g.add((role_id, RDF.type, s.Role))
                g.add((argument, RDF.type, s["coordinate.Argument"]))
                g.add((argument, s["coordinate.argument.position"], Literal(position)))
                g.add((definition, s["coordinate.argument"], argument))
                g.add((binding, RDF.type, s["coordinate.ArgumentBinding"]))
                g.add((binding, s["binding.argument"], argument))
                g.add((binding, s["binding.role"], role_id))
                g.add((pattern, s["pattern.binding"], binding))

        event = {"kind": "record", "id": "r4-roles", "record_time": 1, "payload": {
            "id": "r4-roles", "source": "r4-scope-test", "ontology": {
                "context": "urn:r4:context", "format": "turtle", "data": g.serialize(format="turtle")}}}
        profile = locked_profile()
        self.assertIn("mc-ontology/0.5.", profile["id"])
        result = compile_records([event], evaluation_time=1, profile=profile)
        self.assertTrue(result["validation"]["conforms"])
        for context in result["contexts"]:
            self.assertFalse(any(p == s["condition.satisfies"].n3() for _, p, _ in context["derived"]))
        # A matching name in another definition has a different argument identity.
        g.set((x["process-present:binding:process"], s["binding.argument"],
               x["process-suspended:slot:process"]))
        with self.assertRaisesRegex(ValueError, "argument.*coordinate"):
            validate_coordinates(g)

    def test_mapping_binding_comparison(self):
        """Compare synthetic entity bindings separately from compiler validation."""
        from mc_atlas.condition_readings import COMMON, DIMENSIONS, compare
        for (_, prop), arguments in SIGNATURES.items():
            required = set(arguments) | {"context", "world"}
            self.assertEqual(required, set(COMMON + DIMENSIONS[prop]))
            left = {name: "fixture-" + name for name in required}
            self.assertEqual(compare(prop, "present", "present", left, left)["status"], "satisfied")
            self.assertEqual(compare(prop, "present", "absent", left, left)["status"], "contradicted")
            for slot in sorted(required):
                with self.subTest(prop=prop, slot=slot):
                    right = left.copy()
                    del right[slot]
                    missing = compare(prop, "present", "present", left, right)
                    self.assertEqual(missing["status"], "unresolved")
                    right[slot] = "different-" + slot
                    changed = compare(prop, "present", "absent", left, right)
                    self.assertEqual(changed["status"], "unresolved")

    def test_explicit_library_and_target(self):
        from rdflib import Graph, Namespace, URIRef
        from mc_ontology.typing import produce

        g = Graph().parse(format="turtle", data="""
            @prefix x: <urn:r4:scope:> .
            @prefix s: <https://maneuvercalculus.org/ontology/state/> .
            @prefix c: <https://maneuvercalculus.org/ontology/context/> .
            @prefix m: <https://maneuvercalculus.org/ontology/maneuver/> .
            x:targets a c:Scope ; c:scope.kind c:scope.kind.completeness_claim ; c:scope.member x:target .
            x:base a c:Scope ; c:scope.kind c:scope.kind.completeness_claim ; c:scope.member x:other .
            x:extended a c:Scope ; c:scope.kind c:scope.kind.completeness_claim ; c:scope.member x:other, x:supplier .
            x:other a m:Record .
            x:target a m:Record ; m:record.precondition_clause x:p .
            x:supplier a m:Record ; m:record.postcondition_clause x:q .
            x:p s:clause.pattern x:required .
            x:q s:clause.pattern x:provided .
            x:required a s:ConditionPattern ; s:pattern.variable x:policy ; s:pattern.role x:subject ;
                s:pattern.operator s:operator.equals ; s:pattern.required_value x:present .
            x:provided a s:ConditionPattern ; s:pattern.variable x:policy ; s:pattern.role x:subject ;
                s:pattern.operator s:operator.equals ; s:pattern.required_value x:present ;
                s:pattern.establishes x:required .
            x:policy a s:Variable ; s:variable.admits_value x:absent, x:present ;
                s:variable.reachable_value x:absent, x:present ; s:variable.origin s:origin.defender .
            x:fact a s:ConditionState ; s:condition.entity x:instance ; s:condition.variable x:policy ;
                s:condition.value x:absent .
        """)
        x = "urn:r4:scope:"
        state = Namespace("https://maneuvercalculus.org/ontology/state/")
        def request(name, facts=True):
            item = dict(kind="typing_evaluation", id=x + name + "-evaluation",
                        library_scope=x + name, library_revision="r4-test/1",
                        target_scope=x + "targets", coverage_evaluations=[],
                        state_facts=[x + "fact"] if facts else [],
                        role_bindings={x + "subject": x + "instance"})
            return dict(input=item, source_event="synthetic")
        def evaluate(*items):
            return produce(g, list(items), context=x + "context", evaluation_time=1)

        out = evaluate(request("base"), request("extended"))
        rows = [r["clauses"][0] for r in out["results"]]
        self.assertEqual([r["reading"] for r in rows], ["hardening-absence", "contested"])
        for row in rows:
            self.assertIs(row["satisfied"], False)
            self.assertTrue(row["satisfying_value_reachable"] and row["defeating_value_reachable"])
            self.assertEqual(row["disposition"], "undetermined")
        self.assertIn("clause-attribute-scope-dependent", {q["code"] for q in out["qualifications"]})
        self.assertFalse(list(out["derived"].objects(None, state["clause.adversary_establishable"])))
        g.set((URIRef(x + "policy"), state["variable.origin"], state["origin.neither"]))
        ambient = evaluate(request("base"))["results"][0]
        self.assertEqual(ambient["excluded_records"], [x + "target"])
        self.assertEqual(ambient["clauses"][0]["reading"], "ambient")
        self.assertIsNone(ambient["clauses"][0]["disposition"])
        unknown = evaluate(request("base", False))["results"][0]
        self.assertEqual(unknown["excluded_records"], [])
        self.assertEqual(unknown["clauses"][0]["disposition"], "undetermined")
        self.assertIsNone(unknown["clauses"][0]["satisfied"])


if __name__ == "__main__":
    unittest.main()

