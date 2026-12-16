"""Structural checks on synthetic engineering examples. No blind cases or semantic scorer."""
from copy import deepcopy
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
from unittest.mock import patch

from mc_atlas import MappingCorpus, reports as r
from mc_atlas.errors import MappingError


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':')).encode()).hexdigest()


def example():
    root = files('mc_atlas').joinpath('data', 'reports', 'example')
    read = lambda name: json.loads(root.joinpath(name + '.json').read_bytes())
    return (root.joinpath('source.txt').read_bytes().decode(), read('packet'),
            read('decisions'), read('result'))


def decision_set(text, placements):
    packet = r.prepare(text, mode='report')
    blocks = {b['id']: dict(id=b['id'], status='background', findings=[]) for b in packet['blocks']}
    findings, warrants = [], []
    for i, (definition, record, intervals) in enumerate(placements):
        fid = f'f{i}'
        claims = []
        for a, b in intervals:
            w = r.warrant(packet, text, a, b)
            warrants.append(w)
            claims.append(dict(w=w['w'], claim='Private paraphrase', limit='Private limitation',
                               support='supported', elements=['m']))
            for part in packet['blocks']:
                if a < part['end'] and b > part['start']:
                    block = blocks[part['id']]
                    block['status'] = 'findings'
                    if fid not in block['findings']:
                        block['findings'].append(fid)
        target = dict(definition=definition, record=record,
                      warrants=[c['w'] for c in claims], reason='reported-reading')
        findings.append(dict(id=fid, assertion='reported', status='supported', claims=claims,
                             mapping=target, candidates=[], issues=[]))
    decisions = dict(schema='mc-report-decisions/1', agent=dict(name='example', model=None, version=None,
                     review='agent-only'), packet_sha256=digest(packet), blocks=list(blocks.values()),
                     warrants=warrants, findings=findings)
    return packet, decisions


