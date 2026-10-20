import json
from pathlib import Path
import tempfile
import unittest

from mc_world.qualification import run_development_probe


class IntegrationTests(unittest.TestCase):
    def test_durable_raw_to_state_to_decision_and_control_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "probe"
            report = run_development_probe(output)
            self.assertEqual("ENGINEERING_PROBE_ONLY", report["status"])
            self.assertFalse(report["benchmark_ready"])
            self.assertEqual("scripted_test_double", report["extractor_kind"])
            self.assertTrue(report["checks"]["history_continuity"])
            self.assertTrue(report["checks"]["raw_update_changes_consumed_condition"])
            self.assertTrue(report["checks"]["old_snapshot_replays"])
            self.assertTrue(report["checks"]["control_uses_only_shared_five"])
            self.assertTrue(report["checks"]["clock_expiry_is_not_explicit_false"])
            traces = json.loads((output / "trace.json").read_text())
            first, second, third = traces["mc_commitments"]
            self.assertEqual("proceed", first["commitment"]["action"])
            self.assertEqual("hold", second["commitment"]["action"])
            self.assertEqual("hold", third["commitment"]["action"])
            for row in traces["control_commitments"]:
                self.assertEqual({"recommendation_id", "action", "status", "scope", "key_basis_refs"}, set(row["commitment"]))
                self.assertNotIn("extension", row)
            # Reproduction cannot quietly overwrite an earlier attempt.
            with self.assertRaises(FileExistsError):
                run_development_probe(output)


if __name__ == "__main__":
    unittest.main()
