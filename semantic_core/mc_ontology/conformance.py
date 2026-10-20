"""Run preserved source vectors through the actual ontology stage executor.

This is a source-vector check, not proof of full MC-SPEC implementation. Pending
historical expectations and vectors without active assertions remain visible and
separate. Frozen fixture and expected-result files are never changed.
"""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

from rdflib import Dataset, Graph, URIRef
from pyshacl import validate

from .package import BASE, SOURCES, package, rows, sha
from .runtime import evaluate_graph


VECTOR_BASE = "https://maneuvercalculus.org/conformance#"


def _expand(value):
    if value.startswith("mc:"):
        return URIRef(BASE + value[3:])
    if value.startswith("v:"):
        return URIRef(VECTOR_BASE + value[2:])
    return URIRef(value)


def compare_expectations(expected, observed, migrate_node):
    """Evaluate the frozen runner's contract without promoting its annotations."""
    asserted = {tuple(row) for row in observed["asserted"]}
    derived = {tuple(row) for row in observed["derived"]}
    present = asserted | derived

    def edge_checks(spec, prefix=""):
        checks = []
        for kind in ("derived", "absent"):
            for predicate, pairs in spec.get(prefix + kind, {}).items():
                for subject, obj in pairs:
                    triple = tuple(migrate_node(node).n3() for node in (
                        _expand(subject), URIRef(BASE + predicate), _expand(obj)))
                    found = triple in present
                    checks.append({"kind": kind, "triple": list(triple),
                                   "present": found, "passed": found == (kind == "derived"),
                                   "fixture_asserted": triple in asserted,
                                   "runtime_derived": triple in derived})
        return checks

    active = edge_checks(expected)
    if "conforms" in expected:
        conforms = observed["validation"]["conforms"]
        active.insert(0, {"kind": "conforms", "expected": expected["conforms"],
                          "observed": conforms, "passed": conforms == expected["conforms"]})
    pending = edge_checks(expected.get("_meta", {}), "pending_")
    return {"active_passed": all(check["passed"] for check in active),
            "has_active_assertions": bool(active), "active_checks": active,
            "pending_passed": all(check["passed"] for check in pending) if pending else None,
            "pending_checks": pending}


def _file_hash(path):
    return {"path": str(path.relative_to(SOURCES)), "sha256": sha(path.read_bytes())}


def run_baseline_vectors():
    pkg = package()
    directory = SOURCES / "baseline/conformance"
    expected = json.loads((directory / "expected.json").read_text())
    dataset = Dataset().parse(directory / "vectors.trig", format="trig")
    results = []
    for name in sorted(key for key in expected if not key.startswith("_")):
        started = perf_counter()
        authored = pkg.migrate(dataset.graph(URIRef(VECTOR_BASE + name)))
        entry = {"name": name, "source_graph": VECTOR_BASE + name,
                 "input_triples": len(authored), "source_expectation": expected[name]}
        try:
            # Preserved vectors intentionally author some derived inputs to
            # isolate rules. The production record admission gate is not bypassed
            # for ordinary use; this lower-level executor is the fixture boundary.
            observed = evaluate_graph(authored, source_ids=["preserved-vector:" + name],
                                      context=VECTOR_BASE + name, validate_input=False)
            entry.update(compare_expectations(expected[name], observed, pkg.migrate_node))
            entry["observed"] = observed
        except Exception as exc:
            entry.update(active_passed=False, error={"type": type(exc).__name__, "message": str(exc)})
        entry["elapsed_seconds"] = round(perf_counter() - started, 6)
        results.append(entry)
        print(name + ": " + ("PASS" if entry["active_passed"] else "FAIL"), flush=True)
    active_checks = [check for result in results for check in result.get("active_checks", [])]
    pending_checks = [check for result in results for check in result.get("pending_checks", [])]
    return {"inputs": [_file_hash(directory / filename) for filename in ("vectors.trig", "expected.json")],
            "vectors": results,
            "summary": {"vectors": len(results), "active_passed": sum(r["active_passed"] for r in results),
                        "vectors_without_active_assertions": [r["name"] for r in results
                                                              if r.get("has_active_assertions") is False],
                        "active_assertions": len(active_checks),
                        "active_assertions_passed": sum(c["passed"] for c in active_checks),
                        "pending_assertions": len(pending_checks),
                        "pending_assertions_passed": sum(c["passed"] for c in pending_checks)}}


