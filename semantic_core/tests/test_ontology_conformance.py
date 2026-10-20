"""Conformance reporting must not promote pending or omitted expectations."""
import unittest

from rdflib import URIRef


class ConformanceReportingTests(unittest.TestCase):
    def compare(self, expected, observed, mapping=None):
        from mc_ontology.conformance import compare_expectations
        mapping = mapping or {}
        return compare_expectations(expected, observed, lambda node: mapping.get(node, node))

    def test_pending_failure_does_not_change_active_result(self):
        result = self.compare(
            {"conforms": True, "_meta": {"pending_derived": {"satisfies": [["v:s", "v:p"]]}}},
            {"validation": {"conforms": True}, "asserted": [], "derived": []},
        )
        self.assertTrue(result["active_passed"])
        self.assertEqual(1, len(result["active_checks"]))
        self.assertFalse(result["pending_passed"])
        self.assertEqual(1, len(result["pending_checks"]))

    def test_omitted_conformance_and_empty_assertions_are_reported_unchecked(self):
        result = self.compare({"_meta": {"prior_conforms": False}},
                              {"validation": {"conforms": True}, "asserted": [], "derived": []})
        self.assertTrue(result["active_passed"])
        self.assertFalse(result["has_active_assertions"])
        self.assertEqual([], result["active_checks"])
        self.assertIsNone(result["pending_passed"])

    def test_exact_name_migration_applies_to_all_expected_terms(self):
        old = "https://maneuvercalculus.org/ontology/core#"
        new = "https://maneuvercalculus.org/ontology/state/"
        mapping = {URIRef(old + "satisfies"): URIRef(new + "condition.satisfies"),
                   URIRef(old + "opEquals"): URIRef(new + "operator.equals")}
        row = ["<https://maneuvercalculus.org/conformance#s>",
               "<" + new + "condition.satisfies>", "<" + new + "operator.equals>"]
        result = self.compare({"derived": {"satisfies": [["v:s", "mc:opEquals"]]},
                               "absent": {"satisfies": [["v:s", "v:other"]]}},
                              {"validation": {"conforms": False}, "asserted": [], "derived": [row]},
                              mapping)
        self.assertTrue(result["active_passed"])
        self.assertEqual(2, len(result["active_checks"]))

    def test_asserted_fixture_edge_is_not_reported_as_produced_by_runtime(self):
        row = ["<https://maneuvercalculus.org/conformance#s>",
               "<https://maneuvercalculus.org/ontology/core#satisfies>",
               "<https://maneuvercalculus.org/conformance#p>"]
        result = self.compare({"derived": {"satisfies": [["v:s", "v:p"]]}},
                              {"validation": {"conforms": True}, "asserted": [row], "derived": []})
        self.assertTrue(result["active_passed"])
        self.assertTrue(result["active_checks"][0]["fixture_asserted"])
        self.assertFalse(result["active_checks"][0]["runtime_derived"])


if __name__ == "__main__":
    unittest.main()
