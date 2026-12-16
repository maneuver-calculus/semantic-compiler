"""Repartition the exact authorized campaign into its complete 630-member review packet.

Ported from campaign/agent-review/build.py (SHA-256 in campaign-lock.json).
Only the full packet is needed. Historical code is an inert checksum-bound
packet member. Never execute or extract it. Use build_enterprise.py for restoration.
"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def small(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def lines(records):
    return ''.join(small(r) + '\n' for r in records).encode()


def format_index(value):
    return ('{\n' + ',\n'.join('  ' + small(k) + ': ' + small(v)
                             for k, v in value.items()) + '\n}\n').encode()


def partition(original, here, lock):
    release = lock['release']

    def release_input(rel):
        return 'corpus/releases/enterprise/' + release + '/' + rel

    if not sha(original.read_bytes()) == '216ffd1d5a0f9344347f92728875efedae40703a30e0700600fec0b9f11308c8':
        raise ValueError('Campaign invariant failed at original line 21')
    with ZipFile(original) as z:
        release_raw = z.read(release_input('manifest.json'))
        manifest = json.loads(release_raw)
        raw = z.read(release_input('atlas.json'))
        report = json.loads(z.read('campaign/progress.json'))
        notes = z.read('campaign/NORMALIZATION.md')
    if not sha(raw) == manifest['files']['atlas.json']:
        raise ValueError('Campaign invariant failed at original line 28')
    if not report['enterprise_release'] == manifest['release'] == release:
        raise ValueError('Campaign invariant failed at original line 29')
    data = json.loads(raw)
    atlases = data.pop('atlases')
    if not (data['totals'] == report['totals'] and data['pin'] == report['pin']):
        raise ValueError('Campaign invariant failed at original line 32')
    if not (len(atlases) == 619 and len(data['records']) == 706):
        raise ValueError('Campaign invariant failed at original line 33')
    first = atlases['T1001']
    group = first['techniques'][0]
    common = {k: first[k] for k in ['schema', 'date', 'catalog', 'mc_baseline']}
    layout = dict(common=common, methods=[], order=list(atlases), map_keys=list(first), row_keys=list(group['procedures'][0]), citation_keys=list(group['procedures'][0]['citations'][0]), group_keys=list(group))
    docs = {}
    sources = {}
    fetches = {}
    full = {}
    defs = []
    cases = []
    index = io.StringIO()
    out = csv.writer(index, lineterminator='\n')
    out.writerow('technique name parent origin tactics rows placed unresolved qualified alternatives multi passage_linked supported citations definitions memberships release'.split())
    by_case = {(v['technique'], v['id']): v for v in report['unresolved_and_qualified']}
    seen = set()
    counts = Counter()
    for tid, r in data['records'].items():
        entry = report['entries'][tid]
        preserved = entry['preserved']
        origin = ('Discovery' if preserved else 'new') if r['procedures'] else 'empty'
        keys = ('placed', 'unplaced', 'placed_with_question', 'alternatives', 'multi', 'report_core_procedures', 'rows_with_supported_tag', 'citation_edges', 'maneuvers', 'memberships')
        out.writerow([tid, r['name'], r['parent'], origin, '|'.join(r['tactics']), r['procedures'], *(r.get('counts', {}).get(k, 0) for k in keys), r['release']])
        if not r['procedures']:
            if not (tid not in atlases and r['release'] is None):
                raise ValueError('Campaign invariant failed at original line 51')
            continue
        m = atlases[tid]
        g, = m['techniques']
        if not (r['release'] == entry['release'] and g['id'] == tid):
            raise ValueError('Campaign invariant failed at original line 54')
        if not all((m[k] == val for k, val in common.items())):
            raise ValueError('Campaign invariant failed at original line 55')
        if m['method'] not in layout['methods']:
            layout['methods'].append(m['method'])
        for key, fetch in m['fetches'].items():
            if not fetches.setdefault(key, fetch) == fetch:
                raise ValueError('Campaign invariant failed at original line 58')
        metadata = {'method_id': layout['methods'].index(m['method']), 'fetch_ids': list(m['fetches'])}
        metadata.update({k: v for k, v in m.items() if k not in (*common, 'techniques', 'fetches', 'method')})
        cores = {v['id']: v for v in g['cores']}
        for c in cores.values():
            defs.append(dict(technique=tid, rows=len(c['procedures']), **{k: v for k, v in c.items() if k != 'procedures'}))
        for p in g['procedures']:
            if not p['id'] not in seen:
                raise ValueError('Campaign invariant failed at original line 65')
            seen.add(p['id'])
            if not (p.pop('technique'), p.pop('technique_name'), p.pop('technique_id'), p.pop('technique_revision')) == (tid, r['name'], r['stix'], r['revision']):
                raise ValueError('Campaign invariant failed at original line 67')
            counts[p['status']] += 1
            counts['memberships'] += len(p['memberships'])
            counts['citations'] += len(p['citations'])
            warrants = {w['w']: w['support'] for e in p['citations'] for w in e['warrants']}
            counts['findings'] += len(warrants)
            if p['catalog_open'] or p['alternatives']:
                issue = by_case.pop((tid, p['id']))
                if not (issue['open'] == (p['catalog_open'] or '') and issue['alternatives'] == p['alternatives']):
                    raise ValueError('Campaign invariant failed at original line 75')
                cases.append(dict(**issue, origin=origin, memberships=[dict(core=tag['core'], basis=tag['basis'], support=sorted({warrants[k] for k in tag['warrants']})) for tag in p['memberships']]))
            for e in p['citations']:
                doc = {k: e.pop(k) for k in ('url', 'bibliography', 'expected_title', 'identity', 'reason', 'total_blocks', 'fetch', 'observed_title', 'edition')}
                doc_key = small(doc)
                ref = docs.setdefault(doc_key, 'R%04d' % (len(docs) + 1))
                sources[ref] = doc
                e['source'] = ref
        header = {k: g[k] for k in ('id', 'name', 'counts')}
        full['maps/' + tid + '.json'] = (small(header)[:-1] + ',\n"cores":[\n' + ',\n'.join(map(small, g['cores'])) + '\n],\n"procedures":[\n' + ',\n'.join(map(small, g['procedures'])) + '\n],\n"metadata":' + small(metadata) + '}\n').encode()
    if not (not by_case and len(cases) == 3551 and (len(seen) == 17636) and (len(defs) == 2345)):
        raise ValueError('Campaign invariant failed at original line 88')
    if not counts == Counter(placed=16988, unresolved=648, memberships=24506, citations=24145, findings=13939):
        raise ValueError('Campaign invariant failed at original line 89')
    cases.sort(key=lambda x: (x['status'] != 'unresolved', x['origin'] == 'Discovery', x['technique'], x['subject'].casefold(), x['id']))
    basic = {'index.csv': index.getvalue().encode(), 'NORMALIZATION.md': notes, 'release.json': release_raw, 'cases.jsonl': lines(cases)}
    full.update(basic)
    full.update({'enterprise.json': format_index(data), 'sources.json': format_index(sources), 'fetches.json': format_index(fetches), 'layout.json': format_index(layout), 'restore.py': (here / 'restore.py').read_bytes()})
    full['README.md'] = ((here/'Agent-Review.md').read_text(encoding='utf8') + '\n' +
                         (here/'common.md').read_text(encoding='utf8')).encode()
    full['SHA256SUMS'] = ''.join(sha(v)+'  '+name+'\n' for name,v in sorted(full.items())).encode()
    return full


def generate(root, target):
    lock = json.loads(Path(__file__).with_name('campaign-lock.json').read_bytes())
    if target.exists() or target.is_symlink():
        raise ValueError('Choose a new packet destination')
    packet = partition(root/'MC-Enterprise-v20.1-619-maps-2fe694498dda.zip',
                       root/'campaign/agent-review', lock)
    with TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)/'packet.zip'
        with ZipFile(stage, 'x') as z:
            for name in sorted(packet, key=lambda p: (p != 'README.md', p)):
                item = ZipInfo(name, (2026, 12, 14, 19, 0, 42))
                z.writestr(item, packet[name], compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(stage) as z:
            if z.testzip() or len(z.namelist()) != 630 or any(z.read(k) != v for k,v in packet.items()):
                raise ValueError('Packet member mismatch')
        if sha(stage.read_bytes()) != lock['packet']:
            raise ValueError('Wrong agent review packet digest')
        stage.rename(target)
    print('PASS 630 members', lock['packet'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('campaign', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    generate(args.campaign, args.target)
