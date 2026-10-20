#!/usr/bin/env python3
"""
MC conformance runner for mc-core 0.4.20.1 acceptance suite.

Carry-forward from deposit/0.2.1/conformance/run_conformance.py.
Edits from the frozen deposit (all listed — deposit copy never touched):

  [E1] Path re-pointing: ROOT variable replaced by BUILD = dirname(HERE),
       which is build/.  mc-policy.ttl load removed (no mc-policy in build/;
       vectors.trig and expected.json read from HERE = build/conformance/).
       shapes-generated.ttl load removed (not in build/conformance/scope).

  [E2] Rule shim added between owl-rl passes.  build/rules/*.rq files are
       classified as DERIVATION rules (CONSTRUCT mc: facts, fed back into data
       for chaining) or CHECK rules (CONSTRUCT sh:ValidationResult, accumulated
       in a report graph).  Execution order follows build/rules/INDEX.md STEP-2
       and build/rules/verify_integration.py RULE_ORDER (cited as precedent,
       commit: W5-o1b chain is r-c6-1→r-c2-1→r-c2-2→r-c5-1→r-c8-5→r-c8-1→r-c8-2).
       Full 23-rule order is the dependency graph closure of that chain.

  [E3] Combined conforms verdict: True iff (a) no sh:ValidationResult at
       sh:Violation severity in the CHECK-rule report graph AND (b) pyshacl
       SHACL-core validation returns True.  sh:Info results (V-C7-2 / V-C8-7
       advisory) do NOT affect the boolean — consistent with "conforms left
       unset" annotation for those vectors in expected.json.

Usage:  python3 run_conformance.py
Exit:   0 if all vectors pass, 1 otherwise.
"""
import json, os, sys
import rdflib
from rdflib import Graph, Dataset, URIRef, Namespace
from rdflib.namespace import SH
import owlrl
from pyshacl import validate

HERE  = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(HERE)                      # [E1] was ROOT = dirname(HERE) = deposit root
RULES = os.path.join(BUILD, "rules")

MC = "https://maneuvercalculus.org/ontology/core#"
V  = "https://maneuvercalculus.org/conformance#"

def expand(curie):
    if curie.startswith("mc:"): return URIRef(MC + curie.split(":", 1)[1])
    if curie.startswith("v:"):  return URIRef(V  + curie.split(":", 1)[1])
    return URIRef(curie)

# ---------------------------------------------------------------------------
# [E2] Rule classification and execution order
#
# DERIVATION rules: standalone PREFIX … CONSTRUCT { … } WHERE { … } queries
# that derive mc: facts.  Each result is added to the derived graph AND fed
# back into the working data graph for chaining (verify_integration.py:165
# precedent: "feed derivations back for chaining").
#
# CHECK rules: standalone CONSTRUCT queries whose output graph is
# sh:ValidationResult nodes (SHACL vocabulary only, no mc: mint).  Their
# output is collected in a separate report graph and added to data so that
# the combined graph is complete for subsequent checks.
#
# Execution order: dependency graph closure derived from INDEX.md STEP-2 and
# verify_integration.py RULE_ORDER.  Lower-layer rules run first so derived
# edges are available when higher-layer rules execute.
# ---------------------------------------------------------------------------

DERIVATION_ORDER = [
    # lower-layer input-end derivations (W5-o1b, now live)
    "r-c3-1-satisfies.rq",          # mc:satisfies — base for r-c2-1, r-c3-2
    "r-c4-1-establishes.rq",        # mc:establishes — base for r-c2-1, r-c4-2
    "r-c2-2-element-tier.rq",       # mc:elementTier — base for r-c5-1
    # health ladder (reads SourceStatusFact)
    "r-c6-1-health-ladder.rq",      # mc:faceHealth — base for r-c8-1, r-c8-4
    # core membership (reads r-c3-1 satisfies + r-c4-1 establishes)
    "r-c2-1-core-membership.rq",    # mc:alignsToCore — base for r-c8-1, r-c8-4
    # record identity (extensional, standalone)
    "r-c2-3-denotes-same-maneuver.rq",  # mc:denotesSameManeuverAs
    # canonical representative — reads the r-c2-3 mc:denotesSameManeuverAs grouping
    # edge; MUST precede r-c8-2, which normalizes each posited record through
    # COALESCE(mc:canonicalManeuver, self).  Position dictated by build/rules/INDEX.md
    # 0.4.20.2 dependency chain: r-c2-3 (INDEX row 339) -> r-c2-4 (row 340,
    # mc:canonicalManeuver) -> r-c8-2 (row 344, forced-fact intersection by canonical
    # identity).  Ruling: decision-log 2026-08-14 row 45 / rc12-tiebreak choice (a).
    "r-c2-4-canonical-maneuver.rq", # mc:canonicalManeuver — base for r-c8-2 normalization
    # availability (reads r-c3-1 satisfies)
    "r-c3-2-availability.rq",       # mc:isAvailableIn
    # enablement (reads r-c4-1 establishes)
    "r-c4-2-canunlock.rq",          # mc:canUnlock
    # grounding role (reads r-c2-2 elementTier)
    "r-c5-1-grounding-role.rq",     # mc:groundingRole — base for r-c8-1, r-c8-4
    # chokepoint label (reads r-c5-1 spanning)
    "r-c5-2-chokepoint.rq",         # mc:isChokepointGrounding
    # grid occupancy (standalone)
    "r-c7-2-occupies-cell.rq",      # mc:occupiesCell — base for r-c7-3, r-c7-1, r-fin-1, r-fin-4
    # coverage gap (reads r-c7-2 occupiesCell)
    "r-c7-3-coverage-gap-cell.rq",  # mc:coverageGapCell
    # fan status (standalone)
    "r-c8-5-empty-fan-detection.rq",  # mc:fanStatus
    # elimination (reads r-c6-1 faceHealth + r-c5-1 groundingRole + r-c2-1 alignsToCore)
    "r-c8-1-elimination.rq",        # mc:eliminates — verify_integration.py precedent
    # forced fact (reads r-c8-1 via survives/positsManeuver)
    "r-c8-2-forced-fact-intersection.rq",  # mc:forcedFact
    # plausibility (reads Explanation parsimony/observationConsistency)
    "r-c8-3-plausibility-rollup.rq",  # mc:plausibilityScore
    # diagnostic counterfactual (reads r-c6-1 + r-c5-1 + r-c2-1)
    "r-c8-4-diagnostic-counterfactual.rq",  # mc:eliminatesIfAbsent
]

