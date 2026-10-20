"""Small JSON CLI; no execution infrastructure or remote calls."""
import argparse
import json
from pathlib import Path
from .engine import Compiler, project
from .history import History
from .fixtures import s17_history, correct_s17, macro_history


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    compile_cmd = sub.add_parser('compile')
    compile_cmd.add_argument('--history', required=True)
    compile_cmd.add_argument('--time', required=True, type=int)
    compile_cmd.add_argument('--prefix', type=int)
    compile_cmd.add_argument('--reference-point', default='shared')
    compile_cmd.add_argument('--target', choices=['rich','flat'], default='rich')
    demo = sub.add_parser('demo')
    demo.add_argument('--output', required=True)
    args = parser.parse_args()
    compiler = Compiler()
    if args.command == 'compile':
        h = History.read(args.history)
        world = compiler.compile(h, evaluation_time=args.time, prefix=args.prefix)
        print(json.dumps({'world':world, 'projection':project(world, reference_point=args.reference_point, target=args.target)}, indent=2))
    else:
        root = Path(args.output)
        root.mkdir(parents=True, exist_ok=True)
        h = s17_history()
        before = compiler.compile(h, evaluation_time=100)
        snapshot = h.save_snapshot(before)
        correct_s17(h)
        after = compiler.incremental(h, before)
        clean = compiler.compile(h, evaluation_time=100)
        replay = h.replay(snapshot)
        h.export(root / 's17.history.json')
        m = macro_history(mode='block-all', observed='Allow')
        macro = compiler.compile(m, evaluation_time=100)
        m.export(root / 'macro.history.json')
        for name, obj in [('s17-before',before),('s17-after',after),('macro-world',macro)]:
            (root / (name + '.json')).write_text(json.dumps(obj, indent=2), encoding='utf-8')
        summary = {'source_type':'DRY_RUN_STUB', 'incremental_equals_full':after['semantic_digest']==clean['semantic_digest'],
                   'prefix_replay':replay['semantic_digest']==before['semantic_digest'],
                   's17_snapshot':snapshot, 'macro_expected':macro['assessments']['shared:expected']['value'],
                   'macro_comparison':macro['assessments']['shared:comparison']['value'],
                   'recomputed':len(after['execution_stats']['recomputed']), 'reused':len(after['execution_stats']['reused'])}
        (root / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print(json.dumps(summary, indent=2))
