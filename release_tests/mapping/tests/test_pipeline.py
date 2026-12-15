import copy
import unittest

try:
    from mc_corpus import pipeline
except ImportError:
    pipeline = None


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(pipeline, "connected evidence stage required")
        self.t = {"citations": [{"id": "c", "url": "https://example.org/a",
                                 "subject_id": "s", "procedure_id": "p", "technique_id": "t"}],
                  "catalog": [{"id": key} for key in ["s", "p", "t"]],
                  "retrievals": [{"citation_id": "c", "status": "accepted", "edition": "e"}],
                  "passages": [{"id": "b", "edition": "e", "locator": "/p[1]"}],
                  "claims": [{"id": "a", "citation_id": "c", "block_id": "b", "edition": "e",
                              "quote": "timestamp", "start": 4, "end": 13}],
                  "mappings": [{"id": "m", "claim_id": "a", "citation_id": "c",
                                "elements": {"Q": {"claim_id": "a"}}}],
                  "dispositions": [{"id": "d", "citation_id": "c", "block_id": "b",
                                    "claim_ids": ["a"]}]}
        self.full = {"b": {"text": "The timestamp accompanies the data."}}

    def test_valid_trace(self):
        pipeline.validate(self.t, self.full)

    def test_dangling_warrant_wrong_edition_and_partial_inventory(self):
        for field, value in [("claim_id", "missing"), ("citation_id", "other")]:
            broken = copy.deepcopy(self.t)
            broken["mappings"][0][field] = value
            with self.assertRaises(ValueError):
                pipeline.validate(broken, self.full)
        for table, field, value in [("retrievals", "edition", "different"),
                                    ("claims", "quote", "timezone"),
                                    ("dispositions", "block_id", None)]:
            broken = copy.deepcopy(self.t)
            broken[table][0][field] = value
            with self.assertRaises(ValueError):
                pipeline.validate(broken, self.full)
