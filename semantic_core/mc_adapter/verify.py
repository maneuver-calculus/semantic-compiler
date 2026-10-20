"""Author verification and reusable fixtures; no mission grading keys are read."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

from mc_mvp import Compiler, History
from .adapter import Session, explain_result, semantic_body, verify_core, CORE_REVISION
from .release import canonical, digest, sha
from .runner import capture_run, read_bundle

ROOT = Path(__file__).resolve().parents[2]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(canonical(data) + b'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, help='New author validation directory')
    args = parser.parse_args()
    output = Path(args.output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    verify_core()
    checks = []
    for label, arguments in [('adapter-tests', ['-m', 'unittest', 'mc_adapter.tests.test_adapter', '-v']),
                             ('core-author-tests', ['-m', 'unittest', 'discover', '-s', str(ROOT / 'semantic_core/tests'), '-v'])]:
        completed = subprocess.run([sys.executable] + arguments, cwd=ROOT, text=True, capture_output=True)
        with (output / (label + '.txt')).open('x', encoding='utf-8') as stream:
            stream.write(completed.stdout + completed.stderr)
        checks.append({'suite': label, 'exit_code': completed.returncode})
        if completed.returncode:
            raise RuntimeError(label + ' failed; inspect preserved log')
    releases = ROOT / 'excluded-research-fixtures/agent-output/ws6/validation/contract-self-test-v1'
    receipts = []
    for mission in ('DRY-RUN-MISSION-001', 'DRY-RUN-MISSION-002'):
        base = output / mission
        run_id = 'ws5-local-v1-' + mission
        for condition in ('A', 'B'):
            for checkpoint in ('C0', 'C1'):
                capture_run(condition=condition, release_directory=releases / mission / 'public' / checkpoint,
                    output_directory=base / (condition + '-' + checkpoint), run_id=run_id, evaluation_time=1790686800,
                    previous_output=base / (condition + '-C0') if checkpoint == 'C1' else None)
        initial, later = (read_bundle(base / ('B-' + cp)) for cp in ('C0', 'C1'))
        history = History.read(base / 'B-C1/history.json')
        clean = semantic_body(Compiler().compile(history, evaluation_time=1790686800))
        prefix = semantic_body(Compiler().compile(history, evaluation_time=1790686800, prefix=initial['world']['history_prefix']))
        assert clean == later['world']
        assert prefix == initial['world']
        write(base / 'verification/clean-C1-world.json', clean)
        write(base / 'verification/replayed-C0-world.json', prefix)
        session = Session(history, later['current-input'], later['native'])
        write(base / 'verification/explanation-observed-effect.json', explain_result(session, 'shared:observation.effect'))
        for cp in ('C0', 'C1'):
            a, b = read_bundle(base / ('A-' + cp)), read_bundle(base / ('B-' + cp))
            assert a['current-input'] == b['current-input']
            assert a['capture']['results'] == b['capture']['results']
        receipt = {'mission_id': mission, 'full_objects_compared': True, 'incremental_equals_clean': clean == later['world'],
            'historical_prefix_equals_C0': prefix == initial['world'], 'baseline_and_MC_inputs_equal': True,
            'baseline_and_MC_normalized_results_equal': True,
            'C0_history_prefix': initial['world']['history_prefix'], 'C1_history_prefix': later['world']['history_prefix'],
            'incremental_recomputed': later['native']['world']['execution_stats']['recomputed'],
            'incremental_reused_count': len(later['native']['world']['execution_stats']['reused']),
            'C0_world_content_digest': digest(initial['world']), 'C1_world_content_digest': digest(later['world'])}
        write(base / 'verification/receipt.json', receipt)
        receipts.append(receipt)
    # Byte-unchanged independent conformance source, output-root override only.
    source = ROOT / 'excluded-research-fixtures/agent-output/ws2/run_conformance.py'
    source_hash = sha(source.read_bytes())
    audit_files = {str(p): sha(p.read_bytes()) for p in source.parent.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    audit_output = output / 'author-ws2-rerun'
    (audit_output / 'spec/assets').mkdir(parents=True)
    shutil.copyfile(source.parent / 'spec/assets/MANIFEST.json', audit_output / 'spec/assets/MANIFEST.json')
    spec = importlib.util.spec_from_file_location('ws5_unchanged_ws2', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.HERE = audit_output
    old_argv = sys.argv
    try:
        sys.argv = [str(source)]
        code = module.main()
    finally:
        sys.argv = old_argv
    assert source_hash == sha(source.read_bytes())
    assert all(sha(Path(p).read_bytes()) == value for p, value in audit_files.items())
    verify_core()
    write(output / 'WS2_ISOLATION_RECEIPT.json', {'source_sha256': source_hash, 'unchanged_ws2_files': len(audit_files),
          'output_root_override_only': True, 'author_rerun_not_independent_audit': True, 'exit_code': code})
    if code:
        raise RuntimeError('unchanged WS2 suite failed')
    write(output / 'SUMMARY.json', {'status': 'PASS', 'source_type': 'DRY_RUN_STUB', 'core_revision': CORE_REVISION,
          'suites': checks, 'unchanged_WS2_tests': 39, 'capture_count': 8, 'mission_receipts': receipts,
          'mission_evaluator_keys_read': False, 'os_sandbox_claimed': False, 'real_execution': False})
    print(str(output / 'SUMMARY.json'))


if __name__ == '__main__':
    main()
