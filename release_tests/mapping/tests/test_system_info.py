"""Synthetic two-sentence binding checks for reported host metadata."""
import json
import unittest
from pathlib import Path
from mc_corpus.pipeline import SAMPLE

try:
    from mc_corpus import system_info
except ImportError:
    system_info = None


CASE = {"technique": "T1082", "procedure_id": "example", "id": "example-citation",
        "url": "https://example.org/report", "subject": "Example"}
TEXT = ("In the main task, Example first generates a victim identifier, <victimID>, "
        "to be used in reports. The ID is computed from <machine name>.")


class SystemInfoTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(system_info, "system information case policy is required")
        self.profile = json.loads((SAMPLE /
                                   "system-info.profile.json").read_text())

    def evaluate(self, text=TEXT, heading="Example backdoor", citation=CASE):
        block = {"id": "passage", "edition": "0" * 64, "locator": "/article/p[2]",
                 "headings": [heading], "text": text, "kind": "paragraph"}
        return system_info.analyze(citation, [block], self.profile)

    def test_machine_name_is_a_reported_identifier_input(self):
        result = self.evaluate()
        claim, = result["claims"]
        self.assertEqual(claim["object"], "machine name")
        self.assertEqual(claim["quote"], TEXT[claim["start"]:claim["end"]])
        self.assertEqual(claim["quote"], "<machine name>")
        self.assertEqual(claim["modality"], "reported_behavior")
        subject = claim["field_evidence"]["subject"]
        self.assertEqual(TEXT[subject["start"]:subject["end"]], "Example")
        assertion, = result["mappings"]
        self.assertEqual(assertion["support"], "partial")
        self.assertIsNone(assertion["elements"]["P"]["claim_id"])
        self.assertEqual(assertion["elements"]["Q"]["claim_id"], claim["id"])

    def test_requires_both_sentences_and_matching_software(self):
        for text in (TEXT.replace("Example", "AnotherProgram"), TEXT.replace("The ID", "The score"),
                     TEXT.replace("is computed", "is never computed"), TEXT.replace("name>", "time zone>"),
                     TEXT.split(". ")[1], "It is possible that " + TEXT, TEXT[:-1] + " if enabled."):
            with self.subTest(text=text):
                self.assertEqual(self.evaluate(text)["claims"], [])
        self.assertEqual(self.evaluate(heading="Other tool")["claims"], [])
        self.assertEqual(self.evaluate(citation={**CASE, "technique":"T1124"})["claims"], [])
