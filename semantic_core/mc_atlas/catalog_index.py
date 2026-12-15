"""Compact Enterprise index derived from the same pin as project rosters."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from mc_corpus import catalog
from .inventory import active_collection

INDEX = Path(__file__).parent / "navigator" / "enterprise.json"


def roster(ids):
    return sha256("\n".join(sorted(ids)).encode()).hexdigest()


def derive(bundle):
    active = active_collection(bundle)
    matrix, = [v for v in active.values() if v["type"] == "x-mitre-matrix"]
    tactics = {active[key]["x_mitre_shortname"]: active[key]["name"]
               for key in matrix["tactic_refs"]}
    identities = {key: next(r["external_id"] for r in obj["external_references"]
                            if r["source_name"] == "mitre-attack")
                  for key, obj in active.items() if obj["type"] == "attack-pattern"}
    parents, procedures = {}, defaultdict(list)
    for obj in active.values():
        target = obj.get("target_ref")
        if target not in identities:
            continue
        source = obj.get("source_ref")
        if obj.get("relationship_type") == "subtechnique-of" and source in identities:
            parents[source] = identities[target]
        if (obj.get("relationship_type") == "uses"
                and active.get(source, {}).get("type") in catalog.PROCEDURE_TYPES):
            procedures[target].append(obj["id"])
    rows = {}
    for key, tid in sorted(identities.items(), key=lambda pair: active[pair[0]]["name"].casefold()):
        obj = active[key]
        phases = [p["phase_name"] for p in obj["kill_chain_phases"]
                  if p["kill_chain_name"] == "mitre-attack"]
        if (tid in rows or not phases or set(phases) - tactics.keys()
                or bool(obj.get("x_mitre_is_subtechnique")) != (key in parents)):
            raise ValueError(f"Invalid matrix membership for {tid}")
        rows[tid] = dict(name=obj["name"], stix=key, revision=obj["modified"], tactics=phases, parent=parents.get(key),
                         platforms=obj["x_mitre_platforms"], roster=roster(procedures[key]))
    return dict(release=catalog.RELEASE, digest=catalog.BUNDLE_SHA256, tactics=tactics, rows=rows)


def matrix(bundle=None):
    data = derive(bundle) if bundle else json.loads(INDEX.read_bytes())
    if data["digest"] != catalog.BUNDLE_SHA256 or data["release"] != catalog.RELEASE:
        raise ValueError("Stale Enterprise matrix index")
    return data
