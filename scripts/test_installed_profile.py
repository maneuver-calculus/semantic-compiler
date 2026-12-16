from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import installed_profile
from installed_profile import COMMON, SPECIFIC, validate

VERIFIER = Path(__file__).resolve().parents[1] / "release_tests" / "verify_installed.py"


class Installed(unittest.TestCase):
    def test_both(self):
        for profile in SPECIFIC:
            result = dict(distribution="maneuver-calculus", version="0.1.3a4", profile=profile,
                          status="PASS", checks=[dict(name=name, status="PASS")
                          for name in sorted(COMMON | SPECIFIC[profile])])
            validate(result, profile, "0.1.3a4")
            for change in ({"version":"0.1.0a2"}, {"profile":"other"}, {"checks":[]},
                           {"checks":result["checks"]*2}, {"checks":result["checks"][:-1]},
                           {"checks":result["checks"]+[dict(name="new", status="SKIPPED")]}):
                with self.assertRaises(ValueError):
                    validate(result | change, profile, "0.1.3a4")

    def test_launcher_forwards_version(self):
        version = "2.4.0a17"
        with TemporaryDirectory() as tmp:
            wheel = Path(tmp) / f"maneuver_calculus-{version}-py3-none-any.whl"
            wheel.write_bytes(b"fixture")
            argv = ["installed_profile.py", "--version", version, "--profile", "standard",
                    "--verifier", str(VERIFIER), "--wheel", str(wheel),
                    "--sha256", hashlib.sha256(wheel.read_bytes()).hexdigest()]

            def simulate(command, **kwargs):
                if "-m" in command:
                    return  # No package installation.
                self.assertEqual(command[command.index("--version") + 1], version)
                result = command[command.index("--out") + 1]
                result.mkdir()
                report = dict(distribution="maneuver-calculus", version=version,
                              profile="standard", status="PASS", checks=[
                                  dict(name=name, status="PASS", result={"version": version})
                                  for name in sorted(COMMON | SPECIFIC["standard"])])
                (result / "report.json").write_text(json.dumps(report), encoding="utf-8")

            with patch.object(sys, "argv", argv), patch.object(installed_profile.venv, "create"), \
                    patch.object(subprocess, "run", side_effect=simulate), redirect_stdout(io.StringIO()):
                installed_profile.main()

    def test_isolated_version_probe(self):
        verifier = runpy.run_path(str(VERIFIER))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            metadata = root / "maneuver_calculus-2.4.0a17.dist-info"
            metadata.mkdir()
            (metadata / "METADATA").write_text(
                "Metadata-Version: 2.1\nName: maneuver-calculus\nVersion: 2.4.0a17\n", encoding="utf-8")
            probe = "sys.path.insert(0, str(out))\n" + verifier["VERSION_PROBE"]
            for expected, success in (("2.4.0a17", True), ("2.4.0a16", False)):
                with self.subTest(expected=expected):
                    cmd = verifier["code_command"](probe, root, expected)
                    proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=10)
                    self.assertEqual(proc.returncode == 0, success, proc.stderr)
                    if not success:
                        self.assertIn("Unexpected distribution version", proc.stderr)
                    observed = json.loads((root / "installed-metadata.json").read_bytes())
                    self.assertEqual(observed["version"], "2.4.0a17")

    def test_failed_report_preserves_observation(self):
        verifier = runpy.run_path(str(VERIFIER))
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "result"
            argv = [str(VERIFIER), "--profile", "ontology", "--version", "2.4.0a17", "--out", str(out)]

            def mismatch(command, **kwargs):
                if "-c" in command and verifier["VERSION_PROBE"] in command[command.index("-c") + 1]:
                    self.assertEqual(command[-2:], ["2.4.0a17", "ontology"])
                    metadata = dict(distribution="maneuver-calculus", version="2.4.0a16")
                    (out / "installed-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
                return subprocess.CompletedProcess(command, 1, "", "synthetic failure")

            with patch.object(sys, "argv", argv), patch.object(subprocess, "run", side_effect=mismatch), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(verifier["main"](), 1)
            report = json.loads((out / "report.json").read_bytes())
            self.assertEqual(report["version"], "2.4.0a16")
            self.assertEqual(report["expected_version"], "2.4.0a17")
            self.assertEqual(report["status"], "INCOMPLETE_OR_FAILED")
