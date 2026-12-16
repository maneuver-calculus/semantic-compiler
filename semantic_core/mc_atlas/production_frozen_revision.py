"""Independently audit the two Release 4 mapping revisions using Python 3.10+.

Run compare_review_revision.py PRIOR_MAPPING NEW_MAPPING OUTPUT_JSON.
Both mapping directories are read-only inputs. The report uses identifiers and
counts only. This compares the ledgers and equality semantics, without checking
publisher text, live bindings or the native compiler receipt.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re


PARENT = 'e3c10c723333ae4b0169febfb221fc7609d37f7fe3b928278f8b44a9b1183550'
JOIN = ('technique', 'map_key', 'definition', 'relationship', 'revision')
DECISION = {'types', 'status', 'method', 'rationale', 'followup', 'row_specific',
            'object_kind', 'coordinates', 'fields'}
SIX = {'T1068', 'T1190', 'T1203', 'T1210', 'T1211', 'T1212'}
WRITES = {'save-audio', 'record-collection', 'retain-incoming-file'}
MODIFIED = WRITES | {'select-shortcut', 'open-file', 'load-program-memory',
                     'launch-received-program'}
# The extra single-link attribution controls in the pinned prior ledger.
LINK_LINES = {16294, 16325, 16351, 16353, 16354, 16380, 16414, 16427,
              16430, 16431, 16464}
MANIFEST = {'selection.json', 'authoring.json', 'origins.json', 'overlay.json',
            'profile.json', 'registry.json', 'summary.json', 'pair-boundaries.json',
            'readings.json', 'placements.jsonl'}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def digest(value):
    data = json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    return sha256(data.encode()).hexdigest()


def read(root, name):
    return json.loads((root / name).read_bytes())


def delta(before, after):
    return {k: after[k] - before[k] for k in sorted(before) if isinstance(before[k], int)}


def inspect(root, revision):
    manifest = read(root, 'integrity.json')['files']
    names = MANIFEST | ({'catalog.json'} if revision == 2 else set())
    check(manifest.keys() == names, 'Unexpected mapping manifest inventory')
    for name in sorted(names):
        check(sha(root / name) == manifest[name], 'Digest mismatch for ' + name)
    doc = read(root, 'overlay.json')
    auth = read(root, 'authoring.json')
    summary = read(root, 'summary.json')
    check(doc['revision'] == auth['revision'] == summary['revision'] ==
          f'r4-20261215-{revision}', 'Unexpected revision')
    check(summary['overlay_sha256'] == digest(doc), 'Wrong canonical overlay digest')
    check(summary['records'] == len(doc['records']) == 364 and
          summary['variables'] == len(doc['variables']) and
          summary['bindings'] == len(doc['bindings']), 'Wrong model size')
    check(summary['occurrence'] == 'unassessed' and summary['availability'] == 'undetermined',
          'Unexpected instance claim')
    return doc, auth, summary


def verify_model(old, new, prior_auth, auth):
    expected = deepcopy(old)
    expected['revision'] = new['revision']
    expected['primitives'] = sorted((set(old['primitives']) - {'select-shortcut'})
                                    | {'invoke-shortcut'})
    expected['bindings'] = [b for b in old['bindings'] if b['definition'] != 'T1074-record']
    check(len(expected['bindings']) == 820, 'Missing prior binding for the locality review')
    del expected['variables']['file-openable']
    for name in ('user-file-access', 'handler-compatible', 'recipient-eligible'):
        expected['variables'][name] = dict(
            kind='dominates', values=['absent', 'present'], covers=[['present', 'absent']],
            origin='platform' if name == 'handler-compatible' else 'neither')

    def present(role, variable):
        return dict(role=role, variable=variable, operator='equals', value='present')

    records = expected['records']
    for key in WRITES:
        records[key]['Q'].append(present('destination', 'file-present'))
    records['select-shortcut']['m'] = ['invoke-shortcut']
    records['open-file']['P'] = [present('user', 'user-file-access'),
                                  present('host', 'handler-compatible')]
    records['load-program-memory']['P'] = [
        present('source', 'program-present'), present('destination', 'process-present'),
        present('destination', 'recipient-eligible')]
    records['launch-received-program']['Q'].append(present('output', 'process-present'))
    edits = {}
    for name in sorted(MODIFIED):
        left, right = old['records'][name], new['records'][name]
        check(right['note'].strip() and left['note'] != right['note'], 'Missing scope update ' + name)
        records[name]['note'] = right['note']
        edits[name] = {part: dict(before=left[part], after=right[part])
                       for part in ('P', 'm', 'Q') if left[part] != right[part]}
    check(new == expected, 'Overlay differs outside the seven reviewed records and approved scope changes')
    mutable = {'variables', 'records', 'decisions', 'origin', 'revision', 'distribution'}
    check(all(auth[k] == prior_auth[k] for k in prior_auth.keys() - mutable),
          'Inherited authoring history changed')
    check(auth['records'].keys() == prior_auth['records'].keys() and
          {k for k, v in prior_auth['records'].items() if auth['records'][k] != v} == MODIFIED,
          'Unexpected authored record changes')
    check(auth['decisions'].keys() == prior_auth['decisions'].keys(), 'Definition inventory drift')
    for key, prior in prior_auth['decisions'].items():
        check(auth['decisions'][key][:2] == (['hold', []] if key == 'T1074-record' else prior[:2]),
              'Unexpected authoring projection change ' + key)
    for field in ('variables', 'origin'):
        check(auth[field].keys() - prior_auth[field].keys() == new['variables'].keys() - old['variables'].keys()
              and prior_auth[field].keys() - auth[field].keys() == {'file-openable'},
              'Variable inventory drift')
    check(all(new['variables'][k]['origin'] == v for k, v in auth['origin'].items()
              if k in new['variables']), 'Origin mismatch')
    return dict(
        record_changes=edits,
        scope_notes_changed=sorted(MODIFIED),
        added_variables=sorted(new['variables'].keys() - old['variables'].keys()),
        retired_variables=sorted(old['variables'].keys() - new['variables'].keys()),
        variable_wording_changed=sorted(k for k, v in prior_auth['variables'].items()
                                        if k in auth['variables'] and auth['variables'][k] != v),
        binding_removed=['T1074-record'],
        definition_notes_changed=sorted(k for k, v in prior_auth['decisions'].items()
                                        if auth['decisions'][k][2] != v[2]))


def classify(line, prior):
    tags = []
    if prior.get('review', {}).get('status') == 'hold':
        tags.append('hold')
    if prior['technique'] in SIX:
        tags.append('six')
    if len(prior['types']) > 1:
        tags.append('multi')
    if 'select-shortcut' in prior['types']:
        tags.append('shortcut')
    if 'multi' in tags:
        return 'multi', tags
    if 'six' in tags or 'hold' in tags:
        return 'flagged', tags
    if line in LINK_LINES or line == 16536:
        check(prior['types'] == ['select-link' if line in LINK_LINES else 'request-launch'],
              'Attribution control moved')
        return 'control', ['control']
    if prior['definition'] in ('T1055.001-place','T1055-host','T1620-load') and prior['status']=='row-hold':
        return 'control', ['control','lifecycle']
    if MODIFIED.intersection(prior['types']):
        return 'control', tags or ['control']
    return None, []


def check_assessment(i, prior, row, group, flags, catalog):
    item = row['assessment']
    before = {k: prior[k] for k in DECISION if k in prior}
    links = row['support']
    support = {key: dict(value, evidence=sorted(value['evidence'])) for key, value in links.items()}
    for link in support.values():
        if 'passages' in link:
            link['passages'] = sorted(link['passages'], key=digest)
    check(item['line'] == i and item['population'] == group and item['flags'] == flags and
          item['source_sha256'] == prior['source_sha256'], f'Review identity drift at line {i}')
    check(item['before'] == before and item['prior_sha256'] == digest(before) and
          item['support_sha256'] == digest(support), f'Incomplete review snapshot at line {i}')
    check(item['reason'] == row['rationale'] and item['reason'].strip() and row['row_specific'] is True,
          f'Missing rationale at line {i}')
    if 'review' in prior:
        check(item['checked'] == prior['review']['warrants_checked'], f'Evidence omitted at line {i}')
    expected = None
    if 'six' in flags:
        text = catalog[row['relationship']]['description']
        refs = sorted({x.upper() for x in re.findall(r'\bCVE-\d{4}-\d{4,}\b', text, re.I)})
        expected = dict(catalog_references=refs, affected_version='unassessed',
                        exposure='unassessed', remediation='unassessed', ownership='unassessed')
    check(item.get('applicability') == expected, f'Applicability drift at line {i}')
    old, new = set(prior['types']), set(row['types'])
    if not old:
        verdict = 'admit' if new else 'hold'
    else:
        verdict = 'withdraw' if not new else 'retain' if old == new else 'revise'
    check(item['decision'] == verdict, f'Incorrect outcome at line {i}')
    return verdict


def compare_ledgers(prior_root, root, prior_summary, summary, auth):
    maps = read(root, 'selection.json')['maps']
    catalog = read(root, 'catalog.json')
    check(len(catalog) == 17636, 'Catalog size mismatch')
    seen, sources, groups = set(), set(), {}
    flags, decisions, origins, histories, controls = (Counter() for _ in range(5))
    by_group = defaultdict(Counter)
    changes, disputed = [], []
    counts = [Counter(), Counter()]
    relationships = [set(), set()]
    additions, removals = Counter(), Counter()
    passages = 0
    with (prior_root / 'placements.jsonl').open('rb') as old, (root / 'placements.jsonl').open('rb') as new:
        for i, (left, right) in enumerate(zip(old, new, strict=True), 1):
            a, b = json.loads(left), json.loads(right)
            key = tuple(a[k] for k in JOIN)
            source = a['source_sha256']
            check(key == tuple(b[k] for k in JOIN) and key not in seen and source not in sources and
                  b['source_sha256'] == source and maps[a['technique']]['key'] == a['map_key'] and
                  catalog[b['relationship']]['revision'] == b['revision'], f'Placement join drift at line {i}')
            seen.add(key)
            sources.add(source)
            for name in ('review', 'previous_review'):
                check(a.get(name) == b.get(name), f'Prior history drift at line {i}')
                histories[name] += int(name in a)
            if 'review' in a:
                check(a['review']['previous_line'] == i and a['review']['source_sha256'] == source,
                      f'Prior review join drift at line {i}')
            for index, row in enumerate((a, b)):
                stats = counts[index]
                stats['placements'] += 1
                stats['illustrations'] += bool(row['types'])
                stats['links'] += len(row['types'])
                stats['fields'] += len(row.get('fields', []))
                stats['coordinates'] += len(row.get('coordinates', []))
                if row['types']:
                    relationships[index].add((row['relationship'], row['revision']))
            group, tags = classify(i, a)
            check(('assessment' in b) == bool(group), f'Assessment coverage mismatch at line {i}')
            links = b.get('support', {})
            check(links.keys() == set(b['types']) and len(links) == len(b['types']) and
                  bool(links) == (b['status'] == 'illustration') and
                  set(links) <= set(auth['decisions'][b['definition']][1]),
                  f'Link coverage mismatch at line {i}')
            for record, link in links.items():
                origin = 'inherited' if not group else 'control' if group == 'control' else 'individual'
                refs = set(link['evidence'])
                check(link['origin'] == origin and link['claim'].strip() and refs and
                      len(refs) == len(link['evidence']), f'Bad support at line {i}')
                if group:
                    check(refs <= set(b['assessment']['checked']) | {'catalog'},
                          f'Unreviewed reference at line {i}')
                else:
                    check(link['claim'] == a['rationale'], f'Inherited claim changed at line {i}')
                for passage in link.get('passages', []):
                    check(passage['warrant'] in refs and 0 <= passage['start'] < passage['end'],
                          f'Unbound supplementary reference at line {i}')
                    passages += 1
                if link.get('attribution') == 'disputed':
                    check(link['disagreement']['resolution'] == 'unresolved', 'Attribution overclaim')
                    disputed.append(dict(line=i, record=record))
                origins[origin] += 1
            if group is None:
                check(a == {k: v for k, v in b.items() if k != 'support'},
                      f'Unreviewed decision changed at line {i}')
                continue
            fixed = lambda r: {k: v for k, v in r.items() if k not in DECISION | {'assessment', 'support'}}
            check(fixed(a) == fixed(b), f'Immutable evidence changed at line {i}')
            verdict = check_assessment(i, a, b, group, tags, catalog)
            groups[source] = group
            flags.update(tags)
            decisions[verdict] += 1
            by_group[group][verdict] += 1
            if group == 'control':
                controls.update(a['types'])
            added = sorted(set(b['types']) - set(a['types']))
            removed = sorted(set(a['types']) - set(b['types']))
            if added or removed:
                additions.update(added)
                removals.update(removed)
                changes.append(dict(line=i, source_sha256=source, population=group,
                                    decision=verdict, added=added, removed=removed))
    coverage = Counter(groups.values())
    check(len(seen) == len(sources) == 24506 and histories == {'review': 1615, 'previous_review': 3091},
          'Prior ledger incomplete')
    check(coverage == {'multi': 274, 'flagged': 1221, 'control': 318} and flags['lifecycle']==139 and
          flags['hold'] == 1178 and flags['six'] == 245 and flags['shortcut'] == 9 and
          groups == auth['assessment_population'] and summary['assessed'] == coverage, 'Coverage mismatch')
    check(origins == summary['link_origin'] and decisions == summary['decisions'] and
          summary['link_delta'] == dict(added=additions.total(), removed=removals.total()),
          'Review aggregate mismatch')
    for index, published in enumerate((prior_summary, summary)):
        counts[index]['illustrated_relationships'] = len(relationships[index])
        check(all(published[k] == v for k, v in counts[index].items()), 'Ledger metrics mismatch')
    return dict(before=counts[0], after=counts[1], delta=delta(*counts), preserved_reviews=histories,
                identical_placement_joins=len(seen), assessed=coverage, decisions=by_group,
                flagged_sets=dict(prior_holds=flags['hold'], six_techniques=flags['six'],
                                  intersection=flags['hold'] + flags['six'] - coverage['flagged']),
                controls_by_prior_record=controls, link_origin=origins, supplementary_spans=passages,
                disputed=disputed, additions_by_record=additions, removals_by_record=removals,
                changed_placement_count=len(changes), changed_placements=changes)


def index(items, *keys):
    result = {tuple(item[k] for k in keys): item for item in items}
    check(len(result) == len(items), 'Duplicate reading key')
    return result


def evaluate(root, doc, summary):
    """Evaluate all unary equality pairs directly, including the omitted complement."""
    records = doc['records']
    data = read(root, 'readings.json')
    check(data['library'] == data['targets'] == sorted(records), 'Incomplete reading library')
    published = index(data['shared_variable_pairs'], 'earlier', 'later')
    clauses = index(data['requirements'], 'record', 'clause')
    bounds = index(read(root, 'pair-boundaries.json'), 'earlier', 'later')
    pairs, requirements = {}, {}
    witnesses = set()
    totals = Counter(ordered_pairs=len(records) ** 2)
    # Grouping by target makes supplier lists independent of the serialized index.
    for later, target in records.items():
        suppliers = defaultdict(set)
        comparable = set()
        for earlier, source in records.items():
            key = earlier, later
            conditions = []
            unlock = False
            for p, requirement in enumerate(target['P']):
                label = f'P{p}'
                comparisons = []
                for q, effect in enumerate(source['Q']):
                    if effect['variable'] != requirement['variable']:
                        continue
                    check(effect['operator'] == requirement['operator'] == 'equals',
                          'Only equality comparisons are supported')
                    comparable.add(p)
                    equal = requirement['value'] == effect['value']
                    if equal:
                        suppliers[p].add(earlier)
                        witnesses.add((earlier, later, f'Q{q}', label,
                                       effect['variable'], effect['value']))
                        unlock = True
                    comparisons.append(dict(clause=f'Q{q}', effect=effect, type_witness=equal,
                                            status='satisfied' if equal else 'contradicted'))
                statuses = {x['status'] for x in comparisons}
                conditions.append(dict(clause=label, requirement=requirement, comparisons=comparisons,
                                       status=statuses.pop() if len(statuses) == 1 else 'unresolved'))
            if not any(x['comparisons'] for x in conditions):
                continue
            pending = [c['clause'] for c in conditions if c['status'] != 'satisfied']
            conflicts = [c['clause'] for c in conditions if c['status'] == 'contradicted']
            expected = dict(earlier=earlier, later=later, conditions=conditions, canUnlock=unlock,
                            remaining=pending, conflicts=conflicts, availability='undetermined',
                            occurrence='unassessed', causation='not-evaluated',
                            level='TYPE under assumed identical bindings')
            if key in bounds:
                check(unlock and bounds[key]['restriction'].strip(), 'Orphan pair restriction')
                expected['restriction'] = bounds.pop(key)['restriction']
            check(published.pop(key, None) == expected, f'Incorrect pair reading for {key}')
            pairs[key] = dict(canUnlock=unlock, remaining=pending, contradicted=conflicts,
                              satisfied=[c['clause'] for c in conditions if c['status'] == 'satisfied'],
                              unresolved=[c['clause'] for c in conditions if c['status'] == 'unresolved'],
                              restricted='restriction' in expected)
            totals['contributions'] += unlock
            totals['conflicting_pairs'] += bool(conflicts)
            totals['mixed_pairs'] += bool(conflicts) and unlock
        for p, requirement in enumerate(target['P']):
            key = later, f'P{p}'
            origin = doc['variables'][requirement['variable']]['origin']
            supplied = bool(suppliers[p])
            alternatives = p in comparable and not supplied
            if origin == 'defender':
                reading = 'contested' if supplied else 'hardening-absence'
            else:
                reading = 'composable' if supplied else 'ambient'
            expected = dict(record=later, clause=key[1], condition=requirement, origin=origin,
                            suppliers=sorted(suppliers[p]), other_values_only=alternatives,
                            reading=reading, disposition='undetermined')
            actual = clauses.pop(key)
            check({k: v for k, v in actual.items() if k != 'pattern'} == expected,
                  f'Incorrect clause or supplier list for {key}')
            requirements[key] = expected
            totals['supplied'] += supplied
            totals['other_values_only'] += alternatives
    check(not published and not clauses and not bounds, 'Spurious readings or restrictions')
    metrics = dict(totals, requirements=len(requirements), witnesses=len(witnesses),
                   readings=dict(Counter(r['reading'] for r in requirements.values())))
    check(metrics == data['summary'] == summary['comparison'], 'Comparison counts do not reconcile')
    metrics['shared_variable_pairs'] = len(pairs)
    metrics['omitted_pairs'] = metrics['ordered_pairs'] - len(pairs)
    return metrics, requirements, pairs, witnesses


def compare_readings(before, after):
    old, old_req, old_pairs, old_wit = before
    new, new_req, new_pairs, new_wit = after

    def edges(pairs, field):
        return {k for k, v in pairs.items() if v[field]}

    def pair_delta(field):
        prior, current = edges(old_pairs, field), edges(new_pairs, field)
        return dict(added=sorted(current - prior), removed=sorted(prior - current))

    reqs, pairs = [], []
    for key in sorted(old_req.keys() | new_req.keys()):
        left, right = old_req.get(key), new_req.get(key)
        if left != right:
            check(key[0] in MODIFIED or all(
                k in MODIFIED for k in set(left['suppliers']) ^ set(right['suppliers'])),
                'Unexpected supplier outside the edited records')
            reqs.append(dict(record=key[0], clause=key[1], before=left, after=right))
    for key in sorted(old_pairs.keys() | new_pairs.keys()):
        left, right = old_pairs.get(key), new_pairs.get(key)
        if left != right:
            check(set(key) & MODIFIED, 'Unrelated pair changed')
            pairs.append(dict(earlier=key[0], later=key[1], before=left, after=right))
    changes = delta(old, new)
    changes['readings'] = delta(old['readings'], new['readings'])
    return dict(before=old, after=new, delta=changes, changed_requirements=reqs,
                contributions=pair_delta('canUnlock'), conflicts=pair_delta('contradicted'),
                changed_shared_pair_count=len(pairs), changed_shared_pairs=pairs,
                pair_scope=('A null side shares no variable. All requirements on that side '
                            'are unresolved. Requirements changed on an omitted pair are '
                            'reported once per target above. Remaining includes contradictions.'),
                witnesses=dict(columns=['earlier', 'later', 'Q', 'P', 'variable', 'value'],
                               added=sorted(new_wit - old_wit), removed=sorted(old_wit - new_wit)))


def compare(prior_root, root):
    check(sha(prior_root / 'integrity.json') == PARENT, 'Wrong prior mapping revision')
    old, prior_auth, prior_summary = inspect(prior_root, 1)
    new, auth, summary = inspect(root, 2)
    parent = dict(integrity=PARENT, revision=old['revision'], distribution=prior_auth['distribution'],
                  overlay=digest(old), placements=sha(prior_root / 'placements.jsonl'))
    check(parent == auth['review_parent'] == summary['review_parent'], 'Parent proof mismatch')
    for name in ('selection.json', 'profile.json'):
        check(sha(prior_root / name) == sha(root / name), 'Source selection or profile drift')
    for k in ('atlas', 'profile', 'concepts', 'review', 'changes', 'definitions', 'unplaced'):
        check(prior_summary[k] == summary[k], 'Prior coverage changed for ' + k)
    old_bounds = read(prior_root, 'pair-boundaries.json')
    new_bounds = read(root, 'pair-boundaries.json')
    check(all(boundary in new_bounds for boundary in old_bounds), 'Prior pair scope changed')
    model = verify_model(old, new, prior_auth, auth)
    evidence = compare_ledgers(prior_root, root, prior_summary, summary, auth)
    readings = compare_readings(evaluate(prior_root, old, prior_summary), evaluate(root, new, summary))
    return dict(schema='mc-release4-review-comparison/1', prior=parent,
                current=dict(revision=new['revision'], distribution=auth['distribution'],
                             integrity=sha(root / 'integrity.json'), overlay=digest(new),
                             placements=sha(root / 'placements.jsonl')),
                scope=('Exact placement identities and prior source fingerprints. Publisher text '
                       'and individual occurrence are outside this audit. Equality results assume '
                       'identical bindings. Check native compiler receipts separately.'),
                evidence=evidence, overlay=model, comparisons=readings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('prior_mapping', 'new_mapping', 'output_json'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    output = args.output_json
    for source in (args.prior_mapping, args.new_mapping):
        if output.resolve().is_relative_to(source.resolve()):
            parser.error('Choose an output file outside the input mappings')
    if output.exists() and not output.is_file():
        parser.error('Output must be a JSON file')
    try:
        report = compare(args.prior_mapping, args.new_mapping)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + '\n',
                          encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(dict(assessed=report['evidence']['assessed'],
                          changed_placements=report['evidence']['changed_placement_count'],
                          changed_records=len(report['overlay']['record_changes']),
                          changed_pairs=report['comparisons']['changed_shared_pair_count']),
                     sort_keys=True))


if __name__ == '__main__':
    main()
