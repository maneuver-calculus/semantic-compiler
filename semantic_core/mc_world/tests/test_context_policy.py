"""Offline context-policy, lifecycle and honest usage-coverage checks."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from mc_world.budget import ProductBudget
from mc_world.scored_runtime import (BudgetMonitor, ContextAudit, participant_context_policy,
                                    qualify_context_metering, run_scored_history)


POLICY = {"model_auto_compact_token_limit": 48000, "model_auto_compact_token_limit_scope": "total"}


def usage(incoming, outgoing=5, last_input=None):
    return {"method": "thread/tokenUsage/updated", "params": {"threadId": "root", "turnId": "turn",
        "tokenUsage": {"total": {"inputTokens": incoming, "outputTokens": outgoing,
                                  "totalTokens": incoming + outgoing, "cachedInputTokens": 0},
                       "last": {"inputTokens": incoming if last_input is None else last_input,
                                "outputTokens": outgoing}, "modelContextWindow": 258400}}}


def compaction(method, identity="compact-1", turn="turn"):
    return {"method": "item/" + method, "params": {"threadId": "root", "turnId": turn,
        "item": {"type": "contextCompaction", "id": identity}}}


class ContextPolicyTests(unittest.TestCase):
    def test_allowlist_and_limits_fail_before_creating_outputs(self):
        self.assertEqual({}, participant_context_policy({}, mode="release"))
        config = {"token_limit": 1000000, "participant_context_policy": deepcopy(POLICY)}
        self.assertEqual(POLICY, participant_context_policy(config, mode="engineering"))
        invalid = [None, {}, {**POLICY, "extra": True}, {**POLICY, "compact_prompt": "change"},
                   *[{**POLICY, "model_auto_compact_token_limit": value} for value in (0, -1, True, 1.5, "48000", 1000000)],
                   {**POLICY, "model_auto_compact_token_limit_scope": "unknown"}]
        with tempfile.TemporaryDirectory() as tmp:
            for policy in invalid:
                output = Path(tmp) / "run"
                with self.subTest(policy=policy), self.assertRaises(ValueError):
                    run_scored_history(config={"participant_context_policy": policy}, sources=[], schedule=[],
                        arm="mc", release=None, yardstick_version="v025", output=output)
                self.assertFalse(output.exists())
        for mode in ("release", "development"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "engineering mode"):
                participant_context_policy(config, mode=mode)

    def test_both_arms_deliver_same_policy_and_default_stays_absent(self):
        starts = []
        class CaptureOnlyServer:
            def __init__(self, *args):
                pass
            def rpc(self, method, params):
                if method == "thread/start":
                    starts.append(deepcopy(params))
                    raise ValueError("offline stop after capturing thread/start")
                return {}
            def send(self, message):
                pass
            def close(self):
                return {"tree_termination_confirmed": True}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.toml").write_text("", encoding="utf-8")
            binary = root / "not-executed.exe"
            binary.write_bytes(b"offline fixture")
            config = {"model": "test", "effort": "high", "codex": str(binary), "codex_home": str(root),
                      "participant_context_policy": POLICY}
            with patch("mc_world.scored_runtime.IsolatedServer", CaptureOnlyServer):
                for arm in ("mc", "control"):
                    result = run_scored_history(config=config, sources=[], schedule=[], arm=arm, release=None,
                        output=root / arm, yardstick_version="v025")
                    self.assertIn("offline stop", result["error"])
                    captured = json.loads((root / arm / "invocation.json").read_text(encoding="utf-8"))
                    self.assertEqual(starts[-1]["config"], captured["start"]["config"])
                    self.assertEqual(POLICY, result["participant_context_policy"])
                self.assertEqual(starts[0]["config"], starts[1]["config"])
                self.assertEqual({"model_reasoning_effort": "high", "project_doc_max_bytes": 0, **POLICY}, starts[0]["config"])
                config.pop("participant_context_policy")
                run_scored_history(config=config, sources=[], schedule=[], arm="control", release=None,
                    output=root / "default", yardstick_version="v025")
                self.assertEqual({"model_reasoning_effort": "high", "project_doc_max_bytes": 0}, starts[-1]["config"])

    def test_paired_compaction_with_zero_or_positive_delta_never_infers_charge(self):
        for during in (100, 140):
            with self.subTest(during=during):
                audit = ContextAudit()
                audit.begin("C0")
                audit.observe(usage(100, last_input=70))
                audit.observe(compaction("started"))
                audit.observe(usage(during, last_input=20))
                audit.observe(compaction("completed"))
                audit.observe(usage(during + 20, last_input=21))
                report = audit.report("C0")
                self.assertEqual("PAIRED", report["lifecycle_status"])
                self.assertEqual(1, report["compaction_count"])
                row = report["compactions"][0]
                self.assertEqual(during - 100, row["reported_delta_through_completion"]["inputTokens"])
                self.assertEqual(21, row["first_usage_after_completion"]["last"]["inputTokens"])
                budget = qualify_context_metering({"metering_status": "COMPLETE", "metered_tokens": during + 25}, report)
                self.assertEqual("COMPLETE", budget["reported_usage_metering_status"])
                self.assertEqual("PARTIAL", budget["metering_status"])
                self.assertEqual(during + 25, budget["metered_tokens"])
                self.assertEqual(budget, qualify_context_metering(budget, report))

    def test_lifecycle_issues_are_reported_without_stopping_work(self):
        audit = ContextAudit()
        audit.begin("C0")
        audit.observe(compaction("completed", "orphan"))
        audit.observe(compaction("started", "unfinished"))
        audit.observe(compaction("started", None))
        report = audit.report("C0")
        self.assertEqual("ISSUES_OBSERVED", report["lifecycle_status"])
        self.assertEqual({"COMPACTION_COMPLETION_WITHOUT_START", "COMPACTION_NOT_COMPLETED", "MALFORMED_COMPACTION_IDENTITY"},
                         {row["issue"] for row in report["lifecycle_issues"]})

    def test_late_event_is_linked_to_original_turn_and_current_checkpoint(self):
        audit = ContextAudit()
        audit.begin("C0")
        audit.observe({"method": "turn/started", "params": {"threadId": "root", "turn": {"id": "turn"}}})
        audit.begin("C1")
        audit.observe(compaction("started"))
        audit.observe(compaction("completed"))
        for checkpoint in ("C0", "C1"):
            report = audit.report(checkpoint)
            self.assertEqual("UNVERIFIED_INTERNAL_COMPACTION_USAGE", report["compaction_usage_coverage"])
            self.assertIn("COMPACTION_CROSSES_CHECKPOINT_BOUNDARY", {row["issue"] for row in report["lifecycle_issues"]})

    def test_native_compaction_is_allowed_but_external_routes_stay_denied(self):
        budget = SimpleNamespace(record_usage=lambda *args: None, check=lambda: None,
                                 attempt_call=lambda *args, **kwargs: None)
        monitor = BudgetMonitor(budget)
        monitor.root = "root"
        monitor.context.begin("C0")
        monitor.observe(compaction("started"))
        monitor.observe(compaction("completed"))
        self.assertEqual([], monitor.invalid)
        self.assertEqual("PAIRED", monitor.context.report()["lifecycle_status"])
        monitor.observe({"method": "item/completed", "params": {"threadId": "root", "turnId": "turn",
            "item": {"type": "commandExecution", "id": "forbidden"}}})
        self.assertTrue(monitor.invalid)

    def test_real_budget_charges_only_reported_totals_and_preserves_raw_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            budget = ProductBudget(Path(tmp) / "budget", history_root=Path(tmp))
            budget.begin_product("C0", call_limit=150, token_limit=1000000)
            budget.before_model_request("root", "request")
            monitor = BudgetMonitor(budget)
            monitor.root = "root"
            monitor.context.begin("C0")
            monitor.observe(usage(100, last_input=70))
            monitor.observe(compaction("started"))
            # The last-input value can shrink with no new charged total.
            monitor.observe(usage(100, last_input=20))
            monitor.observe(compaction("completed"))
            monitor.observe(usage(120, outgoing=10, last_input=21))
            budget.complete_model_request("request")
            raw = budget.finish_product("CAPTURED_UNGRADED")
            qualified = qualify_context_metering(raw, monitor.context.report("C0"))
            self.assertEqual(130, raw["metered_tokens"])
            self.assertEqual("COMPLETE", raw["metering_status"])
            self.assertEqual("COMPLETE", budget.audit()["products"]["C0"]["metering_status"])
            self.assertEqual(130, qualified["metered_tokens"])
            self.assertEqual("PARTIAL", qualified["metering_status"])

    def test_no_compaction_preserves_status_and_missing_usage_is_never_upgraded(self):
        audit = ContextAudit()
        no_event = audit.report()
        audit.observe(compaction("started"))
        for status in ("COMPLETE", "PARTIAL", "MISSING", "INVALID"):
            self.assertEqual(status, qualify_context_metering({"metering_status": status}, no_event)["metering_status"])
        for status in ("PARTIAL", "MISSING", "INVALID"):
            self.assertEqual(status, qualify_context_metering({"metering_status": status}, audit.report())["metering_status"])


if __name__ == "__main__":
    unittest.main()
