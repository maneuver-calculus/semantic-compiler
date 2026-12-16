"""Drive P3 through P6 in a private staging directory.

Only production.run dispatches here, after checking a built-in manifest pin,
tool hashes, predecessor, supplied review bytes and stage-specific inputs.
"""
from collections import defaultdict
import json
from tempfile import TemporaryDirectory
from pathlib import Path

from . import MappingCorpus, typed_build as build, typed_conditions as tc
from . import production_frozen_delta as delta
from . import production_frozen_queues as queues
from . import production_frozen_revision as revision
from . import production_frozen_sources as sources
from .typed import Reader
from .typed_pin import INTEGRITY_SHA256
from .errors import MappingError


PROJECT = 'project/semantic_core/mc_atlas'
OVERLAY = 'a17a0399a44913f409ff5a0380663f9cfa402f1d0a21676fd167d37b7cdcecff'
LIMITS = ['historical-agent-judgment', 'no-new-adjudication', 'occurrence-unassessed',
          'availability-undetermined', 'R4-E01']


def _check(checks, name, expected, actual):
    if actual != expected:
        raise MappingError(name + '-mismatch', 'frozen')
    checks.append(dict(name=name, expected=expected, actual=actual, outcome='pass'))


def _file(path):
    return build.sha(path.read_bytes())


def _safe_digest(root, name):
    """Only use names from the locked membership or catalog, never a source directory scan."""
    path = root
    for part in Path(name).parts:
        path = path / part
        if path.is_symlink():
            raise MappingError('source-link', 'source')
    if not path.is_file():
        raise MappingError('missing-source-edition', 'source', exit_code=3)
    return _file(path)


def _roster(root, prior, document, checks):
    techniques = json.loads((prior / 'selection.json').read_bytes())['maps']
    digests = {tid: _safe_digest(root, f'mappings/{tid}/catalog.json') for tid in techniques}
    _check(checks, 'catalog-roster', document['catalog_roster_sha256'], tc.digest(digests))


def _editions(root, members, lines, document, checks):
    # Commit to all three stores as well as the meaningful spans. A relocated
    # copy must preserve exact compressed bytes, including the parser version.
    refs = {(w['edition'], w['fetch']) for i in lines for w in members[i-1]['warrants']}
    _check(checks, 'reviewed-editions', 547, len(refs))
    files = {}
    for key, fetch in refs:
        for name in (f'objects/{key}', f'parsed/{key}.json.gz', f'receipts/{fetch}.json'):
            files[name] = _safe_digest(root, '.atlas-work/' + name)
    _check(checks, 'edition-store', document['edition_store_sha256'], tc.digest(files))


def _sources(root, members, lines, catalog, document, checks):
    """Recheck pre-review source identity before transforming any link."""
    _check(checks, 'reviewed-lines', 1813, len(lines))
    _editions(root, members, lines, document, checks)
    stix, roster = sources.check_catalog(root, catalog, {s['technique'] for s in members})
    by_edition = defaultdict(list)
    for line in lines:
        row = members[line-1]
        for warrant in row['warrants']:
            sources.check_warrant(row, warrant, stix, roster[row['relationship']])
            by_edition[warrant['edition']].append(('warrant', line, warrant))
    anchors = sum(1 for key, items in by_edition.items()
                  for _ in sources.check_blocks(root / '.atlas-work', key, items))
    _check(checks, 'warrant-occurrences', 1200, anchors)


def _outputs(root, expected, checks):
    files = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if files != {entry['path'] for entry in expected}:
        raise MappingError('output-inventory', 'frozen')
    for entry in expected:
        _check(checks, entry['role'], entry['sha256'], _file(root / entry['path']))


def _summary(summary, checks):
    """Preserve the numerical assertions of adjust.py without any source edits."""
    expected = dict(assessed=dict(multi=274, flagged=1221, control=318),
                    decisions=dict(admit=166, hold=1178, retain=467, withdraw=2),
                    coordinates=221, illustrations=8755, links=9035, fields=381,
                    overlay_sha256=OVERLAY)
    for key, value in expected.items():
        _check(checks, key, value, summary[key])


