"""Source-backed synthetic fixture through the normal project, import and release checks."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .campaign import group
from .catalog_scope import synthetic_calendar
from .errors import MappingError
from .project import MappingProject

from .fixture_pin import LOCKS


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def screen(source, work):
    cache = work / 'cache'
    for name in ('objects', 'receipts'):
        (cache / name).mkdir(parents=True)
    for subject in ('Aster', 'Birch'):
        raw = (source / (subject + '.html')).read_bytes()
        receipt = (source / (subject + '.json')).read_bytes()
        url = json.loads(receipt)['url']
        (cache / 'objects' / sha256(raw).hexdigest()).write_bytes(raw)
        (cache / 'receipts' / (sha256(url.encode()).hexdigest() + '.json')).write_bytes(receipt)
    project = MappingProject('T9999', work / 'projects', bundle=source / 'catalog.json', cache=cache)
    project.initialize()
    project.screen(offline=True)
    rows = project.candidates()
    for edge in rows:
        for hit in edge['candidates']:
            hit['excerpt_sha256'] = sha256(hit['text'].encode()).hexdigest()
    return project, dict(schema='mc-source-packet/1', synthetic=True, draft=project.review(),
                         edges=rows, missing=[dict(relationship='relationship--1', field='returned-value')])


def execute(stage, doc, base, out, source_root, previous, checks):
    with synthetic_calendar(), TemporaryDirectory(dir=out) as folder:
        project, packet = screen(source_root, Path(folder))
        raw = encoded(packet)
        if stage == 'prepare':
            (out / 'packet.json').write_bytes(raw)
        else:
            if stage == 'replay' and (previous / 'packet.json').read_bytes() != raw:
                raise MappingError('packet-mismatch', stage)
            decisions = group(project, **json.loads((base / 'authoring.json').read_bytes()))
            if encoded(decisions) != (base / 'review.json').read_bytes():
                raise MappingError('authored-review-mismatch', stage)
            project.import_review(base / 'review.json')
            project.publish()  # Local digest directory, entirely inside the temporary project.
            project.verify()
            exported = project.export(Path(folder) / 'atlas.json')
            atlas = json.loads(exported.read_bytes())
            if atlas != project.atlas():
                raise MappingError('project-export-drift', stage)
            rows = atlas['techniques'][0]['procedures']
            if ([r['status'] for r in rows] != ['placed', 'unresolved']
                    or rows[0]['memberships'][0]['basis'] != 'report' or rows[1]['memberships']):
                raise MappingError('decision-mismatch', stage)
            checks.append(dict(name='review-dispositions', expected=['admit', 'hold'],
                               actual=['admit', 'hold'], outcome='pass'))
            if stage == 'replay':
                (out / 'atlas.json').write_bytes(encoded(atlas))
            else:
                if (previous / 'atlas.json').read_bytes() != encoded(atlas):
                    raise MappingError('regeneration-mismatch', stage)
                (out / 'proof.json').write_bytes(encoded(dict(
                    synthetic=True, atlas=sha256(encoded(atlas)).hexdigest(),
                    packet=sha256(raw).hexdigest(), approvals=doc['approvals'])))
    for item in doc['expected']:
        actual = sha256((out / item['path']).read_bytes()).hexdigest()
        if actual != item['sha256']:
            raise MappingError('fixture-output-drift', stage)
        checks.append(dict(name=item['role'], expected=item['sha256'], actual=actual, outcome='pass'))
    return ['synthetic-only', 'no-occurrence-assessed', 'not-enterprise']
