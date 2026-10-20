"""Persistence and source boundaries; only extraction is a declared test double."""
import importlib
from contextlib import closing
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from mc_mvp import History, Compiler


class ScriptedProvider:
    provider_info = {"kind": "scripted_test_double", "name": "pipeline-tests", "version": "1"}

    def __init__(self, outputs):
        self.outputs = outputs

    def extract(self, source, *, contract):
        output = self.outputs[source["id"]]
        if isinstance(output, Exception):
            raise output
        return output


def source(id, text="Valve A is closed.", system="inspection", available=0):
    return {"id": id, "content": text, "available_at": available, "source_system": system}


def claim(id="c1", value=False, revision=1, subject="valve-a", start=0, end=None, quote="Valve A is closed.", **extra):
    return dict(id=id, subject=subject, predicate="open", value=value, scope="plant-1",
                revision=revision, valid_time=[start, end], quote=quote, **extra)


def extraction(source_id, claims=(), aliases=()):
    return {"schema_version": "mc-extraction/1", "source_id": source_id,
            "claims": list(claims), "aliases": list(aliases)}


def query(id="open", subject="valve-a", predicate="open", scope="plant-1"):
    return dict(id=id, subject=subject, predicate=predicate, scope=scope)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        try:
            self.WorldSession = importlib.import_module("mc_world.pipeline").WorldSession
        except (ImportError, AttributeError):
            self.fail("WorldSession implementation does not yet exist")

    def session(self, outputs):
        return self.WorldSession(self.directory, ScriptedProvider(outputs))

    def row(self, envelope, id="open"):
        return envelope["world"]["assessments"]["shared:" + id]

    def seed(self, outputs=None):
        sess = self.session(outputs or {"s1": extraction("s1", [claim()])})
        sess.ensure_queries([query()], evaluation_time=0)
        return sess, sess.advance([source("s1")], evaluation_time=10, checkpoint="first")

    def test_native_history_reopen_keeps_prefix_and_receipts(self):
        sess, first = self.seed()
        history = History(self.directory / "history.sqlite3")
        self.assertGreater(first["world"]["history_prefix"], 1)
        self.assertEqual(history.replay(first["snapshot_id"])["semantic_digest"], first["world"]["semantic_digest"])
        self.assertEqual(self.row(first)["value"], [False])
        self.assertEqual(self.row(first)["dimensions"]["validation"], "provisional")
        reopened = self.session({})
        self.assertEqual(reopened.current(), first)
        self.assertEqual(reopened.snapshot(first["snapshot_id"]), first)
        self.assertEqual(reopened.current()["history_id"], sess.current()["history_id"])

    def test_late_lower_revision_does_not_replace_later_valid_fact(self):
        outputs = {"s1": extraction("s1", [claim(revision=4, start=5)]),
                   "s2": extraction("s2", [claim(value=True, revision=2)])}
        sess, first = self.seed(outputs)
        prefix = History(self.directory / "history.sqlite3").events
        second = sess.advance([source("s2")], evaluation_time=10, checkpoint="late")
        self.assertEqual(self.row(second)["value"], [False])
        self.assertEqual(History(self.directory / "history.sqlite3").events[:first["world"]["history_prefix"]],
                         prefix)

    def test_complete_batch_rejection_retains_raw_custody_without_history_mutation(self):
        outputs = {"s1": extraction("s1", [claim()]), "good": extraction("good", [claim(revision=2)]),
                   "bad": extraction("bad", [claim(quote="This quote does not occur")])}
        sess, first = self.seed(outputs)
        before = History(self.directory / "history.sqlite3").events
        with self.assertRaises(ValueError):
            sess.advance([source("good"), source("bad")], evaluation_time=10, checkpoint="bad-batch")
        self.assertEqual(History(self.directory / "history.sqlite3").events, before)
        self.assertEqual(self.session({}).current(), first)
        custody = sess.audit()
        self.assertTrue(any(r["source"]["id"] == "bad" for r in custody["sources"]))
        self.assertTrue(any(r["status"] == "rejected" for r in custody["batches"]))
        self.assertTrue(any(r.get("response", {}).get("source_id") == "bad" for r in custody["extraction_calls"]))

    def test_duplicate_delivery_is_idempotent_and_collision_rejected(self):
        sess, first = self.seed()
        duplicate = sess.advance([source("s1")], evaluation_time=10, checkpoint="again")
        self.assertEqual(duplicate["snapshot_id"], first["snapshot_id"])
        self.assertEqual(duplicate["world"]["history_prefix"], first["world"]["history_prefix"])
        self.assertEqual(len(sess.audit()["extraction_calls"]), 1)
        with self.assertRaises(ValueError):
            sess.advance([source("s1", "different")], evaluation_time=10, checkpoint="collision")

    def test_duplicate_compilations_are_accounted_without_overwriting_snapshot(self):
        sess, first = self.seed()
        before = len(sess.audit().get("executions", []))
        for checkpoint in ("repeat-1", "repeat-2"):
            sess.advance([source("s1")], evaluation_time=10, checkpoint=checkpoint)
        executions = sess.audit().get("executions", [])
        self.assertEqual(len(executions), before + 2)
        self.assertEqual(executions[-1]["checkpoint"], "repeat-2")
        self.assertIn("shared:open", executions[-1]["execution_stats"]["reused"])
        self.assertEqual(executions[-1]["history_scan_events"], first["world"]["history_prefix"])
        self.assertGreaterEqual(executions[-1]["compile_elapsed_ns"], 0)
        self.assertGreaterEqual(executions[-1]["history_clone_elapsed_ns"], 0)
        self.assertGreaterEqual(executions[-1]["verification_elapsed_ns"], 0)
        self.assertEqual(sess.snapshot(first["snapshot_id"]), first)

    def test_independent_source_conflict_survives_one_source_correction(self):
        outputs = {"s1": extraction("s1", [claim()]), "s2": extraction("s2", [claim(value=True)]),
                   "s3": extraction("s3", [claim(value=False, revision=2,
                          correction_of={"source_id": "s1", "claim_id": "c1"})])}
        sess, _ = self.seed(outputs)
        contested = sess.advance([source("s2", system="other")], evaluation_time=10, checkpoint="conflict")
        self.assertEqual(self.row(contested)["dimensions"]["conflict"], "contested")
        self.assertFalse(self.row(contested)["established"])
        corrected = sess.advance([source("s3")], evaluation_time=10, checkpoint="correction")
        self.assertEqual(self.row(corrected)["dimensions"]["conflict"], "contested")

    def test_wrong_entity_or_wrong_source_correction_rejected(self):
        for wrong in (dict(subject="valve-b"), dict()):
            with self.subTest(wrong=wrong), tempfile.TemporaryDirectory() as directory:
                self.directory = Path(directory)
                outputs = {"s1": extraction("s1", [claim()]), "s2": extraction("s2", [claim(
                    revision=2, correction_of={"source_id": "s1", "claim_id": "c1"}, **wrong)])}
                sess, first = self.seed(outputs)
                with self.assertRaises(ValueError):
                    sess.advance([source("s2", system="inspection" if wrong else "other")],
                                 evaluation_time=10, checkpoint="wrong")
                self.assertEqual(sess.current(), first)

    def test_expiry_does_not_resurrect_old_revision(self):
        outputs = {"s1": extraction("s1", [claim()]), "s2": extraction("s2", [claim(
            value=True, revision=2, start=5, end=20)])}
        sess, _ = self.seed(outputs)
        sess.advance([source("s2")], evaluation_time=10, checkpoint="new")
        expired = sess.advance([], evaluation_time=20, checkpoint="expiry")
        self.assertEqual(self.row(expired)["value"], [True])
        self.assertEqual(self.row(expired)["dimensions"]["freshness"], "stale")
        self.assertFalse(self.row(expired)["established"])

    def test_new_query_uses_retained_history_and_scope_is_not_crossed(self):
        sess, _ = self.seed()
        expanded = sess.ensure_queries([query("other", scope="plant-2"), query("again")], evaluation_time=10)
        self.assertEqual(self.row(expanded, "again")["value"], [False])
        self.assertFalse(self.row(expanded, "other")["established"])
        self.assertEqual(len(sess.audit()["extraction_calls"]), 1)

    def test_alias_continuity_then_ambiguity_is_unresolved(self):
        alias = dict(id="a1", alias="west-valve", entity="valve-a", scope="plant-1",
                     valid_time=[0, None], revision=1, quote="Valve A is closed.")
        outputs = {"s1": extraction("s1", [claim()], [alias]),
                   "s2": extraction("s2", [], [dict(alias, entity="valve-b")])}
        sess, _ = self.seed(outputs)
        bound = sess.ensure_queries([query("by-alias", subject="west-valve")], evaluation_time=10)
        self.assertEqual(self.row(bound, "by-alias")["value"], [False])
        ambiguous = sess.advance([source("s2", system="other")], evaluation_time=10, checkpoint="ambiguous")
        self.assertFalse(self.row(ambiguous, "by-alias")["established"])
        self.assertEqual(ambiguous["query_resolution"]["by-alias"]["status"], "ambiguous")

    def test_incremental_stats_are_real_and_unchanged_query_reuses(self):
        outputs = {"s1": extraction("s1", [claim(), claim(id="c2", subject="valve-b")]),
                   "s2": extraction("s2", [claim(value=True, revision=2)])}
        sess, _ = self.seed(outputs)
        sess.ensure_queries([query("stable", subject="valve-b")], evaluation_time=10)
        changed = sess.advance([source("s2")], evaluation_time=10, checkpoint="changed")
        self.assertIn("shared:stable", changed["world"]["execution_stats"]["reused"])
        self.assertIn("shared:open", changed["world"]["execution_stats"]["recomputed"])
        native = Compiler().compile(History(self.directory / "history.sqlite3"), evaluation_time=10)
        self.assertEqual(native["semantic_digest"], changed["world"]["semantic_digest"])

    def test_provider_failure_is_captured_and_future_source_rejected(self):
        sess = self.session({"s1": RuntimeError("provider offline")})
        with self.assertRaises(ValueError):
            sess.advance([source("s1", available=11)], evaluation_time=10, checkpoint="future")
        with self.assertRaises(RuntimeError):
            sess.advance([source("s1")], evaluation_time=10, checkpoint="offline")
        self.assertEqual(sess.audit()["extraction_calls"][-1]["error"]["message"], "provider offline")
        self.assertEqual(len(History(self.directory / "history.sqlite3").events), 0)

    def test_provider_can_resolve_correction_from_captured_prior_registry(self):
        sess, _ = self.seed()

        class Corrector(ScriptedProvider):
            last_call = {"capture_dir": "engineering-test", "usage_events": [{"tokens": 7}]}

            def extract(self, raw, *, contract):
                prior = contract.get("prior_admissions", [])
                if not prior:
                    return extraction(raw["id"], [claim(value=True, revision=2,
                        correction_of={"source_id": "unknown", "claim_id": "unknown"})])
                return extraction(raw["id"], [claim(value=True, revision=2,
                    correction_of={"source_id": prior[0]["source_id"], "claim_id": prior[0]["claims"][0]["id"]})])

        sess = self.WorldSession(self.directory, Corrector({}))
        try:
            updated = sess.advance([source("s2")], evaluation_time=10, checkpoint="correction")
        except ValueError as exc:
            self.fail("Source-grounded correction requires a prior registry: " + str(exc))
        self.assertEqual(self.row(updated)["value"], [True])
        call = sess.audit()["extraction_calls"][-1]
        self.assertEqual(call["contract"]["prior_admissions"][0]["source_id"], "s1")
        self.assertEqual(call["provider_capture"]["usage_events"], [{"tokens": 7}])

    def test_crashed_provider_start_remains_in_audit(self):
        sess = self.session({"s1": RuntimeError("offline")})
        with self.assertRaises(RuntimeError):
            sess.advance([source("s1")], evaluation_time=10, checkpoint="failed")
        self.assertTrue(any(e["kind"] == "extraction_started" for e in sess.audit()["entries"]))

    def test_accepted_source_tampering_cannot_change_future_mapping(self):
        sess, _ = self.seed()
        with closing(sqlite3.connect(self.directory / "history.sqlite3")) as db, db:
            payload = json.loads(db.execute("SELECT payload FROM world_sources WHERE id='s1'").fetchone()[0])
            payload["extraction"]["claims"][0]["subject"] = "valve-b"
            db.execute("DROP TRIGGER immutable_world_sources_UPDATE")
            db.execute("UPDATE world_sources SET payload=? WHERE id='s1'", (json.dumps(payload),))
        with self.assertRaises(ValueError):
            sess.ensure_queries([query("forged", subject="valve-b")], evaluation_time=10)

    def test_envelope_metadata_tampering_cannot_reverse_evaluation_time(self):
        sess, _ = self.seed()
        with closing(sqlite3.connect(self.directory / "history.sqlite3")) as db, db:
            seq, raw = db.execute("SELECT seq,payload FROM world_runs ORDER BY seq DESC LIMIT 1").fetchone()
            payload = json.loads(raw)
            payload["evaluation_time"] = 0
            db.execute("DROP TRIGGER immutable_world_runs_UPDATE")
            db.execute("UPDATE world_runs SET payload=? WHERE seq=?", (json.dumps(payload), seq))
        with self.assertRaises(ValueError):
            sess.current()
        with self.assertRaises(ValueError):
            sess.advance([], evaluation_time=1, checkpoint="backwards")

    def test_missing_accepted_source_or_snapshot_tail_is_detected(self):
        for table in ("world_sources", "world_runs"):
            with self.subTest(table=table), tempfile.TemporaryDirectory() as directory:
                self.directory = Path(directory)
                sess, _ = self.seed()
                with closing(sqlite3.connect(self.directory / "history.sqlite3")) as db, db:
                    db.execute("DROP TRIGGER immutable_" + table + "_DELETE")
                    if table == "world_runs":
                        db.execute("DELETE FROM world_runs WHERE seq=(SELECT MAX(seq) FROM world_runs)")
                    else:
                        db.execute("DELETE FROM world_sources")
                with self.assertRaises(ValueError):
                    sess.current()


if __name__ == "__main__":
    unittest.main()
