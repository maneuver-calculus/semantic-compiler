"""Author frontier verification; consumes only emitted current caller releases."""
import argparse
from pathlib import Path
import subprocess
import sys

from mc_mvp import Compiler
from .adapter import semantic_body, verify_core
from .frontier import (REGISTRY, begin_orion_frontier, advance_orion, load_orion_frontier,
                       save_frontier_session, explain_frontier_result)
from .release import canonical, loads, sha

ROOT = Path(__file__).resolve().parents[2]


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(canonical(value) + b'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--regression-output', required=True, help='New eight-capture mc_adapter.verify output')
    args = parser.parse_args()
    output = Path(args.output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    verify_core()
    saved = loads((ROOT / 'excluded-research-fixtures/agent-output/ws5/history/adapter-1.0.0/PRESERVATION_MANIFEST.json').read_bytes())
    require_unchanged = lambda: all(sha((ROOT / path).read_bytes()) == expected for path, expected in saved['existing_v1_validation'].items())
    assert require_unchanged(), 'preserved v1 evidence changed'
    completed = subprocess.run([sys.executable, '-m', 'unittest', 'mc_adapter.tests.test_frontier', '-v'],
                               cwd=ROOT, capture_output=True, text=True)
    with (output / 'frontier-tests.txt').open('x', encoding='utf-8') as stream:
        stream.write(completed.stdout + completed.stderr)
    if completed.returncode:
        raise RuntimeError('frontier tests failed; preserved log available')
    release_root = ROOT / 'excluded-research-fixtures/agent-output/ws7/formal-v1/orion/releases'
    sessions = {}
    previous, journal = None, None
    for stage in REGISTRY:
        frontier = load_orion_frontier(release_root / stage, expected_stage=stage)
        current = begin_orion_frontier(frontier, evaluation_time=1792512000) if previous is None else advance_orion(previous, frontier)
        journal = save_frontier_session(current, output / stage, previous_journal=journal)
        clean = semantic_body(Compiler().compile(current.history, evaluation_time=1792512000))
        assert clean == semantic_body(current.native['world'])
        write(output / 'verification' / (stage + '-clean-world.json'), clean)
        sessions[stage] = current
        previous = current
    final = sessions[list(REGISTRY)[-1]]
    for stage, current in sessions.items():
        replay = semantic_body(Compiler().compile(final.history, evaluation_time=1792512000,
                                                  prefix=current.native['world']['history_prefix']))
        assert replay == semantic_body(current.native['world'])
        write(output / 'verification' / (stage + '-replayed-world.json'), replay)
    write(output / 'verification/T3-retrieval-explanation.json', explain_frontier_result(sessions['T3'], 'shared:frontier.retrieval'))
    write(output / 'verification/T7-effect-explanation.json', explain_frontier_result(sessions['T7'], 'shared:frontier.effect'))
    for stage in ('T1', 'T2'):
        if stage in sessions:
            for identity, result in sessions[stage].native['source_claim_revisions'].items():
                write(output / ('verification/' + stage + '-source-currentness-explanation.json'),
                      explain_frontier_result(sessions[stage], 'shared:' + result['currentness']['id']))
    comparisons = []
    new_root = Path(args.regression_output)
    old_root = ROOT / 'excluded-research-fixtures/agent-output/ws5/validation/adapter-v1'
    for mission in ('DRY-RUN-MISSION-001', 'DRY-RUN-MISSION-002'):
        for condition in ('A', 'B'):
            for checkpoint in ('C0', 'C1'):
                relative = Path(mission) / (condition + '-' + checkpoint)
                for file in ('capture.json', 'native.json', 'journal.json'):
                    before, after = old_root / relative / file, new_root / relative / file
                    assert before.read_bytes() == after.read_bytes(), str(relative / file)
                    comparisons.append({'path': str(relative / file), 'byte_equal': True, 'sha256': sha(after.read_bytes())})
    assert require_unchanged()
    verify_core()
    write(output / 'CAPTURE_REGRESSION.json', {'compared_artifacts': comparisons, 'preserved_v1_files': len(saved['existing_v1_validation']),
          'all_original_v1_evidence_unchanged': True, 'frozen_C0_C1_protocol_changed': False})
    stages = [{'stage': stage, 'history_prefix': session.native['world']['history_prefix'],
               'changed_groups': session.native['changed_groups'], 'recomputed': session.native['world']['execution_stats']['recomputed'],
               'reused': session.native['world']['execution_stats']['reused'],
               'unchanged_conclusion_content': session.native['unchanged_conclusion_content'],
               'source_claim_currentness': {identity: value['currentness']['value'] for identity, value in session.native['source_claim_revisions'].items()},
               'incremental_equals_clean_full_object': True, 'prefix_replay_equals_original_full_object': True}
              for stage, session in sessions.items()]
    write(output / 'SUMMARY.json', {'status': 'PASS', 'adapter_version': '1.1.0', 'preformal_extension': True,
          'source_type': 'DRY_RUN_STUB', 'stages': stages, 'accepted_core_unchanged': True,
          'original_capture_regression': '8 captures plus native/journal artifacts byte-identical',
          'evaluator_private_inputs_read': False, 'real_execution': False,
          'scope': 'Qualified source relations and source-claim currentness; no human attribution truth, measured test or production causal efficacy asserted'})
    print(output / 'SUMMARY.json')


if __name__ == '__main__':
    main()