def run_alpha2_fixtures():
    """Exercise original alpha.2 SHACL independently of the baseline overlay."""
    root = SOURCES / "alpha2"
    core_path = root / "generated/rdf/mc-core-0.5.0-alpha.2.ttl"
    shape_path = root / "generated/shacl/shapes-0.5.0-alpha.2.ttl"
    shapes = Graph().parse(shape_path, format="turtle")
    results = []
    for name in ("generalized-positive.ttl", "generalized-negative.ttl",
                 "legacy-unary.ttl", "legacy-promoted.ttl", "capability-extension-positive.ttl"):
        started = perf_counter()
        fixture = root / "tests/fixtures" / name
        graph = Graph().parse(core_path, format="turtle")
        inputs = [core_path, shape_path, fixture]
        if name == "capability-extension-positive.ttl":
            extension = root / "generated/extensions/capability-operational.ttl"
            graph.parse(extension, format="turtle")
            inputs.append(extension)
        graph.parse(fixture, format="turtle")
        expected = name != "generalized-negative.ttl"
        entry = {"name": name, "expected_conforms": expected,
                 "expectation_basis": ("runner compatibility probe; source migration example"
                                       if name.startswith("legacy-") else "source fixture positive/negative designation"),
                 "inputs": [_file_hash(path) for path in inputs],
                 "engine": "pyshacl", "inference": "owlrl", "advanced": True}
        try:
            conforms, report, report_text = validate(graph, shacl_graph=shapes,
                                                   inference="owlrl", advanced=True,
                                                   inplace=False)
            entry.update(conforms=bool(conforms), passed=bool(conforms) == expected,
                         report_text=report_text, report_triples=rows(report))
        except Exception as exc:
            entry.update(passed=False, error={"type": type(exc).__name__, "message": str(exc)})
        entry["elapsed_seconds"] = round(perf_counter() - started, 6)
        results.append(entry)
        print(name + ": " + ("PASS" if entry["passed"] else "FAIL"), flush=True)
    return {"fixtures": results, "summary": {"fixtures": len(results),
                                             "passed": sum(r["passed"] for r in results)}}


def run():
    started = perf_counter()
    implementation = Path(__file__).parent
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "profile": package().profile, "python": platform.python_version(),
              "dependencies": {name: version(name) for name in ("rdflib", "owlrl", "pyshacl")},
              "command": [sys.executable, "-m", "mc_ontology.conformance", *sys.argv[1:]],
              "implementation_sha256": {path.name: sha(path.read_bytes())
                                          for path in sorted(implementation.glob('*.py'))},
              "limitations": [
                  "Preserved source vectors do not establish full MC-SPEC coverage.",
                  "Pending expectations are exercised separately and remain historical annotations.",
                  "Vectors with no active assertions are identified; a vacuous pass is not behavioral coverage.",
                  "The frozen CURIE-pair expected schema omits literal-valued and some advisory obligations.",
                  "Fixture-authored derived edges are admitted only through evaluate_graph for source-rule isolation.",
                  "Alpha.2 fixture checks use source SHACL with OWL-RL, without source SPARQL derivation rules.",
                  "Legacy alpha.2 migration fixtures are additionally probed for conformance; their positive expectation is a runner assumption.",
              ]}
    report["baseline"] = run_baseline_vectors()
    report["alpha2"] = run_alpha2_fixtures()
    report["passed"] = (report["baseline"]["summary"]["active_passed"] == report["baseline"]["summary"]["vectors"]
                        and report["alpha2"]["summary"]["passed"] == report["alpha2"]["summary"]["fixtures"])
    report["elapsed_seconds"] = round(perf_counter() - started, 6)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh JSON report path; existing evidence is never overwritten")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error("output already exists; choose a fresh report path")
    report = run()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(json.dumps({"output": str(args.output), "passed": report["passed"],
                      "baseline": report["baseline"]["summary"], "alpha2": report["alpha2"]["summary"]}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
