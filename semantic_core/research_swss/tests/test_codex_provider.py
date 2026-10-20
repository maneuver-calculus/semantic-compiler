import unittest
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import Mock

from research_swss.codex_provider import check_inventory, output_from_messages, finish_capture


class ProviderBoundaryTests(unittest.TestCase):
    def test_enabled_native_tool_prevents_dispatch(self):
        with self.assertRaises(ValueError):
            check_inventory({'data': [{'name': 'shell_tool', 'enabled': True}]}, {'data': []})

    def test_mcp_exposure_prevents_dispatch(self):
        with self.assertRaises(ValueError):
            check_inventory({'data': [{'name': 'shell_tool', 'enabled': False}]},
                            {'data': [{'runtimeStatus': 'ready', 'tools': {'read': {}}}]})

    def test_missing_inventory_is_not_qualification(self):
        with self.assertRaises(ValueError):
            check_inventory({}, {'data': []})

    def test_final_json_only_is_selected(self):
        rows = [{'item': {'type': 'agentMessage', 'text': 'Working...', 'phase': 'commentary'}},
                {'item': {'type': 'agentMessage', 'text': '{"spans":[]}', 'phase': 'final_answer'}}]
        self.assertEqual(output_from_messages(rows), {'spans': []})

    def test_cleanup_failure_preserves_successful_generation_receipt_and_usage(self):
        with tempfile.TemporaryDirectory() as directory:
            capture = Path(directory)
            result = {'status': 'generated', 'usage': {}}
            monitor = Mock(usage=[{'tokenUsage': {'total': {'totalTokens': 12, 'inputTokens': 8, 'outputTokens': 4}}}])
            scratch = Mock()
            scratch.cleanup.side_effect = PermissionError('file still in use')
            finish_capture(capture, result, monitor, None, scratch, time.monotonic())
            saved = json.loads((capture / 'result.json').read_text())
            self.assertEqual(saved['status'], 'generated')
            self.assertEqual(saved['usage']['total_tokens'], 12)
            self.assertEqual(saved['scratch_cleanup']['status'], 'incomplete')


if __name__ == '__main__':
    unittest.main()
