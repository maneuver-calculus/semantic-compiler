import argparse
from pathlib import Path
from mc_adapter.release import canonical, loads
from .packet import load_packet, prepare_packet
from .assist import compile_assistance, save_assistance

parser = argparse.ArgumentParser(description='Pretrial practitioner packet/MC tool; does not launch reasoning trials')
commands = parser.add_subparsers(dest='command', required=True)
prepare = commands.add_parser('prepare')
for name in ('sources', 'mission', 'catalog', 'orion', 'runtime-config', 'output'):
    prepare.add_argument('--' + name, required=True)
prepare.add_argument('--overlay')
prepare.add_argument('--effective-snapshot')
assist = commands.add_parser('assist')
for name in ('packet', 'proposal', 'output'):
    assist.add_argument('--' + name, required=True)
assist.add_argument('--evaluation-time', type=int, default=0)
args = parser.parse_args()
if args.command == 'prepare':
    result = prepare_packet(sources=args.sources, mission=args.mission, catalog=args.catalog, orion=args.orion,
        runtime_config=loads(Path(args.runtime_config).read_bytes()), output=args.output,
        overlay=loads(Path(args.overlay).read_bytes()) if args.overlay else None,
        effective_snapshot=loads(Path(args.effective_snapshot).read_bytes()) if args.effective_snapshot else None)
    print(result['manifest']['packet_digest'])
else:
    packet = load_packet(args.packet)
    native = compile_assistance(packet, loads(Path(args.proposal).read_bytes()), evaluation_time=args.evaluation_time)
    print(canonical(save_assistance(native, args.output)).decode('utf-8'))
