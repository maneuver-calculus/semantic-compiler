"""Transactional persisted ingestion through versioned native MC compilation."""
from __future__ import annotations

import json
import sqlite3
from time import perf_counter_ns
import uuid
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path

from mc_mvp import Compiler, History
from mc_mvp.engine import CORE_VERSION, GOOD, holds
from mc_mvp.history import canonical, digest
from mc_rules_visibility import VERSION as VISIBILITY_VERSION
from .extraction import EXTRACTION_CONTRACT, SCHEMA_VERSION, text_field, validate_extraction, validate_source


def _stream(source):
    # Prefixes distinguish a declared stream from a coincidentally identical ID.
    return ["system", source["source_system"]] if "source_system" in source else ["source", source["id"]]


def _domain(source):
    return "source-stream:" + digest(_stream(source))


def _predicate(scope, predicate):
    return canonical([scope, predicate])


def _subject(subject):
    return canonical(["entity", subject])


def _atom_id(source_id, local_id):
    return "extracted:" + digest([source_id, local_id])


def _catalog_fields(value, path=()):
    """Expose only paths the native dot-separated object lookup can address."""
    if isinstance(value, dict) and value:
        for key in sorted(value):
            location = path + (key,)
            if '.' in key or (not key and not path):
                yield location, value[key], False
            else:
                yield from _catalog_fields(value[key], location)
    else:
        yield path, value, value is None or type(value) in (str, int, float, bool)


