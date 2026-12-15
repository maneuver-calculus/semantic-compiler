import json
import tempfile
import unittest
from pathlib import Path

try:
    from mc_corpus import publish
except ImportError:
    publish = None


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(publish, "snapshot publisher is required")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = {"catalog": [{"id": "a"}]}

    def release(self):
        return publish.save(self.root, self.data, {"scope": "unit fixture"},
                            {"packet.md": "# Packet\n", "packet.html": "<h1>Packet</h1>"})

    def test_identical_publications_are_idempotent(self):
        path = self.release()
        self.assertEqual(self.release(), path)
        self.assertEqual((self.root / "CURRENT").read_text().strip(), path.name)
        manifest = publish.verify(path)
        self.assertEqual(manifest["counts"]["catalog"], 1)

    def test_corrupt_prior_release_is_detected_on_repeat_publish(self):
        path = self.release()
        (path / "catalog.jsonl").write_text("{}\n")
        with self.assertRaises(ValueError):
            self.release()
        with self.assertRaises(ValueError):
            publish.verify(path)

    def test_modified_manifest_is_detected(self):
        path = self.release()
        manifest = json.loads((path / "manifest.json").read_text())
        manifest["scope"] = "wider"
        (path / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):
            publish.verify(path)

    def test_failed_serialization_preserves_head(self):
        path = self.release()
        self.data["catalog"].append({"bad": object()})
        with self.assertRaises(TypeError):
            self.release()
        self.assertEqual((self.root / "CURRENT").read_text().strip(), path.name)
        publish.verify(path)
