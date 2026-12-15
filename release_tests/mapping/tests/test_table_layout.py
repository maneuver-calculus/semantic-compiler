import unittest
from mc_corpus.sources import _ReportParser


class DivTableTests(unittest.TestCase):
    def test_only_explicit_div_tables_group_sibling_cells_and_keep_the_subject(self):
        parser = _ReportParser()
        parser.feed('<article><h1>Analysis</h1><h2>Example</h2><div class="table no-header">'
                    '<div>   <div><p>Field</p></div><div>System default language</div></div>'
                    '<div><div>Other</div><div>Other value</div></div></div>'
                    '<div><div><p>Standalone</p></div></div></article>')
        _, _, blocks = parser.finish("Analysis", "edition")
        rows = [b for b in blocks if b["kind"] == "table_row"]
        self.assertEqual([b["text"] for b in rows], ["Field | System default language", "Other | Other value"])
        self.assertEqual(rows[0]["headings"], ["Analysis", "Example"])
        self.assertEqual(blocks[-1]["kind"], "paragraph")
