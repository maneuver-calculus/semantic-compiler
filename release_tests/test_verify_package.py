"""Fast CLI regressions using controlled temporary packages, not the MC suites.

Run from the release root: python -I -B -m unittest discover -s release_tests -v
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest


VERIFIER = Path(__file__).resolve().parents[1] / "verify_package.py"


class VerifierCLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="mc-verifier-test-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.root = self.work / "package"
        self.root.mkdir()
        self.out = self.work / "result"
        self.invocations = self.work / "invocations.jsonl"

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content), encoding="utf-8")

    def marker(self, name):
        return ("from pathlib import Path\n"
                f"with Path({str(self.invocations)!r}).open('a', encoding='utf-8') as log:\n"
                f"    log.write({name!r} + '\\n')\n")

    def package(self, runtime="", author="", examples="", suites=None,
                bad_oracle=False, conformance_pass=True):
        shutil.copyfile(VERIFIER, self.root / "verify_package.py")
        self.write("runtime_checks.py", self.marker("runtime") + runtime)
        self.write("docs/ontology/2026-10-12/run_examples.py",
                   self.marker("ordinary-examples") + examples)
        self.write("semantic_core/mc_ontology/examples/required-yields.ttl",
                   "# Controlled fixture urn:required-yields:test:source\n")
        self.write("author_case.py", """
import argparse
import json
from pathlib import Path
parser = argparse.ArgumentParser()
for name in ('source', 'requests', 'context', 'at', 'advance-to', 'out', 'replay'):
    parser.add_argument('--' + name)
