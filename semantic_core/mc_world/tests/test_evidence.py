"""Real on-disk evidence boundary probes; no participant or oracle models."""
import base64
from contextlib import closing
import hashlib
import importlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        # A missing component is a deliberate assertion failure in the RED run.
        try:
            self.api = importlib.import_module("mc_world.evidence")
        except ModuleNotFoundError:
            self.fail("EvidenceService has not been implemented")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        self.sources = [
            {"id": "record-a", "content": "Alpha café\r\nstatus=unknown\n", "available_at": 0},
            {"id": "record-b", "content": "Alpha corroboration\n", "available_at": 2},
            {"id": "record-c", "content": "Beta status=unknown\n", "available_at": 0,
             "media_type": "text/plain", "source_system": "inventory"},
        ]

    def service(self, name="mc", **kwargs):
        return self.api.EvidenceService(self.directory / name, self.sources, arm=name, **kwargs)

    def test_release_exact_bytes_and_arm_parity(self):
        mc, control = self.service(), self.service("control")
        for service in (mc, control):
            self.assertEqual(service.read("record-a"), self.api.NO_RECORD)
            service.release(0)
        for method, args in [("list_sources", ()), ("read", ("record-a",)),
                             ("search", ("ALPHA",)), ("request", ("alpha",))]:
            self.assertEqual(getattr(mc, method)(*args), getattr(control, method)(*args))
        self.assertEqual(mc.read("record-a").encode("utf-8"), b"Alpha caf\xc3\xa9\r\nstatus=unknown\n")
        self.assertEqual([r["id"] for r in json.loads(mc.list_sources())], ["record-a", "record-c"])

    def test_future_unknown_and_paths_are_opaque(self):
        service = self.service()
        service.release(0)
        for candidate in ("record-b", "missing", "../record-a", "C:\\record-a", "control/record-a", "record-a/.."):
            self.assertEqual(service.read(candidate), "No additional responsive record is available through this interface.")
            self.assertEqual(service.request("id:" + candidate), self.api.NO_RECORD)
        self.assertEqual(service.search("corroboration"), self.api.NO_RECORD)
        service.release(2)
        self.assertEqual(service.read("record-b"), "Alpha corroboration\n")
        self.assertEqual(json.loads(service.request("id:record-b"))[0]["content"], "Alpha corroboration\n")

    def test_lexical_and_matching_no_inferences_or_empty_wildcards(self):
        service = self.service()
        service.release(0)
        self.assertEqual([s["id"] for s in json.loads(service.search("alpha unknown"))], ["record-a"])
        self.assertEqual(service.search("safe"), self.api.NO_RECORD)
        self.assertEqual(service.search(""), self.api.NO_RECORD)
        self.assertEqual(service.request("***"), self.api.NO_RECORD)
        self.assertNotIn("content", json.loads(service.search("alpha"))[0])
        self.assertEqual(json.loads(service.request("alpha"))[0]["content"], self.sources[0]["content"])

    def test_malformed_json_values_remain_opaque_and_are_charged(self):
        service = self.service()
        service.release(0)
        for candidate in (None, True, 123, ["record-a"], {"id": "record-a"}, "\ud800"):
            self.assertEqual(service.read(candidate), self.api.NO_RECORD)
            self.assertEqual(service.search(candidate), self.api.NO_RECORD)
        audit = self.service().audit()
        self.assertEqual(audit["accepted_calls"], 12)
        self.assertEqual(audit["events"][-1]["arguments"], {"query": "\ud800"})

    def test_duplicate_delivery_keeps_lineage_and_collision_rejects(self):
        self.sources.append(dict(self.sources[0]))
        service = self.service()
        service.release(0)
        self.assertEqual(len(json.loads(service.list_sources())), 2)
        self.assertEqual(service.audit()["source_deliveries"], 4)
        self.assertEqual(service.audit()["unique_sources"], 3)
        self.sources.append({**self.sources[0], "content": "Changed"})
        with self.assertRaises(ValueError):
            self.service("control")

    def test_input_sources_copied_and_only_raw_metadata_admitted(self):
        service = self.service()
        self.sources[0]["content"] = "mutated in caller"
        service.release(0)
        self.assertEqual(service.read("record-a"), "Alpha café\r\nstatus=unknown\n")
        with self.assertRaises(ValueError):
            self.api.EvidenceService(self.directory / "oracle", [{**self.sources[0], "truth": True}], arm="mc")
        with self.assertRaises(ValueError):
            self.api.EvidenceService(self.directory / "path", [{**self.sources[0], "id": "../key"}], arm="mc")

    def test_restart_preserves_call_ceiling_and_logs_rejected_calls(self):
        service = self.service(max_calls=2)
        service.release(0)
        service.read("record-a")
        reopened = self.service(max_calls=2)
        self.assertEqual(reopened.read("record-a"), self.sources[0]["content"])
        self.assertEqual(service.read("record-a"), self.api.CALL_LIMIT)
        restarted = self.service(max_calls=2)
        audit = restarted.audit()
        self.assertEqual(audit["attempted_calls"], 3)
        self.assertEqual(audit["accepted_calls"], 2)
        self.assertEqual(audit["events"][-1]["private_reason"], "call_limit")
        with self.assertRaises(self.api.EvidenceIntegrityError):
            self.service(max_calls=20)

    def test_capture_exact_requests_responses_and_raw_source_spans(self):
        service = self.service()
        service.release(0)
        response = service.read("record-a")
        event = service.audit()["events"][-1]
        wire = base64.b64decode(event["response_base64"])
        self.assertEqual(wire, response.encode("utf-8"))
        self.assertEqual(event["arguments"], {"source_id": "record-a"})
        self.assertEqual(event["response_sha256"], hashlib.sha256(wire).hexdigest())
        self.assertEqual(event["response_bytes"], 28)
        self.assertEqual(event["returned_spans"], [{"source_id": "record-a", "start": 0, "end": 28,
                                                  "source_sha256": hashlib.sha256(wire).hexdigest()}])
        self.assertFalse(event["truncated"])
        service.read("record-a")
        audit = service.audit()
        self.assertEqual(audit["source_exposure_bytes"], 56)
        self.assertEqual(audit["repeated_source_bytes"], 28)
        self.assertEqual(audit["released_source_ids"], ["record-a", "record-c"])

    def test_release_is_monotone_even_after_restart(self):
        service = self.service()
        service.release(2)
        service.release(2)
        with self.assertRaises(ValueError):
            self.service().release(1)
        self.assertEqual(self.service().read("record-b"), "Alpha corroboration\n")

    def test_corpus_and_arm_changes_rejected_on_reopen(self):
        service = self.service()
        service.release(0)
        with self.assertRaises(self.api.EvidenceIntegrityError):
            self.api.EvidenceService(self.directory / "mc", self.sources, arm="control")
        self.sources[0]["content"] += "forged"
        with self.assertRaises(self.api.EvidenceIntegrityError):
            self.service()

    def test_log_tampering_and_truncation_detected_before_next_exposure(self):
        for mutation in ("UPDATE events SET payload='{}' WHERE sequence=2", "DELETE FROM events WHERE sequence=2"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as directory:
                service = self.api.EvidenceService(directory, self.sources, arm="mc")
                service.release(0)
                service.read("record-a")
                with closing(sqlite3.connect(Path(directory) / "evidence.sqlite3")) as connection, connection:
                    connection.execute(mutation)
                with self.assertRaises(self.api.EvidenceIntegrityError):
                    service.read("record-a")
                with self.assertRaises(self.api.EvidenceIntegrityError):
                    self.api.EvidenceService(directory, self.sources, arm="mc")


if __name__ == "__main__":
    unittest.main()
