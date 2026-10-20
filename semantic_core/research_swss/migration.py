"""Import curator Ancestry records without claiming cited literature verification."""
import json
from pathlib import Path
import stat
import zipfile
from .capture import digest, revision, prior_receipt
from .contracts import record
from .repository_ingest import safe_relative_path


def read_ancestry_archive(path, *, max_bytes=5_000_000):
    path = Path(path)
    raw = path.read_bytes()
    if len(raw) > max_bytes:
        raise ValueError('Archive exceeds import budget')
    selected = {}
    total = 0
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            name = safe_relative_path(item.filename.rstrip('/'))
            if stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError('Archive symlinks unsupported')
            total += item.file_size
            if total > max_bytes or item.file_size > 2_000_000:
                raise ValueError('Expanded archive exceeds import budget')
            if item.is_dir():
                continue
            if name in selected:
                raise ValueError('Duplicate archive member')
            if name.endswith('src/world.json') or name.endswith('src/core.js') or name.endswith('src/SOURCE_NOTES.md') or '/tests/' in '/' + name or name.endswith('README.md'):
                selected[name] = archive.read(item)
    worlds = [name for name in selected if name.endswith('src/world.json')]
    if len(worlds) != 1:
        raise ValueError('Archive must contain exactly one Ancestry world')
    world_bytes = selected[worlds[0]]
    world = json.loads(world_bytes)
    if not isinstance(world, dict) or not isinstance(world.get('nodes', world.get('concepts')), list):
        raise ValueError('Unsupported legacy world schema')
    return {'archive_sha256': digest(raw), 'members': selected, 'world_bytes': world_bytes, 'world': world, 'world_member': worlds[0]}


def migrate_ancestry(store, path=None, *, operation_id='ancestry-import', access=('owner',), actor='owner'):
    if path is None:
        fixture = Path(__file__).parent / 'fixtures' / 'ancestry'
        manifest = json.loads((fixture / 'manifest.json').read_text(encoding='utf-8'))
        members = {name: (fixture / 'blobs' / value['sha256']).read_bytes() for name, value in manifest['members'].items()}
        for name, raw in members.items():
            if digest(raw) != manifest['members'][name]['sha256']:
                raise ValueError('Ancestry original-byte digest mismatch')
        world_member = manifest['world_member']
        imported = {'archive_sha256': manifest['archive_sha256'], 'members': members, 'world_member': world_member, 'world': json.loads(members[world_member]), 'namespace': manifest.get('namespace','Ancestry/1.0.0'), 'publication_derivation': manifest.get('publication_derivation')}
    else:
        imported = read_ancestry_archive(path)
    namespace = imported.get('namespace', 'Ancestry/1.0.0')
    existing = prior_receipt(store, operation_id)
    request_digest = digest(json.dumps({'archive': imported['archive_sha256'], 'namespace':namespace, 'members': {k:digest(v) for k,v in imported['members'].items()}, 'access':list(access), 'actor':actor}, sort_keys=True).encode())
    if existing is not None:
        if existing['metadata'].get('ancestry_request_digest') != request_digest:
            raise ValueError('Ancestry operation identity collision')
        return {'receipt': existing, 'literature_verification': 'not_performed'}
    records = []
    sources = {}
    for name, raw in imported['members'].items():
        source_id = 'ancestry:original:' + name
        source = record('source', source_id, {'text':raw.decode('utf-8'), 'blob':store.put_blob(raw), 'origin':'archive:' + imported['archive_sha256'] + '!/' + name, 'inspected_extent':{'scope':'curator artifact; cited external literature not inspected'}, 'metadata':{'legacy_namespace':namespace,'original_member':name,'literature_verification':'not_performed'}}, access=access, actor=actor, revision=revision(operation_id, source_id))
        records.append(source)
        sources[name] = source
    world_source = sources[imported['world_member']]
    world = imported['world']
    ids = set()
    node_collection = 'nodes' if 'nodes' in world else 'concepts'
    for collection, kind in [(node_collection,'concept'), ('edges','bridge'), ('sources','assertion')]:
        values = world.get(collection, [])
        iterator = values.items() if isinstance(values, dict) else enumerate(values)
        for index, legacy in iterator:
            legacy_id = legacy.get('id', index if isinstance(index,str) else None)
            if not isinstance(legacy_id, str) or not legacy_id or (collection,legacy_id) in ids:
                raise ValueError('Missing or duplicate legacy ID')
            ids.add((collection,legacy_id))
            object_id = 'ancestry:' + ('concept' if kind == 'concept' else collection) + ':' + legacy_id
            pointer_index=str(index).replace('~','~0').replace('/','~1')
            anchor = {'kind':'json_pointer','pointer':'/' + collection + '/' + pointer_index,'coordinate_source':world_source['revision'],'sha256':world_source['data']['blob']}
            if kind == 'concept':
                data = {'label':legacy.get('label') or legacy.get('title') or legacy_id, 'question':'What does the curator say about ' + legacy_id + '?','members':[], 'facets':{'legacy':legacy,'anchor':anchor,'namespace':namespace,'status':'curator_candidate','literature_verification':'not_performed'}}
            elif kind == 'assertion':
                data = {'text':json.dumps(legacy, ensure_ascii=False), 'role':'curator_citation','status':'source_statement','source_id':world_source['id'],'source_revision':world_source['revision'],'anchor':anchor,'scope':{'namespace':namespace,'legacy':legacy,'literature_verification':'not_performed'}}
            else:
                data = {'source':'ancestry:concept:' + str(legacy.get('from','unknown')), 'target':'ancestry:concept:' + str(legacy.get('to','unknown')), 'relation':legacy.get('kind') or legacy.get('type') or legacy.get('relation') or 'legacy_edge','status':'candidate','legacy':legacy,'anchor':anchor,'namespace':namespace,'prohibited_transfers':['historical_influence','predicate_substitution','literature_verification']}
            refs=[world_source['revision']]
            if kind=='bridge':
                for endpoint in (data['source'],data['target']):
                    match=next((r for r in records if r['id']==endpoint),None)
                    if match is None:
                        raise ValueError('Legacy edge references unknown concept')
                    refs.append(match['revision'])
            records.append(record(kind,object_id,data,refs=list(dict.fromkeys(refs)),access=access,actor=actor,revision=revision(operation_id,object_id)))
    corpus_id = 'ancestry:world'
    records.append(record('corpus',corpus_id,{'members':[x['id'] for x in records], 'coverage':'curator package and exact selected import bytes; external literature uninspected', 'legacy':world, 'namespace':namespace,'archive_sha256':imported['archive_sha256'],'publication_derivation':imported.get('publication_derivation'),'literature_verification':'not_performed'},refs=[x['revision'] for x in records],access=access,actor=actor,revision=revision(operation_id,corpus_id)))
    receipt = store.commit(operation_id,records,expected_head=store.head,actor=actor,metadata={'ancestry_request_digest':request_digest,'literature_verification':'not_performed'})
    return {'receipt':receipt,'literature_verification':'not_performed'}
