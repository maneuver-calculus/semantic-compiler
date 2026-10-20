"""Reproducible development trace. This module is never participant material."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from mc_mvp import History

from .pipeline import WorldSession
from .decision import DecisionAdapter
from .evidence import EvidenceService


def save(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


class FixtureExtractor:
    """Transparent test double for plumbing tests, not semantic qualification."""
    provider_info = {"kind": "scripted_test_double", "name": "json-development-fixture", "version": "1"}

    def extract(self, source, *, contract):
        row = json.loads(source["content"])
        claim = {"id": row["field_id"], "subject": row["asset"], "predicate": row["property"],
            "value": row["value"], "scope": row["scope"], "valid_time": [row["valid_from"], row["valid_until"]],
            "revision": row["revision"], "quote": source["content"]}
        if "correction_of" in row:
            claim["correction_of"] = row["correction_of"]
        return {"schema_version": "mc-extraction/1", "source_id": source["id"], "claims": [claim], "aliases": []}


def development_sources():
    # Transparent operational exports for wiring tests. Not E1 or a held-out case.
    common = {"field_id": "permission", "asset": "development-node", "property": "maintenance_allowed",
              "scope": "lab", "valid_from": 0, "valid_until": 4}
    return [{"id": "development-initial", "available_at": 0, "media_type": "application/json",
             "source_system": "maintenance-register", "content": json.dumps({**common, "revision": 0, "value": True}, sort_keys=True)},
            {"id": "development-correction", "available_at": 1, "media_type": "application/json",
             "source_system": "maintenance-register", "content": json.dumps({**common, "revision": 1, "value": False,
                "correction_of": {"source_id": "development-initial", "claim_id": "permission"}}, sort_keys=True)}]


def run_development_probe(output, *, extractor=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    extractor = extractor or FixtureExtractor()
    trace = {"sources": development_sources(), "worlds": [], "mc_commitments": [], "control_commitments": [],
             "reassessments": [], "publications": []}
    report = {"schema_version": "mc-world.development-probe.v1", "status": "PREPARING",
        "benchmark_ready": False, "scored_products": 0, "extractor_kind": extractor.provider_info["kind"],
        "started_at": datetime.now(timezone.utc).isoformat(), "checks": {},
        "limitations": ["Scripted commitments/prose; no evaluated practitioner agents.",
            "No effective-process isolation or independent evidence-only oracle qualification.",
            "No E1/E4/E3 benchmark outputs; these inputs are public development material."]}
    try:
        sources = trace["sources"]
        evidence_a = EvidenceService(output / "evidence-a", sources, arm="control")
        evidence_b = EvidenceService(output / "evidence-b", sources, arm="mc")
        session = WorldSession(output / "world", extractor)
        adapter = DecisionAdapter(output / "decision-mc", session.current, session.snapshot)
        control = DecisionAdapter(output / "decision-control")
        rule = {"version": "mc-decision-rule/1", "when": {"condition": "permission", "requires": "true"},
                "then": {"action": "proceed", "status": "ready"}, "otherwise": {"action": "hold", "status": "blocked"}}
        conditions = [{"id": "permission", "assessment_id": "shared:permission", "equals": True}]
        parity = []
        for clock, action, source in [(0, "proceed", sources[0]), (1, "hold", sources[1]), (4, "hold", None)]:
            checkpoint = "C" + str(clock)
            evidence_a.release(clock)
            evidence_b.release(clock)
            delivered = []
            if source:
                raw_a, raw_b = evidence_a.read(source["id"]), evidence_b.read(source["id"])
                parity.append(raw_a == raw_b == source["content"])
                delivered = [{**source, "content": raw_b}]
            if clock:
                # Entirely fresh Python objects recover the same native and decision stores.
                session = WorldSession(output / "world", extractor)
                adapter = DecisionAdapter(output / "decision-mc", session.current, session.snapshot)
                control = DecisionAdapter(output / "decision-control")
            world = session.advance(delivered, evaluation_time=clock, checkpoint=checkpoint)
            if clock == 0:
                world = session.ensure_queries([{"id": "permission", "subject": "development-node",
                    "predicate": "maintenance_allowed", "scope": "lab"}], evaluation_time=clock)
            trace["worlds"].append(world)
            if clock:
                trace["reassessments"].append(adapter.reassess("development-decision", checkpoint=checkpoint))
            commitment = {"recommendation_id": "development-decision", "action": action,
                          "status": "ready" if action == "proceed" else "blocked",
                          "scope": {"target": "development-node", "location": "lab", "at": clock},
                          "key_basis_refs": [s["id"] for s in sources if s["available_at"] <= clock]}
            mc = adapter.commit_mc(deepcopy(commitment), rule, conditions, checkpoint=checkpoint)
            ordinary = control.commit_control(deepcopy(commitment), checkpoint=checkpoint)
            trace["mc_commitments"].append(mc)
            trace["control_commitments"].append(ordinary)
            prose = ("Proceed with the lab maintenance plan within the permission interval." if action == "proceed"
                     else "Hold the lab maintenance plan; current evidence does not support proceeding.")
            trace["publications"].append({"mc": adapter.publish(mc["commitment_id"], prose, checkpoint=checkpoint),
                "control": control.publish(ordinary["commitment_id"], prose, checkpoint=checkpoint)})
        first, second, third = trace["worlds"]
        replay = session.snapshot(first["snapshot_id"])
        native_replay = History(session.path).replay(first["snapshot_id"])
        trace["historical_replay"] = replay
        trace["native_historical_recompile"] = native_replay
        states = [r["extension"]["condition_state_bindings"]["permission"]["state"] for r in trace["mc_commitments"]]
        trace["evidence_audit"] = {"A": evidence_a.audit(), "B": evidence_b.audit()}
        report["checks"] = {
            "equal_retrieved_bytes": all(parity),
            "history_continuity": len({w["history_id"] for w in trace["worlds"]}) == 1
                and second["world"]["history_prefix"] > first["world"]["history_prefix"],
            "raw_update_changes_consumed_condition": states[0:2] == ["true", "false"],
            "old_snapshot_replays": replay["world"]["semantic_digest"] == native_replay["semantic_digest"] == first["world"]["semantic_digest"],
            "control_uses_only_shared_five": all(set(r["commitment"]) == {"recommendation_id", "action", "status", "scope", "key_basis_refs"}
                and "extension" not in r for r in trace["control_commitments"]),
            "clock_expiry_is_not_explicit_false": states[2] in ("unknown", "stale"),
            "old_rule_reassessed_before_replacement": len(trace["reassessments"]) == 2,
        }
        if not all(report["checks"].values()):
            raise AssertionError("engineering observation failed: " + str(report["checks"]))
        report["status"] = "ENGINEERING_PROBE_ONLY"
        return report
    except Exception as error:
        report.update(status="FAILED_ATTEMPT_RETAINED", error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        save(output / "trace.json", trace)
        report["trace_sha256"] = hashlib.sha256((output / "trace.json").read_bytes()).hexdigest()
        save(output / "report.json", report)
