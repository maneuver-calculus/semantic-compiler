"""Qualified joins preserve original row-level review and record-specific references."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mc_atlas import MappingCorpus, typed, typed_evidence as ev, typed_build as build

PAIR = '20033d1e8ddfdbe85a9addecc820130e50e6e167f0329e792dca93e2f432bf13'
EXCLUSION = '6a590dbca64a797656a9daf662fdef18efe956a823e2eb69175d63418cad23f9'


class EvidenceIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = typed.Reader()
        cls.index = cls.reader.evidence()

    def test_both_directions(self):
        links = self.index.by_source(PAIR)
        self.assertEqual(len(links), 2)
        expected = {'connect-share': ['catalog'], 'map-shared-resource': ['b9234cc7eee6539f8c3969e8']}
        for link in links:
            name = link['record']
            self.assertIn(link, self.index.by_record(name))
            self.assertEqual(link['support']['evidence'], expected[name])
            self.assertEqual([w['w'] for w in link['warrants']],
                             [w for w in expected[name] if w != 'catalog'])
        source = self.index.memberships[PAIR]
        row = next(r for r in build.read_rows(self.reader._assets['placements.jsonl'])
                   if r['source_sha256'] == PAIR)
        a, b = row['support'].values()
        a['evidence'], b['evidence'] = b['evidence'], a['evidence']
        with self.assertRaisesRegex(ValueError, 'changed without review'):
            ev.validate_support(row, source, self.reader.data('authoring.json'))

    def test_public_rows_do_not_mutate_links(self):
        before = self.index.by_source(PAIR)
        row = self.index.memberships[PAIR]
        support = row['support']['connect-share']
        evidence = support['evidence']
        witness = next(w for w in row['warrants'] if w['w'] == 'b9234cc7eee6539f8c3969e8')
        try:
            support['evidence'] = ['edited']
            witness['w'] = 'edited'
            self.assertEqual(self.index.by_source(PAIR), before)
            for link in before:
                self.assertIn(link, self.index.by_record(link['record']))
        finally:
            support['evidence'] = evidence
            witness['w'] = 'b9234cc7eee6539f8c3969e8'

    def test_qualification(self):
        self.assertEqual(self.index.summary, dict(links=9035, eligible=9034, memberships=24506,
                         illustrations=8755, unplaced=648, report=1115, mixed=3421, catalog=4499))
        self.assertFalse(self.index.by_source(EXCLUSION))
        link, = self.index.by_source(EXCLUSION, include_excluded=True)
        self.assertEqual((link['record'], link['qualification']), ('send-file', 'R4-E01'))
        self.assertTrue(self.index.by_record('send-file'))
        self.assertNotIn(link, self.index.by_record('send-file'))
        self.assertIn(link, self.index.by_record('send-file', include_excluded=True))
        self.assertEqual(Counter(x['status'] for x in self.index.memberships.values())['partial-hold'], 515)
        self.assertEqual(sum('assessment' in x for x in self.index.memberships.values()), 1813)

    def test_missing_or_misbound(self):
        with TemporaryDirectory() as folder:
            policy = Path(folder) / 'qualification.json'
            with self.assertRaises(FileNotFoundError):
                ev.qualification(self.reader, policy)
            policy.write_text('{"id":"R4-E01","record":"other"}')
            with self.assertRaises(ValueError):
                ev.qualification(self.reader, policy)

    def test_overrides(self):
        corpus = MappingCorpus()
        corpus.chosen['T1021.002'] = 'changed'
        index = self.reader.evidence(corpus)
        self.assertFalse(index.by_source(PAIR))
        self.assertNotIn(PAIR, index.memberships)
        self.assertTrue(index.by_record('send-file'))
        self.assertEqual(index.summary['links'] - index.summary['eligible'], 1)
        self.assertEqual(len(self.index.by_source(PAIR)), 2)


class ActiveLibraryTests(unittest.TestCase):
    def test_full_and_narrow_readings(self):
        from mc_atlas.reports import library
        rows = library()
        self.assertEqual((len(rows['definitions']), len(rows['records'])), (2345, 364))
        self.assertEqual(sum(bool(row['records']) for row in rows['definitions'].values()), 820)
        decision, = library('T1124-decision')['results']
        self.assertEqual((decision['batch'], decision['scope']), ('B044', 'alternatives'))
        self.assertEqual(decision['definition_sha256'],
                         '84676c3892c38c6aa432028a005f005cf53c5f1f96a733742d674e803d40755d')
        self.assertEqual([r['id'] for r in decision['records']], ['test-calendar', 'test-zone'])
        self.assertTrue(all(decision[key] for key in ('P', 'm', 'Q', 'boundary')))
        self.assertTrue(all(set(rec) == {'id', 'P', 'm', 'Q', 'scope'} for rec in decision['records']))
        self.assertEqual(library('T1124-derived')['results'][0]['records'], [])

    def test_override_selection_keys(self):
        from mc_atlas.reports import library
        corpus = MappingCorpus()
        corpus.chosen['T1124'] = 'revision-a'
        first = library(corpus=corpus)
        self.assertNotIn('T1124-clock', first['definitions'])
        self.assertNotIn('T1124-derived', first['definitions'])
        self.assertIn('T1614-locale', first['definitions'])
        corpus.chosen['T1124'] = 'revision-b'
        second = library(corpus=corpus)
        self.assertNotEqual(first['selection']['active'], second['selection']['active'])
        self.assertEqual(first['definitions'], second['definitions'])
