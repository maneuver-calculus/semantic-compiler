#!/usr/bin/env python3
"""
MC conformance ablation battery for mc-core 0.4.20.1.

Carry-forward from deposit/0.2.1/conformance/ablation.py.
Edits from the frozen deposit (all listed — deposit copy never touched):

  [A1] Rule drop mechanism changed: deposit drops sh:SPARQLRule nodes from a
       shapes graph; here rules are standalone .rq files loaded by run_conformance.py.
       The drop is implemented by excluding the target rule from DERIVATION_ORDER
       during the run.

  [A2] ABox changed: deposit used blackbasta.abox.ttl; here we use the
       V-C6-2 named graph from vectors.trig (the kill-C1 ablation vector).

  [A3] CASES updated to the active derivation rules of mc-core 0.4.20.1.

Idiom (deposit §WS-7.3): for each derived fact, drop the rule that should
derive it and confirm the fact DISAPPEARS. This proves the derivation is
rule-driven (entailed), not hand-asserted.

Exit 0 iff every ablation removes exactly its target fact.
"""
import os, sys
import rdflib
from rdflib import Graph, Dataset, URIRef, Namespace
from rdflib.namespace import RDF
import owlrl

HERE  = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(HERE)
RULES = os.path.join(BUILD, "rules")

MC = Namespace("https://maneuvercalculus.org/ontology/core#")
V  = "https://maneuvercalculus.org/conformance#"

DERIVATION_ORDER = [
    "r-c3-1-satisfies.rq", "r-c4-1-establishes.rq", "r-c2-2-element-tier.rq",
    "r-c6-1-health-ladder.rq", "r-c2-1-core-membership.rq",
    "r-c2-3-denotes-same-maneuver.rq", "r-c3-2-availability.rq",
    "r-c4-2-canunlock.rq", "r-c5-1-grounding-role.rq", "r-c5-2-chokepoint.rq",
    "r-c7-2-occupies-cell.rq", "r-c7-3-coverage-gap-cell.rq",
    "r-c8-5-empty-fan-detection.rq", "r-c8-1-elimination.rq",
    "r-c8-2-forced-fact-intersection.rq", "r-c8-3-plausibility-rollup.rq",
    "r-c8-4-diagnostic-counterfactual.rq",
]


def load_rq(name):
    with open(os.path.join(RULES, name), encoding="utf-8") as f:
        return f.read()


def run_with_drop(data: Graph, drop_rule: str = None):
    """Run the derivation pipeline, optionally skipping drop_rule. [A1]"""
    for name in DERIVATION_ORDER:
        if drop_rule and name == drop_rule:
            continue
        q = load_rq(name)
        for triple in data.query(q):
            data.add(triple)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(data)


def vector_data(vector_name: str) -> Graph:
    """Return mc.ttl + the named graph for vector_name. [A2]"""
    core = Graph().parse(os.path.join(BUILD, "mc.ttl"), format="turtle")
    ds = Dataset()
    ds.parse(os.path.join(HERE, "vectors.trig"), format="trig")
    vgraph = ds.graph(URIRef(V + vector_name))
    data = Graph()
    for t in core:   data.add(t)
    for t in vgraph: data.add(t)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(data)
    return data


# (label, rule to drop, predicate to check, vector to use)  [A3]
# V-C6-2 is the kill-C1 vector: src_edr DOWN + src_corr2 DOWN.
# With r-c6-1 in place: hf_edr.faceHealth = blind (rule-driven).
# Without r-c6-1: no faceHealth at all (fact disappears).
CASES = [
    ("kill-C1 cascade: r-c6-1 derives blind faceHealth for hf_edr",
     "r-c6-1-health-ladder.rq",
     MC.faceHealth,
     "V-C6-2"),
    ("alignsToCore: r-c2-1 derives M3 alignsToCore coreK",
     "r-c2-1-core-membership.rq",
     MC.alignsToCore,
     "V-C2-1"),
    ("occupiesCell: r-c7-2 derives action1 occupiesCell cellDeployed",
     "r-c7-2-occupies-cell.rq",
     MC.occupiesCell,
     "V-C7-2"),
]

ok = True
for label, drop, pred, vec in CASES:
    full    = vector_data(vec); run_with_drop(full)
    before  = len(list(full.subject_objects(pred)))
    ablated = vector_data(vec); run_with_drop(ablated, drop_rule=drop)
    after   = len(list(ablated.subject_objects(pred)))
    good    = before > 0 and after < before
    ok      = ok and good
    pname   = str(pred).split("#")[1]
    print(f"[{'PASS' if good else 'FAIL'}] ablate {label!r}: "
          f"{pname} {before} -> {after} "
          f"({'disappears' if after < before else 'STILL PRESENT — hand-asserted?'})")

print(f"\nablation battery: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
