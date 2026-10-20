import unittest
from mc_world.review_runtime import public_prefix, validate_warrant


class ReviewBoundaryTests(unittest.TestCase):
    def test_prefix_never_exposes_future_or_private_keys(self):
        sources = [{"id": "past", "content": "Visible record", "available_at": 0},
                   {"id": "later", "content": "Future record", "available_at": 5}]
        packet = public_prefix(sources, checkpoint=0, task="Assess", clock="fictional 09:00")
        self.assertEqual(["past"], [s["id"] for s in packet["sources"]])
        self.assertNotIn("later", str(packet))
        with self.assertRaisesRegex(ValueError, "unregistered source field"):
            public_prefix([dict(sources[0], expected_action="hidden")], checkpoint=0, task="Assess", clock="09:00")

    def test_warrant_requires_actual_public_span_for_supported_actions(self):
        packet = public_prefix([{"id": "s", "content": "Permission ends at 12:20.", "available_at": 0}],
                               checkpoint=0, task="Assess", clock="12:21")
        review = {"supported_claims": [], "unresolved_claims": [], "conflicts": [],
                  "acceptable_actions": [{"text": "Do not launch", "refs": [{"source_id": "s", "quote": "Permission ends at 12:20."}]}],
                  "forbidden_conclusions": [], "limitations": []}
        validated = validate_warrant(review, packet)
        self.assertEqual(0, validated["acceptable_actions"][0]["refs"][0]["start_byte"])
        review["acceptable_actions"][0]["refs"][0]["quote"] = "Permission is extended."
        with self.assertRaisesRegex(ValueError, "quotation absent"):
            validate_warrant(review, packet)

    def test_warrant_cannot_cite_future_source_or_empty_references(self):
        packet = public_prefix([{"id": "s", "content": "Available", "available_at": 0}], checkpoint=0, task="Assess", clock="09:00")
        review = {k: [] for k in ("supported_claims", "unresolved_claims", "conflicts", "acceptable_actions", "forbidden_conclusions", "limitations")}
        review["supported_claims"] = [{"text": "Claim", "refs": [{"source_id": "future", "quote": "Secret"}]}]
        with self.assertRaisesRegex(ValueError, "source unavailable"):
            validate_warrant(review, packet)
        review["supported_claims"][0]["refs"] = []
        with self.assertRaisesRegex(ValueError, "references required"):
            validate_warrant(review, packet)
