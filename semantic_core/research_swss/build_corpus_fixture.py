"""Rebuild the publication corpus from the invented inputs in this module.

No repositories, Git configuration, environment inventories or remote sources are
read. All identifiers and output bytes are portable and reproducible.
From semantic_core: python -B -m research_swss.build_corpus_fixture --out DEST
DEST must not already contain mc_repos or cross_repo_concepts.
"""
import argparse
import json
from pathlib import Path
import tempfile

from .capture import canonical, digest, stable_id
from .concepts import ingest_corpus_fixture, NOMINATION_POLICY
from .store import ResearchStore

_SHARED = """# Harbor comparison example

Identity and equivalence compare maneuver behavior under a declared observer. A join preserves the shared witness binding only when both inputs name the same invented actor.

State and temporal binding describe which synthetic observation was admitted at a given time. A witness remains attached to its originating record when a later query selects a smaller view.

Evidence, support and provenance qualify the example conclusion. Copying this paragraph into another repository adds a visible occurrence but supplies no independent warrant.

Task-relative representation preserves the distinctions needed by a declared question. The observer can request a coarser view while the original source record remains separately available.

Semantic compilation connects the authored source to bounded admission checks. This invented document is demonstration input and does not assert that a compiler implements every research obligation.

Governance keeps a candidate proposal distinct from a ratified decision. The example policy for comparing aliases remains unratified and cannot silently replace the selected rule.
"""

_REPOSITORIES = (
    ('harbor-notes', 'synthetic_specification', {
        'README.md': _SHARED,
        'example.json': '{"fixture":"synthetic","record_count":2}\n',
    }, None),
    ('cedar-runtime', 'synthetic_implementation', {
        'README.md': """# Cedar runtime example

The compiler admits two invented observations with explicit state, time and witness bindings. Semantic admission validates the declared fragment before the task asks whether one actor can support both records.

Evidence qualification follows the source occurrence and its provenance. The example implementation exposes a candidate result for inspection; it supplies no experimental claim about a real deployment.
""",
    }, None),
    ('lumen-review', 'synthetic_audit_finding', {
        'README.md': """# Lumen review example

An identity comparison based only on matching labels does not establish maneuver equivalence. The candidate audit question asks whether distinct witness bindings remain visible after a join.

A governance proposal requests an explicit decision before changing this example rule. The review records the uncertainty and preserves the original scope of the demonstration.
""",
    }, None),
    ('willow-copy', 'mirror', {'README.md': _SHARED}, 'synthetic://harbor-notes/README.md'),
)


def _write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8', newline='\n')


def build(output):
    """Build catalog, content-addressed blobs and grounded projections together."""
    output = Path(output)
    corpus_dir, projection_dir = output / 'mc_repos', output / 'cross_repo_concepts'
    if corpus_dir.exists() or projection_dir.exists():
        raise FileExistsError('Choose a fresh output directory; existing fixtures are never overwritten')
    corpus_dir.mkdir(parents=True)
    blob_dir = corpus_dir / 'blobs'
    blob_dir.mkdir()
    projection_dir.mkdir()
    members, sources = [], []
    for label, role, documents, copied_from in _REPOSITORIES:
        origin = 'synthetic://' + label
        repository_id = stable_id('repository', origin)
        manifest, source_ids = [], []
        for relative, content in sorted(documents.items()):
            raw = content.encode('utf-8')
            sha256 = digest(raw)
            (blob_dir / sha256).write_bytes(raw)
            manifest.append({'path': relative, 'status': 'captured', 'sha256': sha256, 'bytes': len(raw)})
            source_id = stable_id('source', repository_id + '\0' + relative)
            source_ids.append(source_id)
            lineage = {'origin': copied_from or origin + '/' + relative,
                       'kind': 'synthetic_literal_copy' if copied_from else 'invented_example',
                       'independent_warrant': False}
            sources.append({'id': source_id, 'repository_id': repository_id, 'path': relative,
                            'sha256': sha256, 'bytes': len(raw), 'role': role,
                            'origin': origin + '/' + relative, 'lineage': lineage,
                            'inspected_extent': 'Complete invented UTF-8 input; no real repository was inspected.'})
        members.append({'id': repository_id, 'label': label, 'role': role,
                        'discovery_basis': 'Deterministic invented examples embedded in build_corpus_fixture.py',
                        'disposition': 'synthetic_fixture', 'sources': source_ids, 'gaps': [],
                        'lineage': {'kind': 'invented_example', 'independent_warrant': False},
                        'snapshot': {'root': origin, 'origin': origin, 'base_commit': None, 'ref': None,
                                     'manifest': manifest, 'manifest_digest': digest(canonical(manifest)),
                                     'overlay': [], 'overlay_digest': digest(canonical([])),
                                     'inspection': 'Generated example bytes; no filesystem discovery or Git history.',
                                     'coverage': 'complete_synthetic_inputs'}})
    catalog = {'schema': 'research-swss-local-corpus/1', 'fixture_kind': 'synthetic_research_examples',
               'observed_date': '2026-10-20', 'discovery_roots': ['synthetic://'],
               'members': members, 'sources': sources, 'excluded_repositories': [],
               'associated_artifacts': [], 'discovery_gaps': [],
               'scope': 'Four wholly invented repositories demonstrate source grounding, six concept facets, literal-copy lineage and an intentionally unplaced JSON input. No real workspace inventory or research coverage is represented.'}
    _write_json(corpus_dir / 'catalog.json', catalog)
    with tempfile.TemporaryDirectory(prefix='synthetic-corpus-') as temporary:
        store = ResearchStore(Path(temporary) / 'world')
        result = ingest_corpus_fixture(store, corpus_dir, operation_id='synthetic-publication-corpus')
        if result['receipt']['status'] != 'accepted':
            raise ValueError('Synthetic corpus ingestion was not accepted')
        records = {record['id']: record for record in store.list_records()}
        placements = []
        for concept in store.list_records('concept'):
            rows = []
            for assertion_id in concept['data']['members']:
                assertion = records[assertion_id]['data']
                source = records[assertion['source_id']]['data']
                rows.append({'assertion_id': assertion_id, 'source_id': assertion['source_id'],
                             'repository_id': source['metadata']['repository_id'], 'path': source['metadata']['path'],
                             'role': assertion['role'], 'text': assertion['text'], 'anchor': assertion['anchor'],
                             'lineage': source['lineage']})
            placements.append({'concept_id': concept['id'], 'question': concept['data']['question'],
                               'members': rows, 'occurrence_memberships': concept['data']['facets']['meanings']})
        derivation = {'kind': 'generated_from_synthetic_inputs',
                      'catalog_sha256': digest((corpus_dir / 'catalog.json').read_bytes()),
                      'nomination_policy': NOMINATION_POLICY,
                      'notice': 'Generated through fresh ingestion; exact paragraph anchors remain candidates only.'}
        _write_json(projection_dir / 'placements.json', {
            'schema': 'candidate_placements/1', 'status': 'organizational_candidates_not_semantic_equivalence',
            'placements': placements, 'publication_derivation': derivation})
        _write_json(projection_dir / 'coverage.json', {
            'nomination_policy': NOMINATION_POLICY,
            'source_mapping_coverage': records['corpus:mc-local']['data']['source_mapping_coverage'],
            'publication_derivation': derivation})
    return {'repositories': len(members), 'source_occurrences': len(sources),
            'unique_blobs': len({source['sha256'] for source in sources}), 'concepts': len(placements)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='Fresh output directory for the two generated fixture folders')
    args = parser.parse_args()
    print(json.dumps(build(args.out), sort_keys=True))


if __name__ == '__main__':
    main()
