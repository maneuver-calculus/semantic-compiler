"""Export the offline Release 4 review from the verified installed selection."""
from collections import Counter
from html import escape
from importlib.resources import files
from pathlib import Path
import argparse
import json

from mc_atlas.typed import Reader, render

VERSION = '0.1.3a4'
STEM = 'MC-Release-4-Review'
GROUPS = {'multi':'Multi-type placements', 'flagged':'Flagged placements',
          'control':'Additional controls', 'earlier':'Earlier R4 decisions'}
OUTCOMES = {'admit': 'Admitted', 'revise': 'Revised', 'withdraw': 'Withdrawn',
            'retain': 'Retained', 'hold': 'Held'}


def overview(snapshot):
    s = snapshot['summary']
    n = s['assessed']
    outcomes=s['decisions']
    delta=s['link_delta']
    return [
        ('The release', [
            f"Release 4 · {VERSION} · 15 December 2026. This offline review covers {s['records']} maneuver records and {s['bindings']} projections from {s['definitions']:,} definitions in Enterprise 20.1. Of 706 techniques, 619 have examples and 87 have no direct examples.",
            f"Of {s['placements']:,} placements, {s['illustrations']:,} illustrate records through {s['links']:,} links across {s['illustrated_relationships']:,} relationships. Another 648 relationships are unplaced."
        ]),
        ('Evidence qualification', ['R4-E01 excludes only the send-file link on membership 13215 from evidence-sensitive use. The frozen ledger retains all 9,035 links. The 9,034 remaining links do not establish occurrence.']),
        ('Which decisions changed',[
            f"Agents reviewed {n['multi']} multi-type placements and {n['flagged']:,} flagged placements. The latter combine 1,178 previous holds and 245 placements across six techniques, with 202 shared cases. The review includes {n['control']} additional controls. These include 139 older holds involving process eligibility. Of those, 92 now support a scoped placement and 47 stay on hold. The flagged set accounts for 74 admissions.",
            f"Compared with 0.1.2a4, this pass admitted {outcomes.get('admit',0)} placements, revised {outcomes.get('revise',0)}, withdrew {outcomes.get('withdraw',0)}, retained {outcomes.get('retain',0)} and held {outcomes.get('hold',0)}. It added {delta['added']} links and removed {delta['removed']}. The earlier decisions group preserves the remaining original Release 4 judgments relative to Release 3.",
            "Approval, action, access, capability and authorization are distinct. A completed file write establishes the same file at that destination and time. No later persistence follows. File access and handler compatibility are independent. Shortcut invocation requires more than selection."
        ]),
        ('How to check the evidence',[
            "Each decision shows the pinned catalog text. Report references identify scoped evidence. Full publisher passages are external. A source may describe a capability or conditional response without establishing occurrence. Sources checked may be broader than those used.",
            "Read each link separately. Actor, object and branch descriptions are local to the claim. Unspecified identities cannot establish a shared event. The disputed attribution filter separates a source disagreement from a contradiction between state conditions.",
            "Catalog vulnerability identifiers are contextual references. A deployment, exposure, control owner or remediation status requires separate evidence. Review totals describe this selection and do not estimate population precision."
        ]),
        ('Reading the conditions',[
            "The 364 records give 132,496 ordered pairs. Of 217 pairs sharing a variable, 158 contribute, with 159 clause witnesses. Of 60 pairs with a conflict, one also contributes. The other 132,279 pairs share no variable.",
            "P is a requirement, m an action and Q a justified effect. A true canUnlock result means at least one effect contributes. Other requirements can be unresolved or contradicted. The comparison assumes identical bindings and time. Availability remains undetermined, occurrence unassessed and causation unevaluated.",
            "The reader uses exact equality on unary TYPE patterns. Named arguments and incompatible values have separate local checks. The compiler supplies no general satisfaction rule for multi-argument coordinates."
        ]),
        ('Sources', [
            "The mapping uses the bundled 0.5.0-alpha.2-public.2+fixtures.1 profile. The release kit supplies the native receipt and independent checks. Full ontology verification remains open. The exported selection contains the original qualified placement ledger, supporting warrants and review history."
        ])
    ]


def clean(value):
    return escape(str(value), quote=False).replace('|', '\\|').replace('\n', ' ')


