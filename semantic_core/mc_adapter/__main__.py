import argparse
from .runner import capture_run

parser = argparse.ArgumentParser(description='DRY_RUN_STUB local A/B boundary; no execution provider execution')
commands = parser.add_subparsers(dest='operation', required=True)
capture = commands.add_parser('capture')
capture.add_argument('--condition', choices=['A', 'B'], required=True)
capture.add_argument('--release', required=True)
capture.add_argument('--output', required=True)
capture.add_argument('--run-id', required=True)
capture.add_argument('--evaluation-time', type=int, required=True, help='Explicit Unix UTC whole seconds; identical across both conditions/checkpoints')
capture.add_argument('--previous-output')
args = parser.parse_args()
value = capture_run(condition=args.condition, release_directory=args.release, output_directory=args.output,
                    run_id=args.run_id, evaluation_time=args.evaluation_time, previous_output=args.previous_output)
print(value['condition'], value['checkpoint_id'], value['input_digest'], value['producer']['kind'])
