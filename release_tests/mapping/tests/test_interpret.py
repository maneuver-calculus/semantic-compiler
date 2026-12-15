"""Synthetic evidence-edit checks for a deliberately narrow reporting policy."""
import hashlib
import json
import unittest
from pathlib import Path
from mc_corpus.pipeline import SAMPLE

try:
    from mc_corpus import interpret
except ImportError:
    interpret = None


CITATION = {"id": "citation-a", "procedure_id": "example-a", "technique": "T1124",
            "subject": "ExampleTool", "url": "https://example.org/report"}
SENTENCE = "The collected data along with the current timestamp is uploaded."


def passage(text=SENTENCE, heading="ExampleTool"):
    edition = hashlib.sha256((heading + text).encode()).hexdigest()
    return {"id": "b-" + edition[:16], "edition": edition, "kind": "p", "text": text,
            "headings": ["Report", heading], "locator": "/article/p[1]"}


class InterpretationTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(interpret, "the scoped evidence analyzer is required")
        self.profile = json.loads((SAMPLE / "profile.json").read_text())

    def evaluate(self, *blocks, citation=CITATION, profile=None):
        return interpret.analyze(citation, list(blocks), profile or self.profile)

    def test_field_evidence_and_partial_inference(self):
        block = passage()
        result = self.evaluate(block)
        claim, = result["claims"]
        self.assertEqual(claim["quote"], block["text"][claim["start"]:claim["end"]])
        self.assertIn("timestamp", claim["statement"])
        self.assertEqual(claim["field_evidence"]["subject"]["heading_index"], 1)
        self.assertEqual(claim["field_evidence"]["subject"]["block_id"], block["id"])
        self.assertEqual(claim["subject"], "ExampleTool")
        self.assertEqual(claim["modality"], "reported_behavior")
        self.assertEqual(claim["attribution"]["url"], CITATION["url"])
        assertion, = result["mappings"]
        self.assertNotEqual(assertion["id"], assertion["maneuver_id"])
        self.assertEqual(assertion["support"], "partial")
        self.assertEqual(assertion["elements"]["P"]["support"], "unknown")
        self.assertIsNone(assertion["elements"]["P"]["claim_id"])
        self.assertIn(claim["subject"], assertion["elements"]["m"]["statement"])
        self.assertIn(claim["object"], assertion["elements"]["Q"]["statement"])
        self.assertEqual(assertion["elements"]["m"]["claim_id"], claim["id"])
        self.assertEqual(assertion["elements"]["Q"]["claim_id"], claim["id"])
        self.assertIn("availability", assertion["elements"]["Q"]["statement"].lower())
        self.assertEqual(result["dispositions"][0]["claim_ids"], [claim["id"]])

    def test_abstains_when_supporting_features_change(self):
        for block in (
            passage(heading="OtherSoftware"),
            {**passage(), "headings": ["ExampleTool", "OtherSoftware"]},
            passage(SENTENCE.replace("timestamp", "time zone")),
            passage(SENTENCE.replace("is uploaded", "is not uploaded")),
            passage(SENTENCE.replace("is uploaded", "may be uploaded")),
            passage("If reporting is enabled, " + SENTENCE.lower()),
            passage(SENTENCE[:-1] + " only if the user agrees."),
            passage("The vendor speculates that " + SENTENCE.lower()),
            passage(SENTENCE[:-1] + " by OtherSoftware."),
            passage("OtherSoftware is being described here. " + SENTENCE),
            passage(SENTENCE + " This is only a hypothetical example."),
            passage("No relevant text remains."),
            {**passage(), "kind": "h2"},
        ):
            with self.subTest(block=block):
                result = self.evaluate(block)
                self.assertEqual(result["claims"], [])
                self.assertEqual(result["mappings"][0]["support"], "unresolved")
                self.assertIsNone(result["mappings"][0]["maneuver_id"])
                self.assertIsNone(result["mappings"][0]["claim_id"])
                self.assertEqual(len(result["dispositions"]), 1)

    def test_preserves_unresolved_citation_without_borrowing_catalog_claim(self):
        result = self.evaluate(citation={**CITATION, "subject": "Agent Tesla", "description": SENTENCE})
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["dispositions"][0]["citation_id"], "citation-a")
        self.assertIsNone(result["dispositions"][0]["block_id"])
        self.assertEqual(result["dispositions"][0]["status"], "unresolved_citation")
        self.assertTrue(all(e["support"] == "unknown" for e in result["mappings"][0]["elements"].values()))

    def test_scope_and_evidence_are_independent_across_examples(self):
        first = self.evaluate(passage())
        independent = {**CITATION, "id": "citation-b", "url": "https://example.net/other"}
        second = self.evaluate(passage(), citation=independent)
        self.assertNotEqual(first["claims"][0]["id"], second["claims"][0]["id"])
        self.assertEqual(second["claims"][0]["attribution"]["url"], independent["url"])
        self.assertEqual(self.evaluate(passage(), citation={**CITATION, "technique":"T9999"})["claims"], [])
        self.assertEqual(self.evaluate(passage(heading="OtherSoftware"))["claims"], [])
        self.assertEqual(second, self.evaluate(passage(), citation=independent))

    def test_mapping_revision_does_not_invalidate_source_claim(self):
        first = self.evaluate(passage())
        second = self.evaluate(passage(), profile={**self.profile, "id": "revised-local-profile"})
        self.assertEqual(first["claims"], second["claims"])
        self.assertNotEqual(first["mappings"][0]["id"], second["mappings"][0]["id"])

    def test_excerpts_bounded_and_every_block_accounted_for(self):
        blocks = [dict(passage(), id=f"b{i}", locator=f"/p[{i}]") for i in range(5)]
        result = self.evaluate(*blocks)
        self.assertEqual(len(result["dispositions"]), 5)
        self.assertLessEqual(sum(len(c["quote"].split()) for c in result["claims"]), 25)
        self.assertIn("excerpt_limit", {d["status"] for d in result["dispositions"]})

    def test_validator_detects_tampering(self):
        block = passage()
        claim, = self.evaluate(block)["claims"]
        for edit in ({"end": 4}, {"subject": "AnotherSubject"}, {"object": "local time zone"},
                     {"polarity":"negative"}, {"field_evidence":{}}, {"edition": "changed"}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                interpret.validate_claim({**claim, **edit}, CITATION, block)