def identifiers(items):
    return ', '.join(chr(96) + str(item) + chr(96) for item in items) or 'None'


def atom(clause):
    return f"{clause['role']} · {clause['variable']} = {clause['value']}"


def decisions(reader, summary):
    items = []
    for line,row in enumerate(reader.find(''),1):
        current = row.get('assessment')
        old = row.get('review')
        if not (current or old):
            continue
        review = current or old
        links=row.get('support',{})
        item = {k:row[k] for k in ('subject','definition','relationship','revision','map_key','types',
                                    'source_sha256','description_sha256','catalog_description')}
        item.update(before=review['before']['types'], line=line, reason=review['reason'],
                    status=current['decision'] if current else old['status'],
                    population=current['population'] if current else 'earlier',
                    method=row['method'],basis=row['original']['basis'],support=links,
                    evidence=sorted({ref for link in links.values() for ref in link['evidence']}),
                    warrants_checked=[w['w'] for w in row['warrants']],
                    warrants={w['w']:w for w in row['warrants']},
                    previous='0.1.2a4' if current else 'Release 3')
        if current:
            item['flags']=current['flags']
        if current and old:
            item['prior_review'] = dict(reason=old['reason'],status=old['status'],population=old['population'])
        if current and 'applicability' in current:
            item['applicability']=current['applicability']
        for attr in ('object_kind','coordinates','fields'):
            if row.get(attr):
                item[attr]=row[attr]
        items.append(item)
    items.sort(key=lambda x:(list(GROUPS).index(x['population']), x['subject'].casefold(),x['line']))
    now = [x for x in items if x['population']!='earlier']
    if (len({x['source_sha256'] for x in items})!=len(items)
            or Counter(x['population'] for x in now)!=summary['assessed']
            or Counter(x['status'] for x in now)!=summary['decisions']
            or any(set(x['types'])!=set(x['support']) for x in items)):
        raise ValueError('Incomplete decision snapshot')
    return items


