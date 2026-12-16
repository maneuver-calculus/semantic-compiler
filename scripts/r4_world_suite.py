"""Run source ontology-world tests in separate processes with discovery parity."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
import json
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / 'semantic_core/mc_world/tests'
PATTERN = 'test_ontology*.py'


def identifiers(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from identifiers(item)
        else:
            yield item.id()


def run_module(module):
    proc = subprocess.run([sys.executable, '-I', '-B', '-u', '-X', 'utf8', __file__, module.name],
                          cwd=ROOT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                          capture_output=True, text=True, encoding='utf8')
    print(proc.stderr, end='', flush=True)
    if proc.returncode:
        raise RuntimeError('Test failure in ' + module.name)
    return json.loads(proc.stdout.splitlines()[-1])


def child(name):
    if Path(name).name != name or not Path(name).match(PATTERN):
        raise ValueError('Unexpected test module')
    tests = unittest.defaultTestLoader.discover(str(TESTS), pattern=name)
    class Result(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            success.append(test.id())
    success = []
    result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(tests)
    if not result.wasSuccessful() or result.testsRun != len(success):
        raise RuntimeError('Every discovered test must pass')
    print(json.dumps(success))


def main():
    sys.path.insert(0, str(ROOT / 'semantic_core'))
    if len(sys.argv) == 2:
        child(sys.argv[1])
        return
    expected = Counter(identifiers(unittest.defaultTestLoader.discover(str(TESTS), pattern=PATTERN)))
    modules = sorted(TESTS.glob(PATTERN))
    if not expected or set(expected.values()) != {1}:
        raise RuntimeError('Missing or duplicate test IDs')
    with ThreadPoolExecutor(4) as pool:
        found = Counter(t for group in pool.map(run_module, modules) for t in group)
    if found != expected:
        raise RuntimeError('Mismatch against original discovery ' + repr((expected-found,found-expected)))
    print('PASS', len(found), 'tests from',len(modules),'modules passed exactly once')


if __name__ == '__main__':
    main()
