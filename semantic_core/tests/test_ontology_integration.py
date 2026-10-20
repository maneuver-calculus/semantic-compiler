"""Native ontology boundary: explicit source/version custody and historical replay.

Source: MC-SPEC 0.4.20 §12.1 (semantic preservation), reconciled source lock,
and admission-clauses 0.2.0 append-only historical-context contract.
"""
from copy import deepcopy
import tempfile
from pathlib import Path
import unittest

from mc_mvp import Compiler, History
from mc_mvp.fixtures import context, record


DATA = '<urn:integration:item> <urn:integration:property> <urn:integration:value> .'


def ontology_record(identifier="ontology-source", data=DATA, **changes):
    value = record(identifier, "ontology-integration-fixture", [])
    value["ontology"] = dict(data=data, format="turtle", context="urn:integration:context")
    value["ontology"].update(changes)
    return value


def ontology_context():
    from mc_ontology import locked_profile, ONTOLOGY_CORE_VERSION
    value = context([])
    value["ontology"] = locked_profile()
    value["versions"].update(core=ONTOLOGY_CORE_VERSION, ontology=value["ontology"]["id"])
    return value


class OntologyBoundaryTests(unittest.TestCase):
    def test_explicit_analysis_bindings_are_preserved_but_unknown_operations_fail(self):
        request = {"operation": "core_support", "core": "urn:core:c", "population_scope": "urn:scope:s"}
        event = History().append("record", ontology_record(requests=[request]), record_time=1)
        self.assertEqual(event["payload"]["ontology"]["requests"], [request])
        with self.assertRaises(ValueError):
            History().append("record", ontology_record(requests=[dict(request, operation="arbitrary-code")]), record_time=1)

    def test_legacy_context_cannot_silently_ignore_ontology(self):
        history = History()
        history.append("context", context([]), record_time=0)
        history.append("record", ontology_record(), record_time=1)
        with self.assertRaisesRegex(ValueError, "ontology"):
            Compiler().compile(history, evaluation_time=1)

    def test_ontology_envelope_rejects_unsafe_or_ambiguous_formats(self):
        for changes in ({"format": "json-ld"}, {"context": "relative/context"},
                        {"data": 1}, {"unknown": "ignored"}):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    History().append("record", ontology_record(**changes), record_time=1)

    def test_native_compile_executes_profile_and_replays_historical_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            history = History(Path(directory) / "native.sqlite3")
            history.append("context", context([]), record_time=0)
            old = Compiler().compile(history, evaluation_time=0)
            old_id = history.save_snapshot(old)
            history.append("context", ontology_context(), record_time=1)
            history.append("record", ontology_record(), record_time=1)
            world = Compiler().compile(history, evaluation_time=1)
            self.assertEqual(world["ontology"]["profile"], ontology_context()["ontology"])
            self.assertTrue(world["ontology"]["contexts"])
            new_id = history.save_snapshot(world)
            self.assertEqual(history.replay(old_id)["semantic_digest"], old["semantic_digest"])
            self.assertEqual(history.replay(new_id)["semantic_digest"], world["semantic_digest"])
            reopened = History(Path(directory) / "native.sqlite3")
            self.assertEqual(reopened.replay(new_id)["ontology"], world["ontology"])

    def test_wrong_lock_and_missing_profile_fail_closed(self):
        original = ontology_context()
        variants = [deepcopy(original), deepcopy(original), deepcopy(original)]
        variants[0].pop("ontology")
        variants[1]["ontology"]["digest"] = "0" * 64
        variants[2]["versions"]["ontology"] = "unmatched-ontology/1"
        for value in variants:
            with self.subTest(value=value):
                history = History()
                history.append("context", value, record_time=0)
                with self.assertRaises(ValueError):
                    Compiler().compile(history, evaluation_time=0)


if __name__ == "__main__":
    unittest.main()
