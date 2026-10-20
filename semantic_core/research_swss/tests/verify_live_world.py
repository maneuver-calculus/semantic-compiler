"""Offline continuation of the authorized saved synthesis; no provider invocation.

Writes clearly labeled validation fixtures into a requested local world, preserves
the original model revision, and restores a complete package into a fresh world.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from mc_mvp.history import digest
from research_swss.__main__ import initialize
from research_swss.contracts import PROFILE, record
from research_swss.exchange import export_world, import_world
from research_swss.integration import compose_bridge
from research_swss.scenes import save_scene, project_scene
from research_swss.split import save_author_text, split_model, undo_split, correct_meaning
from research_swss.store import ResearchStore
from research_swss.tasks import evaluate_task


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    parser.add_argument('--run-id', required=True, help='fresh acceptance operation namespace')
    args = parser.parse_args()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    report_path = args.artifacts / 'result.json'
    if report_path.exists(): raise ValueError('use a fresh acceptance output directory')
    store = ResearchStore(args.world)
    initialize(store)
    prefix = 'live-acceptance:' + args.run_id + ':'
    try:
        model = store.receipt(prefix + 'split')['metadata']['before']
    except KeyError:
        model = store.get('model:identity-live')
    original = deepcopy(model)
    assert store.get(model['data']['generation_id'])['data']['provider']['kind'] == 'model_capture_replay'
    def accepted(receipt):
        assert receipt['status'] == 'accepted', receipt.get('reason', receipt['status'])
        return receipt
    paragraph = 'VALIDATION FIXTURE, not user authorship: preserve this exact paragraph.\n  Source roles remain distinct.'
    accepted(save_author_text(store, 'validation:author-paragraph', paragraph, operation_id=prefix + 'paragraph'))
    notes = [record('attachment', prefix + kind, {'target_kind': kind, 'target': target,
                    'text': 'VALIDATION FIXTURE: exact ' + kind + ' note.'}, refs=[model['revision']])
             for kind, target in [('composite', model['revision']), ('unresolved', model['revision'])]]
    native = store.get('demo-meaning:native')
    notes.append(record('attachment', prefix + 'member', {'target_kind': 'member', 'target': native['id'],
                        'text': 'VALIDATION FIXTURE: exact source-scoped note.'}, refs=[native['revision']]))
    try:
        accepted(store.receipt(prefix + 'notes'))
    except KeyError:
        accepted(store.commit(prefix + 'notes', notes, expected_head=store.head))
    accepted(compose_bridge(store, 'demo-meaning:native', 'demo-meaning:audit',
        text='Candidate relation: support-preserving composition and identity qualification concern different obligations.',
        preserved='The question about justified combination of source evidence.',
        differences='The API describes bounded operations; the static audit attributes a specific implementation defect.',
        operation_id=prefix + 'bridge'))
    split = accepted(split_model(store, model['id'], ['demo-meaning:lean'],
        reason='VALIDATION FIXTURE: keep reported Lean FactId reuse distinct from native joins and semantic merging.',
        operation_id=prefix + 'split', expected_revision=model['revision']))
    assert {prefix + kind for kind in ('member', 'composite', 'unresolved')} <= {
        route['attachment_id'] for route in split['metadata']['routing']}
    assert store.get(model['id'])['data']['spans'][:len(original['data']['spans'])] == original['data']['spans']
    later = paragraph + '\nLater validation contribution.'
    accepted(save_author_text(store, 'validation:author-paragraph', later, operation_id=prefix + 'later'))
    accepted(undo_split(store, prefix + 'split', operation_id=prefix + 'undo'))
    assert store.get(model['id'])['data']['spans'] == original['data']['spans']
    assert store.get('validation:author-paragraph')['data']['text'] == later
    # Exercise the protected decision on a dedicated fixture; no source's wording
    # or actual user's intended definition is replaced for acceptance testing.
    src = record('source', prefix + 'correction-source', {'text': 'Synthetic intended meaning fixture.',
                 'blob': store.put_blob(b'Synthetic intended meaning fixture.'), 'origin': 'synthetic:acceptance',
                 'inspected_extent': 'complete synthetic fixture'})
    meaning = record('assertion', prefix + 'correction-meaning', {'text': src['data']['text'], 'role': 'synthetic_fixture',
                     'status': 'candidate', 'source_id': src['id'], 'anchor': {'start': 0, 'end': len(src['data']['text'])}},
                     refs=[src['revision']])
    accepted(store.commit(prefix + 'correction-fixture', [src, meaning], expected_head=store.head))
    accepted(correct_meaning(store, meaning['id'], 'VALIDATION FIXTURE: explicit intended meaning.',
        operation_id=prefix + 'correction', expected_revision=meaning['revision'], reason='Exact synthetic author-decision test.'))
    assert store.get(meaning['id'], revision=meaning['revision']) == meaning
    selected = ['fixture:witness:read', 'fixture:witness:connect']
    task = {'id': 'live-validation-witness', 'operation_id': prefix + 'checked', 'mode': 'checked',
            'profile': PROFILE, 'evaluation_time': 100, 'selected': selected,
            'query': {'op': 'shared_witness', 'answer': 'same', 'predicates': ['Read', 'Connect'],
                      'witness_key': 'process', 'transmission_predicate': 'ContentObservedAt'}}
    checked = evaluate_task(store, task)
    assert checked['qualification'] == 'exact' and checked['answer'] == 'supported'
    unsupported = evaluate_task(store, dict(task, operation_id=prefix + 'substitution', query={'op': 'substitution'}))
    assert unsupported['qualification'] == 'unsupported'
    branch = evaluate_task(store, dict(task, operation_id=prefix + 'branch', mode='hypothetical',
        branch={'id': prefix + 'withdraw', 'base_head': store.head, 'withdraw': [selected[0]], 'assume': []}))
    assert branch['hypothetical'] and branch['answer'] == 'no-witness'
    assert store.get('use:' + task['operation_id'])['data'] == checked
    accepted(save_scene(store, model['id'], operation_id=prefix + 'resume',
        selected='demo-meaning:audit', next_start='Inspect the distinction between support composition and required identity qualification.'))
    canonical = store.all_records()
    reloaded = ResearchStore(args.world)
    assert reloaded.all_records() == canonical
    package = export_world(reloaded)
    package_path = args.artifacts / 'world.zip'
    package_path.write_bytes(package)
    restored = import_world(package, args.artifacts / 'restored')
    assert restored.all_records() == canonical and restored.head == reloaded.head
    assert project_scene(restored) == project_scene(reloaded)
    assert restored.get('validation:author-paragraph')['data']['text'] == later
    assert restored.get(model['id'], revision=original['revision']) == original
    report = {'status': 'passed', 'provider_calls': 0, 'profile': PROFILE,
              'records': len(canonical), 'head': restored.head, 'records_digest': digest(canonical),
              'original_model_revision': original['revision'], 'package_bytes': len(package),
              'source_occurrences': len(restored.list_records('occurrence')),
              'checks': ['final corpus plus real saved synthesis', 'candidate bridge', 'all attachment routes',
                         'split keeps useful common account and exact original bindings', 'compensation preserves later paragraph',
                         'specific synthetic author decision', 'unsupported substitution refusal',
                         'finite checked and hypothetical witness', 'fresh store resumption',
                         'complete multi-repository private restore equality'],
              'human_semantic_acceptance': 'not inferred; validation author text is explicitly synthetic'}
    report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