CHECK_ORDER = [
    # Check rules emit sh:ValidationResult; Violation → conforms=False; Info → advisory
    "r-c7-1-profile-bounds-record.rq",       # sh:Violation (record⊆profile break)
    "r-c8-6-completeness-claim-should.rq",   # sh:Info (SHOULD-NOT-rely)
    "r-fin-1-collapse-semantic-match.rq",    # sh:Violation (declares-none over separable)
    "r-fin-2-projection-no-silent-drop.rq",  # sh:Violation (undeclared narrowing)
    "r-fin-3-projection-order-declared.rq",  # sh:Violation (undeclared reorder)
    "r-fin-4-states-separable.rq",           # sh:Info (design/config gap separable)
]


def load_rq(name):
    with open(os.path.join(RULES, name), encoding="utf-8") as f:
        return f.read()


def run_rules(data: Graph):
    """[E2] Execute DERIVATION rules (chaining) then CHECK rules.
    Returns (derived_graph, report_graph).
    Cite: verify_integration.py lines 161-166 (chaining idiom)."""
    derived = Graph()
    report  = Graph()

    # DERIVATION pass — each rule's output fed back into data for chaining
    for name in DERIVATION_ORDER:
        q = load_rq(name)
        res = data.query(q)
        for triple in res:
            derived.add(triple)
            data.add(triple)   # chaining: verify_integration.py:165

    # CHECK pass — reads data (now includes all derived facts)
    for name in CHECK_ORDER:
        q = load_rq(name)
        res = data.query(q)
        for triple in res:
            report.add(triple)
            data.add(triple)   # add so pyshacl sees the complete graph

    return derived, report


def compute_conforms(data: Graph, shapes: Graph, report: Graph) -> bool:
    """[E3] Combined conforms verdict.
    (a) Any sh:Violation in the CHECK report → False.
    (b) pyshacl SHACL-core result (advanced=True for SPARQLTarget shapes).
    Returns True iff BOTH pass."""
    # (a) CHECK rule violations
    for _r in report.subjects(rdflib.RDF.type, SH.ValidationResult):
        sev = report.value(_r, SH.resultSeverity)
        if sev == SH.Violation:
            return False

    # (b) pyshacl — fresh graph copy to avoid pyshacl's in-place mutation
    data_copy = Graph()
    for t in data:
        data_copy.add(t)
    shacl_conforms, _, _ = validate(
        data_copy, shacl_graph=shapes, advanced=True, inplace=False)
    return shacl_conforms


def main():
    # [E1] Load TBox only (no mc-policy; base = mc.ttl alone)
    core   = Graph().parse(os.path.join(BUILD, "mc.ttl"),         format="turtle")
    shapes = Graph().parse(os.path.join(BUILD, "shapes.shacl.ttl"), format="turtle")

    expected = json.load(open(os.path.join(HERE, "expected.json")))

    ds = Dataset()
    ds.parse(os.path.join(HERE, "vectors.trig"), format="trig")

    results = []
    for name in sorted(k for k in expected if not k.startswith("_")):
        gname  = URIRef(V + name)
        vgraph = ds.graph(gname)
        data   = Graph()
        for t in core:   data.add(t)   # [E1] base = mc.ttl only
        for t in vgraph: data.add(t)

        # pass 1: owl-rl (deposit pipeline step 1)
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(data)

        # rule shim [E2]: derivation + check
        derived, report = run_rules(data)

        # pass 2: owl-rl (deposit pipeline step 3)
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(data)

        # conforms [E3]
        conforms = compute_conforms(data, shapes, report)

        spec     = expected[name]
        problems = []

        if "conforms" in spec and conforms != spec["conforms"]:
            problems.append(f"conforms={conforms}, expected {spec['conforms']}")

        # derived/absent checks over the post-stack data graph
        # (data now includes all derived triples — deposit idiom)
        for pred, pairs in spec.get("derived", {}).items():
            for s, o in pairs:
                if (expand(s), URIRef(MC + pred), expand(o)) not in data:
                    problems.append(f"missing derived {pred}({s},{o})")

        for pred, pairs in spec.get("absent", {}).items():
            for s, o in pairs:
                if (expand(s), URIRef(MC + pred), expand(o)) in data:
                    problems.append(f"unexpected {pred}({s},{o}) was derived")

        ok = not problems
        results.append((name, ok, problems))
        status = "PASS" if ok else "FAIL"
        detail = "" if ok else "  -> " + "; ".join(problems)
        print(f"[{status}] {name}{detail}")

    npass = sum(1 for _, ok, _ in results if ok)
    print(f"\n{npass}/{len(results)} vectors passed.")
    sys.exit(0 if npass == len(results) else 1)


if __name__ == "__main__":
    main()
