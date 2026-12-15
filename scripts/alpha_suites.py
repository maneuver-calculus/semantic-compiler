"""Release 2 public-source suites. Archival authority and yardstick data stay external."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CORE = Path(__file__).resolve().parents[1] / 'semantic_core'
PY = [sys.executable, '-B', '-X', 'utf8']


def world_case(name):
    sys.path.insert(0, str(CORE))
    sys.path.insert(0, str(CORE/'mc_world/tests'))
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    if name == 'test_yardstick_runtime':
        # This single probe imports the historical external schedule builder.
        suite = unittest.TestSuite(t for group in suite for t in group
                                   if not t.id().endswith('.test_runner_smoke_uses_original_schedule_builder'))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.testsRun or not result.wasSuccessful():
        raise SystemExit(1)


def world():
    cases = sorted(p.stem for p in (CORE/'mc_world/tests').glob('test*.py'))
    for case in ('test_identity_contract', 'test_scope'):
        cases.remove(case)
    print('External inputs absent: identity probe, capability envelope and original schedule builder', flush=True)
    def run(case):
        return subprocess.run([*PY, str(Path(__file__).resolve()), 'case', case], cwd=CORE).returncode
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, cases))
    if not cases or any(results):
        raise SystemExit('world suite failed')


def compare(report, rc):
    vectors = report['baseline']['vectors']
    fixtures = report['alpha2']['fixtures']
    failed = {v['name']: [c for c in v['active_checks'] if c['passed'] is False]
              for v in vectors if not v['active_passed']}
    alpha = {r['name']: [r['expected_conforms'], r['conforms']] for r in fixtures if not r['passed']}
    expected = {name+'.ttl': [True, False] for name in ('generalized-positive', 'legacy-unary', 'legacy-promoted')}
    checks = [c for v in vectors for c in v['active_checks']]
    pending = [c for v in vectors for c in v['pending_checks']]
    print('Source conformance', report['passed'], failed, alpha)
    if (rc != 1 or report['passed'] is not False or len(vectors) != 20 or len(fixtures) != 5
            or len(set(v['name'] for v in vectors)) != 20 or len(set(r['name'] for r in fixtures)) != 5
            or any('error' in row for row in vectors + fixtures)
            or len(checks) != 45 or sum(c['passed'] for c in checks) != 44
            or len(pending) != 9 or not all(c['passed'] for c in pending)
            or failed != {'V-C3-1': [{'kind':'conforms', 'expected':True, 'observed':False, 'passed':False}]}
            or alpha != expected):
        raise ValueError('Conformance changed or incomplete. Review regressions and fixes before updating the baseline.')


def conformance():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'report.json'
        result = subprocess.run([*PY, '-m', 'mc_ontology.conformance', '--output', path], cwd=CORE)
        compare(json.loads(path.read_bytes()), result.returncode)


if __name__ == '__main__':
    if sys.argv[1] == 'case':
        world_case(sys.argv[2])
    else:
        {'world':world, 'conformance':conformance}[sys.argv[1]]()
