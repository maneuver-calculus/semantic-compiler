"""Evidence revisions for the selected language capability, using compact authored rows."""
from copy import deepcopy
import json
from pathlib import Path
from mc_corpus.pipeline import SAMPLE
import unittest

from mc_corpus import language


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.citation = {"id": "citation-redline", "technique": "T1614.001", "subject": "RedLine Stealer",
                         "procedure_id": "relationship--example", "url": "https://example.org/report"}
        self.block = {
            "edition": "sample-edition", "locator": "/test/table[1]/tr[2]", "id": "block-1",
            "kind": "table_row", "headings": ["Report", "RedLine Stealer Deep Dive", "Gather System Information"],
            "text": "func_GetLanguageTimeZoneOsVersion() | Retrieves system default language, timezone and OS version"
        }
        self.profile = json.loads((SAMPLE / "language.profile.json").read_bytes())

    def test_only_language_value_is_claimed_and_warranted(self):
        analysis = language.analyze(self.citation, [self.block], self.profile)
        self.assertEqual(len(analysis["claims"]), 1)
        claim = analysis["claims"][0]
        self.assertEqual(claim["object"], "system default language")
        self.assertEqual(claim["quote"], "Retrieves system default language")
        self.assertEqual(claim["modality"], "reported_capability")
        self.assertEqual(claim["polarity"], "affirmative")
        evidence = claim["field_evidence"]
        self.assertEqual(self.block["headings"][evidence["subject"]["heading_index"]], "RedLine Stealer Deep Dive")
        self.assertEqual(self.block["text"][evidence["object"]["start"]:evidence["object"]["end"]], claim["object"])
        mapping = analysis["mappings"][0]
        self.assertEqual(mapping["support"], "partial")
        self.assertIsNone(mapping["elements"]["P"]["claim_id"])
        self.assertIn("conditional", mapping["elements"]["Q"]["statement"].lower())

    def test_change_to_qualifier_object_or_cell_abstains(self):
        for original, replacement in [
            ("Retrieves", "May retrieve"), ("Retrieves", "Does not retrieve"),
            ("Retrieves", "Sometimes retrieves"), ("Retrieves", "Attempts to retrieve"),
            ("system default language", "system timezone"), ("OS version", "OS version only on some hosts"),
            (" | ", " in prose: "), ("func_GetLanguageTimeZoneOsVersion()", "another component")
        ]:
            with self.subTest(edit=replacement):
                edited = {**self.block, "text": self.block["text"].replace(original, replacement)}
                self.assertIsNone(language.extract(self.citation, edited))

    def test_subject_scope_and_section_are_required(self):
        for field, value in [("technique", "T1614"), ("subject", "Some other tool"), ("procedure_id", None)]:
            with self.subTest(field=field):
                self.assertIsNone(language.extract({**self.citation, field:value}, self.block))
        for field, value in [("kind", "paragraph"), ("headings", ["Report", "Gather System Information"]),
                             ("headings", ["RedLine Stealer Deep Dive", "Other utility", "Gather System Information"])]:
            with self.subTest(field=field):
                self.assertIsNone(language.extract(self.citation, {**self.block, field:value}))

    def test_different_signal_remains_an_open_discrepancy(self):
        block = deepcopy(self.block)
        block["text"] = "The system might use a different language."
        analysis = language.analyze(self.citation, [block], self.profile)
        self.assertEqual(analysis["claims"], [])
        self.assertEqual(analysis["dispositions"][0]["status"], "discrepancy_open")
        self.assertEqual(analysis["mappings"][0]["support"], "unresolved")


if __name__ == "__main__":
    unittest.main()
