import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
import zipfile

from research_swss.capture import capture_text
from research_swss.repository_ingest import inspect_repository, refresh_repository, safe_relative_path
from research_swss.migration import read_ancestry_archive, migrate_ancestry
from research_swss.concepts import ingest_corpus_fixture, nominate_memberships
from research_swss.store import ResearchStore
from research_swss.build_corpus_fixture import build


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = ResearchStore(self.root / 'world')

    def test_capture_duplicate_preserves_source_and_operation(self):
        a = capture_text(self.store, 'exact\r\nwording', 'author://one', operation_id='capture-one')
        b = capture_text(self.store, 'exact\r\nwording', 'author://one', operation_id='capture-one')
        self.assertEqual(a['receipt'], b['receipt'])
        self.assertEqual(self.store.read_blob(a['source']['data']['blob']), b'exact\r\nwording')
        with self.assertRaises(ValueError):
            capture_text(self.store, 'changed', 'author://one', operation_id='capture-one')

    def test_non_git_manifest_refresh_keeps_old_passage(self):
        source = self.root / 'source'
        source.mkdir()
        (source / 'README.md').write_text('Identity means scoped comparison.', encoding='utf-8')
        first = refresh_repository(self.store, source, repository_id='repo', operation_id='first', paths=['README.md'])
        old = first['sources'][0]
        self.assertIsNone(first['snapshot']['base_commit'])
        (source / 'README.md').write_text('Identity now has a different scope.', encoding='utf-8')
        second = refresh_repository(self.store, source, repository_id='repo', operation_id='second', paths=['README.md'])
        self.assertEqual(second['changed_paths'], ['README.md'])
        self.assertEqual(self.store.get(old['id'], revision=old['revision'])['data']['text'], 'Identity means scoped comparison.')
        self.assertNotEqual(first['snapshot']['manifest_digest'], second['snapshot']['manifest_digest'])

    def test_unchanged_refresh_is_new_occurrence_without_new_warrant(self):
        source=self.root/'unchanged'
        source.mkdir()
        (source/'README.md').write_text('Source evidence remains scoped.',encoding='utf-8')
        first=refresh_repository(self.store,source,repository_id='unchanged',operation_id='unchanged-one',paths=['README.md'],origin='original-repo')
        second=refresh_repository(self.store,source,repository_id='unchanged',operation_id='unchanged-two',paths=['README.md'],origin='original-repo')
        duplicate=refresh_repository(self.store,source,repository_id='unchanged',operation_id='unchanged-two',paths=['README.md'],origin='original-repo')
        self.assertEqual(second['receipt']['status'],'accepted')
        self.assertEqual(second['changed_paths'],[])
        self.assertNotEqual(first['occurrences'][0]['id'],second['occurrences'][0]['id'])
        self.assertFalse(second['occurrences'][0]['data']['lineage']['independent_warrant'])
        self.assertEqual(duplicate['receipt'],second['receipt'])

    def test_unsafe_and_secret_paths_refused(self):
        for path in ['../outside', '/absolute', 'C:/absolute', '.git/config', '.env.local', 'auth.json', 'nested/credentials.json','nested/private.pem','.npmrc']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                safe_relative_path(path)

    def test_capture_access_is_not_public(self):
        result = capture_text(self.store, 'private canary', 'private://source', operation_id='private')
        with self.assertRaises(KeyError):
            self.store.get(result['source']['id'], principal='visitor')

    def test_identical_bytes_keep_distinct_source_identity(self):
        a=capture_text(self.store,'same original bytes','author://one',operation_id='origin-one')
        b=capture_text(self.store,'same original bytes','author://two',operation_id='origin-two')
        self.assertEqual(a['source']['data']['blob'],b['source']['data']['blob'])
        self.assertNotEqual(a['source']['id'],b['source']['id'])

    def test_git_snapshot_separates_exact_commit_from_dirty_overlay(self):
        source=self.root/'git-source'
        source.mkdir()
        def git(*args):
            subprocess.run(['git','-C',str(source),*args],check=True,capture_output=True)
        git('init')
        (source/'README.md').write_text('Original bounded scope.',encoding='utf-8')
        git('add','README.md')
        git('-c','user.name=Fixture Author','-c','user.email=fixture@example.invalid','commit','-m','Synthetic corpus fixture')
        first=inspect_repository(source,paths=['README.md'])
        (source/'README.md').write_text('Changed bounded scope.',encoding='utf-8')
        dirty=inspect_repository(source,paths=['README.md'])
        self.assertEqual(first['base_commit'],dirty['base_commit'])
        self.assertEqual(first['overlay'],[])
        self.assertEqual(dirty['overlay'][0]['base_sha256'],first['manifest'][0]['sha256'])
        self.assertEqual(dirty['overlay'][0]['sha256'],dirty['manifest'][0]['sha256'])
        self.assertNotEqual(first['overlay_digest'],dirty['overlay_digest'])

    def test_archive_preserves_exact_legacy_fields_and_original_bytes(self):
        archive = self.root / 'ancestry.zip'
        world = {'version':'1.0.0', 'concepts':[{'id':'legacy-a','label':'Enough','opaque':{'x':1}}], 'edges':[], 'sources':[{'id':'paper','citation':'unverified'}]}
        raw = json.dumps(world, indent=3).encode()
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('src/world.json', raw)
            output.writestr('src/core.js', b'export const legacy = true;\n')
        parsed = read_ancestry_archive(archive)
        self.assertEqual(parsed['world_bytes'], raw)
        receipt = migrate_ancestry(self.store, archive, operation_id='legacy')
        imported = self.store.get('ancestry:concept:legacy-a')
        self.assertEqual(imported['data']['facets']['legacy'], world['concepts'][0])
        self.assertEqual(imported['data']['members'], [])
        self.assertEqual(receipt['literature_verification'], 'not_performed')

    def test_archive_traversal_refused(self):
        archive = self.root / 'unsafe.zip'
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('../world.json', '{}')
        with self.assertRaises(ValueError):
            read_ancestry_archive(archive)

    def test_public_ancestry_namespace_and_all_fields_survive(self):
        result=migrate_ancestry(self.store)
        self.assertEqual(result['receipt']['status'],'accepted')
        ancestry=self.store.get('ancestry:world')['data']
        world=ancestry['legacy']
        self.assertEqual(ancestry['namespace'], 'Ancestry/1.0.0-public.1')
        self.assertTrue(all(source['url'].startswith('https://') for source in world['sources'].values()))
        self.assertEqual(len(world['nodes']),16)
        self.assertEqual(len(world['edges']),7)
        self.assertEqual(len(world['sources']),16)
        records={r['id']:r for r in self.store.list_records()}
        for node in world['nodes']:
            self.assertEqual(records['ancestry:concept:'+node['id']]['data']['facets']['legacy'],node)
        for edge in world['edges']:
            self.assertEqual(records['ancestry:edges:'+edge['id']]['data']['legacy'],edge)
        for key,source in world['sources'].items():
            self.assertEqual(records['ancestry:sources:'+key]['data']['scope']['legacy'],source)
        original=records['ancestry:original:src/world.json']
        self.assertEqual(original['data']['blob'],'a4d0de5410f91f5d6717ad669cfea2cd4d294c5e140730fdaa57b132c37ff1d3')
        self.assertEqual(json.loads(self.store.read_blob(original['data']['blob'])),world)

    def test_synthetic_fixture_complete_and_grounded_copy_lineage(self):
        result = ingest_corpus_fixture(self.store, operation_id='synthetic-corpus')
        self.assertEqual(result['receipt']['status'], 'accepted')
        registry = self.store.get('corpus:mc-local')
        self.assertEqual(len(registry['data']['members']), 4)
        concepts = self.store.list_records('concept')
        self.assertEqual(len(concepts), 6)
        self.assertTrue(all(concept['data']['members'] for concept in concepts))
        records = {r['id']: r for r in self.store.list_records()}
        sources={r['id']:r for r in records.values() if r['type']=='source'}
        coverage=registry['data']['source_mapping_coverage']
        self.assertEqual({x['source_id'] for x in coverage},set(sources))
        self.assertTrue(any(x['state']=='captured_unplaced' for x in coverage))
        self.assertTrue(any(x['state']=='literal_occurrence_linked' for x in coverage))
        for concept in concepts:
            for member in concept['data']['members']:
                assertion = records[member]
                source = records[assertion['data']['source_id']]
                anchor = assertion['data']['anchor']
                self.assertEqual(assertion['data']['text'], source['data']['text'][anchor['start']:anchor['end']])
                self.assertEqual(hashlib.sha256(assertion['data']['text'].encode()).hexdigest(), anchor['sha256'])
                self.assertEqual(assertion['data']['source_revision'],source['revision'])
                self.assertGreaterEqual(len(assertion['data']['text']),60)
                self.assertNotIn('<html',assertion['data']['text'].lower())
        occurrences = self.store.list_records('occurrence')
        self.assertTrue(any(x['data']['lineage'].get('origin') for x in occurrences))
        self.assertTrue(all(x['data']['lineage'].get('independent_warrant') is False for x in occurrences))

    def test_synthetic_rebuild_is_portable_and_matches_published_bytes(self):
        first, second = self.root / 'first', self.root / 'second'
        build(first)
        build(second)
        fixture = Path(__file__).parents[1] / 'fixtures'
        for directory in ('mc_repos', 'cross_repo_concepts'):
            def payload(root):
                return {p.relative_to(root).as_posix(): p.read_bytes()
                        for p in (root / directory).rglob('*') if p.is_file()}
            self.assertEqual(payload(first), payload(second))
            self.assertEqual(payload(first), payload(fixture))
        catalog = json.loads((first / 'mc_repos/catalog.json').read_text())
        self.assertEqual(catalog['fixture_kind'], 'synthetic_research_examples')
        self.assertEqual(catalog['excluded_repositories'], [])
        self.assertEqual(catalog['associated_artifacts'], [])
        self.assertEqual(catalog['discovery_gaps'], [])
        blobs = set()
        for source in catalog['sources']:
            raw = (first / 'mc_repos/blobs' / source['sha256']).read_bytes()
            blobs.add(source['sha256'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source['sha256'])
            self.assertEqual(len(raw), source['bytes'])
            self.assertTrue(source['origin'].startswith('synthetic://'))
        self.assertEqual(blobs, {p.name for p in (first / 'mc_repos/blobs').iterdir()})
        for member in catalog['members']:
            self.assertTrue(member['snapshot']['root'].startswith('synthetic://'))
            self.assertIsNone(member['snapshot']['base_commit'])
            self.assertIsNone(member['snapshot']['ref'])

    def test_synthetic_builder_refuses_overwriting_existing_fixture(self):
        output = self.root / 'destination'
        build(output)
        marker = output / 'mc_repos' / 'keep.txt'
        marker.write_text('existing contents', encoding='utf-8')
        with self.assertRaises(FileExistsError):
            build(output)
        self.assertEqual(marker.read_text(), 'existing contents')

    def test_live_demo_preparation_uses_only_synthetic_sources(self):
        from research_swss.tests.live_demo import prepare
        store, selected = prepare(self.root / 'demo')
        self.assertEqual(selected, store.get('concept:identity')['data']['members'])
        self.assertGreaterEqual(len(selected), 2)
        for assertion_id in selected:
            assertion = store.get(assertion_id)
            source = store.get(assertion['data']['source_id'])
            self.assertTrue(source['data']['origin'].startswith('synthetic://'))
        repeated, again = prepare(self.root / 'demo')
        self.assertEqual(selected, again)
        self.assertEqual(store.head, repeated.head)

    def test_nomination_keeps_complete_paragraph_and_refuses_literal_html(self):
        paragraph='A scoped equivalence compares maneuver behavior under its declared observer.\nThe continuation belongs to the same complete paragraph and preserves the distinction.'
        source={'id':'source-one','revision':'source-r1','data':{'text':'# Identity\n\n'+paragraph+'\n\nRuntime identity is an artifact version label.','metadata':{'path':'README.md'}}}
        nominated=nominate_memberships([source])
        self.assertEqual(nominated['identity'][0]['text'],paragraph)
        html={'id':'html','revision':'html-r1','data':{'text':'<p>Scoped equivalence compares maneuver behavior and requires its declared observer.</p>','metadata':{'path':'spec.html'}}}
        self.assertTrue(all(not x for x in nominate_memberships([html]).values()))
        source['data']['text']=source['data']['text'].replace('\n','\r\n')
        nominated=nominate_memberships([source])
        self.assertEqual(nominated['identity'][0]['text'],paragraph.replace('\n','\r\n'))


if __name__ == '__main__':
    unittest.main()
