"""Off-tree installed release check. Run with -I in a fresh Python 3.12 environment."""
from hashlib import sha256
from importlib import metadata, resources
from pathlib import Path
import argparse
import json
import subprocess
import sys
from tempfile import TemporaryDirectory


def check(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--receipt',type=Path,help='verify an existing complete receipt')
    modes.add_argument('--compile',type=Path,help='write a fresh receipt using the ontology environment')
    args = parser.parse_args()
    check(sys.prefix!=sys.base_prefix and sys.flags.isolated and __debug__, 'use venv Python -I without -O')
    check(metadata.version('maneuver-calculus')=='0.1.3a4','unexpected release')
    root = resources.files('mc_atlas').joinpath('data','r4')
    check(Path(root).resolve().is_relative_to(Path(sys.prefix).resolve()),'expected installed mapping')
    from mc_atlas.production_frozen import LOCKS
    from mc_atlas.typed import Reader
    from mc_atlas.typed_evidence import qualification
    check(set(LOCKS) == {'prepare','replay','verify'}, 'missing production manifest locks')
    check(qualification(Reader())['id'] == 'R4-E01', 'missing evidence qualification')
    instructions = resources.files('mc_atlas').joinpath('data','reports','AGENT-WORKFLOW.md')
    check('mc-report-agent/1' in instructions.read_text(encoding='utf-8'), 'wrong workflow')
    receipt = (args.receipt or args.compile).resolve()
    def run(*command):
        return subprocess.run([sys.executable, '-I','-B','-X','utf8',*command],
                              check=True,stdout=subprocess.PIPE).stdout
    def cli(*cmd):
        return json.loads(run('-m','mc_atlas.cli','typed',*cmd))
    with TemporaryDirectory() as temp:
        export, rebuilt = Path(temp)/'view', Path(temp)/'derived'
        summary = cli('verify')
        expected = dict(schema='mc-enterprise-typed/4', revision='r4-20261215-2',
                        records=364, variables=587, placements=24506, unplaced=648,
                        definitions=2345, bindings=820, illustrations=8755, links=9035,
                        illustrated_relationships=7420, coordinates=221, fields=381)
        for key, value in expected.items():
            check(summary[key]==value, 'R4 summary mismatch for '+key)
        lock = json.loads(Path(__file__).with_name('mapping').joinpath('selection-lock.json').read_bytes())
        check(summary == lock['summary'], 'unrecognized mapping summary')
        cli('export',export)
        check({f.name:sha256(f.read_bytes()).hexdigest() for f in export.iterdir()} == lock['export'],
              '17-file baseline mismatch')
        check(cli('rebuild',export,rebuilt)==summary,'inconsistent counts')
        check({p.name for p in rebuilt.iterdir()}=={p.name for p in root.iterdir()},'asset coverage')
        for file in root.iterdir():
            check(file.read_bytes()==(export/file.name).read_bytes()==(rebuilt/file.name).read_bytes(),
                  'installed, exported and regenerated assets differ for '+file.name)
        manifest = json.loads((export/'export-hashes.json').read_bytes())
        for name,digest in manifest.items():
            check(sha256((export/name).read_bytes()).hexdigest()==digest,'export drift')
        for name,expected in [('memberships',24506),('unplaced',648),('crosswalk',2345)]:
            with (export/(name+'.jsonl')).open('rb') as f:
                check(sum(1 for row in f)==expected,'export coverage '+name)
        if args.compile:
            cli('compile',receipt)
        native = cli('check-receipt',receipt)
        check(native['overlay_sha256']==summary['overlay_sha256'],'wrong receipt')
        check(native['profile']==summary['profile'] and native['conforms'] is True
              and native['status']=='qualified-source-graph'
              and native['full_ontology_verified'] is False
              and native['undetermined']==summary['records'], 'unexpected native scope')
        for key, value in summary['comparison'].items():
            check(native[key]==value,'native comparison mismatch for '+key)
        independent = run(Path(__file__).with_name('check_r4_receipt.py'),export,receipt).decode()
        print(independent)
        print(json.dumps(dict(status='PASS', profile=summary['profile'], mapping=summary['revision'],
                              native=native, receipt_sha256=sha256(receipt.read_bytes()).hexdigest(),
                              exported_hashes=manifest),indent=1))


if __name__=='__main__':
    main()