class ReportTests(unittest.TestCase):
    def test_contract_bytes(self):
        text, packet, ledger, gold = example()
        self.assertEqual(r.prepare(text, mode='passage'), packet)
        self.assertEqual(r.warrant(packet, text, 0, len(text)), ledger['warrants'][0])
        self.assertEqual(sha256(r.instructions().encode()).hexdigest(), packet['workflow']['sha256'])
        self.assertEqual(digest(packet), ledger['packet_sha256'])
        self.assertEqual(digest(ledger), 'fd8c633e72eeda5471f1dc17917b6ac67621c1ca94213b8c371ff122314ce6bf')
        self.assertEqual(r.export(packet, text, ledger), gold)
        self.assertEqual(r.replay(packet, text, ledger, gold), dict(status='matched', result_sha256=digest(gold)))
        self.assertEqual(r.validate(packet, text, ledger)['count'], 1)
        self.assertNotEqual(r.canonical(gold).find(b'"test-zone"'), -1)
        self.assertNotIn(text.encode(), r.canonical(gold))
        self.assertNotIn(ledger['findings'][0]['claims'][0]['limit'].encode(), r.canonical(gold))

    def test_complete_inventory(self):
        line = 'The utility obtained the configured host name.'
        prefix = 'Équipe 🏠\r\n\n' + 'a' * 8192 + '\n'
        text = prefix + line + '\r\n' + line
        begin = len(prefix)
        packet, ledger = decision_set(text, [
            ('T1082-inventory-properties', 'read-host-name', [(len(text) - len(line), len(text))]),
            ('T1082-inventory-properties', 'read-host-name', [(begin, begin + len(line))]),
        ])
        self.assertEqual(packet['source']['sha256'], sha256(text.encode()).hexdigest())
        self.assertEqual(packet['status'], 'awaiting-review')
        self.assertEqual([b['end'] - b['start'] for b in packet['blocks']][1:5], [1, 4096, 4096, 1])
        self.assertEqual(''.join(r.inspect(packet, text, b['id'])['text'] for b in packet['blocks']), text)
        result = r.export(packet, text, ledger)
        self.assertEqual([x['id'] for x in result['findings']], ['f1', 'f0'])
        ids = [x['evidence'][0]['w'] for x in result['findings']]
        self.assertNotEqual(ids[0], ids[1])
        self.assertNotIn('Private', json.dumps(result))
        for item in ledger['warrants']:
            self.assertEqual(item['span_sha256'], sha256(line.encode()).hexdigest())

    def test_context_and_other_witnesses(self):
        text = 'First.\r\nSecond.\nThird.'
        packet, ledger = decision_set(text, [
            ('T1124-clock', 'read-calendar', [(0, 6)]),
            ('T1124-artifact', 'record-calendar', [(2, 11), (16, len(text))])])
        self.assertEqual(r.validate(packet, text, ledger)['count'], 2)
        for mutate in (
            lambda d: d['blocks'].pop(),
            lambda d: d['blocks'][1].update(status='background', findings=[]),
            lambda d: d['warrants'][0].update(end=500),
            lambda d: d['warrants'][0].update(span_sha256='a' * 64),
            lambda d: d['warrants'].append(d['warrants'][0]),
            lambda d: d['findings'][0]['claims'][0].update(elements=['invalid']),
            lambda d: d['findings'][0]['claims'][0].update(support='partial'),
            lambda d: d['findings'][0]['mapping'].update(warrants=[d['warrants'][1]['w']]),
            lambda d: d['findings'][0]['mapping'].update(record='test-zone'),
            lambda d: d['findings'][0]['mapping'].update(reason='Private paraphrase'),
            lambda d: d['findings'][0]['candidates'].append(d['findings'][0]['mapping']),
            lambda d: d['findings'][0].update(assertion='conditional'),
            lambda d: d['findings'][0].update(occurrence='verified'),
            lambda d: d['agent'].update(review='human'),
        ):
            changed = deepcopy(ledger)
            mutate(changed)
            for operation in (r.validate, r.export):
                with self.subTest(line=mutate.__code__.co_firstlineno, operation=operation.__name__):
                    with self.assertRaises(MappingError):
                        operation(packet, text, changed)

    def test_held_and_disputed(self):
        text = 'A reading.\nA correction.'
        packet, ledger = decision_set(text, [('T1124-clock', 'read-calendar', [(0, 10), (11, len(text))])])
        finding, = ledger['findings']
        finding.update(assertion='conflicting', status='conflict', mapping=None, issues=['contradictory-claims'])
        for block in ledger['blocks']:
            block['status'] = 'unresolved'
        result, = r.export(packet, text, ledger)['findings']
        self.assertEqual((len(result['evidence']), result['mapping'], result['occurrence']), (2, None, 'unassessed'))
        finding.update(assertion='conditional', status='partial', issues=['conditional-only'])
        self.assertIsNone(r.export(packet, text, ledger)['findings'][0]['mapping'])
        finding['issues'] = []
        with self.assertRaises(MappingError):
            r.export(packet, text, ledger)

    def test_replay_is_scoped(self):
        text, packet, ledger, gold = example()
        for data in [dict(packet, mode='report'), dict(packet, workflow={}), dict(packet, schema='v2')]:
            with self.assertRaises(MappingError):
                r.export(data, text, ledger)
        with self.assertRaises(MappingError):
            r.export(packet, text + ' ', ledger)
        with self.assertRaises(MappingError):
            r.replay(packet, text, ledger, dict(gold, findings=[]))
        with patch.object(r, 'LOCK', '0' * 64), self.assertRaises(MappingError):
            r.export(packet, text, ledger)
        with patch.object(r.typed, 'INTEGRITY_SHA256', '0' * 64), self.assertRaises(MappingError):
            r.export(packet, text, ledger)
        with patch.object(r.typed_evidence, 'POLICY_SHA256', '0' * 64), self.assertRaises(MappingError):
            r.export(packet, text, ledger)
        ledger['findings'][0]['claims'][0]['limit'] += ' Updated.'
        self.assertNotEqual(r.export(packet, text, ledger)['decisions_sha256'], gold['decisions_sha256'])

    def test_lookups(self):
        text, packet, *_ = example()
        page = r.lookup(packet)
        self.assertEqual((len(page['items']), page['next_offset'], page['total']), (50, 50, 2345))
        rows = r.lookup(packet, query='CALENDAR')['items']
        self.assertIn('T1124-clock', {x['definition'] for x in rows})
        row, = r.lookup(packet, definition='T1124-decision')['items']
        self.assertEqual(row['scope'], 'alternatives')
        self.assertIn(row, r.lookup(packet, record='test-calendar')['items'])
        self.assertEqual(r.lookup(packet, definition='T1124-derived')['items'][0]['records'], [])
        with self.assertRaises(MappingError):
            r.lookup(packet, definition='T1124-clock', record='read-calendar')

    def test_invalid_input(self):
        for text in (None, '', ' \r\n', 'abc\x00', '\udfff', b'raw'):
            with self.assertRaises(MappingError) as error:
                r.prepare(text, mode='report')
            self.assertEqual(error.exception.exit_code, 2)
        text, packet, ledger, _ = example()
        for interval in [(False, 8), (3.0, 9), (9, 9), (-1, 0), (3, len(text) + 1)]:
            with self.assertRaises(MappingError):
                r.warrant(packet, text, *interval)
        with self.assertRaises(MappingError) as error:
            r.export(packet, text, None)
        self.assertEqual(error.exception.exit_code, 3)

    def test_lookup_packet_shape(self):
        _, packet, *_ = example()
        for field, value in [('id', ''), ('revision', [])]:
            bad = dict(packet, source=dict(packet['source'], **{field: value}))
            with self.assertRaises(MappingError):
                r.lookup(bad, definition='T1124-clock')
        packet['blocks'][0]['extra'] = 'unexpected'
        with self.assertRaises(MappingError):
            r.lookup(packet, record='read-calendar')

    def test_local_only_identical_maps(self):
        from mc_atlas.typed import Reader
        corpus = MappingCorpus(enterprise=False, examples=True)
        text = 'An isolated passage.'
        p = r.prepare(text, mode='passage', corpus=corpus)
        self.assertNotEqual(p['selection']['active'], 'packaged')
        row, = r.lookup(p, definition='T1124-clock', corpus=corpus)['items']
        self.assertEqual(row['map_key'], corpus.chosen['T1124'])
        index = Reader().evidence(corpus)
        self.assertTrue(index.by_record('read-calendar'))
        self.assertFalse(index.by_record('send-file'))
        with self.assertRaises(MappingError):
            r.lookup(p, definition='T1124-clock')

    def test_override_drops_binding(self):
        text, packet, ledger, gold = example()
        corpus = MappingCorpus()
        corpus.chosen['T1124'] = 'changed'
        changed = r.prepare(text, mode='passage', corpus=corpus)
        self.assertNotEqual(changed['selection'], packet['selection'])
        with self.assertRaises(MappingError):
            r.export(packet, text, ledger, corpus=corpus)
        with self.assertRaises(MappingError):
            r.export(changed, text, dict(ledger, packet_sha256=digest(changed)), corpus=corpus)
        self.assertEqual(r.export(packet, text, ledger), gold)

    def test_cli(self):
        text, packet, ledger, gold = example()
        with TemporaryDirectory() as directory:
            p = Path(directory) / 'packet'
            d = Path(directory) / 'decisions'
            def invoke(code, *args, raw=text.encode()):
                run = subprocess.run([sys.executable, '-B', '-m', 'mc_atlas.cli', 'report', *args],
                                     input=raw, capture_output=True)
                self.assertEqual(run.returncode, code, run.stderr)
                if code:
                    self.assertFalse(run.stdout)
                    self.assertNotIn(directory.encode(), run.stderr)
                    self.assertNotIn(text.encode(), run.stderr)
                    return json.loads(run.stderr)
                self.assertFalse(run.stderr)
                return run.stdout
            self.assertEqual(invoke(0, 'instructions'), r.instructions().encode())
            self.assertEqual(invoke(0, 'schema'), r.canonical(r.schema()))
            invoke(2, 'prepare', '--mode', 'report', '-', p, raw=b'\xff')
            self.assertEqual(invoke(0, 'prepare', '--mode', 'passage', '-', p), r.canonical(packet))
            self.assertEqual(p.read_bytes(), r.canonical(packet))
            invoke(5, 'prepare', '--mode', 'passage', '-', p)
            self.assertEqual(invoke(3, 'export', p, '-', d)['code'], 'awaiting-review')
            d.write_text('{"schema":null,"schema":"invalid"}')
            invoke(2, 'validate', p, '-', d)
            d.write_bytes(r.canonical(ledger))
            self.assertEqual(invoke(0, 'export', p, '-', d), r.canonical(gold))

    def test_background_requires_input(self):
        text = 'Background only.'
        packet, ledger = decision_set(text, [])
        self.assertEqual(r.export(packet, text, ledger)['findings'], [])
        with self.assertRaises(MappingError):
            r.export(packet, None, ledger)

    def test_duplicate_finding(self):
        text, packet, decisions, _ = example()
        copy = deepcopy(decisions['findings'][0])
        copy['id'] = 'copy'
        decisions['findings'].append(copy)
        decisions['blocks'][0]['findings'].append('copy')
        for operation in (r.validate, r.export):
            with self.assertRaises(MappingError) as caught:
                operation(packet, text, decisions)
            self.assertEqual(caught.exception.code, 'duplicate-finding')

    def test_closed_stdout(self):
        import os
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, 'wb') as out:
            run = subprocess.run([sys.executable, '-IB', '-m', 'mc_atlas.cli', 'report', 'schema'],
                                 stdout=out, stderr=subprocess.PIPE)
        self.assertEqual(run.returncode, 5)
        self.assertEqual(json.loads(run.stderr), {'code': 'check-output-access', 'stage': 'output'})

    def test_reverse_roles(self):
        text, packet, ledger, gold = example()
        links = r.references(packet, text, ledger, gold, definition='T1124-decision')
        self.assertEqual([item['role'] for item in links], ['primary', 'candidate', 'candidate'])
        zone, = r.references(packet, text, ledger, gold, record='test-zone')
        self.assertEqual(zone, links[-1])
        self.assertEqual(zone['evidence'][0]['w'], ledger['warrants'][0]['w'])

    def test_qualified_override_pairs(self):
        corpus = MappingCorpus()
        replacement = corpus.atlas('T1124')
        replacement['techniques'][0]['cores'][0]['boundary'] += ' New local qualification.'
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'local.json'
            path.write_text(json.dumps(replacement))
            selected = MappingCorpus(atlases=[path])
            self.assertNotEqual(selected.chosen['T1124'], corpus.chosen['T1124'])
            pairs = []
            for tid, atlas in selected.items():
                for core in atlas['techniques'][0]['cores']:
                    scoped = {k: core[k] for k in ('id','name','P','m','Q','boundary','unknowns')}
                    pairs.append([selected.chosen[tid], digest(scoped)])
            self.assertEqual(len(pairs), 2345)
            packet = r.prepare('Private input', mode='report', corpus=selected)
            self.assertEqual(packet['selection']['active'], digest(sorted(pairs)))

    def test_packaged_review_provenance(self):
        corpus = MappingCorpus()
        corpus.versions['T1124'][corpus.chosen['T1124']]['review'] = 'other'
        with patch('mc_atlas.MappingCorpus', return_value=corpus), self.assertRaises(MappingError):
            r.prepare('Private input', mode='report')
