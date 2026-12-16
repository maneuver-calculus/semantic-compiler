"""AT-02/04 negative checks. Requires controlled inputs and a successful replay.

Run from a disposable directory outside the project with installed Python -IB:
  .../test_frozen_producer.py FROZEN-DIR GENERATED-DIR SOURCE-ROOT
Only newly created private copies are mutated. Never write to the given paths.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mc_atlas import production
from mc_atlas.errors import MappingError


@contextmanager
def damaged(path):
    """Temporarily alter a disposable artifact without editing its source."""
    raw = path.read_bytes()
    try:
        path.write_bytes(raw + b' ')
        yield
    finally:
        path.write_bytes(raw)


def copied_sources(root, selected, out):
    # Copy precisely the assessed population, preserving every unrelated byte.
    files = {'.atlas-catalog/enterprise-attack-20.1.json'}
    with (selected / 'prior/memberships.jsonl').open('rb') as stream:
        members = [json.loads(line) for line in stream]
    files.update(f"mappings/{m['technique']}/catalog.json" for m in members)
    with (selected.parent / 'generated/inputs/placements.jsonl').open('rb') as stream:
        assessed = [m['assessment']['line'] for line in stream if 'assessment' in (m := json.loads(line))]
    editions = set()
    for line in assessed:
        for warrant in members[line-1]['warrants']:
            edition = warrant['edition']
            editions.add(edition)
            files.update({f'.atlas-work/objects/{edition}', f'.atlas-work/parsed/{edition}.json.gz',
                          f".atlas-work/receipts/{warrant['fetch']}.json"})
    if len(editions) != 547:
        raise ValueError('Unexpected reviewed edition population')
    for name in sorted(files):
        target = production._path(out, name, 'copy')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(production._path(root, name, 'copy'), target)
    return out / '.atlas-work/objects' / min(editions)


def run_cases(frozen, generated, source_root):
    def rejected(label, code, exit_code=4):
        try:
            production.run('verify', local / 'check.json', proof, source_root=sources)
        except MappingError as exc:
            if exc.code != code or exc.exit_code != exit_code or proof.exists():
                raise ValueError('Wrong rejection or visible output for ' + label) from None
            results.append(dict(case=label, outcome='pass', exit_code=exit_code, code=exc.code))
            return
        raise ValueError('Unexpected verification for ' + label)

    results = []
    with TemporaryDirectory() as temp:
        base = Path(temp).resolve()
        local, replay, proof = base / 'frozen', base / 'generated', base / 'proof'
        sources, tools = base / 'sources', base / 'package'
        # Copy only the explicitly listed roles. The installed manifest must
        # approve each one before any ledger or relative source name is read.
        from mc_atlas.production_frozen import LOCKS
        check = production._path(frozen, 'check.json', 'test')
        if production.digest(check) != LOCKS['verify']:
            raise ValueError('Unrecognized manifest')
        doc = json.loads(check.read_bytes())
        production._validate(doc, 'verify', frozen, source_root, generated, [])
        for group in ('inputs', 'tools'):
            for item in doc[group]:
                role = item.get('root', 'package' if group == 'tools' else 'manifest')
                if role == 'source':
                    continue
                src, dst = {'manifest':(frozen, local), 'previous':(generated, replay),
                            'package':(production.PACKAGE, tools)}[role]
                target = dst / item['path']
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(src / item['path'], target)
        shutil.copyfile(check, local / 'check.json')
        edition = copied_sources(source_root, local, sources)
        # Substitute a byte-identical disposable tool directory only for the
        # validation path. No edited tool code is imported or executed.
        with patch.object(production, 'PACKAGE', tools):
            for label, path, code in [
                ('tool', tools / 'production_frozen_delta.py', 'mismatch-tool-production_frozen_delta.py'),
                ('predecessor', local / 'prior/integrity.json', 'mismatch-prior-integrity.json'),
                ('receipt', local / 'native.json.gz', 'mismatch-native-full'),
                ('overlay', replay / 'project/semantic_core/mc_atlas/data/r4/overlay.json',
                 'mismatch-asset-overlay.json'),
                ('review', local / 'reviews/service-final.jsonl', 'mismatch-review-service-final.jsonl'),
                ('source', edition, 'edition-store-mismatch'),
                ('manifest', local / 'check.json', 'unapproved-manifest'),
            ]:
                with damaged(path):
                    rejected(label, code)
            (replay / 'extra').write_bytes(b'')
            rejected('unexpected-file', 'output-inventory')
            (replay / 'extra').unlink()
            receipt = local / 'native.json.gz'
            receipt.rename(local / 'other')
            rejected('missing-receipt', 'missing-native-full', 3)
            receipt.symlink_to('other')
            rejected('linked-receipt', 'symlink-refused')
            receipt.unlink()
            (local / 'other').rename(receipt)
            # Verify that the same environment accepts the exact restored bytes.
            positive = production.run('verify', local / 'check.json', proof, source_root=sources)
            if positive['status'] != 'verified-frozen' or len(positive['outputs']) != 3:
                raise ValueError('Restored evidence failed verification')
    return dict(negative=results, restored=positive['status'])


def main():
    parser = ArgumentParser(description=__doc__)
    for key in ('frozen', 'generated', 'source_root'):
        parser.add_argument(key, type=Path)
    print(json.dumps(run_cases(**vars(parser.parse_args())), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
