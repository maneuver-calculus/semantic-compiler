import unittest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch
from mc_world.agent_runtime import public_instructions, WorldTransport, latest_usage, run_agent_development


class AgentRuntimeTests(unittest.TestCase):
    def test_control_instructions_do_not_prescribe_mc_dependencies(self):
        prompt = public_instructions("control")
        for field in ("recommendation_id", "action", "status", "scope", "key_basis_refs"):
            self.assertIn(field, prompt)
        for field in ("decision_rule", "decisive_conditions", "condition_state_bindings", "snapshot"):
            self.assertNotIn(field, prompt)
        self.assertIn("decision_rule", public_instructions("mc"))

    def test_child_transport_never_dispatches_host_broker(self):
        class NoCalls:
            def dispatch(self, *args):
                raise AssertionError("child reached broker")
        transport = WorldTransport(NoCalls())
        transport.root_thread_id = "root"
        ok, response = transport.dispatch("child", "read", {"source_id": "future"})
        self.assertFalse(ok)
        self.assertEqual("DENIED_NONROOT_THREAD", response["error"])

    def test_cumulative_usage_not_double_counted(self):
        events = [{"threadId": "t", "tokenUsage": {"total": {"inputTokens": 10, "outputTokens": 2, "totalTokens": 12}}},
                  {"threadId": "t", "tokenUsage": {"total": {"inputTokens": 25, "outputTokens": 4, "totalTokens": 29}}},
                  {"threadId": "u", "tokenUsage": {"total": {"inputTokens": 8, "outputTokens": 1, "totalTokens": 9}}}]
        result = latest_usage(events)
        self.assertEqual(38, result["totalTokens"])
        self.assertEqual(33, result["inputTokens"])
        self.assertIsNone(latest_usage([]))

    def test_unknown_usage_stays_unknown_without_losing_capture(self):
        self.assertIsNone(latest_usage([{"threadId": "t", "tokenUsage": None}]))
        self.assertIsNone(latest_usage([{"tokenUsage": {"total": {"totalTokens": 10}}}]))
        result = latest_usage([{"threadId": "t", "tokenUsage": {"total": {"totalTokens": None,
            "inputTokens": -1, "outputTokens": "unknown"}}}])
        self.assertIsNone(result["totalTokens"])
        self.assertIsNone(result["inputTokens"])
        self.assertIsNone(result["outputTokens"])

    def test_agent_start_and_cleanup_failures_both_survive_in_capture(self):
        class BrokenServer:
            def __init__(self, *args):
                pass
            def rpc(self, *args):
                raise RuntimeError("startup interrupted")
            def close(self):
                raise OSError("stdin already broken")
        with tempfile.TemporaryDirectory() as tmp, patch("mc_world.agent_runtime.CapturedServer", BrokenServer):
            root = Path(tmp)
            (root / "config.toml").write_text("", encoding="utf-8")
            config = {"codex": "unused", "codex_home": tmp, "model": "test-model", "effort": "high"}
            with self.assertRaisesRegex(RuntimeError, "startup interrupted"):
                run_agent_development(config=config, sources=[{"id": "s", "content": "text", "available_at": 0}],
                    arm="control", mission="Read the source.", checkpoints=[0], output=root / "attempt")
            result = json.loads((root / "attempt/result.json").read_text())
            self.assertEqual("RuntimeError", result["error_type"])
            self.assertEqual("OSError", result["termination"]["error_type"])
            self.assertTrue((root / "attempt/calls.json").exists())


if __name__ == "__main__":
    unittest.main()
