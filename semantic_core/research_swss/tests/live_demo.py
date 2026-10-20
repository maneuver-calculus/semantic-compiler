"""Explicitly authorized live M1 walkthrough, never run by unittest discovery.

Requires a local provider config and explicit --authorized. Inputs are the shipped invented examples. Output world/captures must be outside automatically synced trees.
"""
import argparse
import json
from pathlib import Path

from research_swss.contracts import record
from research_swss.store import ResearchStore
from research_swss.codex_provider import CodexProvider, CapturedCodexOutput
from research_swss.integration import integrate
from research_swss.policy import RunAuthorization
from research_swss.worker import ResearchWorker


def prepare(world):
    """Select exact synthetic identity assertions without inspecting local sources."""
    from research_swss.concepts import ingest_corpus_fixture
    store = ResearchStore(world)
    result = ingest_corpus_fixture(store, operation_id='synthetic-live-demo-inputs')
    if result['receipt']['status'] != 'accepted':
        raise ValueError('Synthetic demonstration preparation refused')
    selected = store.get('concept:identity')['data']['members']
    if not selected:
        raise ValueError('Synthetic fixture has no identity assertions')
    return store, selected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', required=True)
    parser.add_argument('--captures', required=True)
    parser.add_argument('--provider-config', required=True)
    parser.add_argument('--authorized', action='store_true')
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--recover-capture', help='offline exact-response recovery; never invokes a model')
    args = parser.parse_args()
    store, selected = prepare(args.world)
    if args.prepare_only:
        print(json.dumps({'prepared': selected, 'disclosure': [a['data']['text'] for a in store.list_records('assertion')]}))
        return
    if args.recover_capture:
        provider = CapturedCodexOutput(args.recover_capture)
        result = integrate(store, 'model:identity-live', selected, provider=provider,
            operation_id='live-integration-1',
            question='How do shared identity, fact reuse, and semantic merging differ across these synthetic MC sources, and what can the evidence actually establish?')
        if result['status'] == 'accepted':
            previous = store.get('job:live-integration-1')
            model = store.get('model:identity-live')
            data = dict(previous['data'], state='recovered', recovery={'external_calls': 0, 'provider': provider.info})
            job = record('job', previous['id'], data, parents=[previous['revision']],
                         refs=list(dict.fromkeys(previous['refs'] + [model['revision']])))
            receipt = store.commit('live-integration-1:offline-recovery', [job], expected_head=store.head)
            if receipt['status'] != 'accepted': raise ValueError('recovery status commit failed')
        print(json.dumps({'result': result, 'recovery_usage': provider.usage, 'external_calls': 0}))
        if result['status'] != 'accepted': raise SystemExit(1)
        return
    if not args.authorized:
        raise PermissionError('live provider/disclosure/budget authorization required')
    provider = CodexProvider(json.loads(Path(args.provider_config).read_text()), args.captures)
    authorization = RunAuthorization('explicit-synthetic-live-demo', selected)
    result = ResearchWorker(store, authorization, provider).run(
        'model:identity-live', selected, operation_id='live-integration-1',
        question='How do shared identity, fact reuse, and semantic merging differ across these synthetic MC sources, and what can the evidence actually establish?')
    print(json.dumps({'result': result, 'usage': provider.usage, 'capture': getattr(provider, 'last_capture', None)}))
    if result['status'] != 'accepted':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
