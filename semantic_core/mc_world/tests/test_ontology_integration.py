"""Maintained ontology admission uses native history and transactional custody.

Source: MC-SPEC 0.4.20 §12.1; source-locked reconciliation profile. These
checks establish maintained reachability and preservation, not full conformance.
"""
from pathlib import Path
import tempfile
import unittest

from mc_mvp import History
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession


DATA = '<urn:integration:item> <urn:integration:property> <urn:integration:value> .'
SATISFACTION_DATA = '''
@prefix mc: <https://maneuvercalculus.org/ontology/core#> .
@prefix ex: <urn:integration:> .
ex:variable a mc:StateVariable ; mc:valueOrderKind mc:dominatesOrder ;
    mc:originDeclaration mc:originDefender .
ex:held a mc:StateValue .
ex:other a mc:StateValue .
ex:role a mc:Role .
ex:entity a <https://maneuvercalculus.org/ontology/world/Entity> .
ex:key a mc:OrderKey ; mc:hasProvenanceKind mc:Asserted .
ex:fact a mc:ConditionState ; mc:onEntity ex:entity ; mc:onVariable ex:variable ; mc:atValue ex:held ;
    mc:orderKey ex:key ; mc:hasProvenanceKind mc:Asserted .
ex:matching a mc:ConditionPattern ; mc:patternVariable ex:variable ;
    mc:patternOperator mc:opEquals ; mc:patternRole ex:role ; mc:requiredValue ex:held .
ex:different a mc:ConditionPattern ; mc:patternVariable ex:variable ;
    mc:patternOperator mc:opEquals ; mc:patternRole ex:role ; mc:requiredValue ex:other .
'''


class MaintainedOntologyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.session = WorldSession(self.directory, ScriptedExtractor({}))

    def admit(self, **changes):
        arguments = dict(data=DATA, source_id="ontology-source", context="urn:integration:context",
                         evaluation_time=10)
        arguments.update(changes)
        return self.session.admit_ontology(**arguments)

    def test_admission_is_queryable_persisted_and_replayable(self):
        first = self.admit()
        query = self.session.query_ontology(subject="<urn:integration:item>",
                                            predicate="<urn:integration:property>")
        self.assertEqual(query["snapshot_id"], first["snapshot_id"])
        self.assertEqual(len(query["triples"]), 1)
        self.assertEqual(query["triples"][0]["triple"], ["<urn:integration:item>",
            "<urn:integration:property>", "<urn:integration:value>"])
        self.assertTrue(query["receipts"])
        self.assertFalse(query["full_ontology_verified"])
        self.assertEqual(query["selection"], {"subject": "<urn:integration:item>",
            "predicate": "<urn:integration:property>", "object": None, "context": None})
        reopened = WorldSession(self.directory, ScriptedExtractor({}))
        self.assertEqual(reopened.current(), first)
        self.assertEqual(History(reopened.path).replay(first["snapshot_id"])["ontology"], first["world"]["ontology"])

    def test_duplicate_is_idempotent_and_changed_source_id_is_rejected(self):
        first = self.admit()
        self.assertEqual(self.admit()["snapshot_id"], first["snapshot_id"])
        before = History(self.session.path).events
        with self.assertRaises(ValueError):
            self.admit(data=DATA.replace("integration:value", "integration:other"))
        self.assertEqual(History(self.session.path).events, before)
        self.assertEqual(self.session.current(), first)

    def test_invalid_candidate_preserves_snapshot_and_rejection_custody(self):
        first = self.admit()
        before = History(self.session.path).events
        with self.assertRaises(ValueError):
            self.admit(source_id="broken", data="this is not Turtle")
        self.assertEqual(self.session.current(), first)
        self.assertEqual(History(self.session.path).events, before)
        entries = self.session.audit()["entries"]
        self.assertTrue(any(e["kind"] == "ontology_admission" and e["data"].get("status") == "rejected"
                            for e in entries))

    def test_ontology_constraint_rejection_does_not_commit_partial_graph(self):
        # mc-core 0.4.20.2 ClausePatternCardinalityShape / approved row 52:
        # a clause wraps exactly one pattern, not two separately valid patterns.
        first = self.admit()
        malformed = SATISFACTION_DATA + '''
        ex:clause a mc:Clause ; mc:hasProvenanceKind mc:Asserted ;
            mc:clausePattern ex:matching, ex:different .
        '''
        with self.assertRaises(ValueError):
            self.admit(source_id="invalid-clause", data=malformed, requests=[{
                "operation": "core_support", "core": "urn:missing:core",
                "population_scope": "urn:missing:scope"}])
        self.assertEqual(self.session.current(), first)
        self.assertEqual(self.session.query_ontology(subject="<urn:integration:clause>")["triples"], [])
        rejections = [e["data"] for e in self.session.audit()["entries"]
                      if e["kind"] == "ontology_admission" and e["data"].get("status") == "rejected"]
        self.assertFalse(rejections[-1]["error"]["validation_report"]["conforms"])

    def test_profile_survives_queries_and_ordinary_advances(self):
        first = self.admit()
        self.session.ensure_queries([dict(id="unrelated", subject="plant", predicate="temperature")],
                                    evaluation_time=10)
        later = self.session.advance([], evaluation_time=11, checkpoint="later")
        self.assertEqual(later["world"]["ontology"]["profile"], first["world"]["ontology"]["profile"])
        self.assertEqual(len(self.session.query_ontology(subject="<urn:integration:item>",
            predicate="<urn:integration:property>")["triples"]), 1)
        self.assertEqual(self.session.query_ontology(context="urn:integration:other")["triples"], [])

    def test_satisfaction_is_derived_and_nonmatching_value_is_withheld(self):
        # MC-SPEC §3.3 / baseline r-c3-1: opEquals requires exact equality.
        # 0.5 registry maps the legacy predicate to this canonical IRI.
        self.admit(data=SATISFACTION_DATA)
        result = self.session.query_ontology(subject="<urn:integration:fact>",
            predicate="<https://maneuvercalculus.org/ontology/state/condition.satisfies>")
        self.assertEqual([(row["kind"], row["triple"][2]) for row in result["triples"]],
                         [("derived", "<urn:integration:matching>")])

    def test_order_reachability_is_downward_and_shared_ancestor_does_not_satisfy(self):
        cases=[
            ('dominates',SATISFACTION_DATA.replace('mc:opEquals','mc:opDominates')+
                'ex:held mc:assertedDominates ex:other .', {'matching','different'}),
            ('reverse',SATISFACTION_DATA.replace('mc:opEquals','mc:opDominates')+
                'ex:other mc:assertedDominates ex:held .', {'matching'}),
            ('subsumes',SATISFACTION_DATA.replace('mc:dominatesOrder','mc:subsumesOrder')
                .replace('mc:opEquals','mc:opSubsumes')+
                'ex:ancestor a mc:StateValue ; mc:assertedSubsumes ex:held, ex:other .', {'matching'})]
        for label,data,expected in cases:
            with self.subTest(operator=label),tempfile.TemporaryDirectory() as directory:
                session=WorldSession(directory,ScriptedExtractor({}))
                snapshot=session.admit_ontology(data,source_id=label,context='urn:integration:context',evaluation_time=10)
                result=session.query_ontology(subject='<urn:integration:fact>',
                    predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>')
                self.assertEqual({'<urn:integration:'+name+'>' for name in expected},
                    {row['triple'][2] for row in result['triples']})
                self.assertEqual(snapshot['world']['ontology'],History(session.path).replay(snapshot['snapshot_id'])['ontology'])

    def test_required_yields_preserves_analysis_scope_and_reused_patterns(self):
        data = (Path(__file__).parents[2] / "mc_ontology/examples/required-yields.ttl").read_text()
        data = data.replace("ex:required", "ex:yielded")
        request = {"operation": "required_yields", "record": "urn:required-yields:test:source",
                   "library_scope": "urn:required-yields:test:scope"}
        first = self.admit(data=data, requests=[request])
        query = self.session.query_ontology()
        analysis = query["contexts"][0]["analyses"][0]
        self.assertEqual(analysis["result"]["required_patterns"], ["urn:required-yields:test:yielded"])
        self.assertEqual(analysis["result"]["patterns"][0]["lost_continuations"], ["urn:required-yields:test:target"])
        self.assertEqual(analysis["request"], request)
        self.assertTrue(analysis["source_events"])
        self.assertEqual(History(self.session.path).replay(first["snapshot_id"])["ontology"],
                         first["world"]["ontology"])

    def test_default_reachability_assumption_is_queryable_and_replays(self):
        request = {"operation": "defender_reachability", "variable": "urn:integration:variable",
                   "value": "urn:integration:held"}
        data = SATISFACTION_DATA + 'ex:variable mc:admitsValue ex:held, ex:other .'
        first = self.admit(data=data, requests=[request])
        query = self.session.query_ontology()
        analysis = query["contexts"][0]["analyses"][0]
        self.assertEqual(analysis["request"], request)
        self.assertTrue(analysis["result"]["reachable"])
        self.assertEqual(analysis["result"]["basis"], "default-open-assumption")
        self.assertTrue(analysis["result"]["qualifications"])
        self.assertEqual(analysis["derived"], [])
        self.assertEqual(History(self.session.path).replay(first["snapshot_id"])["ontology"],
                         first["world"]["ontology"])

    def test_unresolved_concurrent_state_preserves_source_and_withholds_verdict(self):
        data = SATISFACTION_DATA + '''
          <urn:integration:key2> a <https://maneuvercalculus.org/ontology/core#OrderKey> ;
            <https://maneuvercalculus.org/ontology/core#hasProvenanceKind>
              <https://maneuvercalculus.org/ontology/core#Asserted> .
          <urn:integration:fact2> a <https://maneuvercalculus.org/ontology/core#ConditionState> ;
            <https://maneuvercalculus.org/ontology/core#onEntity> <urn:integration:entity> ;
            <https://maneuvercalculus.org/ontology/core#onVariable> <urn:integration:variable> ;
            <https://maneuvercalculus.org/ontology/core#atValue> <urn:integration:other> ;
            <https://maneuvercalculus.org/ontology/core#orderKey> <urn:integration:key2> ;
            <https://maneuvercalculus.org/ontology/core#hasProvenanceKind>
              <https://maneuvercalculus.org/ontology/core#Asserted> .'''
        self.admit(data=data)
        query = self.session.query_ontology(predicate="<https://maneuvercalculus.org/ontology/state/condition.satisfies>")
        self.assertEqual(query["triples"], [])
        self.assertEqual(query["status"], "qualified-source-graph")
        self.assertEqual(len(query["contexts"][0]["qualifications"]), 2)
        self.assertTrue(self.session.query_ontology(subject="<urn:integration:fact>")["triples"])


if __name__ == "__main__":
    unittest.main()
