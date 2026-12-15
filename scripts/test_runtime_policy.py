"""Synthetic negative controls for dependency, import and packaging policy."""
import unittest
from audit_distribution import check_file, check_imports


class RuntimePolicyTests(unittest.TestCase):
    def test_unexpected_code_and_binary(self):
        for name, data, mode in [('x/a.pth', b'', 0), ('x/_vendor/module.py', b'', 0),
                                 ('data', b'SQLite format 3', 0), ('tool', b'', 0o755)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_file(name, data, mode)

    def test_external_imports(self):
        for source in ("import pretend_plugin", "from rdflib import Graph", "import pip",
                       "importlib.import_module('unknown_dependency')"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                check_imports("mc_mvp/history.py", source)
        check_imports("mc_ontology/_engine/runtime.py", "from rdflib import Graph")