class WorldSession:
    """Single-session SQLite store. Optimistic head checks reject concurrent writes.

    A full native candidate History and Compiler run precedes one SQLite commit.
    Raw custody and provider calls are recorded separately before acceptance, so
    validation failures and crashes preserve the input without a partial world.
    """

    def __init__(self, directory, extractor):
        self.directory = Path(directory).absolute()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "history.sqlite3"
        self.extractor = extractor
        info = getattr(extractor, "provider_info", None)
        if not isinstance(info, dict) or info.get("kind") not in {"model", "scripted_test_double"}:
            raise ValueError("extractor must explicitly declare model or scripted_test_double provider_info")
        for key in ("name", "version"):
            text_field(info.get(key), "provider_info." + key)
        self.provider_info = json.loads(canonical(info))
        History(self.path)
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS world_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS world_audit (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS world_sources (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS world_runs (seq INTEGER PRIMARY KEY, snapshot_id TEXT NOT NULL, payload TEXT NOT NULL)")
            for table in ("world_meta", "world_audit", "world_sources", "world_runs"):
                for op in ("UPDATE", "DELETE"):
                    db.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_{table}_{op} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT, 'append-only world session'); END")
            db.execute("INSERT OR IGNORE INTO world_meta VALUES ('history_id', ?)", (str(uuid.uuid4()),))
            self.history_id = db.execute("SELECT value FROM world_meta WHERE key='history_id'").fetchone()[0]
        self._verify()

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _audit_insert(db, kind, data):
        last = db.execute("SELECT seq,payload FROM world_audit ORDER BY seq DESC LIMIT 1").fetchone()
        item = {"seq": last[0] + 1 if last else 1, "kind": kind, "data": data,
                "previous": json.loads(last[1])["id"] if last else "0" * 64}
        item["id"] = digest(item)
        db.execute("INSERT INTO world_audit VALUES (?,?)", (item["seq"], canonical(item)))

    def _record_audit(self, kind, data):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            self._audit_insert(db, kind, data)

    def _verify(self):
        started = perf_counter_ns()
        with self._db() as db:
            # Native events, snapshots and their custody seals must come from
            # one read snapshot. Separate connections can straddle a valid
            # concurrent commit and falsely report missing/mismatched seals.
            db.execute('BEGIN')
            events = [json.loads(row[0]) for row in db.execute('SELECT payload FROM events ORDER BY seq')]
            History.verify(events)
            snapshots = {key: json.loads(payload) for key, payload in db.execute('SELECT id,payload FROM snapshots')}
            if any(digest(value) != key for key, value in snapshots.items()):
                raise ValueError('corrupt derived snapshot')
            previous = "0" * 64
            source_digests = {}
            snapshot_seals = {}
            audit_count = snapshot_count = 0
            research_receipts = []
            for seq, (payload,) in enumerate(db.execute("SELECT payload FROM world_audit ORDER BY seq"), 1):
                audit_count += 1
                item = json.loads(payload)
                body = {k: v for k, v in item.items() if k != "id"}
                if item["seq"] != seq or item["previous"] != previous or digest(body) != item["id"]:
                    raise ValueError("invalid ingestion audit chain")
                previous = item["id"]
                if item["kind"] == "research_changeset":
                    research_receipts.append(item["data"])
                if item["kind"] == "batch" and item["data"].get("status") == "accepted":
                    source_digests.update(item["data"].get("accepted_source_digests", {}))
                elif item["kind"] == "snapshot_committed":
                    seal = item["data"]
                    if seal["seq"] in snapshot_seals:
                        raise ValueError("duplicate snapshot custody seal")
                    snapshot_seals[seal["seq"]] = seal
            seen_sources = set()
            for source_id, payload in db.execute("SELECT id,payload FROM world_sources"):
                seen_sources.add(source_id)
                accepted = json.loads(payload)
                if (accepted["source"]["id"] != source_id or accepted["source_digest"] != digest(accepted["source"])
                        or source_digests.get(source_id) != digest(accepted)):
                    raise ValueError("corrupt accepted source")
            if seen_sources != set(source_digests):
                raise ValueError("accepted source custody is incomplete")
            seen_runs = set()
            for run_seq, snapshot_id, payload in db.execute("SELECT seq,snapshot_id,payload FROM world_runs"):
                seen_runs.add(run_seq)
                snapshot_count += 1
                envelope = json.loads(payload)
                seal = snapshot_seals.get(run_seq, {})
                if seal.get("snapshot_id") != snapshot_id or seal.get("envelope_digest") != digest(envelope):
                    raise ValueError("corrupt full session envelope")
                world = deepcopy(envelope["world"])
                world.pop("execution_stats", None)
                if envelope["snapshot_id"] != snapshot_id or digest(world) != snapshot_id or envelope["history_id"] != self.history_id:
                    raise ValueError("corrupt world envelope")
                prefix = world["history_prefix"]
                if (not 0 < prefix <= len(events) or world["history_head"] != events[prefix-1]["id"]
                        or envelope["evaluation_time"] != world["evaluation_time"]):
                    raise ValueError("session metadata or native history prefix mismatch")
                if snapshots.get(snapshot_id) != world:
                    raise ValueError("world envelope differs from native snapshot")
            if seen_runs != set(snapshot_seals):
                raise ValueError("snapshot custody is incomplete")
            if research_receipts or any('research_payload' in e['payload'] for e in events):
                from research_swss.contracts import verify_research
                verify_research(events, research_receipts, directory=self.directory)
        return {"verification_elapsed_ns": perf_counter_ns() - started,
                "verification_history_events": len(events), "verification_audit_entries": audit_count,
                "verification_snapshots": snapshot_count}

    def commit_changeset(self, operation_id, records, *, expected_head, actor='owner', metadata=None):
        """Commit an allowlisted research batch and custody receipt atomically.

        This application extension uses zero-assertion native record envelopes.
        It performs no extraction, native inference, or arbitrary SQL callbacks.
        """
        from research_swss.contracts import (SCHEMA, StaleParent, native_envelope,
                                             research_records, validate_changeset)
        text_field(operation_id, 'operation_id')
        request = json.loads(canonical({'records': records, 'expected_head': expected_head,
                                      'actor': actor, 'metadata': metadata}))
        request_digest = digest(request)
        self._verify()
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            for (payload,) in db.execute('SELECT payload FROM world_audit ORDER BY seq'):
                entry = json.loads(payload)
                if entry['kind'] == 'research_changeset' and entry['data']['operation_id'] == operation_id:
                    original = entry['data']
                    if original['request_digest'] == request_digest:
                        return deepcopy(original)
                    collision = {'operation_id': operation_id, 'status': 'rejected',
                                 'reason': 'operation ID reused with different content',
                                 'request_digest': request_digest, 'revision_ids': [], 'proposal': request['records']}
                    self._audit_insert(db, 'research_operation_collision', collision)
                    return collision
            events = [json.loads(row[0]) for row in db.execute('SELECT payload FROM events ORDER BY seq')]
            actual_head = events[-1]['id'] if events else '0' * 64
            receipt = {'schema': SCHEMA, 'operation_id': operation_id, 'request_digest': request_digest,
                       'expected_head': expected_head, 'actor': actor, 'metadata': request['metadata'],
                       'proposal': request['records'], 'status': 'accepted', 'revision_ids': [],
                       'event_ids': [], 'head': actual_head, 'before_head': actual_head}
            if expected_head != actual_head:
                receipt.update(status='conflict', reason='stale native history head')
            else:
                try:
                    validate_changeset(request['records'], research_records(events),
                                       actor=actor, directory=self.directory)
                    candidate = list(events)
                    for item in request['records']:
                        event = History._next(candidate, 'record', native_envelope(item, operation_id),
                                              candidate[-1]['record_time'] if candidate else 0)
                        candidate.append(event)
                except StaleParent as exc:
                    receipt.update(status='conflict', reason=str(exc))
                except (ValueError, TypeError, KeyError) as exc:
                    receipt.update(status='rejected', reason=str(exc))
                else:
                    for event in candidate[len(events):]:
                        db.execute('INSERT INTO events VALUES (?,?)', (event['seq'], canonical(event)))
                    receipt.update(revision_ids=[r['revision'] for r in request['records']],
                                   event_ids=[e['id'] for e in candidate[len(events):]],
                                   head=candidate[-1]['id'] if candidate else actual_head)
            # The receipt seals exact revisions, native events and post-commit head.
            self._audit_insert(db, 'research_changeset', receipt)
        return deepcopy(receipt)

    def current(self):
        self._verify()
        with self._db() as db:
            row = db.execute("SELECT payload FROM world_runs ORDER BY seq DESC LIMIT 1").fetchone()
        if row is None:
            raise ValueError("session has no compiled snapshot")
        return json.loads(row[0])

    def snapshot(self, snapshot_id):
        self._verify()
        with self._db() as db:
            row = db.execute("SELECT payload FROM world_runs WHERE snapshot_id=? ORDER BY seq LIMIT 1", (snapshot_id,)).fetchone()
        if row is None:
            raise KeyError(snapshot_id)
        return json.loads(row[0])

    def admit_ontology(self, data, *, source_id, context, evaluation_time, format="turtle", requests=None, inputs=None):
        """Validate a source-locked ontology graph before one immutable commit.

        This is structured source admission, not extraction or verification that
        an asserted fact is empirically true. Context is an absolute IRI naming
        the source frame. Reusing an ID with changed bytes or scope is rejected.
        """
        from mc_ontology import require_ontology
        require_ontology()
        seq, previous, accepted, verification = self._state()
        self._time(evaluation_time, previous)
        text_field(source_id, "ontology.source_id")
        raw = json.loads(canonical({"source_id": source_id, "data": data,
                                   "context": context, "format": format}))
        if requests is not None:
            raw["requests"] = json.loads(canonical(requests))
        if inputs is not None:
            raw["inputs"] = json.loads(canonical(inputs))
        self._record_audit("ontology_admission", {"status": "received", "source": raw,
                           "source_digest": digest(raw), "evaluation_time": evaluation_time})
        try:
            payload = {"id": "ontology:" + digest(source_id), "source": source_id,
                       "source_type": "SOURCE_ASSERTED_ONTOLOGY",
                       "custody": ["mc-world-ontology-admission/1", digest(raw)],
                       "raw_artifact": "sqlite:events/ontology:" + digest(source_id),
                       "parser": {"id": "mc-ontology-source", "version": "1"},
                       "assertions": [],
                       "ontology": {"data": data, "format": format, "context": context}}
            if requests is not None:
                payload["ontology"]["requests"] = raw["requests"]
            if inputs is not None:
                payload["ontology"]["inputs"] = raw["inputs"]
            queries = previous["queries"] if previous else []
            return self._compile_commit(seq, previous, accepted, [], queries, evaluation_time,
                                        "admit-ontology", None, verification, ontology_record=payload)
        except Exception as exc:
            error = {"type": type(exc).__name__, "message": str(exc)}
            if isinstance(getattr(exc, "report", None), dict):
                error["validation_report"] = deepcopy(exc.report)
            self._record_audit("ontology_admission", {"status": "rejected", "source_id": source_id,
                               "source_digest": digest(raw), "error": error})
            raise

    def project_ontology(self, request, *, snapshot_id=None):
        """Read a named ontology lens from one persisted immutable snapshot."""
        snapshot = self.snapshot(snapshot_id) if snapshot_id is not None else self.current()
        if not snapshot or 'ontology' not in snapshot['world']:
            raise ValueError('session has no source-locked ontology snapshot')
        from mc_ontology.projections import project_ontology
        return project_ontology(snapshot['world']['ontology'], request, snapshot['snapshot_id'])

    def query_ontology(self, subject=None, predicate=None, object=None, context=None):
        """Select exact RDF N3 terms from the latest persisted ontology snapshot.

        RDF terms use ``<absolute-IRI>`` or serialized literals. Context uses its
        bare absolute IRI. Assertions and derivations remain distinguishable;
        validation and receipts travel with results and do not certify truth.
        """
        for key, value in (("subject", subject), ("predicate", predicate),
                           ("object", object), ("context", context)):
            if value is not None:
                text_field(value, "ontology.query." + key)
        current = self.current()
        ontology = current["world"].get("ontology")
        if ontology is None:
            raise ValueError("session has no source-locked ontology snapshot")
        rows = []
        contexts = []
        for frame in ontology["contexts"]:
            if context is not None and frame["context"] != context:
                continue
            contexts.append({key: deepcopy(frame[key]) for key in ("context", "validation", "receipts", "qualifications", "analyses")})
            contexts[-1]["computations"] = deepcopy(frame.get("computations", []))
            contexts[-1]["withdrawals"] = deepcopy(frame.get("withdrawals", []))
            for kind in ("asserted", "derived"):
                for triple in frame[kind]:
                    if all(wanted is None or actual == wanted
                           for actual, wanted in zip(triple, (subject, predicate, object))):
                        rows.append({"context": frame["context"], "kind": kind, "triple": deepcopy(triple)})
            for analysis in frame["analyses"]:
                for triple in analysis["derived"]:
                    if all(wanted is None or actual == wanted
                           for actual, wanted in zip(triple, (subject, predicate, object))):
                        rows.append({"context": frame["context"], "kind": "analysis-derived", "triple": deepcopy(triple),
                                     "request_id": analysis["request_id"], "request": deepcopy(analysis["request"])})
        return {"schema_version": "mc-world-ontology-query/1", "history_id": self.history_id,
                "snapshot_id": current["snapshot_id"], "evaluation_time": current["evaluation_time"],
                "selection": {"subject": subject, "predicate": predicate, "object": object, "context": context},
                "ordering": "context, assertion/derivation category, lexical RDF terms; not chronology",
                "profile": deepcopy(ontology["profile"]), "triples": rows, "contexts": contexts,
                "validation": deepcopy(ontology["validation"]), "status": ontology["status"],
                "compiler": ontology["compiler"], "runtime": deepcopy(ontology["runtime"]),
                "implementation_sha256": deepcopy(ontology["implementation_sha256"]),
                "full_ontology_verified": ontology["full_ontology_verified"],
                "receipts": deepcopy(ontology["receipts"]), "limits": deepcopy(ontology["limits"])}

    def catalog(self, *, source_id=None, subject=None, predicate=None, scope=None, offset=0, limit=10):
        """Read admitted selectors without compiling or asserting their truth.

        Rows are scalar fields, not just claims: pagination can discover every
        supported value path in a large object. Superseded and expired admissions
        stay visible as evidence; the native query remains the authority on their
        current qualification. Neither raw custody nor failed extraction calls
        are catalogued.
        """
        filters = {'source_id': source_id, 'subject': subject, 'predicate': predicate, 'scope': scope}
        for key, value in filters.items():
            if value is not None:
                text_field(value, 'catalog.' + key)
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 25:
            raise ValueError('catalog offset must be nonnegative and limit must be between 1 and 25')
        _, previous, accepted, _ = self._state()
        tau = previous['evaluation_time'] if previous else None
        rows = []
        for sid, item in sorted(accepted.items()):
            if source_id is not None and sid != source_id:
                continue
            for claim in sorted(item['extraction']['claims'], key=lambda entry: entry['id']):
                if any(value is not None and claim[key] != value
                       for key, value in filters.items() if key != 'source_id'):
                    continue
                for path, value, scalar in _catalog_fields(claim['value']):
                    selector = {key: claim[key] for key in ('subject', 'predicate', 'scope')}
                    if scalar and path:
                        selector['value_path'] = '.'.join(path)
                    quote = claim['quote']
                    start, end = claim['valid_time']
                    row = {'entry_id': digest([sid, claim['id'], list(path)]),
                           'source_id': sid, 'source_system': item['source'].get('source_system'),
                           'source_digest': item['source_digest'], 'claim_id': claim['id'],
                           'assertion_id': _atom_id(sid, claim['id']), 'selector': selector,
                           'queryable_scalar': scalar, 'value_location': list(path),
                           'revision': claim['revision'], 'valid_time': claim['valid_time'],
                           'interval_status': 'not_started' if tau < start else
                               'expired' if end is not None and tau >= end else 'within_interval',
                           'qualification': {'validation': 'provisional', 'trust': 'unreported'},
                           'quote': quote[:512], 'quote_truncated': len(quote) > 512}
                    if 'correction_of' in claim:
                        row['correction_of'] = deepcopy(claim['correction_of'])
                    if scalar:
                        if isinstance(value, str) and len(value) > 2048:
                            row.update(value_preview=value[:2048], value_characters=len(value),
                                       value_sha256=digest(value), value_truncated=True)
                        else:
                            row['value'] = value
                    else:
                        row['value_kind'] = type(value).__name__
                        row['limitation'] = ('Native scalar selectors cannot address this value; '
                                             'arrays and object keys containing dots are unsupported.')
                    rows.append(row)
        # Bound both row count and returned JSON bytes. Large values/quotes have
        # explicit previews; never silently turn a preview into a scalar fact.
        page, size = [], 0
        for row in rows[offset:offset + limit]:
            row_size = len(canonical(row).encode('utf-8'))
            if row_size > 48 * 1024:
                row = {'entry_id': row['entry_id'], 'source_id_preview': row['source_id'][:256],
                       'claim_id_preview': row['claim_id'][:256], 'queryable_scalar': False,
                       'limitation': 'Exact selector exceeds the bounded catalog response; admission is retained in host audit.'}
                row_size = len(canonical(row).encode('utf-8'))
            if page and size + row_size > 48 * 1024:
                break
            page.append(row)
            size += row_size
        consumed = offset + len(page)
        return {'schema_version': 'mc-world-catalog/1', 'history_id': self.history_id,
                'snapshot_id': previous['snapshot_id'] if previous else None, 'evaluation_time': tau,
                'accepted_source_count': len(accepted), 'offset': offset, 'total': len(rows),
                'next_offset': consumed if consumed < len(rows) else None, 'entries': page,
                'meaning': 'Admitted provisional claims, including older revisions. Query exact selectors for current native qualification; interval_status alone is not current truth.'}

    def audit(self):
        self._verify()
        result = {"sources": [], "batches": [], "extraction_calls": [], "executions": [], "entries": []}
        with self._db() as db:
            for (payload,) in db.execute("SELECT payload FROM world_audit ORDER BY seq"):
                item = json.loads(payload)
                result["entries"].append(item)
                if item["kind"] == "source":
                    result["sources"].append(item["data"])
                elif item["kind"] == "batch":
                    result["batches"].append(item["data"])
                elif item["kind"] == "extraction":
                    result["extraction_calls"].append(item["data"])
                elif item["kind"] == "execution":
                    result["executions"].append(item["data"])
        return result

    def _state(self):
        verification = self._verify()
        with self._db() as db:
            row = db.execute("SELECT seq,payload FROM world_runs ORDER BY seq DESC LIMIT 1").fetchone()
            sources = {id: json.loads(p) for id, p in db.execute("SELECT id,payload FROM world_sources")}
        previous = json.loads(row[1]) if row else None
        if previous and "ontology" in previous["world"]:
            # Advancing a mixed world can recompile its ontology. Check before
            # recording a batch, invoking an extractor or writing any receipts.
            from mc_ontology import require_ontology
            require_ontology()
        return (row[0] if row else 0, previous, sources, verification)

    @staticmethod
    def _time(evaluation_time, previous):
        if type(evaluation_time) is not int:
            raise ValueError("evaluation_time must be an explicit integer")
        if previous and evaluation_time < previous["evaluation_time"]:
            raise ValueError("session evaluation time cannot move backwards; use snapshot replay")

    def ensure_queries(self, queries, *, evaluation_time):
        seq, previous, accepted, verification = self._state()
        self._time(evaluation_time, previous)
        if not isinstance(queries, list):
            raise ValueError("queries must be a list")
        combined = {q["id"]: q for q in previous["queries"]} if previous else {}
        for query in queries:
            if not isinstance(query, dict) or set(query) - {"id", "subject", "predicate", "scope", "value_path"}:
                raise ValueError("malformed query")
            query = deepcopy(query)
            query.setdefault("scope", "shared")
            for key in ("id", "subject", "predicate", "scope"):
                text_field(query.get(key), "query." + key)
            if query["id"].startswith("__alias:"):
                raise ValueError("reserved query identifier")
            if "value_path" in query:
                text_field(query["value_path"], "query.value_path")
            if query["id"] in combined and combined[query["id"]] != query:
                raise ValueError("query IDs are immutable; use a new ID")
            combined[query["id"]] = query
        return self._compile_commit(seq, previous, accepted, [], list(combined.values()), evaluation_time,
                                    "ensure-queries", None, verification)

    def advance(self, sources, *, evaluation_time, checkpoint):
        seq, previous, accepted, verification = self._state()
        self._time(evaluation_time, previous)
        text_field(checkpoint, "checkpoint")
        if not isinstance(sources, list):
            raise ValueError("sources must be a list")
        # Canonical copy before callbacks; all JSON source envelopes are held even
        # when validation fails. Non-JSON Python objects are outside the API.
        sources = json.loads(canonical(sources))
        batch_id = str(uuid.uuid4())
        self._record_audit("batch", {"batch_id": batch_id, "status": "received", "checkpoint": checkpoint,
                                     "evaluation_time": evaluation_time, "source_count": len(sources)})
        for raw in sources:
            self._record_audit("source", {"batch_id": batch_id, "source": raw, "source_digest": digest(raw)})
        try:
            new = {}
            for raw in sources:
                raw = validate_source(raw, evaluation_time)
                old = accepted.get(raw["id"]) or new.get(raw["id"])
                if old:
                    if old["source_digest"] != digest(raw):
                        raise ValueError("source ID collision: immutable raw content changed")
                    continue
                new[raw["id"]] = {"source": raw, "source_digest": digest(raw)}
            extracted = []
            for item in new.values():
                raw = item["source"]
                contract = deepcopy(EXTRACTION_CONTRACT)
                prior = list(accepted.values()) + extracted
                contract["prior_admissions"] = [{"source_id": p["source"]["id"],
                    "source_system": p["source"].get("source_system"), "source_digest": p["source_digest"],
                    "claims": p["extraction"]["claims"], "aliases": p["extraction"]["aliases"]} for p in prior]
                call = {"batch_id": batch_id, "source_id": raw["id"], "provider": self.provider_info,
                        "call_id": str(uuid.uuid4()), "contract": contract, "request": raw}
                self._record_audit("extraction_started", deepcopy(call))
                try:
                    response = self.extractor.extract(deepcopy(raw), contract=deepcopy(contract))
                    # Provider outputs must be JSON; raw text responses are still captured.
                    call["response"] = json.loads(canonical(response))
                except Exception as exc:
                    call["error"] = {"type": type(exc).__name__, "message": str(exc)}
                    raise
                finally:
                    metadata = getattr(self.extractor, "last_call", None)
                    if metadata is not None:
                        try:
                            call["provider_capture"] = json.loads(canonical(metadata))
                        except (TypeError, ValueError):
                            call["provider_capture_error"] = "provider last_call was not JSON serializable"
                    self._record_audit("extraction", call)
                item["extraction"] = validate_extraction(response, raw)
                item["provider"] = deepcopy(self.provider_info)
                item["contract"] = contract
                extracted.append(item)
            all_sources = dict(accepted, **new)
            self._validate_corrections(all_sources, extracted)
            queries = previous["queries"] if previous else []
            return self._compile_commit(seq, previous, all_sources, extracted, queries, evaluation_time, checkpoint, batch_id, verification)
        except Exception as exc:
            self._record_audit("batch", {"batch_id": batch_id, "status": "rejected",
                                         "error": {"type": type(exc).__name__, "message": str(exc)}})
            raise

    @staticmethod
    def _validate_corrections(sources, extracted):
        for item in extracted:
            for claim in item["extraction"]["claims"]:
                if "correction_of" not in claim:
                    continue
                ref = claim["correction_of"]
                old = sources.get(ref["source_id"])
                targets = [c for c in old["extraction"]["claims"] if c["id"] == ref["claim_id"]] if old and "extraction" in old else []
                if len(targets) != 1 or _stream(old["source"]) != _stream(item["source"]):
                    raise ValueError("correction target missing or belongs to another source stream")
                target = targets[0]
                if any(target[k] != claim[k] for k in ("subject", "predicate", "scope")) or claim["revision"] <= target["revision"]:
                    raise ValueError("correction must advance the same entity/property/scope revision")

    @staticmethod
    def _aliases(sources, query, tau):
        groups = {}
        for item in sources.values():
            for alias in item["extraction"]["aliases"]:
                if alias["alias"] == query["subject"] and alias["scope"] == query["scope"]:
                    groups.setdefault(_domain(item["source"]), []).append((item["source"]["id"], alias))
        chosen = []
        for group in groups.values():
            begun = [(sid, a) for sid, a in group if a["valid_time"][0] <= tau]
            if begun:
                rev = max(a["revision"] for _, a in begun)
                chosen.extend((sid, a) for sid, a in begun if a["revision"] == rev)
        targets = sorted({a["entity"] for _, a in chosen if holds(a["valid_time"], tau)})
        status = "literal" if not groups else "resolved" if len(targets) == 1 else "ambiguous" if targets else "unresolved"
        return {"status": status, "targets": targets,
                "alias_assertion_ids": sorted(_atom_id(sid, a["id"]) for sid, a in chosen)}

    def _context(self, sources, queries, tau, ontology_profile=None):
        rules, resolutions = [], {}
        for query in queries:
            resolution = self._aliases(sources, query, tau)
            resolutions[query["id"]] = resolution
            subject = query["subject"] if resolution["status"] == "literal" else resolution["targets"][0] if resolution["status"] == "resolved" else None
            rule = {"id": query["id"], "op": "query", "version": "1", "allow_proposals": True,
                    "subject": _subject(subject) if subject is not None else canonical(["unresolved-query", query["id"]]),
                    "predicate": _predicate(query["scope"], query["predicate"]), "source_query": query,
                    "identity_resolution": resolution}
            if "value_path" in query:
                rule["value_path"] = query["value_path"]
            # Identity evidence travels in native annotations and context, not a
            # fabricated factual support environment for the operational claim.
            if resolution["status"] != "literal":
                alias_rule_id = "__alias:" + query["id"]
                rules.append({"id": alias_rule_id, "op": "query", "version": "1", "allow_proposals": True,
                              "subject": canonical(["alias", query["subject"]]), "predicate": _predicate(query["scope"], "__identity__")})
                rule["annotations"] = [alias_rule_id]
            rules.append(rule)
        source_type = "MODEL_PROPOSALS" if sources and all(s["provider"]["kind"] == "model" for s in sources.values()) else "DRY_RUN_STUB"
        context = {"source_type": source_type, "versions": {
            "contract": SCHEMA_VERSION, "spec": "MC-SPEC/0.4.20", "ontology": "mc-core/0.4.20.2",
            "library": "mc-world-session/0.2.1", "core": CORE_VERSION, "mapping": "mc-world-mapping/1",
            "visibility": VISIBILITY_VERSION, "policy": "mc-world-query-policy/1"},
            "reference_points": {}, "order_domains": sorted({_domain(s["source"]) for s in sources.values()}),
            "rules": rules, "completeness": {"scope": "only explicitly ingested source claims", "closed": False,
                "clock": "explicit integer; half-open validity intervals", "declared_limits": EXTRACTION_CONTRACT["limits"]}}
        if ontology_profile is not None:
            from mc_ontology import ONTOLOGY_CORE_VERSION
            context["ontology"] = deepcopy(ontology_profile)
            context["versions"].update(core=ONTOLOGY_CORE_VERSION, ontology=ontology_profile["id"])
            context["source_type"] = "MIXED_ONTOLOGY_AND_PROPOSALS" if sources else "SOURCE_ASSERTED_ONTOLOGY"
        return context, resolutions

    @staticmethod
    def _append_source(history, item, record_time):
        raw, result = item["source"], item["extraction"]
        record_id = "raw:" + digest(raw["id"])
        history.append("record", {"id": record_id, "source": raw.get("source_system", raw["id"]),
            "source_type": "RAW_SOURCE", "custody": ["mc-world-session/0.2.1", item["source_digest"]],
            "raw_artifact": "sqlite:world_sources/" + digest(raw["id"]), "raw_source": raw,
            "parser": {"id": "mc-world-raw-custody", "version": "1"}, "assertions": []}, record_time=record_time)
        atoms = []
        for group in ("claims", "aliases"):
            for claim in result[group]:
                alias = group == "aliases"
                atoms.append({"id": _atom_id(raw["id"], claim["id"]),
                    "subject": canonical(["alias", claim["alias"]]) if alias else _subject(claim["subject"]),
                    "predicate": _predicate(claim["scope"], "__identity__" if alias else claim["predicate"]),
                    "value": claim["entity"] if alias else claim["value"], "valid_time": claim["valid_time"],
                    "order": {"domain": _domain(raw), "key": claim["revision"]}, "provenance": "asserted",
                    "qualifiers": dict(GOOD, validation="provisional", trust="unreported"),
                    "source_citation": {"source_id": raw["id"], "quote": claim["quote"], "source_digest": item["source_digest"]},
                    "extracted_claim": claim})
        history.append("proposal", {"id": "proposal:" + digest(raw["id"]), "source_record": record_id,
            "model": item["provider"]["name"], "model_version": item["provider"]["version"],
            "provider_info": item["provider"], "prompt": item["contract"],
            "extraction_contract": SCHEMA_VERSION, "assertions": atoms}, record_time=record_time)

    def _compile_commit(self, expected_seq, previous, sources, extracted, queries, tau, checkpoint, batch_id, verification,
                        ontology_record=None):
        clone_started = perf_counter_ns()
        history = History(self.path)
        old_events = history.events
        candidate = History()
        for event in old_events:
            candidate.append(event["kind"], event["payload"], record_time=event["record_time"])
        ontology_profile = previous["world"].get("ontology", {}).get("profile") if previous else None
        if ontology_record is not None:
            from mc_ontology import locked_profile
            selected = locked_profile()
            if ontology_profile is not None and ontology_profile != selected:
                raise ValueError("cannot silently migrate an existing ontology profile")
            ontology_profile = selected
        context, resolutions = self._context(sources, queries, tau, ontology_profile)
        if ontology_record is None and previous and ontology_profile is not None:
            context["versions"]["core"] = previous["world"]["ontology"]["compiler"]
        contexts = [e["payload"] for e in old_events if e["kind"] == "context"]
        record_time = max(tau, old_events[-1]["record_time"] if old_events else tau)
        if not contexts or contexts[-1] != context:
            candidate.append("context", context, record_time=record_time)
        if ontology_record is not None:
            existing = [e["payload"] for e in old_events
                        if e["kind"] == "record" and e["payload"]["id"] == ontology_record["id"]]
            if existing and existing != [ontology_record]:
                raise ValueError("ontology source ID collision: immutable content or context changed")
            if not existing:
                candidate.append("record", ontology_record, record_time=record_time)
        for item in extracted:
            self._append_source(candidate, item, record_time)
        clone_elapsed = perf_counter_ns() - clone_started
        compile_started = perf_counter_ns()
        world = Compiler().compile(candidate, evaluation_time=tau, previous=previous["world"] if previous else None)
        compile_elapsed = perf_counter_ns() - compile_started
        snapshot_id = candidate.save_snapshot(world)
        execution_id = str(uuid.uuid4())
        self._record_audit("execution", {"execution_id": execution_id, "status": "candidate_compiled",
            "batch_id": batch_id, "checkpoint": checkpoint, "snapshot_id": snapshot_id,
            "evaluation_time": tau, "execution_stats": world["execution_stats"],
            "compile_elapsed_ns": compile_elapsed, "history_clone_elapsed_ns": clone_elapsed,
            "history_scan_events": len(old_events), "compiler_history_events": len(candidate.events), **verification})
        if previous and previous["snapshot_id"] == snapshot_id:
            # Preserve the original snapshot envelope. This actual invocation's
            # execution and delivery checkpoint are separately audited above.
            envelope = previous
        else:
            envelope = {"schema_version": "mc-world-session/1", "snapshot_id": snapshot_id, "history_id": self.history_id,
                        "world": world, "evaluation_time": tau, "checkpoint": checkpoint,
                        "queries": queries, "query_resolution": resolutions,
                        "source_type": context["source_type"], "accepted_source_count": len(sources)}
            if ontology_profile is not None:
                envelope["ontology_source_count"] = sum(e["kind"] == "record" and "ontology" in e["payload"]
                                                         for e in candidate.events)
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            current_seq = db.execute("SELECT COALESCE(MAX(seq),0) FROM world_runs").fetchone()[0]
            actual_events = [json.loads(r[0]) for r in db.execute("SELECT payload FROM events ORDER BY seq")]
            if current_seq != expected_seq or actual_events != old_events:
                raise ValueError("session changed during ingestion; retry the batch")
            for event in candidate.events[len(old_events):]:
                db.execute("INSERT INTO events VALUES (?,?)", (event["seq"], canonical(event)))
            db.execute("INSERT OR IGNORE INTO snapshots VALUES (?,?)", (snapshot_id, canonical(candidate.snapshot(snapshot_id))))
            for item in extracted:
                db.execute("INSERT INTO world_sources VALUES (?,?)", (item["source"]["id"], canonical(item)))
            if not previous or previous["snapshot_id"] != snapshot_id:
                db.execute("INSERT INTO world_runs VALUES (?,?,?)", (expected_seq + 1, snapshot_id, canonical(envelope)))
                self._audit_insert(db, "snapshot_committed", {"seq": expected_seq + 1, "snapshot_id": snapshot_id,
                    "envelope_digest": digest(envelope), "execution_id": execution_id})
            if batch_id:
                self._audit_insert(db, "batch", {"batch_id": batch_id, "status": "accepted", "snapshot_id": snapshot_id,
                                                 "new_source_count": len(extracted), "checkpoint": checkpoint,
                                                 "execution_id": execution_id,
                                                 "accepted_source_digests": {item["source"]["id"]: digest(item) for item in extracted}})
            if ontology_record is not None:
                self._audit_insert(db, "ontology_admission", {"status": "accepted", "snapshot_id": snapshot_id,
                    "source_id": ontology_record["source"], "record_id": ontology_record["id"],
                    "record_digest": digest(ontology_record), "execution_id": execution_id})
        return deepcopy(envelope)