args = parser.parse_args()
""" + f"\nwith Path({str(self.invocations)!r}).open('a', encoding='utf-8') as log:\n"
                   "    log.write(('independent-replay' if args.replay else 'independent-authoring') + '\\n')\n"
                   "if args.replay:\n"
                   "    (Path(args.replay) / 'replay.json').write_text('[{\"equal\": true}]')\n"
                   "    raise SystemExit(0)\n" + author + "\n"
                   "out = Path(args.out)\n"
                   "out.mkdir(parents=True)\n"
                   f"required = {[] if bad_oracle else ['urn:alpha-independent:yielded']!r}\n"
                   "query = {'contexts': [{'analyses': [{'result': {'required_patterns': required, "
                   "'patterns': [{'lost_continuations': ['urn:alpha-independent:target']}]}}]}]}\n"
                   "for number in (('01', '02') if args.advance_to else ('01',)):\n"
                   "    (out / ('query-' + number + '.json')).write_text(json.dumps(query))\n"
                   "    (out / ('snapshot-' + number + '.json')).write_text('{}')\n")
        # The verifier invokes unittest as a module; this controlled stand-in models
        # each selected suite's process result without importing actual MC tests.
        self.write("semantic_core/unittest.py", "import sys\n"
                   "from pathlib import Path\n"
                   "source = sys.argv[sys.argv.index('-s') + 1]\n"
                   "name = ('research-swss-tests' if 'research_swss' in source else "
                   "'ontology-world-tests' if 'mc_world' in source else 'native-tests')\n"
                   f"with Path({str(self.invocations)!r}).open('a', encoding='utf-8') as log:\n"
                   "    log.write(name + '\\n')\n"
                   f"exec({(suites or {})!r}.get(name, ''))\n")
        self.write("semantic_core/mc_ontology/__init__.py", "")
        self.write("semantic_core/mc_ontology/conformance.py", self.marker("source-conformance")
                   + "import json, sys\nfrom pathlib import Path\n"
                   + f"Path(sys.argv[sys.argv.index('--output') + 1]).write_text(json.dumps({{'passed': {conformance_pass!r}}}))\n"
                   + f"raise SystemExit({0 if conformance_pass else 1})\n")
        self.seal()

    def seal(self):
        files = {}
        for path in self.root.rglob("*"):
            if path.is_file() and path.name != "MANIFEST.json":
                content = path.read_bytes()
                files[path.relative_to(self.root).as_posix()] = {
                    "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        self.write("MANIFEST.json", json.dumps({
            "format": "mc-research-alpha-manifest/1", "distribution": "synthetic-test-only",
            "recovered_commit": "test", "files": files,
            "components": {"research_swss": "test", "ontology": "test"}}))

    def invoke(self, *arguments):
        command = [sys.executable, "-I", "-B", "-S", str(self.root / "verify_package.py"),
                   "--profile", "ontology", "--python", sys.executable, "--out", str(self.out), *arguments]
        started = time.monotonic()
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.elapsed = time.monotonic() - started
        path = self.out / "report.json"
        self.assertTrue(path.exists(), "Verifier must write a report: " + result.stderr)
        report = json.loads(path.read_text())
        self.checks = {entry["name"]: entry for entry in report["checks"]}
        return result, report

    def invoked(self):
        return self.invocations.read_text().splitlines() if self.invocations.exists() else []

    def test_default_is_one_authored_snapshot_without_examples_or_suites(self):
        self.package()
        result, report = self.invoke()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("BOUNDED_PACKAGE_CHECKS_PASSED", result.stdout)
        self.assertNotIn("ordinary-examples", self.invoked())
        self.assertNotIn("native-tests", self.invoked())
        self.assertEqual(len(list((self.out / "authored-case").glob("snapshot-*.json"))), 1)
        self.assertEqual(report["budget"]["total_timeout_seconds"], 120)
        self.assertEqual(report["budget"]["timeout_seconds"], 60)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(self.checks["payload-after"]["status"], "PASS")
        self.assertTrue((self.out / report["authored_case"]["source"]).is_file())

    def test_failed_check_continues_to_later_passing_check(self):
        self.package(runtime="raise SystemExit(3)\n")
        result, report = self.invoke()
        self.assertIn("independent-authoring", self.invoked())
        self.assertEqual(self.checks["runtime"]["status"], "FAIL")
        self.assertEqual(self.checks["independent-replay"]["status"], "PASS")
        self.assertEqual(self.checks["payload-after"]["status"], "PASS")
        self.assertEqual(report["status"], "completed_with_failures")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("BOUNDED_PACKAGE_CHECKS_FAILED", result.stdout)
        self.assertNotIn("BOUNDED_PACKAGE_CHECKS_PASSED", result.stdout)

    def test_multiple_failures_are_all_retained_and_nonzero(self):
        self.package(runtime="raise SystemExit(3)\n", examples="raise SystemExit(5)\n",
                     suites={"native-tests": "raise SystemExit(2)",
                             "ontology-world-tests": "raise SystemExit(7)"})
        result, report = self.invoke("--examples", "--tests")
        for name in ("runtime", "ordinary-examples", "native-tests", "ontology-world-tests"):
            self.assertEqual(self.checks.get(name, {}).get("status"), "FAIL", name)
        self.assertEqual(self.checks["research-swss-tests"]["status"], "PASS")
        self.assertEqual(report["summary"]["FAIL"], 4)
        self.assertEqual(report["status"], "completed_with_failures")
        self.assertNotEqual(result.returncode, 0)

    @unittest.skipUnless(os.name == "posix", "POSIX process-group cleanup assertion")
    def test_timeout_kills_descendants_and_continues_without_killing_unrelated_process(self):
        child_pid = self.work / "child.pid"
        child_code = "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"
        runtime = ("import subprocess, sys, time\n"
                   f"child = subprocess.Popen([sys.executable, '-c', {child_code!r}])\n"
                   f"Path({str(child_pid)!r}).write_text(str(child.pid))\n"
                   "time.sleep(30)\n")
        self.package(runtime=runtime)
        unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            result, report = self.invoke("--timeout-seconds", "0.4", "--total-timeout-seconds", "4")
            self.assertEqual(self.checks["runtime"]["status"], "TIMEOUT")
            self.assertEqual(self.checks["independent-authoring"]["status"], "PASS")
            self.assertEqual(self.checks["independent-replay"]["status"], "PASS")
            self.assertEqual(report["status"], "incomplete")
            self.assertNotEqual(result.returncode, 0)
            self.assertIsNone(unrelated.poll(), "Cleanup must not kill unrelated processes")
            self.assertTrue(child_pid.exists(), "Fixture child must have started")
            state = Path("/proc") / child_pid.read_text() / "stat"
            if state.exists():
                self.assertEqual(state.read_text().split(") ", 1)[1][0], "Z",
                                 "The timed-out process's child is still running")
        finally:
            unrelated.kill()
            unrelated.wait(timeout=2)
            if child_pid.exists():
                try:
                    os.kill(int(child_pid.read_text()), 9)
                except ProcessLookupError:
                    pass

    def test_total_budget_skips_remaining_work_but_attempts_final_integrity(self):
        self.package(runtime="import time; time.sleep(30)\n")
        result, report = self.invoke("--tests", "--timeout-seconds", "10", "--total-timeout-seconds", "0.4")
        self.assertLess(self.elapsed, 2.0)
        self.assertEqual(self.checks["native-tests"]["status"], "SKIPPED")
        self.assertEqual(self.checks["native-tests"]["reason_code"], "total_budget_exhausted")
        self.assertEqual(self.checks["payload-after"]["status"], "PASS")
        self.assertEqual(report["status"], "incomplete")
        self.assertNotEqual(result.returncode, 0)

    def test_failed_authoring_skips_its_oracle_and_replay_but_runs_selected_suites(self):
        self.package(author="raise SystemExit(4)\n")
        result, report = self.invoke("--tests")
        self.assertNotIn("independent-replay", self.invoked())
        for name in ("independent-computation", "independent-replay"):
            self.assertEqual(self.checks.get(name, {}).get("status"), "SKIPPED", name)
            self.assertEqual(self.checks[name]["reason_code"], "prerequisite_failed")
        self.assertEqual(self.checks["native-tests"]["status"], "PASS")
        self.assertNotEqual(result.returncode, 0)

    def test_authoring_setup_error_is_recorded_and_suites_continue(self):
        self.package()
        (self.root / "semantic_core/mc_ontology/examples/required-yields.ttl").unlink()
        self.seal()
        result, report = self.invoke("--tests")
        self.assertEqual(self.checks.get("independent-authoring", {}).get("status"), "ERROR")
        self.assertEqual(self.checks["independent-replay"]["status"], "SKIPPED")
        self.assertEqual(self.checks["native-tests"]["status"], "PASS")
        self.assertNotEqual(result.returncode, 0)

    def test_oracle_failure_does_not_prevent_independent_replay(self):
        self.package(bad_oracle=True)
        result, report = self.invoke()
        self.assertIn("independent-replay", self.invoked())
        self.assertEqual(self.checks["independent-computation"]["status"], "FAIL")
        self.assertEqual(self.checks["independent-replay"]["status"], "PASS")
        self.assertEqual(report["status"], "completed_with_failures")
        self.assertNotEqual(result.returncode, 0)

    def test_payload_failure_is_a_hard_stop_before_any_child_runs(self):
        self.package()
        self.write("unexpected.txt", "unlisted")
        result, report = self.invoke("--tests")
        self.assertEqual(self.invoked(), [])
        self.assertEqual(self.checks.get("payload-before", {}).get("status"), "FAIL")
        self.assertFalse(report["admitted"])
        self.assertEqual(report["status"], "failed_admission")
        self.assertNotEqual(result.returncode, 0)

    def test_final_integrity_is_checked_even_after_an_earlier_failure(self):
        self.package(runtime="Path(__file__).with_name('new-payload.txt').write_text('changed')\nraise SystemExit(3)\n")
        result, report = self.invoke()
        self.assertEqual(self.checks.get("payload-after", {}).get("status"), "FAIL")
        self.assertEqual(self.checks["runtime"]["status"], "FAIL")
        self.assertNotEqual(result.returncode, 0)

    def test_full_selects_all_extended_groups_under_one_budget(self):
        self.package()
        result, report = self.invoke("--full")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for name in ("ordinary-examples", "native-tests", "ontology-world-tests", "research-swss-tests", "source-conformance"):
            self.assertEqual(self.checks[name]["status"], "PASS", name)
        self.assertEqual(report["budget"]["total_timeout_seconds"], 600)
        self.assertEqual(report["budget"]["timeout_seconds"], 300)
        self.assertEqual(report["status"], "completed")

    def test_requested_diagnostic_failure_is_visible_and_nonzero(self):
        self.package(conformance_pass=False)
        result, report = self.invoke("--source-conformance")
        self.assertEqual(self.checks.get("source-conformance", {}).get("status"), "FAIL")
        self.assertTrue(self.checks["source-conformance"]["diagnostic_only"])
        self.assertEqual(report["status"], "completed_with_failures")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
