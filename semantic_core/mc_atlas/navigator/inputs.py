"""Application facts. Resolve only declared relationships, preserving input records."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

from ..assemble import require

SCHEMA = "mc-implementation-evidence/1"
KINDS = ("implementations", "observables", "telemetry", "rules", "gaps",
         "validations", "chains", "groundings")


def _strings(row, field):
    items = row.get(field, [])
    require(isinstance(items, list) and all(isinstance(i, str) and i.strip() for i in items),
            f"Expected a list of identifiers for {field}")
    return items


def load(inputs, catalog, demo=False):
    tables = {kind: {} for kind in KINDS}
    origins = defaultdict(list)
    for item in inputs:
        if isinstance(item, dict):
            data = item
            raw = json.dumps(data, sort_keys=True).encode()
            name = data.get("source", "Python")
        else:
            raw = Path(item).read_bytes()
            data = json.loads(raw)
            name = Path(item).name
        require(data["schema"] == SCHEMA and data.get("synthetic", False) is demo,
                "Unexpected evidence schema or mode")
        require(not set(data).difference(KINDS, {"schema", "source", "synthetic"}),
                "Unrecognized evidence collection")
        source = f"{name} · {sha256(raw).hexdigest()}"
        for kind, table in tables.items():
            require(isinstance(data.get(kind, []), list), f"Expected a list of {kind}")
            for record in data.get(kind, []):
                require(isinstance(record, dict), f"Expected a {kind} object")
                require(not {"scope", "platform", "environments"}.intersection(record),
                        "Use platforms and environment on individual records")
                key = record["grounding" if kind == "groundings" else "id"]
                require(isinstance(key, str) and key.strip(), "Empty record identity")
                require(table.setdefault(key, record) == record, f"Conflicting {kind} record {key}")
                if source not in origins[kind, key]:
                    origins[kind, key].append(source)
    return _relate(tables, catalog, origins)


def _relate(t, catalog, origins):
    impl = t["implementations"]
    maneuvers = defaultdict(set)
    by_observable = defaultdict(set)
    by_rule = defaultdict(set)
    platforms = {p for r in catalog["rows"].values() for p in r["platforms"]}
    environments = set()
    for kind, table in t.items():
        for key, row in table.items():
            require(set(_strings(row, "platforms")) <= platforms, f"Unknown platform on {key}")
            if "environment" in row:
                require(isinstance(row["environment"], str) and row["environment"].strip(),
                        "Invalid environment")
                environments.add(row["environment"])
            if kind == "implementations":
                require(row["technique"] in catalog["rows"], f"Unknown technique on {key}")
                require(set(row.get("platforms", [])) <= set(catalog["rows"][row["technique"]]["platforms"]),
                        f"Platform outside the catalog scope of {key}")
                if "maneuver" in row:
                    require(isinstance(row["maneuver"], str) and row["maneuver"], "Invalid maneuver")
                    maneuvers[row["maneuver"]].add(key)

    def canonical(key):
        seen = set()
        while "equivalent_to" in impl[key]:
            other = impl[key]["equivalent_to"]
            require(other in impl and other not in seen, f"Unknown or circular equivalence on {key}")
            require(impl[key].get("maneuver") == impl[other].get("maneuver"),
                    "Equivalence cannot cross distinct maneuvers")
            seen.add(key)
            key = other
        return key

    links = {key: defaultdict(list) for key in impl}

    def targets(row):
        ids = set(_strings(row, "implementations"))
        require(ids <= impl.keys(), f"Unknown implementation on {row['id']}")
        return ids

    def attach(kind, key, ids):
        for identity in sorted(ids):
            require(identity in impl, f"Unknown implementation on {key}")
            links[identity][kind].append(key)

    for key, row in t["observables"].items():
        ids = targets(row)
        for m in _strings(row, "spans"):
            require(m in maneuvers, f"Unknown maneuver {m}")
            ids.update(maneuvers[m])
        by_observable[key] = ids
        attach("observables", key, ids)
    for key, row in t["rules"].items():
        ids = targets(row)
        obs = _strings(row, "observables")
        require(set(obs) <= t["observables"].keys(), f"Unknown observable on {key}")
        for m in _strings(row, "spans"):
            require(any(m in t["observables"][o].get("spans", []) for o in obs),
                    f"Rule {key} lacks spanning support for {m}")
            ids.update(maneuvers[m])
        require(ids, f"No declared reach on {key}")
        if "robustness" in row:
            require(type(row["robustness"]) is int and 1 <= row["robustness"] <= 5,
                    "Use an explicit 1–5 assessment")
        if "tested" in row:
            require(type(row["tested"]) is bool, "Expected boolean tested")
        by_rule[key] = ids
        attach("rules", key, ids)
    for key, row in t["telemetry"].items():
        require(row["status"] in ("available", "unavailable", "unknown"), "Invalid telemetry")
        if "observable" in row:
            require(row["observable"] in by_observable, "Unknown observable")
            ids = by_observable[row["observable"]]
            if "implementation" in row:
                require(row["implementation"] in ids, "Unrelated telemetry target")
                ids = {row["implementation"]}
        else:
            ids = {row["implementation"]}
        attach("telemetry", key, ids)
    for key, row in t["gaps"].items():
        require(row["kind"] in ("rule", "telemetry") and row["basis"], "Expected gap basis")
        attach("gaps", key, [row["implementation"]])
    for key, row in t["validations"].items():
        require(row["result"] and row["implementation"] in by_rule.get(row["rule"], ()),
                "Validation requires an explicit implementation and related rule")
        attach("validations", key, [row["implementation"]])
    for key, row in t["chains"].items():
        steps = _strings(row, "steps")
        require(len(steps) >= 2 and set(steps) <= maneuvers.keys(), "Invalid chain steps")
        attach("chains", key, set().union(*(maneuvers[m] for m in steps)))
    # Keep the ontology producer's envelope intact. A joint grounding never
    # becomes separate spanning predicates or a tested detection here.
    for key, row in t["groundings"].items():
        obs = _strings(row, "observables")
        require(obs and "role" in row, "Expected an MC grounding result")
        ids = set(maneuvers.get(row.get("core"), ()))
        for o in obs:
            ids.update(by_observable.get(o, ()))
        attach("groundings", key, ids)
    return dict(records=t, links=links, identities={key: canonical(key) for key in impl},
                environments=sorted(environments),
                sources={kind: {key: origins[kind, key] for key in table}
                         for kind, table in t.items()})
