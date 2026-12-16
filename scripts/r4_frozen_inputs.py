"""Stage controlled approved inputs in a NEW private directory.

Arguments: manifest directory, exact predecessor mapping directory, authorized
review directory (16 JSONL files), full native .json.gz, new destination.
Use Python -IB from an environment with the matching release installed.
No project or report code is imported from the input directories.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from mc_atlas.production_frozen import LOCKS


def checked(path, expected, role):
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ValueError('unsafe-' + role)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError('wrong-' + role)
    return raw


def stage(manifests, prior, reviews, receipt, destination):
    if destination.exists() or destination.is_symlink() or any(
            p.is_symlink() for p in destination.parents):
        raise ValueError('choose-new-private-destination')
    with TemporaryDirectory(dir=destination.parent) as scratch:
        out = Path(scratch) / 'frozen'
        out.mkdir(mode=0o700)
        for role, name in [('prepare', 'intake.json'), ('replay', 'approved.json'), ('verify', 'check.json')]:
            raw = checked(manifests / name, LOCKS[role], 'manifest')
            (out / name).write_bytes(raw)
        check = json.loads((out / 'check.json').read_bytes())
        for entry in check['inputs']:
            if entry.get('root') in {'previous', 'source'}:
                continue
            relative = Path(entry['path'])
            source = receipt if relative.name == 'native.json.gz' else (
                {'prior': prior, 'reviews': reviews}[relative.parts[0]] / relative.name)
            raw = checked(source, entry['sha256'], entry['role'])
            (out / relative).parent.mkdir(mode=0o700, exist_ok=True)
            (out / relative).write_bytes(raw)
        out.rename(destination)


def main():
    parser = ArgumentParser(description=__doc__)
    for field in ('manifests', 'prior', 'reviews', 'receipt', 'destination'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    try:
        stage(**vars(args))
    except ValueError as exc:
        sys.exit('Input validation failed: ' + str(exc))
    except OSError:
        sys.exit('Missing or inaccessible input or staging directory')
    print('Private frozen workspace ready. Historical decisions remain controlled.')


if __name__ == '__main__':
    main()
