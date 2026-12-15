"""Offline checks of ATT&CK membership, citation ownership, scope and integrity."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mc_corpus import catalog


class CatalogTests(unittest.TestCase):
    def test_source_attribution_is_bound_to_a_specific_procedure_revision(self):
        data = catalog.load()
        subjects = {obj["id"]: obj for obj in data["subjects"]}
        citations = data["citations"]
        self.assertEqual(len(subjects), 5)
        self.assertEqual({c["subject"] for c in citations}, {"Agent Tesla", "BeaverTail"})
        self.assertEqual(len({c["id"] for c in citations}), 2)
        for citation in citations:
            procedure = subjects[citation["procedure_id"]]
            self.assertEqual(procedure["type"], "relationship")
            self.assertEqual(procedure["revision"], citation["procedure_revision"])
            self.assertEqual(subjects[procedure["target_ref"]]["external_id"], "T1124")
            self.assertEqual(subjects[procedure["source_ref"]]["name"], citation["subject"])
            self.assertEqual(citation["description_marker_count"], 1)
            self.assertIn(citation["title"], citation["bibliography"])
            self.assertIn(citation["citation_key"], procedure["catalog_attribution"])

    def test_interpretation_denominators_and_source_pin(self):
        scope = catalog.load()["scope"]
        self.assertEqual(scope["commit"], catalog.COMMIT)
        self.assertEqual(scope["bundle_sha256"], catalog.BUNDLE_SHA256)
        self.assertEqual(scope["selected_procedures"], 2)
        self.assertEqual(scope["unselected_procedures"], 102)
        self.assertEqual(scope["distinct_technique_and_procedure_urls"], 128)
        self.assertEqual(scope["selected_citation_diagnostics"], [])

    def test_alternate_technique_and_selection_with_unknown_identity(self):
        # The mini bundle has a distinct hash and invented technique solely for this test.
        data = json.loads(catalog.SAMPLE.read_bytes())
        selection = json.loads(catalog.SELECTION.read_bytes())
        technique = next(o for o in data["objects"] if o["type"] == "attack-pattern")
        technique["external_references"][0]["external_id"] = "T9999"
        selection.update(technique="T9999", relationship_ids=selection["relationship_ids"][:1],
                         bibliography_titles={}, selection_basis="Synthetic single-example test")
        procedure = next(o for o in data["objects"] if o["id"] in selection["relationship_ids"])
        procedure["external_references"][0].pop("url")
        collection = {
            "type": "x-mitre-collection", "id": catalog.COLLECTION, "x_mitre_version": catalog.RELEASE,
            "modified": data["collection_revision"],
            "x_mitre_contents": [{"object_ref": o["id"], "object_modified": o["modified"]} for o in data["objects"]],
        }
        bundle = catalog.encode({"id": "bundle--test", "objects": [*data["objects"], collection, *data["markings"]]})
        digest = catalog.sha256(bundle).hexdigest()
        selection["bundle_sha256"] = digest
        with tempfile.TemporaryDirectory() as temp, patch.object(catalog, "BUNDLE_SHA256", digest):
            bundle_path, selection_path = Path(temp) / "bundle.json", Path(temp) / "selection.json"
            bundle_path.write_bytes(bundle)
            selection_path.write_bytes(catalog.encode(selection))
            result = catalog.from_selection(bundle_path, selection_path)
            scope = result["scope"]
            self.assertEqual((scope["technique"], scope["selected_procedures"], scope["eligible_procedures"]),
                             ("T9999", 1, 2))
            citation, = result["citations"]
            self.assertEqual((citation["url"], citation["title"], citation["title_basis"]), (None, None, None))
            self.assertEqual(citation["procedure_id"], selection["relationship_ids"][0])
            self.assertEqual({row["status"] for row in scope["selected_citation_diagnostics"]},
                             {"missing_title", "missing_url"})
            selection["relationship_ids"] = ["relationship--outside-scope"]
            with self.assertRaisesRegex(ValueError, "missing from active procedures"):
                catalog.derive(bundle_path, selection)

    def test_wrong_bundle_and_corrupt_slice_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "corrupt.json"
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "bundle digest mismatch"):
                catalog.derive(path)
            with self.assertRaisesRegex(ValueError, "slice digest mismatch"):
                catalog.load(path)

    def test_diagnostics_keep_citation_edges_even_when_urls_repeat(self):
        data = json.loads(catalog.SAMPLE.read_bytes())
        procedure = next(obj for obj in data["objects"] if obj["type"] == "relationship")
        original = procedure["external_references"][0]
        procedure["external_references"] += [dict(original), {"source_name": "unattached"}]
        procedure["description"] += "(Citation: unmatched marker)"
        projected = catalog.project(data, "synthetic-test")
        rows = [c for c in projected["citations"] if c["procedure_id"] == procedure["id"]]
        self.assertEqual(len({row["id"] for row in rows}), 3)
        self.assertEqual(rows[0]["url"], rows[1]["url"])
        self.assertEqual({d["status"] for d in projected["scope"]["selected_citation_diagnostics"]},
                         {"ambiguous_marker", "missing_url", "missing_title", "unattached_reference", "marker_without_reference"})


if __name__ == "__main__":
    unittest.main()
