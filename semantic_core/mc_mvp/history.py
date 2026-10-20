"""Canonical append-only input and derivation history, with immutable SQL rows."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from copy import deepcopy
from contextlib import contextmanager
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def interval(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("valid_time must be [start, end), with null for open end")
    start, end = value
    if type(start) is not int or (end is not None and (type(end) is not int or end <= start)):
        raise ValueError("invalid validity interval")


def validate_payload(kind, payload):
    if not isinstance(payload, dict):
        raise ValueError("event payload must be an object")
    required = {
        "context": ["versions", "rules", "reference_points", "completeness"],
        "record": ["id", "source", "custody", "raw_artifact", "parser", "assertions"],
        "proposal": ["id", "source_record", "model", "model_version", "prompt", "extraction_contract", "assertions"],
    }
    if kind not in required or any(k not in payload for k in required[kind]):
        raise ValueError("unknown event kind or missing required envelope fields")
    if kind == "context":
        versions = payload["versions"]
        for name in ("contract", "spec", "ontology", "library", "core", "mapping", "visibility", "policy"):
            if not isinstance(versions.get(name), str) or not versions[name]:
                raise ValueError("missing semantic version: " + name)
        return
    if "ontology" in payload:
        if kind != "record":
            raise ValueError("ontology data must be an immutable source record, not a proposal")
        ontology = payload["ontology"]
        if (not isinstance(ontology, dict) or not {"data", "format", "context"} <= set(ontology)
                or set(ontology) - {"data", "format", "context", "requests", "inputs"}):
            raise ValueError("ontology requires data, format, context, and optional requests/inputs")
        if not isinstance(ontology["data"], str):
            raise ValueError("ontology data must be text")
        if ontology["format"] not in ("turtle", "nt"):
            raise ValueError("ontology format must be turtle or nt")
        iri = ontology["context"]
        if (not isinstance(iri, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*:[^\s<>\"{}|^`\\]+", iri)):
            raise ValueError("ontology context must be an absolute IRI")
        if "inputs" in ontology:
            from mc_ontology.contracts import validate_inputs
            validate_inputs(ontology["inputs"])
        requests = ontology.get("requests", [])
        if not isinstance(requests, list):
            raise ValueError("ontology requests must be a list")
        fields = {"core_support": {"core", "population_scope"},
                  "required_yields": {"record", "library_scope"},
                  "defender_reachability": {"variable", "value"},
                  "grounding_assessment": {"groundings"}}
        for request in requests:
            if not isinstance(request, dict) or request.get("operation") not in fields:
                raise ValueError("unknown ontology analysis operation")
            expected = fields[request["operation"]]
            if set(request) != expected | {"operation"}:
                raise ValueError("ontology analysis binding fields do not match operation")
            for key in expected:
                values = request[key] if key == "groundings" else [request[key]]
                if not isinstance(values, list) or not values:
                    raise ValueError("ontology analysis list binding must be nonempty")
                for value in values:
                    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*:[^\s<>\"{}|^`\\]+", value):
                        raise ValueError("ontology analysis bindings must be absolute IRIs")
    if not payload["id"]:
        raise ValueError("empty envelope ID")
    for atom in payload["assertions"]:
        if any(k not in atom for k in ("id", "subject", "predicate", "value", "valid_time", "order", "provenance", "qualifiers")):
            raise ValueError("atomic assertion missing required fields")
        interval(atom["valid_time"])
        order = atom["order"]
        if not isinstance(order, dict) or not order.get("domain") or type(order.get("key")) is not int:
            raise ValueError("every atomic write requires a declared ordering domain/key")
        if atom["provenance"] not in ("asserted", "measured"):
            raise ValueError("input cannot assert derived provenance")
        if kind == "proposal" and atom["provenance"] != "asserted":
            raise ValueError("LLM extraction is an asserted proposal, never measured")
        if atom["provenance"] == "measured":
            test = atom.get("test", {})
            if any(k not in test for k in ("id", "date", "varied", "observed", "criterion", "population", "source_type")):
                raise ValueError("measured input requires a complete test receipt")


class History:
    """No mutable head pointer: event sequence and hash chain identify every prefix.

    In-memory use is available; an explicit SQLite path adds transactional storage.
    Stored inputs and snapshots have SQL UPDATE/DELETE guards. This is local
    integrity protection, not a signature or a defense against database owners.
    """

    def __init__(self, path=None):
        self.path = str(Path(path).absolute()) if path is not None else None
        self._events = []
        self._snapshots = {}
        if self.path:
            with self._connect() as db:
                db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL UNIQUE)")
                db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
                for table in ("events", "snapshots"):
                    for op in ("UPDATE", "DELETE"):
                        db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_{table}_{op} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT, 'append-only history'); END")
            self._load()

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    def _load(self):
        with self._connect() as db:
            events = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events ORDER BY seq")]
            snapshots = {k: json.loads(v) for k, v in db.execute("SELECT id,payload FROM snapshots")}
        self.verify(events)
        for key, value in snapshots.items():
            if digest(value) != key:
                raise ValueError("corrupt derived snapshot")
        self._events, self._snapshots = events, snapshots

    @property
    def events(self):
        return deepcopy(self._events)

    @staticmethod
    def verify(events):
        prev = "0" * 64
        seen = set()
        record_ids = set()
        last_time = None
        for seq, event in enumerate(events, 1):
            core = {k: event[k] for k in ("seq", "record_time", "kind", "payload", "previous")}
            if seq != event["seq"] or event["previous"] != prev or digest(core) != event["id"]:
                raise ValueError("invalid canonical history chain")
            if type(event["record_time"]) is not int or (last_time is not None and event["record_time"] < last_time):
                raise ValueError("record times must be explicit and nondecreasing")
            validate_payload(event["kind"], event["payload"])
            p = event["payload"]
            if event["kind"] == "proposal" and p["source_record"] not in record_ids:
                raise ValueError("proposal must reference a prior source record")
            if event["kind"] != "context":
                if p["id"] in seen:
                    raise ValueError("envelope ID is immutable")
                seen.add(p["id"])
                for atom in p["assertions"]:
                    if atom["id"] in seen:
                        raise ValueError("atomic ID is immutable")
                    seen.add(atom["id"])
                if event["kind"] == "record":
                    record_ids.add(p["id"])
            prev, last_time = event["id"], event["record_time"]
        return prev

    def append(self, kind, payload, *, record_time):
        # Canonical roundtrip makes all nested caller objects detached immediately.
        payload = json.loads(canonical(payload))
        if self.path:
            with self._connect() as db:
                db.execute("BEGIN IMMEDIATE")
                events = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events ORDER BY seq")]
                event = self._next(events, kind, payload, record_time)
                db.execute("INSERT INTO events VALUES (?,?)", (event["seq"], canonical(event)))
            self._load()
        else:
            event = self._next(self._events, kind, payload, record_time)
            self._events.append(event)
        return deepcopy(event)

    @classmethod
    def _next(cls, events, kind, payload, record_time):
        event = {"seq": len(events) + 1, "record_time": record_time, "kind": kind,
                 "payload": payload, "previous": events[-1]["id"] if events else "0" * 64}
        event["id"] = digest(event)
        cls.verify(events + [event])
        return event

    def save_snapshot(self, world):
        # Statistics are execution metadata, not a semantic derivation.
        body = deepcopy(world)
        body.pop("execution_stats", None)
        key = digest(body)
        if self.path:
            with self._connect() as db:
                db.execute("INSERT OR IGNORE INTO snapshots VALUES (?,?)", (key, canonical(body)))
        self._snapshots[key] = body
        return key

    def snapshot(self, key):
        return deepcopy(self._snapshots[key])

    def replay(self, key):
        from .engine import Compiler
        old = self.snapshot(key)
        result = Compiler().compile(self, evaluation_time=old["evaluation_time"], prefix=old["history_prefix"])
        body = deepcopy(result)
        body.pop("execution_stats", None)
        if body != old:
            raise AssertionError("historical replay differs from stored derivation")
        return result

    def export(self, path):
        Path(path).write_text(canonical({"format": "mc-history/1", "events": self.events}), encoding="utf-8")

    @classmethod
    def read(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format") != "mc-history/1":
            raise ValueError("unsupported history format")
        cls.verify(data["events"])
        obj = cls()
        obj._events = data["events"]
        return obj
