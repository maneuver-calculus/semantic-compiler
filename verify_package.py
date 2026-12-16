"""Verify extracted package bytes and run a quick, budgeted authoring/replay smoke check.

Launch with a trusted interpreter: python -I -B -S verify_package.py --python ENV_PYTHON --out FRESH
The default has a 120-second total budget; extended checks are explicitly opt-in.
The manifest and adjacent ZIP checksum establish consistency, not publisher authentication.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import signal
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe(name):
    p = PurePosixPath(name)
    devices = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}
    return (bool(name) and not p.is_absolute() and '..' not in p.parts and p.as_posix() == name
            and all(part.rstrip(' .') == part and part.split('.')[0].upper() not in devices and not PureWindowsPath(part).is_reserved()
                    and not any(ord(c) < 32 or c in '<>:"\\|?*' for c in part) for part in p.parts))


def check_payload():
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text(encoding='utf-8'))
    if manifest.get('format') != 'mc-research-alpha-manifest/1':
        raise ValueError('Unsupported release manifest')
    files = manifest['files']
    if not isinstance(files, dict) or any(not safe(n) for n in files) or len(files) != len({n.casefold() for n in files}):
        raise ValueError('Unsafe manifest paths')
    actual = set()
    for directory, dirs, names in os.walk(ROOT, followlinks=False):
        for name in dirs + names:
            path = Path(directory) / name
            if path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction()) or not path.resolve().is_relative_to(ROOT):
                raise ValueError('Linked or escaped payload: ' + str(path))
        actual.update((Path(directory) / n).relative_to(ROOT).as_posix() for n in names)
    expected = set(files) | {'MANIFEST.json'}
    if actual != expected:
        raise ValueError('Payload membership mismatch: ' + repr({'missing': sorted(expected-actual), 'extra': sorted(actual-expected)}))
    for name, item in files.items():
        path = ROOT / name
        if path.stat().st_size != item['bytes'] or digest(path) != item['sha256']:
            raise ValueError('Payload digest mismatch: ' + name)
    return manifest


class CheckFailure(Exception):
    """An executed check found a mismatch, rather than a runner/setup error."""


def stop_process_tree(process, deadline):
    """Stop only this check's process group/tree, with bounded cleanup time.

    POSIX checks own a new session, including any nested replay subprocesses.
    Windows uses taskkill /PID /T for the specific process created by this runner.
    A cleanup error blocks further child work and is retained in the report.
    """
    started = time.monotonic()
    result = {'method': 'posix-process-group' if os.name == 'posix' else 'windows-taskkill-tree',
              'completed': False, 'errors': []}
    try:
        if os.name == 'posix':
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=max(0, min(0.2, (deadline - time.monotonic()) / 2)))
            except subprocess.TimeoutExpired:
                pass
            # The group can still contain a child after its leader has exited.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        elif os.name == 'nt':
            killed = subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                    timeout=max(0.01, deadline - time.monotonic()))
            if killed.returncode:
                raise OSError('Process-tree cleanup failed: ' + killed.stdout.strip())
        else:
            raise OSError('Process-tree cleanup is unsupported on this platform')
        process.wait(timeout=max(0, deadline - time.monotonic()))
        result['completed'] = True
    except Exception as error:
        result['errors'].append(type(error).__name__ + ': ' + str(error))
        if process.poll() is None:
            # This fallback targets only our immediate child. Do not claim that
            # the tree is clean if the platform-specific operation failed.
            try:
                process.kill()
                process.wait(timeout=max(0, deadline - time.monotonic()))
            except Exception as fallback:
                result['errors'].append(type(fallback).__name__ + ': ' + str(fallback))
    result['elapsed_seconds'] = round(time.monotonic() - started, 3)
    return result


class CheckRunner:
    def __init__(self, interpreter, out, report, timeout, total, started):
        self.interpreter, self.out, self.report = interpreter, out, report
        self.timeout, self.total, self.started = timeout, total, started
        self.deadline = started + total
        self.cleanup_reserve = min(2.0, total / 10)
        self.budget_exhausted = False
        self.cleanup_failed = False

    def remaining(self):
        return max(0, self.deadline - time.monotonic())

    def save(self):
        temporary = self.out / 'report.json.tmp'
        temporary.write_text(json.dumps(self.report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
        temporary.replace(self.out / 'report.json')

    def record(self, name, status, reason, *, elapsed=0, requested=True, **details):
        entry = {'name': name, 'status': status, 'passed': status == 'PASS' if status != 'SKIPPED' else None,
                 'requested': requested, 'reason': reason, 'elapsed_seconds': round(elapsed, 3), **details}
        self.report['checks'].append(entry)
        self.save()
        print(f'{name}: {status} ({entry["elapsed_seconds"]:.3f}s) — {reason}', flush=True)
        return entry

    def skip(self, name, reason, reason_code, *, requested=True, **details):
        return self.record(name, 'SKIPPED', reason, requested=requested, reason_code=reason_code, **details)

    def blocked(self, name, prerequisites=(), diagnostic=False):
        states = {entry['name']: entry['status'] for entry in self.report['checks']}
        failed = {key: states.get(key, 'not_run') for key in prerequisites if states.get(key) != 'PASS'}
        if failed:
            return self.skip(name, 'Required prior check did not pass: ' + repr(failed),
                             'prerequisite_failed', prerequisites=failed, diagnostic_only=diagnostic)
        if self.cleanup_failed:
            return self.skip(name, 'A prior process tree could not be confirmed stopped',
                             'process_cleanup_incomplete', diagnostic_only=diagnostic)
        if self.budget_exhausted or self.remaining() <= self.cleanup_reserve:
            self.budget_exhausted = True
            return self.skip(name, 'The shared total work budget is exhausted; final integrity is still attempted',
                             'total_budget_exhausted', diagnostic_only=diagnostic)
        return None

    def local(self, name, action, prerequisites=(), *, force=False):
        if not force:
            skipped = self.blocked(name, prerequisites)
            if skipped:
                return skipped
        started = time.monotonic()
        try:
            detail = action()
            return self.record(name, 'PASS', 'Check completed', elapsed=time.monotonic() - started,
                               **({'result': detail} if detail is not None else {}))
        except Exception as error:
            return self.record(name, 'FAIL' if isinstance(error, CheckFailure) else 'ERROR', str(error),
                               elapsed=time.monotonic() - started,
                               error={'type': type(error).__name__, 'message': str(error)})

    def run(self, name, mode, target, arguments, *, prerequisites=(), prepare=None, diagnostic=False):
        skipped = self.blocked(name, prerequisites, diagnostic)
        if skipped:
            return skipped
        bootstrap = ('import runpy,sys; root=sys.argv.pop(1); mode=sys.argv.pop(1); target=sys.argv.pop(1); '
                     'sys.path.insert(0,root); sys.argv=[target]+sys.argv[1:]; '
                     'runpy.run_path(target,run_name="__main__") if mode=="script" else runpy.run_module(target,run_name="__main__",alter_sys=True)')
        command = [str(self.interpreter), '-I', '-B', '-u', '-X', 'utf8', '-c', bootstrap,
                   str(ROOT / 'semantic_core'), mode, str(target), *map(str, arguments)]
        env = os.environ.copy()
        for key in ('PYTHONHASHSEED', 'PYTHONOPTIMIZE'):
            env.pop(key, None)
        # Nested example replays inherit the same package path and bytecode policy.
        env.update(PYTHONPATH=str(ROOT / 'semantic_core'), PYTHONSAFEPATH='1', PYTHONNOUSERSITE='1',
                   PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1', PYTHONUNBUFFERED='1')
        started = time.monotonic()
        details = {'command': command, 'returncode': None, 'diagnostic_only': diagnostic, 'log': name + '.log'}
        process = None
        status, reason = 'ERROR', 'Check did not start'
        print(f'{name}: RUN (up to {min(self.timeout, max(0, self.remaining() - self.cleanup_reserve)):.1f}s; '
              f'{self.remaining():.1f}s total remaining; log: {name}.log)', flush=True)
        with (self.out / details['log']).open('w', encoding='utf-8') as log:
            try:
                if prepare:
                    prepare()
                effective = min(self.timeout, self.remaining() - self.cleanup_reserve)
                if effective <= 0:
                    self.budget_exhausted = True
                    return self.skip(name, 'Shared total budget exhausted during check setup', 'total_budget_exhausted',
                                     diagnostic_only=diagnostic, log=details['log'])
                details['effective_timeout_seconds'] = round(effective, 3)
                timeout_is_total = effective < self.timeout
                if os.name == 'posix':
                    process_options = {'start_new_session': True}
                elif os.name == 'nt':
                    process_options = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP}
                else:
                    raise OSError('Safe process-tree cleanup is unsupported on this platform')
                process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                           stderr=subprocess.STDOUT, **process_options)
                child_deadline = min(time.monotonic() + effective, self.deadline - self.cleanup_reserve)
                while True:
                    remaining = child_deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, effective)
                    try:
                        details['returncode'] = process.wait(timeout=min(15, remaining))
                        break
                    except subprocess.TimeoutExpired:
                        if time.monotonic() >= child_deadline:
                            raise
                        print(f'{name}: still running ({time.monotonic() - started:.1f}s; '
                              f'{self.remaining():.1f}s total remaining; log: {name}.log)', flush=True)
                status = 'PASS' if details['returncode'] == 0 else 'FAIL'
                reason = 'Process exited successfully' if status == 'PASS' else f'Process exited with code {details["returncode"]}'
            except subprocess.TimeoutExpired:
                status = 'TIMEOUT'
                details['reason_code'] = 'total_budget_exhausted' if timeout_is_total else 'check_timeout'
                self.budget_exhausted = self.budget_exhausted or timeout_is_total
                reason = 'Shared total budget reached' if timeout_is_total else 'Per-check time limit reached'
                details['cleanup'] = stop_process_tree(process, min(self.deadline, time.monotonic() + self.cleanup_reserve))
                self.cleanup_failed = not details['cleanup']['completed']
                details['returncode'] = process.returncode
                log.write('\n' + reason + '\n' + json.dumps(details['cleanup']) + '\n')
            except Exception as error:
                status, reason = 'ERROR', str(error)
                details['error'] = {'type': type(error).__name__, 'message': str(error)}
                traceback.print_exc(file=log)
            finally:
                # Also clean up on cancellation or a runner error while a child runs.
                if process is not None and process.poll() is None:
                    details['cleanup'] = stop_process_tree(process, min(self.deadline, time.monotonic() + self.cleanup_reserve))
                    self.cleanup_failed = not details['cleanup']['completed']
        return self.record(name, status, reason, elapsed=time.monotonic() - started, **details)


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=('standard', 'ontology'), default='standard')
    parser.add_argument('--python', type=Path, default=Path(sys.executable), help='Trusted Python 3.12+ environment for the selected profile, outside the package')
    parser.add_argument('--out', type=Path, required=True, help='Fresh output directory outside the extracted package')
    parser.add_argument('--examples', action='store_true', help='also run all nine ordinary examples and their fresh-process replays')
    parser.add_argument('--tests', action='store_true', help='also run native, ontology-world and Research SWSS suites, with verbose output and no failfast')
    parser.add_argument('--source-conformance', action='store_true', help='record source-fixture diagnostics and fail on unmet expectations')
    parser.add_argument('--parallel-world', action='store_true',
                        help='run selected ontology-world modules with four workers and verify discovery parity')
    parser.add_argument('--full', action='store_true', help='select --examples --tests --source-conformance under one total budget')
    parser.add_argument('--timeout-seconds', type=float, help='Per-check limit; default 60 for smoke, 300 with any extended option')
    parser.add_argument('--total-timeout-seconds', type=float, help='One total budget for all selected checks and cleanup; default 120 for smoke, 600 with any extended option')
    args = parser.parse_args()
    extended = args.full or args.examples or args.tests or args.source_conformance
    ontology = args.profile == 'ontology'
    if extended and not ontology:
        parser.error('The extended source suites require --profile ontology. See DEPENDENCIES.md.')
    timeout = args.timeout_seconds if args.timeout_seconds is not None else (300 if extended else 60)
    total = args.total_timeout_seconds if args.total_timeout_seconds is not None else (600 if extended else 120)
    for name, value in (('--timeout-seconds', timeout), ('--total-timeout-seconds', total)):
        if not math.isfinite(value) or value <= 0:
            parser.error(name + ' must be a finite positive number')
    out = args.out.resolve()
    if out.is_relative_to(ROOT):
        parser.error('--out must be outside the immutable extracted package')
    # Preserve venv/bin/python symlinks: resolving the final link loses POSIX venv identity.
    interpreter = args.python.absolute()
    if not interpreter.is_file() or not os.access(interpreter, os.X_OK) or interpreter.resolve().is_relative_to(ROOT):
        parser.error('--python must identify a trusted executable interpreter outside the package')
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        parser.error('Cannot create fresh --out directory: ' + str(error))
    selected = {
        'runtime': True, 'independent-authoring': ontology, 'independent-computation': ontology, 'independent-replay': ontology,
        'ordinary-examples': args.examples or args.full, 'native-tests': args.tests or args.full,
        'ontology-world-tests': args.tests or args.full, 'research-swss-tests': args.tests or args.full,
        'source-conformance': args.source_conformance or args.full}
    report = {'format': 'mc-research-alpha-check/2', 'package': str(ROOT), 'python': str(interpreter),
              'status': 'running', 'admitted': False, 'mode': 'extended' if extended else 'smoke',
              'checks': [], 'provider_calls': 0, 'full_ontology_verified': False,
              'scope': 'Package integrity, explicit dependencies, one authored required-yields snapshot and a fresh-process replay; only explicitly selected additional checks.',
              'budget': {'timeout_seconds': timeout, 'total_timeout_seconds': total,
                         'policy': 'One shared wall-clock budget, including process cleanup. Final integrity and report writing are always attempted after admission and may add a small finalization overrun.'},
              'suite_policy': 'unittest assertions continue without failfast; a suite timeout stops that process tree and moves to the next selected check if total time remains.',
              'authored_case': {'source': 'authored-source.ttl', 'requests': 'authored-requests.json', 'output': 'authored-case',
                                'query': 'authored-case/query-01.json', 'snapshot': 'authored-case/snapshot-01.json',
                                'replay': 'authored-case/replay.json', 'context': 'urn:alpha:independent-context', 'evaluation_time': 10,
                                'origin': 'Renamed packaged required-yields example; a reproducible smoke case, not an independent ontology conformance proof.',
                                'oracle': {'required_patterns': ['urn:alpha-independent:yielded'],
                                           'lost_continuations': ['urn:alpha-independent:target']}},
              'omitted': ['authenticated model runs', 'full historical world fixture suites', 'legacy adapter/practitioner qualification',
                          'browser interaction', 'unratified source amendments']}
    report['profile'] = args.profile
    if not ontology:
        report.pop('authored_case')
        report['scope'] = 'Package integrity, source locks, standard imports, native demo and research restoration.'
    runner = CheckRunner(interpreter, out, report, timeout, total, started)
    runner.save()
    admission_started = time.monotonic()
    try:
        manifest = check_payload()
        initial_manifest_hash = digest(ROOT / 'MANIFEST.json')
        report.update(distribution=manifest['distribution'], manifest_sha256=initial_manifest_hash,
                      recovered_commit=manifest['recovered_commit'], payload_files=len(manifest['files']), components=manifest['components'])
        report['admitted'] = True
        runner.record('payload-before', 'PASS', 'Manifest membership, path safety and all payload hashes match',
                      elapsed=time.monotonic() - admission_started)
    except Exception as error:
        runner.record('payload-before', 'FAIL', 'Unsafe or inconsistent package: ' + str(error),
                      elapsed=time.monotonic() - admission_started,
                      error={'type': type(error).__name__, 'message': str(error)})

    if report['admitted']:
        try:
            runner.run('runtime', 'script', ROOT / 'runtime_checks.py', ['--out', out / 'runtime', '--profile', args.profile])
            if not ontology:
                runner.run('native-demo', 'module', 'mc_mvp', ['demo', '--output', out / 'native'])
            else:
                authored, requests = out / 'authored-source.ttl', out / 'authored-requests.json'

                def prepare_authoring():
                    authored.write_text((ROOT / 'semantic_core/mc_ontology/examples/required-yields.ttl').read_text(encoding='utf-8')
                                        .replace('urn:required-yields:test:', 'urn:alpha-independent:'), encoding='utf-8')
                    requests.write_text(json.dumps([{'operation': 'required_yields', 'record': 'urn:alpha-independent:source',
                                                      'library_scope': 'urn:alpha-independent:scope'}], indent=2) + '\n', encoding='utf-8')
                    report['authored_case']['input_sha256'] = {path.name: digest(path) for path in (authored, requests)}

                runner.run('independent-authoring', 'script', ROOT / 'author_case.py',
                           ['--source', authored, '--requests', requests, '--context', 'urn:alpha:independent-context',
                            '--at', '10', '--out', out / 'authored-case'], prepare=prepare_authoring)

                def verify_computation():
                    query = json.loads((out / 'authored-case/query-01.json').read_text(encoding='utf-8'))
                    result = query['contexts'][0]['analyses'][0]['result']
                    actual = {'required_patterns': result['required_patterns'], 'lost_continuations': result['patterns'][0]['lost_continuations']}
                    if actual != report['authored_case']['oracle']:
                        raise CheckFailure('Authored required-yields computation mismatch: ' + repr(actual))
                    return actual

                runner.local('independent-computation', verify_computation, prerequisites=('independent-authoring',))
                runner.run('independent-replay', 'script', ROOT / 'author_case.py', ['--replay', out / 'authored-case'],
                           prerequisites=('independent-authoring',))
            if selected['ordinary-examples']:
                runner.run('ordinary-examples', 'script', ROOT / 'docs/ontology/2026-10-12/run_examples.py', ['--output', out / 'examples'])
            if selected['native-tests']:
                runner.run('native-tests', 'module', 'unittest', ['discover', '-s', ROOT / 'semantic_core/tests', '-v'])
                if args.parallel_world:
                    runner.run('ontology-world-tests', 'script', ROOT / 'scripts/r4_world_suite.py', [])
                else:
                    runner.run('ontology-world-tests', 'module', 'unittest', ['discover', '-s', ROOT / 'semantic_core/mc_world/tests', '-p', 'test_ontology*.py', '-v'])
                if not manifest['components'].get('research_swss'):
                    runner.skip('research-swss-tests', 'This package does not include Research SWSS', 'component_not_included', requested=False)
                elif not shutil.which('git'):
                    runner.skip('research-swss-tests', 'The selected corpus suite requires the git executable on PATH', 'missing_prerequisite')
                else:
                    runner.run('research-swss-tests', 'module', 'unittest', ['discover', '-s', ROOT / 'semantic_core/research_swss/tests', '-v'])
            if selected['source-conformance']:
                runner.run('source-conformance', 'module', 'mc_ontology.conformance', ['--output', out / 'source-conformance.json'], diagnostic=True)
        except KeyboardInterrupt:
            runner.record('verification-interrupted', 'ERROR', 'Verification cancelled by the operator', reason_code='interrupted')
        except Exception as error:
            runner.record('verifier-error', 'ERROR', str(error), error={'type': type(error).__name__, 'message': str(error)})
        finally:
            def final_integrity():
                try:
                    check_payload()
                    if digest(ROOT / 'MANIFEST.json') != initial_manifest_hash:
                        raise ValueError('Manifest changed during verification')
                except Exception as error:
                    raise CheckFailure(str(error)) from error
            runner.local('payload-after', final_integrity, force=True)

    recorded = {entry['name'] for entry in report['checks']}
    for name, requested in selected.items():
        if name not in recorded:
            runner.skip(name, 'Not selected for this profile and options' if not requested else
                        'Package admission failed; no child execution is allowed' if not report['admitted'] else 'Verification was interrupted before this check',
                        'not_requested' if not requested else 'admission_failed' if not report['admitted'] else 'verification_interrupted',
                        requested=bool(requested), diagnostic_only=name == 'source-conformance')
    requested_states = [entry['status'] for entry in report['checks'] if entry['requested']]
    report['summary'] = {state: sum(entry['status'] == state for entry in report['checks'])
                         for state in ('PASS', 'FAIL', 'TIMEOUT', 'ERROR', 'SKIPPED')}
    report['status'] = ('failed_admission' if not report['admitted'] else
                        'incomplete' if any(state in ('TIMEOUT', 'SKIPPED') for state in requested_states) else
                        'completed_with_failures' if any(state != 'PASS' for state in requested_states) else 'completed')
    elapsed = time.monotonic() - started
    report['elapsed_seconds'] = round(elapsed, 3)
    report['budget'].update(exhausted=runner.budget_exhausted, cleanup_incomplete=runner.cleanup_failed,
                            remaining_seconds=round(runner.remaining(), 3), overrun_seconds=round(max(0, elapsed - total), 3))
    runner.save()
    rows = ['| Check | Status | Seconds | Reason |', '| --- | --- | ---: | --- |']
    for entry in report['checks']:
        reason = entry['reason'].replace('|', '\\|').replace('\n', ' ')
        rows.append(f'| {entry["name"]} | {entry["status"]} | {entry["elapsed_seconds"]:.3f} | {reason} |')
    (out / 'REPORT.md').write_text('# Package verification\n\n' + report['status'] + '\n\n' + report['scope'] + '\n\n' +
        f'Total elapsed: {elapsed:.3f}s. Configured total budget: {total:g}s; per-check limit: {timeout:g}s.\n\n' +
        '\n'.join(rows) + '\n\nGenerated source and requests: authored-source.ttl, authored-requests.json. '
        'Query, snapshot, history and replay receipt: authored-case/. See report.json for the exact expected result and input hashes.\n\n'
        'A skipped check is not a pass. Requested diagnostic failures also return nonzero. Full source conformance remains unqualified. '
        'Final integrity is always attempted after admission, including after timeouts or failed checks.\n', encoding='utf-8')
    print('BOUNDED_PACKAGE_CHECKS_PASSED' if report['status'] == 'completed' else 'BOUNDED_PACKAGE_CHECKS_FAILED', flush=True)
    print(json.dumps({'status': report['status'], 'summary': report['summary'], 'elapsed_seconds': report['elapsed_seconds'],
                      'report': str(out / 'report.json')}, indent=2), flush=True)
    return 0 if report['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
