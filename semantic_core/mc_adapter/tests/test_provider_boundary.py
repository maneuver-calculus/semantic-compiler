import inspect
from pathlib import Path
import tempfile
import unittest

from mc_adapter.frontier import select_reports
from mc_adapter.runner import capture_run


class ProviderBoundaryTests(unittest.TestCase):
    def test_execution_action_still_refuses_external_execution(self):
        self.assertIn('execution_action', inspect.signature(capture_run).parameters)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'output'
            with self.assertRaisesRegex(ValueError, 'dry-run transport'):
                capture_run(condition='B', release_directory=Path(directory) / 'missing-release',
                            output_directory=output, run_id='synthetic-boundary',
                            evaluation_time=1, execution_action='EXECUTED')
            self.assertFalse(output.exists())

    def test_neutral_execution_records_keep_separate_outcomes(self):
        member = 'public/execution_provider/execution_records.jsonl'
        result = select_reports({member: [{'id': 'synthetic-execution', 'executed': True,
                                          'behavioral_effect_occurred': False}]})
        self.assertEqual(result['execution']['records'],
                         [{'id': 'synthetic-execution', 'field': 'executed', 'value': True}])
        self.assertEqual(result['effect']['records'],
                         [{'id': 'synthetic-execution', 'field': 'behavioral_effect_occurred', 'value': False}])
        self.assertEqual(result['detection']['records'], [])
        self.assertEqual(result['execution']['member'], member)


if __name__ == '__main__':
    unittest.main()
