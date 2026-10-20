"""Single-current-frontier CLI; emits native sidecar results, never WS6 captures."""
import argparse
from pathlib import Path
from .frontier import (load_orion_frontier, begin_orion_frontier, advance_orion,
                       load_frontier_session, save_frontier_session)
from .release import loads


def main():
    parser = argparse.ArgumentParser(description='Preformal DRY_RUN_STUB ORION frontier extension')
    parser.add_argument('--release', required=True)
    parser.add_argument('--expected-stage', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--evaluation-time', type=int, required=True)
    parser.add_argument('--previous-output')
    args = parser.parse_args()
    frontier = load_orion_frontier(args.release, expected_stage=args.expected_stage)
    if args.previous_output:
        session = load_frontier_session(args.previous_output)
        if session.native['world']['evaluation_time'] != args.evaluation_time:
            raise ValueError('evaluation time changed across frontier session')
        result = advance_orion(session, frontier)
        journal = loads((Path(args.previous_output) / 'journal.json').read_bytes())
    else:
        result = begin_orion_frontier(frontier, evaluation_time=args.evaluation_time)
        journal = None
    save_frontier_session(result, args.output, previous_journal=journal)
    print(result.native['frontier']['frontier'], result.native['world']['semantic_digest'])


if __name__ == '__main__':
    main()
