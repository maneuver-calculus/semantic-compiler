"""Verify R4 review anchors against the private Enterprise 20.1 corpus, offline.

Run with three positional arguments, the corpus root, exported mapping directory
and summary JSON destination. Only the summary is suitable for distribution.
This checks source identity and exact spans, without evaluating the interpretation
of a passage or regenerating the parser cache.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile


PIN = '539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5'
KEY = ('technique', 'definition', 'map_key', 'relationship', 'revision')
SOURCE = KEY + ('subject', 'subject_id', 'description_sha256', 'original', 'warrants')
ANCHOR = ('citation', 'edition', 'parser', 'locator', 'start', 'end')
EXPECTED = {'multi': 274, 'flagged': 1221, 'control': 318}


class InvalidEvidence(Exception):
    """Fixed error labels prevent disclosure of source text and local paths."""


def require(ok, label):
    if not ok:
        raise InvalidEvidence(label)


def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()


def canonical(value):
    return digest(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')))


def unique(items):
    obj = dict(items)
    require(len(obj) == len(items), 'duplicate JSON key')
    return obj


def check_catalog(root, packaged, techniques):
    raw = (root / '.atlas-catalog' / 'enterprise-attack-20.1.json').read_bytes()
    require(sha256(raw).hexdigest() == PIN, 'Enterprise bundle mismatch')
    stix = {r['id']: r for r in json.loads(raw)['objects']}
    roster = {}
    for technique in sorted(techniques):
        require(re.fullmatch(r'T[0-9]{4}(?:\.[0-9]{3})?', technique), 'invalid technique ID')
        local = root / 'mappings' / technique / 'catalog.json'
        for record in json.loads(local.read_bytes(), object_pairs_hook=unique):
            rid = record['id']
            ref = stix[rid]
            target = stix[ref['target_ref']]
            require(rid not in roster and ref['relationship_type'] == 'uses'
                    and target['id'] == record['technique_id']
                    and target['external_references'][0]['external_id'] == technique == record['technique']
                    and ref['source_ref'] == record['subject_id']
                    and stix[ref['source_ref']]['name'] == record['subject'], 'catalog identity mismatch')
            require(packaged[rid] == dict(description=ref['description'], revision=ref['modified'])
                    and record['revision'] == ref['modified']
                    and record['description'] == ref['description']
                    and record['description_sha256'] == digest(ref['description']),
                    'catalog description or revision mismatch')
            roster[rid] = record
    require(len(roster) == 17636 and roster.keys() == packaged.keys(), 'incomplete relationship census')
    return stix, roster


def check_warrant(source, warrant, stix, record):
    rid = source['relationship']
    cite = warrant['citation']
    prefix = rid + '@' + source['revision'] + '/external_references/'
    index = int(cite.rsplit('/', 1)[-1])
    require(index >= 0 and cite == prefix + str(index), 'wrong citation origin')
    url = stix[rid]['external_references'][index]['url']
    require(any(c['id'] == cite and c['url'] == url for c in record['citations'])
            and warrant['fetch'] == digest(url), 'wrong citation target')
    # Atlas passage IDs use the original JSON array encoding, including spaces.
    require(warrant['w'] == digest(json.dumps([warrant[k] for k in ANCHOR]))[:24]
            and source['definition'] in warrant['cores'], 'warrant ID or binding mismatch')


def check_blocks(cache, edition, items):
    require(re.fullmatch('[0-9a-f]{64}', edition), 'invalid edition identifier')
    raw = (cache / 'objects' / edition).read_bytes()
    require(sha256(raw).hexdigest() == edition, 'raw edition digest mismatch')
    for fetch in {w['fetch'] for kind, _, w in items if kind == 'warrant'}:
        receipt = json.loads((cache / 'receipts' / (fetch + '.json')).read_bytes())
        require(receipt['status'] == 'retrieved' and receipt['edition'] == edition
                and receipt['bytes'] == len(raw) and digest(receipt['url']) == fetch,
                'fetch receipt mismatch')
    with gzip.open(cache / 'parsed' / (edition + '.json.gz')) as stream:
        parsed = json.load(stream)
    by_location = defaultdict(list)
    for block in parsed['blocks']:
        by_location[block['l']].append(block['t'])
    for kind, number, item in items:
        blocks = by_location[item['locator']]
        require(parsed['parser'] == item['parser'] and len(blocks) == 1, 'parser or locator mismatch')
        text = blocks[0]
        require(digest(text) == item['block_sha256'], 'source block digest mismatch')
        if kind == 'dispute':
            # These alternatives are anchored to whole blocks, without subspans.
            start, end = 0, len(text)
        else:
            start, end = item['start'], item['end']
        require(type(start) is int and type(end) is int and 0 <= start < end <= len(text),
                'invalid source offsets')
        fingerprint = digest(text[start:end])
        if kind == 'supplement':
            require(fingerprint == item['span_sha256'], 'supplementary span digest mismatch')
        yield [number, kind, edition, item['parser'], item['locator'], item['block_sha256'],
               start, end, fingerprint]


def verify(root, mapping):
    hashes = {'enterprise_sha256': PIN}
    def read(name, extension):
        data = (mapping / (name + extension)).read_bytes()
        hashes[name + '_sha256'] = sha256(data).hexdigest()
        if extension == '.jsonl':
            return [json.loads(row, object_pairs_hook=unique) for row in data.splitlines()]
        return json.loads(data, object_pairs_hook=unique)

    sources = read('memberships', '.jsonl')
    rows = read('placements', '.jsonl')
    require(len(sources) == len(rows) == 24506 and
            len({m['source_sha256'] for m in sources}) == len(sources), 'membership count mismatch')
    techniques = {m['technique'] for m in sources}
    require(len(techniques) == 619, 'technique count mismatch')
    stix, roster = check_catalog(root, read('catalog', '.json'), techniques)
    assessed = Counter()
    counts = Counter()
    editions = defaultdict(list)
    ids, receipts = set(), set()
    for n, (s, row) in enumerate(zip(sources, rows), 1):
        record = roster[s['relationship']]
        require(all(row[k] == s[k] for k in KEY)
                and all(s[k] == record[k] for k in ('technique','subject','subject_id','description_sha256','revision'))
                and canonical({k: s[k] for k in SOURCE}) == row['source_sha256'] == s['source_sha256'],
                'membership source mismatch')
        if 'assessment' not in row:
            continue
        assessment = row['assessment']
        assessed[assessment['population']] += 1
        warrants = {w['w']: w for w in s['warrants']}
        require(n == assessment['line'] and assessment['source_sha256'] == s['source_sha256']
                and sorted(assessment['checked']) == sorted(warrants) == sorted(s['original']['warrants'])
                and len(warrants) == len(s['warrants']), 'assessment coverage mismatch')
        for wid, w in warrants.items():
            check_warrant(s, w, stix, record)
            ids.add(wid)
            receipts.add(w['fetch'])
            editions[w['edition']].append(('warrant', n, w))
        support = row.get('support', {})
        ordered = {t: dict(link, evidence=sorted(link['evidence'])) for t, link in support.items()}
        for link in ordered.values():
            if 'passages' in link:
                link['passages'] = sorted(link['passages'], key=canonical)
        require(set(support) == set(row['types']) and canonical(ordered) == assessment['support_sha256'],
                'per-record support mismatch')
        for link in support.values():
            require(link['evidence'] and set(link['evidence']) <= warrants.keys() | {'catalog'},
                    'unknown evidence origin')
            for item in link.get('passages', []):
                ref = warrants[item['warrant']]
                require(item['warrant'] in link['evidence'] and
                        all(item[k] == ref[k] for k in ('parser','edition')), 'unbound supplement')
                editions[item['edition']].append(('supplement', n, item))
            if 'disagreement' in link or link.get('attribution') == 'disputed':
                conflict = link['disagreement']
                other = conflict['related_line']
                require(link['attribution'] == 'disputed' and conflict['resolution'] == 'unresolved'
                        and 1 <= other <= len(sources) and other != n and 'assessment' in rows[other-1],
                        'invalid dispute origin')
                related = sources[other-1]
                require(related['source_sha256'] == conflict['related_placement']
                        and related['subject_id'] == s['subject_id'], 'unrelated dispute')
                alternatives = conflict['alternatives']
                require(len({(a['edition'], a['locator']) for a in alternatives}) == 2,
                        'missing distinct dispute blocks')
                for item in alternatives:
                    require(any(all(item[k] == w[k] for k in ('edition','parser'))
                                for w in related['warrants']), 'unbound dispute edition')
                    editions[item['edition']].append(('dispute', n, item))

    require(assessed == EXPECTED, 'review population mismatch')
    verified = []
    for edition, items in editions.items():
        verified.extend(check_blocks(root / '.atlas-work', edition, items))
        counts.update(kind for kind, _, _ in items)
    require(counts['warrant'] == 1200 and counts['supplement'] == 48 and counts['dispute'] == 2
            and len(ids) == 1099 and len(editions) == len(receipts) == 547, 'source coverage mismatch')
    hashes['verified_anchors_sha256'] = canonical(sorted(verified))
    return dict(status='PASS', techniques=len(techniques), catalog_descriptions=len(roster),
                memberships=len(rows), assessments=sum(assessed.values()), populations=dict(assessed),
                warrant_occurrences=counts['warrant'], distinct_warrants=len(ids),
                raw_editions=len(editions), fetch_receipts=len(receipts),
                supplementary_spans=counts['supplement'], dispute_blocks=counts['dispute'], **hashes)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('corpus_root', type=Path)
    parser.add_argument('mapping', type=Path)
    parser.add_argument('summary', type=Path)
    args = parser.parse_args()
    try:
        summary = verify(args.corpus_root, args.mapping)
        text = json.dumps(summary, sort_keys=True, indent=2) + '\n'
        with NamedTemporaryFile('w', encoding='utf-8', dir=args.summary.parent, delete=False) as temp:
            temp.write(text)
        Path(temp.name).replace(args.summary)
    except InvalidEvidence as exc:
        sys.exit('FAIL - ' + str(exc))
    except (OSError, EOFError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        sys.exit('FAIL - missing, invalid or inaccessible input or output')
    sys.stdout.write(text)


if __name__ == '__main__':
    main()
