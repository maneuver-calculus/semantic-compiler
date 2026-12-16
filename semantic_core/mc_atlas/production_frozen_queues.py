"""P3 replay of inputs.py and extract_controls.py against predecessor rows only.

The original order, branch priority, JSON formatting and text truncation are
significant. All review packet output is restricted to the caller's staging area.
"""
from contextlib import ExitStack
import json
import re

from . import typed_build as build
from .typed_conditions import require
from .typed_evidence import SIX


CONTROLS = (
    'record-collection', 'save-audio', 'retain-incoming-file',
    'open-file', 'launch-received-program', 'load-program-memory',
)


def _assignment(row):
    tid = row['technique']
    review = row.get('review', {})
    flags = []
    if review.get('status') == 'hold':
        flags.append('hold')
    if tid in SIX:
        flags.append('six')
    if len(row['types']) > 1:
        flags.append('multi')
    if 'select-shortcut' in row['types']:
        flags.append('shortcut')
    population = review.get('population')
    if 'multi' in flags or 'shortcut' in flags or population == 'useraction':
        return flags, 'evidence'
    if ('hold' not in flags or population == 'service'
            or (tid.startswith('T1055') and population == 'authority')):
        return flags, 'service'
    return flags, 'remaining'


def queues(prior, members, packet, catalog):
    cross = {(r['technique'], r['definition']): r
             for r in build.read_rows((prior / 'crosswalk.jsonl').read_bytes())}
    with ExitStack() as stack:
        streams = {
            name: stack.enter_context((packet / (name + '-input.jsonl')).open('xb'))
            for name in ('service', 'evidence', 'remaining', 'all')
        }
        for line, row in enumerate(members, 1):
            definition = cross[row['technique'], row['definition']]
            flags, agent = _assignment(row)
            if not flags:
                continue
            entry = dict(line=line, flags=flags, agent=agent,
                         description=catalog[row['relationship']]['description'],
                         candidates=definition['records'], boundary=definition['original'].get('boundary'),
                         definition_reason=definition['reason'], **row)
            encoded = (json.dumps(entry, ensure_ascii=False) + '\n').encode()
            streams[agent].write(encoded)
            streams['all'].write(encoded)


def catalog_for(prior, root):
    catalog = {}
    for technique in json.loads((prior / 'selection.json').read_bytes())['maps']:
        for entry in json.loads((root / 'mappings' / technique / 'catalog.json').read_bytes()):
            require(build.sha(entry['description'].encode()) == entry['description_sha256'],
                    'catalog text drift')
            require(entry['id'] not in catalog, 'duplicate relationship')
            catalog[entry['id']] = dict(revision=entry['revision'], description=entry['description'])
    require(len(catalog) == 17636, 'catalog coverage')
    return catalog


def extract_controls(prior, root, inputs, packet):
    # Build the complete census once, then use the same descriptions for both
    # passes. Membership hashes and revisions must match even for unflagged rows.
    catalog = catalog_for(prior, root)
    members = list(build.read_rows((prior / 'memberships.jsonl').read_bytes()))
    for row in members:
        entry = catalog[row['relationship']]
        require(entry['revision'] == row['revision']
                and build.sha(entry['description'].encode()) == row['description_sha256'],
                'membership source drift')
    queues(prior, members, packet, catalog)
    (inputs / 'catalog.json').write_bytes(
        (json.dumps(catalog, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode())
    for target in CONTROLS:
        with (packet / ('control-' + target + '.txt')).open('x', encoding='utf-8', newline='\n') as out:
            for line, row in enumerate(members, 1):
                if target not in row['types']:
                    continue
                text = catalog[row['relationship']]['description']
                text = re.sub(r'\(Citation:[^)]+\)', '', re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text))
                print(line, row['subject'], row['original']['basis'], text[:230], '|',
                      ' '.join(w['claim'] for w in row['warrants'])[:202], file=out)