def _generate(inputs, compiled, project, checks):
    payload = build.generate({name:(inputs / name).read_bytes() for name in build.INPUTS})
    if compiled.read_bytes() != payload['overlay.json']:
        raise MappingError('compiled-input-drift', 'generate')
    _summary(json.loads(payload['summary.json']), checks)
    digest = build.sha(payload['integrity.json'])
    _check(checks, 'typed-integrity', INTEGRITY_SHA256, digest)
    build.write_new(project / 'data/r4', payload)
    # The reference driver wrote a staged pin. Never update the installed package.
    (project / 'typed_pin.py').write_bytes(
        ('"""Anchor for the reviewed Enterprise mapping, regenerated only at release."""\n'
         f'INTEGRITY_SHA256 = "{digest}"\n').encode())


def _replay(stage, doc, base, out, root, checks):
    prior = base / 'prior'
    packet, inputs = out / 'reviews', out / 'inputs'
    packet.mkdir()
    inputs.mkdir()
    queues.extract_controls(prior, root, inputs, packet)
    for entry in doc['expected']:
        if entry['role'].startswith(('queue-', 'control-')):
            _check(checks, 'pre-import-' + entry['role'], entry['sha256'], _file(out / entry['path']))
    if stage == 'prepare':
        return
    for item in doc['inputs']:
        if item['role'].startswith('review-'):
            path = base / item['path']
            (packet / path.name).write_bytes(path.read_bytes())
    for name in ('profile.json', 'selection.json'):
        (inputs / name).write_bytes((prior / name).read_bytes())
    compiled = out / 'compiled-input.json'
    delta.update_model(prior, inputs, compiled)
    def validate(members, lines, catalog):
        _sources(root, members, lines, catalog, doc, checks)
    delta.scope_links(prior, root, inputs, packet, compiled, validate)
    _generate(inputs, compiled, out / PROJECT, checks)


def _verify(doc, base, out, root, previous, checks):
    _outputs(previous, [i for i in doc['inputs'] if i.get('root') == 'previous'], [])
    generated = previous / PROJECT / 'data/r4'
    reader = Reader(generated)
    _summary(reader.data('summary.json'), checks)
    if reader._assets != Reader()._assets:
        raise MappingError('installed-atlas-drift', 'verify')
    corpus = MappingCorpus()
    corpus.verify()
    with TemporaryDirectory(dir=out) as scratch:
        exported = Path(scratch) / 'mapping'
        reader.export(exported)
        _check(checks, 'standalone-export', doc['export_sha256'], _file(exported / 'export-hashes.json'))
        compared = revision.compare(base / 'prior', exported)
        (out / 'comparison.json').write_bytes(
            (json.dumps(compared, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode())
        members = list(build.read_rows((exported / 'memberships.jsonl').read_bytes()))
        _editions(root, members, {i for i,m in enumerate(members, 1) if 'assessment' in m}, doc, checks)
        audit = sources.verify(root, exported)
        (out / 'anchors.json').write_bytes((json.dumps(audit, sort_keys=True, indent=2) + '\n').encode())
    native = reader.native(base / 'native.json.gz', verify=True)
    _check(checks, 'native-summary', doc['native_summary_sha256'], tc.digest(native))
    _check(checks, 'full-ontology-verified', False, native['full_ontology_verified'])
    (out / 'receipt-summary.json').write_bytes(build.pretty(native))


def execute(stage, doc, base, out, source_root, previous, checks):
    if source_root is None:
        raise MappingError('supply-source-root', stage, exit_code=3)
    try:
        _roster(source_root, base / 'prior', doc, checks)
        if stage == 'verify':
            _verify(doc, base, out, source_root, previous, checks)
        else:
            _replay(stage, doc, base, out, source_root, checks)
        _outputs(out, doc['expected'], checks)
    except MappingError:
        raise
    except FileNotFoundError:
        raise MappingError('missing-frozen-input', stage, exit_code=3) from None
    except (ValueError, TypeError, KeyError, IndexError, AssertionError, EOFError,
            sources.InvalidEvidence, StopIteration):
        raise MappingError('frozen-evidence-mismatch', stage) from None
    if stage == 'verify':
        return LIMITS + ['stored-full-receipt', 'fresh-native-compile-separate', 'full-ontology-unverified']
    return LIMITS + ['native-verification-pending']
