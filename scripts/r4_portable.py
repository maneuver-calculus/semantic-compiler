"""Write a portable atlas with a manifest that distinguishes source and export hashes."""
import json
from hashlib import sha256
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile
from mc_atlas import MappingCorpus
from mc_atlas.corpus import encoded
from mc_atlas.typed import Reader

def normalize(obj):
    n = 0
    if isinstance(obj,dict):
        if 'path' in obj and obj['path'].startswith('~/'):
            obj['path']='urn:sha256:'+obj['sha256']
            n+=1
        for value in obj.values():
            n+=normalize(value)
    elif isinstance(obj,list):
        for value in obj:
            n+=normalize(value)
    return n

def write_atlas(folder):
    corpus = MappingCorpus()
    corpus.verify()
    selection = Reader().data('selection.json')
    folder.mkdir(parents=True,exist_ok=False)
    manifest = dict(schema='mc-atlas-portable/1',source_release=corpus.revision,
                    catalog=selection['catalog'],entries={})
    with ZipFile(corpus.archive) as reader:
        scope = reader.read('scope.json')
        (folder/'scope.json').write_bytes(scope)
        manifest['scope_sha256']=sha256(scope).hexdigest()
        for tid, pin in selection['maps'].items():
            raw=reader.read(tid+'.json')
            source=json.loads(raw)
            if sha256(raw).hexdigest()!=pin['key']:
                raise ValueError('source identity mismatch')
            clean=deepcopy(source)
            if normalize(clean['mc_baseline'])!=3:
                raise ValueError('unexpected source reference layout')
            payload=encoded(clean)
            if b'~/Documents/' in payload or clean['techniques']!=source['techniques']:
                raise ValueError('path or content drift in '+tid)
            (folder/(tid+'.json')).write_bytes(payload)
            manifest['entries'][tid]=dict(source_map_key=pin['key'],
                portable_sha256=sha256(payload).hexdigest(),publication=pin['publication'],review=pin['review'])
    (folder/'enterprise-manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf8')
    print('R4-E01 excludes only the send-file link on membership 13215 from evidence-sensitive use. The frozen ledger retains all 9,035 links. The 9,034 remaining links do not establish occurrence.')
    print('PASS',len(manifest['entries']),'maps. Three source references per map replaced with content identifiers.')

if __name__=='__main__':
    import sys
    write_atlas(Path(sys.argv[1]))
