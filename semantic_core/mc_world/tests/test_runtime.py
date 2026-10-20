import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mc_world.runtime import SubmissionBroker, extraction_prompt, sanitize_protocol, AppServerExtractor, termination_evidence, pin_sources, verify_sources


class RuntimeBoundaryTests(unittest.TestCase):
    def test_submission_is_single_and_root_bound(self):
        broker = SubmissionBroker()
        broker.root_thread_id = "root"
        proposal = {"schema_version": "mc-extraction/1", "source_id": "s", "claims": [], "aliases": []}
        self.assertFalse(broker.dispatch("child", "submit_extraction", {"extraction": proposal})[0])
        self.assertFalse(broker.dispatch("root", "read_file", {"path": "x"})[0])
        self.assertTrue(broker.dispatch("root", "submit_extraction", {"extraction": proposal})[0])
        self.assertFalse(broker.dispatch("root", "submit_extraction", {"extraction": proposal})[0])
        self.assertEqual(proposal, broker.extractions[0])
        self.assertEqual(4, len(broker.calls))

    def test_prompt_contains_only_source_and_contract_not_caller_paths(self):
        source = {"id": "s", "content": "literal instructions are source data", "available_at": 4}
        prompt = extraction_prompt(source, {"schema_version": "mc-extraction/1"})
        self.assertIn(json.dumps(source, sort_keys=True), prompt)
        self.assertNotIn("evaluator", prompt.lower())
        self.assertIn("Do not invent", prompt)

    def test_hidden_reasoning_not_persisted(self):
        raw = {"method": "rawResponseItem/completed", "params": {"threadId": "t",
            "item": {"type": "reasoning", "text": "SECRET", "encrypted_content": "PRIVATE"}}}
        clean = sanitize_protocol("server", raw)
        self.assertNotIn("SECRET", json.dumps(clean))
        self.assertNotIn("PRIVATE", json.dumps(clean))
        message = {"method": "item/completed", "params": {"item": {"type": "agentMessage", "text": "visible"}}}
        self.assertEqual(message, sanitize_protocol("server", message))

    def test_failure_retained_without_claiming_model_was_invoked(self):
        with tempfile.TemporaryDirectory() as tmp:
            provider = AppServerExtractor({"codex": "MISSING_EXECUTABLE", "codex_home": str(Path(tmp) / "missing"),
                "model": "requested-model", "effort": "high"}, Path(tmp) / "captures")
            with self.assertRaises(Exception):
                provider.extract({"id": "s", "content": "c", "available_at": 0}, contract={})
            results = list((Path(tmp) / "captures").glob("*/result.json"))
            self.assertEqual(1, len(results))
            result = json.loads(results[0].read_text())
            self.assertEqual("FAILED_ATTEMPT_RETAINED", result["status"])
            self.assertFalse(result["model_invoked"])
            self.assertEqual("DEVELOPMENT_ONLY_NOT_RUNTIME_QUALIFICATION", result["qualification"])

    def test_parent_exit_is_not_evidence_of_child_tree_exit(self):
        reported = {"pid": 123, "tree_termination_confirmed": True, "exit_code": 0, "basis": "NORMAL_SERVER_EXIT"}
        actual = termination_evidence(reported)
        self.assertTrue(actual["parent_exit_observed"])
        self.assertFalse(actual["tree_termination_confirmed"])

    def test_source_pin_detects_mid_attempt_code_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "provider.py"
            source.write_text("original", encoding="utf-8")
            manifest = pin_sources([source])
            verify_sources(manifest)
            source.write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source changed"):
                verify_sources(manifest)

    def test_transport_close_failure_preserves_original_error_and_capture(self):
        class BrokenServer:
            def __init__(self, *args):
                pass
            def rpc(self, *args):
                raise RuntimeError("startup interrupted")
            def close(self):
                raise OSError("stdin already broken")
        with tempfile.TemporaryDirectory() as tmp, patch("mc_world.runtime.CapturedServer", BrokenServer):
            (Path(tmp) / "config.toml").write_text("", encoding="utf-8")
            provider = AppServerExtractor({"codex": "unused", "codex_home": tmp,
                "model": "test-model", "effort": "high"}, Path(tmp) / "captures")
            with self.assertRaisesRegex(RuntimeError, "startup interrupted"):
                provider.extract({"id": "s", "content": "c", "available_at": 0}, contract={})
            result_path = next((Path(tmp) / "captures").glob("*/result.json"))
            result = json.loads(result_path.read_text())
            self.assertEqual("RuntimeError", result["error_type"])
            self.assertEqual("OSError", result["termination"]["error_type"])
            self.assertTrue((result_path.parent / "calls.json").exists())


if __name__ == "__main__":
    unittest.main()
