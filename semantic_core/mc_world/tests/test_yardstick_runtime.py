"""Engineering mode integrity tests; no model or external process is invoked."""
from copy import deepcopy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from mc_world.agent_runtime import public_instructions
from mc_world.runtime import pin_sources
from mc_world.scored_runtime import (ScoredTransport, execution_mode, run_scored_history,
                                    yardstick_manifest, verify_yardstick_manifest)


class YardstickModeTests(unittest.TestCase):
    def test_modes_are_explicit_and_mutually_exclusive_before_output(self):
        self.assertEqual("release", execution_mode(release=None))
        self.assertEqual("development", execution_mode(release=None, development_rehearsal=True))
        self.assertEqual("engineering", execution_mode(release=None, yardstick_version="v025"))
        invalid = [{"release": {}, "yardstick_version": "v025"},
                   {"release": None, "development_rehearsal": True, "yardstick_version": "v025"},
                   {"release": {}, "development_rehearsal": True},
                   {"release": None, "yardstick_version": "v022"},
                   {"release": None, "yardstick_version": "v023"},
                   {"release": None, "yardstick_version": "future"}]
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            for mode in invalid:
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    run_scored_history(config={}, sources=[], schedule=[], arm="mc", output=output, **mode)
                self.assertFalse(output.exists())

    def test_engineering_instructions_preserve_control_and_reject_other_versions(self):
        self.assertEqual(public_instructions("control"), public_instructions("control", yardstick_version="v025"))
        self.assertNotEqual(public_instructions("mc"), public_instructions("mc", yardstick_version="v025"))
        for arm in ("mc", "control"):
            for version in ("v022", "v023", "future"):
                with self.subTest(arm=arm, version=version), self.assertRaisesRegex(ValueError, "instruction version"):
                    public_instructions(arm, yardstick_version=version)

    def test_default_still_refuses_missing_scored_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            with self.assertRaisesRegex(ValueError, "frozen scored release"):
                run_scored_history(config={}, sources=[], schedule=[], arm="mc", release=None, output=output)
            self.assertFalse(output.exists())

    def test_response_projection_is_explicit_and_preserves_baseline_default(self):
        body = {"ok": True, "result": {"large_state": [1, 2]}}
        broker = SimpleNamespace(dispatch=lambda *args: deepcopy(body))
        baseline = ScoredTransport(broker, None)
        engineering = ScoredTransport(broker, None, response_view=lambda method, raw: {"ok": raw["ok"], "method": method})
        baseline.root_thread_id = engineering.root_thread_id = "root"
        self.assertEqual(body, baseline.dispatch("root", "current", {})[1])
        self.assertEqual({"ok": True, "method": "current"}, engineering.dispatch("root", "current", {})[1])
        self.assertEqual(body, broker.dispatch())

    def test_manifest_detects_changed_effective_inputs_and_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runtime = root / "module.py"
            input_file = root / "config.json"
            runtime.write_text("original runtime", encoding="utf-8")
            input_file.write_text('{"model":"test"}', encoding="utf-8")
            values = {"config": {"model": "test", "token_limit": 1000000},
                      "sources": [{"id": "s", "content": "Original", "available_at": 0}],
                      "schedule": [{"checkpoint": 0, "clock": "zero", "task": "Original task"}],
                      "arm": "mc", "family": "E1", "instructions": "Original instructions"}
            manifest = yardstick_manifest(**values, source_manifest=pin_sources([runtime]), input_files=[input_file])
            self.assertEqual("v025", manifest["yardstick_version"])
            self.assertTrue(verify_yardstick_manifest(manifest, **values))
            for field, replacement in (("config", {"model": "other"}), ("sources", []), ("schedule", []),
                                       ("arm", "control"), ("family", "E4"), ("instructions", "Changed")):
                changed = deepcopy(values)
                changed[field] = replacement
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "inputs changed"):
                    verify_yardstick_manifest(manifest, **changed)
            input_file.write_text('{"model":"other"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                verify_yardstick_manifest(manifest, **values)
            input_file.write_text('{"model":"test"}', encoding="utf-8")
            runtime.write_text("changed runtime", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "runtime source changed"):
                verify_yardstick_manifest(manifest, **values)

    def test_runner_smoke_uses_original_schedule_builder(self):
        repo = next(parent for parent in Path(__file__).resolve().parents
                    if (parent / "docs/scored-execution/v021/launch_e1.py").is_file())
        path = repo / "docs/yardstick/v025/run.py"
        spec = importlib.util.spec_from_file_location("yardstick_runner_test", path)
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        args = runner.arguments(["--worlds", "e1-a", "--mc", "--smoke"])
        self.assertEqual(["e1-a"], args.worlds)
        self.assertEqual(["mc"], args.arms)
        self.assertEqual(1, args.checkpoint_limit)
        schedule = runner.build_schedule(runner.SCORED_ROOT / "fixtures/e1-a")
        self.assertEqual(19, len(schedule))
        self.assertIn("SOURCE CONTRACT", schedule[0]["task"])
        self.assertEqual(540, schedule[0]["checkpoint"])
        # Wrong-version or wrong-location imports must fail before any output
        # directory, configuration read, or participant process can be created.
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            with patch.object(runner, "YARDSTICK_VERSION", "v022"), self.assertRaisesRegex(ValueError, "runtime snapshot"):
                runner.main(["--out", str(output)])
            self.assertFalse(output.exists())
            with patch.object(runner, "ROOT", Path(tmp)), self.assertRaisesRegex(ValueError, "runtime snapshot"):
                runner.main(["--out", str(output)])
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
