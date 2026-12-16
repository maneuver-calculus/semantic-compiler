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


def world_cases(shard=None):
    cases = sorted(p.stem for p in (CORE/'mc_world/tests').glob('test*.py'))
    for case in ('test_identity_contract', 'test_scope'):
        cases.remove(case)
    if shard is None:
        return cases
    if shard not in range(4) or len(cases) < 4:
        raise ValueError('invalid world partition')
    return cases[shard::4]


def world(shard=None):
    cases = world_cases(shard)
    print('External inputs absent: identity probe, capability envelope and original schedule builder', flush=True)
    def run(case):
        return subprocess.run([*PY, str(Path(__file__).resolve()), 'case', case], cwd=CORE).returncode
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, cases))
    if not cases or any(results):
        raise SystemExit('world suite failed')


# The three zero-check vectors are tracked explicitly, never counted as
# independent positive behavior tests. Values are active and pending counts.
COVERAGE = {
    'V-C2-1': (5,0), 'V-C2-2': (1,1), 'V-C3-1': (1,2), 'V-C4-1': (1,1),
    'V-C4-2': (1,1), 'V-C5-1': (1,4), 'V-C6-1': (6,0), 'V-C6-2': (5,0),
    'V-C7-1': (1,0), 'V-C7-2': (3,0), 'V-C8-1': (4,0), 'V-C8-2': (3,0),
    'V-C8-3': (3,0), 'V-C8-4': (2,0), 'V-C8-5': (4,0), 'V-C8-6': (3,0),
    'V-C8-7': (0,0), 'V-FIN-1': (1,0), 'V-FIN-2': (0,0), 'V-FIN-3': (0,0),
}
FIXTURES = {name+'.ttl': name != 'generalized-negative' for name in (
    'generalized-positive','generalized-negative','legacy-unary',
    'legacy-promoted','capability-extension-positive')}


# The frozen boolean expectation format cannot distinguish sh:Info from silence.
# Check that advisory separately, retaining the other observed diagnostics.
ADVISORIES = {
    'V-C8-7': ('ff1','forced_relativity',0),
    'V-FIN-2': ('proj2','projection_no_silent_drop',8),
    'V-FIN-3': ('proj3','projection_order_declared',11),
}
INFO = '<http://www.w3.org/ns/shacl#Info>'
VIOLATION = '<http://www.w3.org/ns/shacl#Violation>'


def check_advisory(vector):
    focus, shape, count = ADVISORIES[vector['name']]
    validation = vector.get('observed',{}).get('validation',{})
    results = validation.get('results',[])
    match = [row for row in results if row.get('severity') == [INFO]
             and row.get('focus') == [f'<https://maneuvercalculus.org/conformance#{focus}>']
             and row.get('shape') == [f'<https://maneuvercalculus.org/ontology/validation/shape.{shape}>']]
    if (validation.get('conforms') is not (count == 0) or len(match) != 1
            or len(results) != 1+count or sum(r.get('severity') == [VIOLATION] for r in results) != count):
        raise ValueError('Unexpected advisory or surrounding diagnostics '+vector['name'])


def compare(report, rc):
    vectors = report['baseline']['vectors']
    fixtures = report['alpha2']['fixtures']
    if (rc != 0 or report.get('passed') is not True or len(vectors) != len(COVERAGE)
            or len(fixtures) != len(FIXTURES) or any('error' in row for row in vectors+fixtures)
            or {v['name'] for v in vectors} != COVERAGE.keys()
            or {f['name'] for f in fixtures} != FIXTURES.keys()):
        raise ValueError('Incomplete or failed conformance run')
    for v in vectors:
        active, pending = v['active_checks'], v['pending_checks']
        if (COVERAGE[v['name']] != (len(active),len(pending))
                or v['active_passed'] is not True
                or any(c['passed'] is not True for c in active+pending)):
            raise ValueError('Baseline regression '+v['name'])
        if v['name'] in ADVISORIES:
            check_advisory(v)
    for f in fixtures:
        expected = FIXTURES[f['name']]
        if (f['passed'] is not True or f['expected_conforms'] is not expected
                or f['conforms'] is not expected):
            raise ValueError('Unexpected alpha result '+f['name'])
    print('PASS three advisory checks, retaining the 8 and 11 other violations in V-FIN-2 and V-FIN-3')
    print('PASS 45 active assertions, 9 pending checks, 5 alpha expectations including negative control')


def conformance():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'report.json'
        result = subprocess.run([*PY, '-m', 'mc_ontology.conformance', '--output', path], cwd=CORE)
        compare(json.loads(path.read_bytes()), result.returncode)
        audit = CORE.parent/'release_tests/audit_fixture_results.py'
        subprocess.run([*PY, '-I', str(audit), str(path)], stdout=subprocess.DEVNULL, check=True)
        print('PASS six rule-specific checks including both intended baseline violations')


if __name__ == '__main__':
    if sys.argv[1] == 'world' and len(sys.argv) == 3:
        world(int(sys.argv[2]))
    elif sys.argv[1] == 'case':
        world_case(sys.argv[2])
    else:
        {'world':world, 'conformance':conformance}[sys.argv[1]]()
