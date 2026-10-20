import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from mc_world.scored_runtime import decision_view, validate_release, BudgetMonitor
from mc_world.budget import ProductBudget, BudgetExceeded


class ScoredBoundaryTests(unittest.TestCase):
    def test_decision_view_preserves_bindings_and_full_original(self):
        body = {"ok": True, "result": {"commitment_id": "x", "extension": {"condition_state_bindings": {"p": {"state": "stale"}}},
                "capture": {"state_reads": [{"world": "large"}], "rule_evaluations": [{"result": "hold"}]}}}
        before = copy.deepcopy(body)
        view = decision_view("commit", body)
        self.assertEqual(before, body)
        self.assertEqual(before["result"]["extension"], view["result"]["extension"])
        self.assertNotIn("state_reads", view["result"]["capture"])
        self.assertEqual(body, decision_view("current", body))

    def test_release_refuses_unsealed_or_tampered_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root / "gate.json"
            evidence.write_text("verified")
            receipt = {"schema_version": "mc-world.scored-release/1", "status": "RELEASED", "family": "E1",
                       "gates": {g: {"status": "PASS", "evidence": [str(evidence)]} for g in ("G01", "G02", "G03", "G04", "G11", "G14")},
                       "files": {str(evidence): hashlib.sha256(evidence.read_bytes()).hexdigest()},
                       "oracle_status": "FROZEN_AFTER_ABC", "candidate": "test"}
            validate_release(receipt, family="E1")
            evidence.write_text("changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                validate_release(receipt, family="E1")

    def test_raw_wrapper_calls_and_cumulative_usage_share_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            budget = ProductBudget(Path(tmp) / "budget", history_root=tmp)
            budget.begin_product("C0", token_limit=10)
            budget.before_model_request("t", "request")
            monitor = BudgetMonitor(budget)
            monitor.root = "t"
            monitor.observe({"method": "rawResponseItem/completed", "params": {"threadId": "t", "turnId": "turn", "item": {
                "type": "custom_tool_call", "name": "exec", "call_id": "call1", "input": "text(1)"}}})
            with self.assertRaises(BudgetExceeded):
                monitor.observe({"method": "thread/tokenUsage/updated", "params": {"threadId": "t", "tokenUsage": {"total": {
                    "inputTokens": 8, "outputTokens": 3, "totalTokens": 11}}}})
            result = budget.finish_product("RESOURCE_EXHAUSTED")
            self.assertEqual(11, result["metered_tokens"])
            self.assertEqual(1, result["admitted_calls"])

    def test_unknown_raw_route_invalidates_without_relying_on_native_item_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            budget = ProductBudget(Path(tmp) / "budget", history_root=tmp)
            budget.begin_product("C0")
            monitor = BudgetMonitor(budget)
            monitor.root = "t"
            monitor.observe({"method": "rawResponseItem/completed", "params": {"threadId": "t", "turnId": "turn", "item": {
                "type": "function_call", "name": "new_external_tool", "call_id": "call1", "arguments": "{}"}}})
            self.assertTrue(monitor.invalid)