def markdown(snapshot, license_text):
    summary = snapshot['summary']
    md = ['# MC Release 4 · Maneuver review', '']
    for heading, paragraphs in overview(snapshot):
        md.extend(['## ' + heading, ''])
        for paragraph in paragraphs:
            md.extend([paragraph, ''])
    md.extend(['## Snapshot identity', ''])
    for label, value in (
        ('Release', VERSION), ('Selection', summary['revision']), ('Enterprise atlas', summary['atlas']),
        ('Profile', summary['profile']['id']), ('Profile SHA-256', summary['profile']['digest']),
        ('Release 3 overlay SHA-256', summary['baseline_overlay']), ('Release 4 overlay SHA-256', summary['overlay_sha256'])
    ):
        md.append('- ' + label + ' ' + identifiers([value]))
    md.extend(['', '## Every shared-variable pair', '',
               'The record index gives the full text of each clause. A repeated record compares two possible occurrences.', ''])
    for x in snapshot['pairs']:
        md.extend(['### ' + x['earlier'] + ' → ' + x['later'], '',
                   'canUnlock = ' + str(x['canUnlock']).lower() + ' · ' +
                   clean(x.get('restriction', 'The same bindings are assumed.')), '',
                   '| Earlier effect | Later requirement | Result |', '|---|---|---|'])
        for c in x['conditions']:
            effects = ', '.join(t['clause'] + ' ' + atom(t['effect']) for t in c['comparisons'])
            md.append('| ' + ' | '.join(map(clean, [effects or 'No matching observation',
                      c['clause'] + ' ' + atom(c['requirement']), c['status'].capitalize()])) + ' |')
        md.append('')
    md.extend(['## Reviewed placements', '',
               'Each number identifies the membership line in this selection. Evidence and checked warrant identifiers are scoped to the stated placement.', ''])
    for group, label in GROUPS.items():
        items = [x for x in snapshot['decisions'] if x['population'] == group]
        counts = Counter(x['status'] for x in items)
        md.extend(['### ' + label + ' · ' + str(len(items)), '',
                   ' · '.join(f'{counts[k]} {v.lower()}' for k, v in OUTCOMES.items() if counts[k]), ''])
        for x in items:
            md.extend([f"#### {x['line']} · {clean(x['subject'])} · {clean(x['definition'])}", '',
                       '**' + OUTCOMES[x['status']] + '** · ' + clean(x['reason']), '',
                       '- '+x['previous']+' links — ' + identifiers(x['before']),
                       '- 0.1.3a4 links — ' + identifiers(x['types']),
                       '- Review — ' + clean(x['method']) + ' · ' + clean(x['basis']),
                       '- Link evidence — ' + identifiers(x['evidence']),
                       '- Warrants checked — ' + identifiers(x['warrants_checked']),
                       '- Relationship — ' + identifiers([x['relationship']]) + ' · ' + x['revision'],
                       '- Mapping SHA-256 — ' + identifiers([x['map_key']]),
                       '- Source SHA-256 — ' + identifiers([x['source_sha256']]),
                       '- Description SHA-256 — ' + identifiers([x['description_sha256']])])
            if x.get('flags'):
                md.append('- Review flags — '+identifiers(x['flags']))
            md.append('- Catalog description — '+clean(x['catalog_description']))
            for record,support in x['support'].items():
                md.extend(['', '**'+clean(record)+'** · '+clean(support['claim']),
                           '- Support — '+identifiers(support['evidence']),
                           '- Claim — '+support['claim_kind']+' · '+identifiers(support['actions']),
                           '- Source mapping — '+support['origin']])
                for name in ('actor','object','branch'):
                    md.append('- '+name.title()+' — '+clean(support[name] or 'Unspecified'))
                if support.get('disagreement'):
                    md.append('- Disputed attribution — '+clean(support['disagreement']['note']))
                    for claim in support['disagreement']['alternatives']:
                        md.append('- Alternative — '+clean(json.dumps(claim,ensure_ascii=False)))
                for span in support.get('passages',[]):
                    md.append('- Supporting passage — '+clean(json.dumps(span,ensure_ascii=False)))
            for label in ('prior_review','applicability','warrants'):
                if x.get(label):
                    md.append('- '+label.replace('_',' ').capitalize()+' — '+clean(json.dumps(x[label],ensure_ascii=False)))
            if x.get('object_kind'):
                md.append('- Object — ' + identifiers([x['object_kind']]))
            for key in ('coordinates', 'fields'):
                for item in x.get(key, []):
                    md.append('- ' + key.capitalize() + ' — ' +
                              identifiers([json.dumps(item, ensure_ascii=False, sort_keys=True)]))
            md.append('')
    md.extend(['## Maneuver record index', ''])
    for key, r in snapshot['records'].items():
        md.extend(['### ' + key, '', clean(r['scope']), ''])
        for side in ('P', 'm', 'Q'):
            md.extend('- ' + side + ('' if side == 'm' else str(i)) + ' · ' + clean(text)
                      for i, text in enumerate(r[side]))
        md.append('')
    md.extend(['## Source license', '', license_text])
    return '\n'.join(md)


def generate(reader):
    summary = reader.verify()
    doc, registry = reader.data('overlay.json'), reader.data('registry.json')
    records = {k: render(registry, doc['records'][k]) for k in sorted(doc['records'])}
    pairs = reader.data('readings.json')['shared_variable_pairs']
    if (len(records), len(pairs), summary['revision']) != (364, 217, 'r4-20261215-2'):
        raise ValueError('This narrative belongs to the reviewed Release 4 selection')
    snapshot = dict(version=VERSION, summary=summary, records=records, pairs=pairs,
                    decisions=decisions(reader, summary), groups=GROUPS, outcomes=OUTCOMES)
    license_text = files('mc_atlas').joinpath('data', 'ATTACK-LICENSE.txt').read_text(encoding='utf8')
    snapshot['notes'] = markdown(snapshot, license_text)
    raw = json.dumps(snapshot, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    html = Path(__file__).with_name('r4-reader.html').read_text(encoding='utf8')
    findings = ''.join('<h3>' + escape(heading) + '</h3>' +
                       ''.join('<p>' + escape(p) + '</p>' for p in paragraphs)
                       for heading, paragraphs in overview(snapshot))
    html = html.replace('__R4_OVERVIEW__', findings).replace('__R4_LICENSE__', escape(license_text))
    return {STEM + '.html': html.replace('__R4_JSON__', raw), STEM + '.md': snapshot['notes']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    payload = generate(Reader())
    out.mkdir(parents=True, exist_ok=False)
    for name, data in payload.items():
        (out / name).write_bytes(data.encode('utf8'))
