"""Both recovered APIs share custody without converting research text into RDF."""
import tempfile
import unittest

from mc_mvp import History
from research_swss.capture import capture_text
from research_swss.exchange import export_world
from research_swss.store import ResearchStore


class OntologyCoexistenceTests(unittest.TestCase):
    def test_interleaved_custody_and_ontology_preserve_snapshots_on_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ResearchStore(directory)
            first_source = capture_text(store, 'Captured prose is not an RDF assertion.',
                                        'test:first', operation_id='capture-first')
            self.assertEqual(first_source['receipt']['status'], 'accepted')
            first = store.session.admit_ontology(
                '<urn:coexistence:first> <urn:coexistence:property> <urn:coexistence:value> .',
                source_id='ontology-first', context='urn:coexistence:context', evaluation_time=10)
            second_source = capture_text(store, 'A later research source.',
                                         'test:second', operation_id='capture-second')
            self.assertEqual(second_source['receipt']['status'], 'accepted')
            self.assertNotEqual(store.head, first['world']['history_head'])
            self.assertEqual(store.session.current(), first)

            reopened = ResearchStore(directory)
            self.assertEqual(reopened.session.current(), first)
            self.assertEqual(reopened.get(first_source['source']['id']), first_source['source'])
            self.assertEqual(reopened.get(second_source['source']['id']), second_source['source'])
            self.assertEqual(History(reopened.session.path).replay(first['snapshot_id'])['ontology'],
                             first['world']['ontology'])
            later = reopened.session.admit_ontology(
                '<urn:coexistence:second> <urn:coexistence:property> <urn:coexistence:value> .',
                source_id='ontology-second', context='urn:coexistence:context', evaluation_time=11)
            query = reopened.session.query_ontology(predicate='<urn:coexistence:property>')
            self.assertEqual({row['triple'][0] for row in query['triples']},
                             {'<urn:coexistence:first>', '<urn:coexistence:second>'})
            self.assertEqual(later['world']['ontology']['profile'], first['world']['ontology']['profile'])
            self.assertEqual(reopened.session.snapshot(first['snapshot_id']), first)
            self.assertEqual(ResearchStore(directory).session.current(), later)
            self.assertEqual(len(reopened.all_records()), 2)
            # Existing private restore format deliberately cannot package a mixed history.
            with self.assertRaisesRegex(ValueError, 'non-research history'):
                export_world(reopened)


if __name__ == '__main__':
    unittest.main()
