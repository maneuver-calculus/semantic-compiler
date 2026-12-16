"""Production boundary tests with synthetic inputs only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import shutil

from mc_atlas.errors import MappingError
from mc_atlas.production import run, _path


class SyntheticReview(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.inputs = self.base / 'fixture'
        shutil.copytree(Path(__file__).resolve().parents[1] / 'fixture', self.inputs)
        self.sources = self.inputs / 'sources'
        self.packet = self.base / 'packet'
        self.generated = self.base / 'generated'

    def prepare(self):
        result = run('prepare', self.inputs/'intake.json', self.packet, source_root=self.sources)
        self.assertEqual(result['status'], 'awaiting-review')
        self.assertEqual((self.packet/'packet.json').read_bytes(),
                         (self.inputs/'screened-example.json').read_bytes())

    def replay(self):
        return run('replay', self.inputs/'approved.json', self.generated, source_root=self.sources)

    def test_review_roundtrip(self):
        self.prepare()
        self.assertEqual(self.replay()['status'], 'generated')
        proof = run('verify', self.inputs/'check.json', self.base/'proof', source_root=self.sources)
        self.assertEqual(proof['status'], 'verified-fixture')
        with self.assertRaises(MappingError) as error:
            self.replay()
        self.assertEqual(error.exception.exit_code, 5)

    def test_changed_decision_order_proposal_and_absence(self):
        self.prepare()
        for file, edit in [('review.json', lambda doc: doc['procedures'].pop()),
                           ('packet.json', lambda doc: doc['edges'].reverse()),
                           ('review.json', lambda doc: doc.update(proposal='unapproved-model')),
                           ('approved.json', lambda doc: doc.update(approvals=[])),
                           ('approved.json', lambda doc: doc.update(schema='mc-production/99'))]:
            target = (self.packet if file == 'packet.json' else self.inputs) / file
            raw = target.read_bytes()
            obj = json.loads(raw)
            edit(obj)
            target.write_text(json.dumps(obj))
            with self.assertRaises(MappingError) as error:
                self.replay()
            self.assertEqual(error.exception.exit_code, 2 if obj.get('schema') == 'mc-production/99' else 4)
            self.assertFalse(self.generated.exists())
            target.write_bytes(raw)
        (self.inputs/'review.json').rename(self.inputs/'missing')
        with self.assertRaises(MappingError) as error:
            self.replay()
        self.assertEqual(error.exception.exit_code, 3)
        self.assertFalse(self.generated.exists())

    def test_path_rejection(self):
        for path in ['../a', 'a//b', '/a', 'a/./b', 'C:/a']:
            with self.assertRaises(MappingError):
                _path(self.inputs, path, 'verify')
        if __import__('sys').platform != 'win32':
            (self.inputs/'link').symlink_to(self.sources)
            with self.assertRaises(MappingError):
                _path(self.inputs, 'link/catalog.json', 'verify')
