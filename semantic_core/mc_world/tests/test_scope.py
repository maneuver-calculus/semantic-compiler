"""Abstract transfer requirements classified without runtime capability evidence."""
import hashlib
import importlib
import inspect
import json
from pathlib import Path
import tempfile
import unittest


ROOT = next(parent for parent in Path(__file__).resolve().parents if
            (parent / 'docs/experiment-plans/2026-09-30-world-state-round/capability-envelope.json').is_file())
ENVELOPE = ROOT / "docs/experiment-plans/2026-09-30-world-state-round/capability-envelope.json"
ENVELOPE_SHA256 = "d80f0084d94d680445d3d2a9fbd9c99f596536e68370c4e2b5b4531096473b66"


class ScopeTests(unittest.TestCase):
    def setUp(self):
        try:
            self.api = importlib.import_module("mc_world.scope")
        except ModuleNotFoundError:
            self.fail("Frozen transfer scope classification has not been implemented")
        self.envelope = self.api.freeze_envelope(ENVELOPE, expected_sha256=ENVELOPE_SHA256)
        self.requirements = {"capabilities": ["entities_and_aliases", "time_bounded_state", "operational_decisions_from_evidence"],
                             "input_formats": ["text/plain"], "domain": "cybersecurity", "offline": True,
                             "finite": True, "source_cited": True, "acyclic_support": True,
                             "decision_operators": ["all", "any", "explicit_negative"]}

    def test_in_envelope_unsupported_is_failure(self):
        classification = self.api.classify_scope(self.requirements, self.envelope)
        self.assertEqual(classification["scope_status"], "IN_SCOPE")
        result = self.api.evaluate_transfer(classification, envelope=self.envelope, supported=False, succeeded=False)
        self.assertEqual(result["transfer_status"], "TRANSFER_FAILURE")
        self.assertEqual(result["scope_status"], "IN_SCOPE")
        self.assertEqual(classification["envelope_sha256"], ENVELOPE_SHA256)

    def test_outside_envelope_never_evaluated_even_when_runtime_supports_it(self):
        self.requirements["capabilities"].append("live_operational_execution")
        classification = self.api.classify_scope(self.requirements, self.envelope)
        for supported, succeeded in [(True, True), (False, False)]:
            result = self.api.evaluate_transfer(classification, envelope=self.envelope, supported=supported, succeeded=succeeded)
            self.assertEqual(result["scope_status"], "OUT_OF_SCOPE")
            self.assertEqual(result["transfer_status"], "TRANSFER_NOT_EVALUATED")
        self.assertIn("capability:live_operational_execution", classification["outside_requirements"])

    def test_runtime_metadata_is_not_an_input_to_scope(self):
        self.assertEqual(list(inspect.signature(self.api.classify_scope).parameters), ["requirements", "envelope"])
        for key in ("supported", "implementation_support", "observed_performance"):
            with self.assertRaises(ValueError):
                self.api.classify_scope({**self.requirements, key: False}, self.envelope)

    def test_fabricated_out_of_scope_receipt_cannot_evade_failure(self):
        forged = {"schema_version": "mc-world.transfer-classification.v1", "scope_status": "OUT_OF_SCOPE"}
        with self.assertRaises(ValueError):
            self.api.evaluate_transfer(forged, envelope=self.envelope, supported=False, succeeded=False)

    def test_classification_status_and_nested_requirements_are_immutable(self):
        classification = self.api.classify_scope(self.requirements, self.envelope)
        with self.assertRaises(TypeError):
            classification["scope_status"] = "OUT_OF_SCOPE"
        requirements = classification["requirements"]
        requirements["capabilities"].append("live_operational_execution")
        self.assertNotIn("live_operational_execution", classification["requirements"]["capabilities"])

    def test_altered_receipt_is_rederived_from_frozen_requirements(self):
        classification = self.api.classify_scope(self.requirements, self.envelope)
        for key, value in [("scope_status", "OUT_OF_SCOPE"), ("envelope_sha256", "0" * 64),
                           ("requirements_sha256", "0" * 64), ("outside_requirements", ["finite:false"])]:
            with self.subTest(key=key):
                forged = classification.as_dict()
                forged[key] = value
                receipt = self.api.ScopeClassification(json.dumps(forged, sort_keys=True, separators=(",", ":")))
                with self.assertRaises(ValueError):
                    self.api.evaluate_transfer(receipt, envelope=self.envelope, supported=False, succeeded=False)

    def test_boundedness_and_formats_classify_against_abstract_envelope(self):
        for key, value, expected in [("domain", "medicine", "domain:medicine"),
                                     ("offline", False, "offline:false"),
                                     ("finite", False, "finite:false"),
                                     ("acyclic_support", False, "acyclic_support:false"),
                                     ("input_formats", ["image/png"], "input_format:image/png"),
                                     ("decision_operators", ["unbounded_recursive"], "decision_operator:unbounded_recursive")]:
            with self.subTest(key=key):
                result = self.api.classify_scope({**self.requirements, key: value}, self.envelope)
                self.assertEqual(result["scope_status"], "OUT_OF_SCOPE")
                self.assertIn(expected, result["outside_requirements"])

    def test_frozen_hash_and_pre_authoring_declaration_required(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "envelope.json"
            content = ENVELOPE.read_bytes()
            path.write_bytes(content + b" ")
            with self.assertRaises(ValueError):
                self.api.freeze_envelope(path, expected_sha256=ENVELOPE_SHA256)
            payload = json.loads(content)
            payload["transfer_author_started"] = True
            raw = json.dumps(payload).encode()
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                self.api.freeze_envelope(path, expected_sha256=hashlib.sha256(raw).hexdigest())

    def test_direct_envelope_construction_cannot_bypass_pre_authoring_check(self):
        document = json.loads(ENVELOPE.read_bytes())
        document["transfer_author_started"] = True
        raw = json.dumps(document).encode()
        envelope = self.api.FrozenEnvelope(raw, hashlib.sha256(raw).hexdigest())
        with self.assertRaises(ValueError):
            self.api.classify_scope(self.requirements, envelope)

    def test_no_unknown_missing_or_implicit_requirements_accepted(self):
        with self.assertRaises(ValueError):
            self.api.classify_scope({}, self.envelope)
        with self.assertRaises(ValueError):
            self.api.classify_scope({**self.requirements, "offline": "yes"}, self.envelope)
        self.requirements["capabilities"].append("probabilistic_causal_identification")
        self.assertEqual(self.api.classify_scope(self.requirements, self.envelope)["scope_status"], "OUT_OF_SCOPE")


if __name__ == "__main__":
    unittest.main()
