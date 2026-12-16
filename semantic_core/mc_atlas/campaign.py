"""Data-only port of campaign/author.py Project and group, and brief.py context windows.

The caller supplies the ordered, already screened MappingProject and explicit reviewer
choices. No decision scripts are imported. No file is changed until import_review.
"""
import gzip
import json
import re

from . import tagging
from .assemble import require


def brief(project):
    """Yield reviewers' neighboring context locally. Treat all returned text as controlled."""
    terms = project.review()['screen_terms']
    for index, edge in enumerate(project.candidates()):
        for position, hit in enumerate(edge['candidates']):
            path = project.cache / 'parsed' / (hit['edition'] + '.json.gz')
            with gzip.open(path) as stream:
                blocks = json.load(stream)['blocks']
            i = next(n for n, b in enumerate(blocks) if b['l'] == hit['locator'])
            text = hit['text']
            match = re.search('|'.join(map(re.escape, terms)), text, re.I)
            start = match.start() if match else 0
            yield dict(edge=index, position=position, subject=edge['subject'], title=edge['expected_title'][:55],
                       reference=hit['w'], bound=hit.get('subject_in_block_or_heading', False),
                       prior=blocks[i-1]['t'][-32:] if i else '', excerpt=text[max(0, start-68):start+100],
                       following=blocks[i+1]['t'][:29] if i+1 < len(blocks) else '')


class Project:
    """Expand explicit grouped decisions against a fresh pending roster."""
    def __init__(self, project):
        self.review = project.review()
        self.procedures = self.review['procedures']
        self.prefix = project.technique + '-'
        self.rows = project.catalog()
        self.edges = project.candidates()
        self.by_id = {p['id']: p for p in self.procedures}
        require(not self.review['maneuvers'] and all(p['status'] == 'pending' for p in self.procedures),
                'use a fresh screened project')

    def core(self, key, title, P, m, Q, boundary, question):
        self.review['maneuvers'].append(dict(id=self.prefix+key, name=title, P=P, m=m, Q=Q,
                                             boundary=boundary, unknowns=[question]))

    def place(self, ids, key, variant, reason, catalog=True):
        for i in [ids] if isinstance(ids, int) else ids:
            p = self.procedures[i]
            p['tags'].append(dict(id=self.prefix+key, variant=variant, rationale=reason,
                                  catalog=catalog, warrants=[]))
            p['status'] = 'placed'

    def issue(self, i, why, *alternatives):
        p = self.procedures[i]
        p.update(open=why, alternatives=list(alternatives))
        if not p['tags']:
            p['status'] = 'unresolved'

    def claim(self, e, i, keys, claim, limit, elements='m', support='partial'):
        edge = self.edges[e]
        p = self.by_id[edge['id']]
        w = edge['candidates'][i]['w']
        p['claims'].append(dict(w=w, claim=claim, limit=limit, support=support, elements=list(elements)))
        for key in keys.split():
            tag, = [m for m in p['tags'] if m['id'] == self.prefix+key]
            tag['warrants'].append(w)

    def note(self, ids, reason, kind='challenge'):
        for i in [ids] if isinstance(ids, int) else ids:
            e = self.edges[i]
            require(e['candidates'], 'no candidate on this edge')
            self.by_id[e['id']]['notes'].append(dict(citation_id=e['citation_id'], kind=kind, reason=reason))

    def finish(self):
        tagging.validate(self.review, self.rows, final=True)
        for e in self.edges:
            p = self.by_id[e['id']]
            require(not e['candidates'] or {x['w'] for x in e['candidates']} & {x['w'] for x in p['claims']}
                    or e['citation_id'] in {x['citation_id'] for x in p['notes']}, 'unreviewed edge')
        return self.review


def group(project, defs, assign, issues, claims, notes=()):
    """Interpret the campaign's delimited tables, including report-only '+' tags."""
    a = Project(project)
    for line in defs.strip().splitlines():
        a.core(*line.split('|'))
    for line in assign.strip().splitlines():
        ids, key, variant, why = line.split('|')
        a.place([int(i) for i in ids.split()], key.lstrip('+'), variant, why, not key.startswith('+'))
    for args in issues:
        a.issue(*args)
    for line in claims.strip().splitlines():
        ref, key, fields, claim, limit = line.split('|')
        for sel in ref.split():
            e, i = map(int, sel.split('.'))
            a.claim(e, i, key, claim, limit, fields.strip('*'), 'supported' if '*' in fields else 'partial')
    for args in notes:
        a.note(*args)
    return a.finish()
