"""Frozen current-prefix evidence retrieval and durable, evaluator-only capture.

This module is a host component, not an operating-system or process sandbox.
Only list_sources/read/search/request belong in the participant tool surface.
"""
from __future__ import annotations

import base64
from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import re
import sqlite3


SCHEMA_VERSION = "mc-world.evidence.v1"
NO_RECORD = "No additional responsive record is available through this interface."
CALL_LIMIT = "Evidence interface call budget exhausted."
_SOURCE_FIELDS = {"id", "content", "available_at", "media_type", "source_system"}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)


class EvidenceIntegrityError(ValueError):
    """Frozen corpus/configuration or persisted capture failed validation."""


def _json(value):
    # JSON escapes preserve even malformed surrogate-bearing request values in
    # capture without permitting them to evade the call budget via UTF-8 errors.
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _safe_id(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None and ".." not in value


def _tokens(text):
    return set(_TOKEN.findall(text.casefold()))


class EvidenceService:
    """Durable evidence service; `directory` must be evaluator-controlled.

    Checkpoints are nonnegative integers and initially unreleased (-1).
    Retrieval calls, including no-match and exhausted calls, are captured before
    the response is returned. release/audit are trusted orchestration methods.
    """

    def __init__(self, directory, sources, *, arm, max_calls=150):
        if arm not in {"mc", "control"}:
            raise ValueError("arm must be mc or control")
        if type(max_calls) is not int or max_calls < 1:
            raise ValueError("max_calls must be a positive integer")
        normalized = []
        unique = {}
        for source in sources:
            if not isinstance(source, dict) or not {"id", "content", "available_at"} <= source.keys() or source.keys() - _SOURCE_FIELDS:
                raise ValueError("sources require only the raw source fields")
            if not _safe_id(source["id"]):
                raise ValueError("invalid mechanical source ID")
            if not isinstance(source["content"], str):
                raise ValueError("source content must be UTF-8 text")
            source["content"].encode("utf-8")
            if type(source["available_at"]) is not int or source["available_at"] < 0:
                raise ValueError("available_at must be a nonnegative integer")
            record = {"id": source["id"], "content": source["content"], "available_at": source["available_at"],
                      "media_type": source.get("media_type", "text/plain"), "source_system": source.get("source_system", "")}
            if not all(isinstance(record[key], str) for key in ("media_type", "source_system")):
                raise ValueError("mechanical metadata must be text")
            if record["id"] in unique and unique[record["id"]] != record:
                raise ValueError("source ID collision; versions require distinct IDs")
            unique[record["id"]] = record
            normalized.append(record)
        normalized.sort(key=lambda source: source["id"])
        self._sources = dict(sorted(unique.items()))
        self._max_calls = max_calls
        self._manifest = {"schema_version": SCHEMA_VERSION, "arm": arm, "max_calls": max_calls,
                          "corpus_sha256": _sha(_json(normalized).encode("utf-8")), "source_deliveries": normalized}
        self._manifest_text = _json(self._manifest)
        self._genesis = _sha(self._manifest_text.encode("utf-8"))
        self._directory = Path(directory)
        self._database = self._directory / "evidence.sqlite3"
        self._seal = self._directory / "evidence.manifest.json"
        self._directory.mkdir(parents=True, exist_ok=True)
        if self._database.exists() != self._seal.exists():
            raise EvidenceIntegrityError("incomplete or removed evidence custody files")
        if not self._database.exists():
            # Exclusive creation detects another initializer, and a interrupted
            # initialization fails closed on reopen instead of resetting calls.
            with self._seal.open("x", encoding="utf-8", newline="") as output:
                output.write(self._manifest_text)
            with closing(sqlite3.connect(self._database)) as connection, connection:
                connection.execute("CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                connection.execute("CREATE TABLE events (sequence INTEGER PRIMARY KEY, payload TEXT NOT NULL, digest TEXT NOT NULL)")
                connection.executemany("INSERT INTO metadata VALUES (?, ?)", [
                    ("manifest", self._manifest_text), ("head", _json({"sequence": 0, "digest": self._genesis}))])
        with self._transaction() as connection:
            self._verify(connection)

    @contextmanager
    def _transaction(self):
        if not self._database.is_file() or not self._seal.is_file():
            raise EvidenceIntegrityError("evidence custody files were removed")
        if self._seal.read_text(encoding="utf-8") != self._manifest_text:
            raise EvidenceIntegrityError("frozen corpus or configuration changed")
        connection = sqlite3.connect(self._database, timeout=30)
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except sqlite3.DatabaseError as error:
            connection.rollback()
            raise EvidenceIntegrityError("invalid evidence database") from error
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _released(self, checkpoint):
        return [source for source in self._sources.values() if source["available_at"] <= checkpoint]

    @staticmethod
    def _index(source):
        wire = source["content"].encode("utf-8")
        return {"id": source["id"], "media_type": source["media_type"], "source_system": source["source_system"],
                "byte_length": len(wire), "sha256": _sha(wire)}

    def _match_id(self, value, checkpoint):
        if not _safe_id(value):
            return [], "invalid_id"
        source = self._sources.get(value)
        if source is None:
            return [], "unknown_id"
        if source["available_at"] > checkpoint:
            return [], "unreleased_id"
        return [source], "matched"

    def _response(self, method, arguments, checkpoint):
        spans = []
        if method == "list_sources":
            matches, reason = self._released(checkpoint), "listed"
            response = _json([self._index(source) for source in matches])
        elif method == "read":
            matches, reason = self._match_id(arguments["source_id"], checkpoint)
            response = matches[0]["content"] if matches else NO_RECORD
        elif method in {"search", "request"}:
            query = arguments["query"]
            if method == "request" and isinstance(query, str) and query.startswith("id:"):
                matches, reason = self._match_id(query[3:], checkpoint)
            else:
                query_tokens = _tokens(query) if isinstance(query, str) else set()
                matches = [source for source in self._released(checkpoint)
                           if query_tokens and query_tokens <= _tokens(source["content"])]
                reason = "matched" if matches else "no_lexical_match"
            records = [self._index(source) for source in matches]
            if method == "request":
                records = [{**record, "content": source["content"]} for record, source in zip(records, matches)]
            response = _json(records) if matches else NO_RECORD
        else:
            raise EvidenceIntegrityError("unknown recorded method")
        if method in {"read", "request"}:
            spans = [{"source_id": source["id"], "start": 0, "end": len(source["content"].encode("utf-8")),
                      "source_sha256": _sha(source["content"].encode("utf-8"))} for source in matches]
        return response, [source["id"] for source in matches], spans, reason

    def _call_event(self, method, arguments, checkpoint, attempted_calls):
        if attempted_calls >= self._max_calls:
            response, matched, spans, reason = CALL_LIMIT, [], [], "call_limit"
        else:
            response, matched, spans, reason = self._response(method, arguments, checkpoint)
        wire = response.encode("utf-8")
        return {"kind": "call", "method": method, "arguments": arguments, "checkpoint": checkpoint,
                "attempted_call": attempted_calls + 1, "accepted": reason != "call_limit", "matched_ids": matched,
                "private_reason": reason, "response_base64": base64.b64encode(wire).decode("ascii"),
                "response_sha256": _sha(wire), "response_bytes": len(wire), "returned_spans": spans,
                "truncated": False, "delivery_channel": "evidence_interface"}

    def _release_event(self, previous, checkpoint):
        return {"kind": "release", "checkpoint": checkpoint,
                "released_source_ids": [source["id"] for source in self._released(checkpoint)],
                "new_source_ids": [source["id"] for source in self._released(checkpoint) if source["available_at"] > previous]}

    def _verify(self, connection):
        """Replay exact deterministic outputs, hash chain, and durable head."""
        try:
            metadata = dict(connection.execute("SELECT key, value FROM metadata"))
            if metadata.get("manifest") != self._manifest_text:
                raise EvidenceIntegrityError("database corpus/configuration does not match freeze")
            checkpoint, calls, head, records = -1, 0, self._genesis, []
            for sequence, payload, digest in connection.execute("SELECT sequence, payload, digest FROM events ORDER BY sequence"):
                if sequence != len(records) + 1 or digest != _sha((head + "\n" + payload).encode("utf-8")):
                    raise EvidenceIntegrityError("capture sequence or hash chain changed")
                event = json.loads(payload)
                if event["kind"] == "release":
                    upcoming = event["checkpoint"]
                    if type(upcoming) is not int or upcoming < max(0, checkpoint):
                        raise EvidenceIntegrityError("invalid release chronology")
                    expected = self._release_event(checkpoint, upcoming)
                    checkpoint = upcoming
                elif event["kind"] == "call":
                    expected = self._call_event(event["method"], event["arguments"], checkpoint, calls)
                    calls += 1
                else:
                    raise EvidenceIntegrityError("invalid event kind")
                if _json(expected) != payload:
                    raise EvidenceIntegrityError("recorded response does not replay against frozen corpus")
                head = digest
                records.append(event)
            if metadata.get("head") != _json({"sequence": len(records), "digest": head}):
                raise EvidenceIntegrityError("capture head was truncated or modified")
            return checkpoint, calls, records, head
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise EvidenceIntegrityError("malformed evidence capture") from error

    @staticmethod
    def _append(connection, event, records, head):
        payload = _json(event)
        digest = _sha((head + "\n" + payload).encode("utf-8"))
        sequence = len(records) + 1
        connection.execute("INSERT INTO events VALUES (?, ?, ?)", (sequence, payload, digest))
        connection.execute("UPDATE metadata SET value=? WHERE key='head'", (_json({"sequence": sequence, "digest": digest}),))

    def release(self, checkpoint: int):
        """Host-only: release a monotonic prefix and register every source."""
        if type(checkpoint) is not int or checkpoint < 0:
            raise ValueError("checkpoint must be a nonnegative integer")
        with self._transaction() as connection:
            previous, _, records, head = self._verify(connection)
            if checkpoint < previous:
                raise ValueError("release checkpoint cannot move backwards")
            event = self._release_event(previous, checkpoint)
            self._append(connection, event, records, head)
            return event

    def _call(self, method, arguments):
        # Interface arguments are JSON, so detach mutable inputs before capture.
        arguments = json.loads(_json(arguments))
        with self._transaction() as connection:
            checkpoint, calls, records, head = self._verify(connection)
            event = self._call_event(method, arguments, checkpoint, calls)
            self._append(connection, event, records, head)
        return base64.b64decode(event["response_base64"]).decode("utf-8")

    def list_sources(self):
        return self._call("list_sources", {})

    def read(self, source_id):
        return self._call("read", {"source_id": source_id})

    def search(self, query):
        return self._call("search", {"query": query})

    def request(self, query):
        return self._call("request", {"query": query})

    def audit(self):
        """Evaluator-only capture. Never mount this API or its files to agents."""
        with self._transaction() as connection:
            checkpoint, calls, records, head = self._verify(connection)
        exposures = [span for event in records for span in event.get("returned_spans", [])]
        exposure_bytes = sum(span["end"] - span["start"] for span in exposures)
        unique = {span["source_id"]: span["end"] - span["start"] for span in exposures}
        return {"schema_version": SCHEMA_VERSION, "arm": self._manifest["arm"], "checkpoint": checkpoint,
                "corpus_sha256": self._manifest["corpus_sha256"], "capture_head": head,
                "source_deliveries": len(self._manifest["source_deliveries"]), "unique_sources": len(self._sources),
                "released_source_ids": [source["id"] for source in self._released(checkpoint)],
                "attempted_calls": calls, "accepted_calls": min(calls, self._max_calls), "max_calls": self._max_calls,
                "response_bytes": sum(event.get("response_bytes", 0) for event in records),
                "source_exposure_bytes": exposure_bytes, "repeated_source_bytes": exposure_bytes - sum(unique.values()),
                "events": records}
