"""Bounded package checks in the explicitly selected dependency environment."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'semantic_core'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', choices=('standard', 'ontology'), default='standard')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    if sys.version_info < (3, 12):
        raise ValueError('Python 3.12 or newer is required')
    import mc_mvp, mc_world.pipeline, mc_ontology
    dependencies = {}
    if args.profile == 'ontology':
        mc_ontology.require_ontology()
        dependencies = {key: importlib.metadata.version(key) for key in mc_ontology.TESTED}
        if dependencies != mc_ontology.TESTED:
            raise ValueError(f'Unexpected ontology dependency versions: {dependencies}')
    from mc_ontology import locked_profile
    module_paths = {m.__name__: str(Path(m.__file__).resolve()) for m in (mc_mvp, mc_world.pipeline, mc_ontology)}
    if not all(Path(p).is_relative_to(ROOT / 'semantic_core') for p in module_paths.values()):
        raise ValueError('Imported a product module outside the extracted package')
    manifest = json.loads((ROOT / 'MANIFEST.json').read_text())
    if mc_ontology.ONTOLOGY_CORE_VERSION != manifest['components']['ontology']:
        raise ValueError('Ontology compiler version mismatch')
    profile = locked_profile()
    if profile['digest'] != manifest['ontology_source_manifest_sha256']:
        raise ValueError('Ontology profile does not match release identity')
    loaded = None
    if args.profile == 'ontology':
        from mc_ontology.package import package
        loaded = package()
    elif set(sys.modules).intersection(mc_ontology.TESTED):
        raise ValueError('Unexpected dependency during standard imports')
    if loaded is not None and (not loaded.core or not loaded.shapes):
        raise ValueError('Ontology graph or shapes were not loaded')
    ontology_root = ROOT / 'semantic_core/mc_ontology'
    source_manifest = json.loads((ontology_root / 'sources/manifest.json').read_text(encoding='utf-8'))
    source_assets = len(source_manifest['files'])
    if source_assets != 140 or source_assets != manifest['source_assets']:
        raise ValueError('Unexpected current ontology source asset count')
    if any((ontology_root / name).exists() for name in ('_legacy_v010', '_legacy_v020', '_legacy_v030')):
        raise ValueError('Historical ontology runtimes are present in the current-only package')
    swss = {'included': manifest['components']['research_swss'] is not None}
    if swss['included']:
        import research_swss.capture, research_swss.store, research_swss.exchange
        for module in (research_swss.capture, research_swss.store, research_swss.exchange):
            path = Path(module.__file__).resolve()
            if not path.is_relative_to(ROOT / 'semantic_core/research_swss'):
                raise ValueError('Research SWSS imported outside the extracted package: ' + str(path))
            module_paths[module.__name__] = str(path)
        from research_swss.capture import capture_text
        from research_swss.store import ResearchStore
        from research_swss.exchange import export_world, import_world
        store = ResearchStore(args.out / 'research-world')
        first = capture_text(store, 'Independent authored concept: original meaning.', 'author://release-check', operation_id='capture-one')
        second = capture_text(store, 'Independent authored concept: revised meaning.', 'author://release-check', operation_id='capture-two')
        if store.get(first['source']['id'], revision=first['source']['revision']) != first['source']:
            raise ValueError('Original Research SWSS source revision was not retained')
        payload = export_world(store)
        import_world(payload, args.out / 'restored-research-world')
        restored = ResearchStore(args.out / 'restored-research-world')
        if restored.get(second['source']['id']) != second['source']:
            raise ValueError('Research SWSS restoration mismatch')
        swss.update(source_revisions=2, old_revision_retained=True, restored=True, provider_calls=0)
    result = {'python': sys.version, 'executable': sys.executable, 'dependencies': dependencies,
              'imports': module_paths, 'ontology_profile': profile, 'profile': args.profile, 'core_triples': len(loaded.core) if loaded else None,
              'shape_triples': len(loaded.shapes) if loaded else None, 'source_assets': source_assets,
              'historical_ontology_runtimes_included': False, 'research_swss': swss,
              'full_ontology_verified': False, 'provider_calls': 0}
    (args.out / 'report.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
