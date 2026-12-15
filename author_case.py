"""Admit your own structured ontology source, inspect it, and replay saved state."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
if (ROOT / 'semantic_core').is_dir():
    sys.path.insert(0, str(ROOT / 'semantic_core'))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--inputs', type=Path)
    parser.add_argument('--requests', type=Path)
    parser.add_argument('--context')
    parser.add_argument('--at', type=int)
    parser.add_argument('--advance-to', type=int)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--replay', type=Path)
    args = parser.parse_args()
    if not args.replay and (args.source is None or args.out is None or args.context is None or args.at is None):
        parser.error('--source, --context, --at and a fresh --out are required')
    from mc_ontology import require_ontology
    require_ontology()
    from mc_mvp import History
    from mc_world.extraction import ScriptedExtractor
    from mc_world.pipeline import WorldSession
    if args.replay:
        history = History(args.replay / 'world/history.sqlite3')
        checks = []
        for path in sorted(args.replay.glob('snapshot-*.json')):
            old = json.loads(path.read_text(encoding='utf-8'))
            actual = history.replay(old['snapshot_id'])
            if actual['semantic_digest'] != old['world']['semantic_digest'] or actual['ontology'] != old['world']['ontology']:
                raise ValueError('Replay mismatch: ' + str(path))
            checks.append({'snapshot_id': old['snapshot_id'], 'equal': True, 'compiler': actual['ontology']['compiler']})
        if not checks:
            raise ValueError('No snapshots to replay')
        save(args.replay / 'replay.json', checks)
        print(json.dumps(checks, indent=2))
        return
    args.out.mkdir(parents=True, exist_ok=False)
    session = WorldSession(args.out / 'world', ScriptedExtractor({}))
    snapshot = session.admit_ontology(args.source.read_text(encoding='utf-8'), source_id='authored-case:source',
        context=args.context, evaluation_time=args.at,
        inputs=json.loads(args.inputs.read_text(encoding='utf-8')) if args.inputs else None,
        requests=json.loads(args.requests.read_text(encoding='utf-8')) if args.requests else None)
    save(args.out / 'snapshot-01.json', snapshot)
    save(args.out / 'query-01.json', session.query_ontology(context=args.context))
    save(args.out / 'incident-01.json', session.project_ontology({'lens': 'incident', 'context': args.context}))
    if args.advance_to is not None:
        later = session.advance([], evaluation_time=args.advance_to, checkpoint='authored-case-advance')
        save(args.out / 'snapshot-02.json', later)
        save(args.out / 'query-02.json', session.query_ontology(context=args.context))
    print(json.dumps({'output': str(args.out.resolve()), 'snapshot_id': snapshot['snapshot_id'],
                      'compiler': snapshot['world']['ontology']['compiler'], 'provider_calls': 0}, indent=2))


if __name__ == '__main__':
    main()
