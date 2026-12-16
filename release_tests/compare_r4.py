# Historical verification only. Use the 0.1.2a4 environment and its original inputs.
"""Compare preserved R3 and R4 exports, including the scope of individual review.

Run with the installed Release 4 package. Both inputs are read-only. Supply a
new output directory for an inspectable summary, changes and decision ledger.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import argparse

from mc_atlas.typed_conditions import digest, require
from mc_atlas.typed_build import key
from mc_atlas.typed import Reader

IDENTITY = ('technique', 'map_key', 'definition', 'relationship', 'revision')
PRIOR = ('types', 'method', 'rationale', 'followup', 'status', 'row_specific')
FIXED = ('source_sha256', 'subject', 'subject_id', 'description_sha256', 'original', 'warrants', 'occurrence')


def read(root, name):
    return json.loads((root / name).read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def check_export(root, pin):
    require(sha(root / 'integrity.json') == pin, 'wrong selection')
    export = read(root, 'export-hashes.json')
    manifest = read(root, 'integrity.json')['files']
    for name, expected in {**export, **manifest}.items():
        require(Path(name).name == name and sha(root / name) == expected, 'resource drift '+name)
    # Prove each joined membership is exactly the authored decision plus
    # its original evidence, even for fields outside the reviewed population.
    with (root/'placements.jsonl').open('rb') as authored, (root/'memberships.jsonl').open('rb') as joined:
        for left, right in zip(authored, joined, strict=True):
            decision, row = json.loads(left), json.loads(right)
            require(all(row[k] == v for k, v in decision.items()), 'placement join drift')
            source = {k:v for k,v in row.items() if k in IDENTITY or k in FIXED[1:-1]}
            require(digest(source) == row['source_sha256'], 'membership source drift')
            yield row


def target(r):
    screen = r.get('review', {}).get('population') == 'actor-screen'
    exclusion = r['method'] == 'family exclusion'
    require(not (screen and exclusion), 'overlap')
    if exclusion:
        return 'exclusions'
    if screen:
        family = r['technique'].split('.')[0]
        if family == 'T1204':
            return 'useraction'
        if family in ('T1055','T1134','T1548','T1068'):
            return 'authority'
        require(family in ('T1021','T1190','T1203','T1210','T1211','T1212'), 'unexpected actor group')
        return 'service'


def contributions(library):
    pairs = {}
    witnesses = set()
    for pair in library['shared_variable_pairs']:
        records = pair['earlier'], pair['later']
        if pair['canUnlock']:
            pairs[records] = pair['remaining']
        for requirement in pair['conditions']:
            for q in requirement['comparisons']:
                if q['type_witness']:
                    witnesses.add((*records, q['clause'], requirement['clause'],
                                   q['effect']['variable'], q['effect']['value']))
    return pairs, witnesses


def compare(old, current, out):
    reader = Reader()
    reader.verify()
    auth = reader.data('authoring.json')
    require(auth['previous_source_sha256'] == sha(old/'placements.jsonl'), 'unexpected baseline ledger')
    previous = check_export(old, auth['previous_manifest_sha256'])
    present = check_export(current, sha256(reader._assets['integrity.json']).hexdigest())
    reviews, changes, identities = [], [], set()
    checked = 0
    for i,(a,b) in enumerate(zip(previous,present,strict=True),1):
        require(key(a) == key(b) and key(a) not in identities, 'row identity mismatch')
        identities.add(key(a))
        require(all(a[k] == b[k] for k in FIXED), 'immutable evidence changed')
        require(a.get('review') == b.get('previous_review'), 'review history drift')
        checked += 'review' in a
        group = target(a)
        if not group:
            expected = dict(a)
            if 'review' in expected:
                expected['previous_review'] = expected.pop('review')
            require(expected == b, 'unrequested change')
            continue
        r = b['review']
        require(r['previous_line'] == i and r['population'] == group and
                r['before'] == {k:a[k] for k in PRIOR}, 'incorrect prior decision')
        require(r['source_sha256'] == a['source_sha256'] and
                r['warrants_checked'] == [w['w'] for w in a['warrants']], 'evidence coverage')
        row = {k:b[k] for k in (*IDENTITY,'subject','subject_id','description_sha256','types')}
        row.update(r)
        reviews.append(row)
        if set(a['types']) != set(b['types']):
            changes.append(dict(row, before=a['types']))
    groups = Counter(r['population'] for r in reviews)
    outcomes = Counter(r['status'] for r in reviews)
    require(len(identities) == 24506 and checked == 3091, 'ledger completeness')
    require(groups == dict(useraction=439, service=407, authority=403, exclusions=366), 'scope')
    require(outcomes == dict(admit=367, hold=1178, withdraw=1, revise=2, retain=67), 'outcomes')
    require(len(changes) == 370, 'changed placements')
    earlier = read(old, 'authoring.json')
    require(auth['prior_decisions'] == {k:v for k,v in earlier['decisions'].items()
            if auth['decisions'][k] != v}, 'projection history')
    for name in ['records','variables','origin']:
        require(all(auth[name][k] == v for k,v in earlier[name].items()), 'existing model drift')
    p1,w1 = contributions(read(old,'readings.json'))
    p2,w2 = contributions(read(current,'readings.json'))
    require(not w1-w2 and len(w2-w1) == 3 and len(p2.keys()-p1.keys()) == 3, 'witness drift')
    def metrics(path):
        summary = read(path,'summary.json')
        return {k:summary[k] for k in ('overlay_sha256','revision','records','bindings','illustrations',
                'illustrated_relationships','links','fields','coordinates')} | summary['comparison']
    delta = dict(before=metrics(old), after=metrics(current), coverage=len(identities),
                 preserved_reviews=checked, groups=groups, outcomes=outcomes, changed_placements=len(changes),
                 added_records=sorted(auth['records'].keys() - earlier['records'].keys()),
                 definitions_before=auth['prior_decisions'],
                 added_pairs=sorted(p2.keys()-p1.keys()), removed_pairs=sorted(p1.keys()-p2.keys()),
                 changed_remainders=[dict(pair=k,previous=p1[k],current=p2[k])
                                     for k in sorted(p1.keys() & p2.keys()) if p1[k]!=p2[k]],
                 witness_columns=['earlier','later','Q','P','variable','value'],
                 added_witnesses=sorted(w2-w1),removed_witnesses=sorted(w1-w2))
    out.mkdir(parents=True,exist_ok=False)
    (out/'change-report.json').write_text(json.dumps(delta,indent=1,ensure_ascii=False)+'\n', encoding='utf8')
    for name,rows in [('placement-changes',changes), ('individual-reviews',reviews)]:
        (out/(name+'.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows),
                                       encoding='utf8')
    print('PASS matched',len(identities),'placements, preserved',checked,'earlier assessments')
    print('PASS reviewed',len(reviews),'changed',len(changes),dict(outcomes))
    print('PASS preserved previous record definitions and clause witnesses')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('previous', 'current', 'output'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    compare(args.previous,args.current,args.output)
