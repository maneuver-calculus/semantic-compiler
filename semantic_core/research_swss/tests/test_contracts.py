"""Research envelopes reject unsupported and malformed shapes before persistence."""
import unittest

from research_swss.contracts import record, validate_record


class ContractsTests(unittest.TestCase):
    def test_kind_and_fields_allowlist(self):
        with self.assertRaises(ValueError):
            record('sql', 'execute', {'query': 'DELETE'})
        good = record('concept', 'c', {'label': 'C', 'question': 'Why?', 'members': []})
        with self.assertRaises(ValueError):
            validate_record(dict(good, approved=True))

    def test_minimum_shapes_and_typed_ids(self):
        for kind, data in [('source', {'text': 'missing custody'}), ('model', {'title': 'missing spans'}), ('policy', {'target': 'x'})]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                record(kind, 'x', data)
        with self.assertRaises(ValueError):
            record('concept', None, {'label': 'C', 'question': 'Why?', 'members': []})
        with self.assertRaises(ValueError):
            record('concept', 'c', {'label': 'C', 'question': 'Why?', 'members': []}, refs=[None])

    def test_records_detach_mutable_inputs(self):
        data = {'label': 'C', 'question': 'Why?', 'members': []}
        value = record('concept', 'c', data)
        data['members'].append('later')
        self.assertEqual(value['data']['members'], [])


if __name__ == '__main__':
    unittest.main()
