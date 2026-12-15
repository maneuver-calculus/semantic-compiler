# Persisted ingestion — mc-world-session/1

## Research application changesets — added 2026-10-06

`commit_changeset(operation_id, records, *, expected_head, actor='owner',
metadata=None)` accepts allowlisted `research_swss.contracts` records. It returns
an `accepted`, `conflict`, or `rejected` receipt with `revision_ids`, native
`event_ids`, resulting `head`, request digest and exact retained proposal. These
full custody receipts are internal; browser/provider callers must use authorized
application projections. The application authenticates the actor; this local
Python API is not a separate identity provider.

The sole SQLite write authority remains this WorldSession. Each accepted research
revision is a native `record` envelope with `assertions: []`, complete custody and
parser fields, and a namespaced `research_payload` containing schema, application
profile, operation ID and typed record. These custody-only records add no native semantic assertions. This entry point does not perform extraction or compile a native
snapshot. Existing ingestion methods continue to seal their native snapshots.

Inside `BEGIN IMMEDIATE`, the method checks the native head, immutable IDs,
latest object parents, authenticated actor, current authorization closure,
protected decisions, source blobs and typed references, then inserts the native
events and their acceptance receipt/seal in one transaction. References must
resolve to prior records or earlier records in the same batch. A stale head or
semantic parent retains an internal conflict proposal without accepting any of
its revisions. The same operation ID and identical request returns its original
receipt; changed content is rejected and audited separately. An exception during
the transaction rolls back accepted events and the receipt together.

The `ResearchStore` facade stages content-addressed bytes in `blobs/<sha256>`;
files are flushed and atomically linked before acceptance. Orphan staged files
are permitted, while incomplete or digest-mismatched referenced files are not.
Reopen verifies every research record against exactly one acceptance seal,
replays schema/reference/authorization validation, and checks referenced bytes.
Research reads fold native history with current policy; they do not maintain an
independent authoritative database. Local privileged file/SQLite access can
rewrite both hashes and bytes; these checks do not provide external signatures.

Research application details and current checks are documented in
[the Research SWSS API](../research_swss/README.md).

## Ontology and research custody coexistence — integrated 2026-10-19

The recovered `admit_ontology`, `query_ontology`, and `project_ontology` methods
remain available alongside research changesets. Ontology admission compiles a
versioned snapshot with its locked ontology profile; a research changeset only
appends custody records. The latest compiled snapshot can therefore precede the
current history head. Reopen verifies both the sealed snapshots and the research
acceptance receipts against one SQLite read transaction.

Research checked tasks still use their existing bounded native adapter. Storing
research records does not translate them into ontology statements or execute
ontology reasoning. Research private-restore export rejects mixed ontology/native
history; no unified export adapter is supplied by this integration.

The ordinary native and research custody paths use the Python standard library.
Ontology admission requires the [consumer-supplied environment](../../DEPENDENCIES.md).
Run with `semantic_core` on `PYTHONPATH`. On Windows, invoke the interpreter with
`python -X utf8 -B ...`: the recovered ontology runtime reads UTF-8 source assets
through Python's default text encoding, so the Windows legacy code page can fail
to decode them. The explicit flag also applies when isolated mode ignores
`PYTHONUTF8`.

```python
from mc_world.pipeline import WorldSession

session = WorldSession(directory, extractor)
session.ensure_queries([
    {"id": "door-open", "subject": "door-7", "predicate": "open", "scope": "site-a"}
], evaluation_time=0)
current = session.advance(raw_sources, evaluation_time=10, checkpoint="checkpoint-1")
row = current["world"]["assessments"]["shared:door-open"]
restored = WorldSession(directory, extractor).current()
old = session.snapshot(current["snapshot_id"])
audit = session.audit()
```

`WorldSession(directory, extractor)` owns `directory/history.sqlite3`. The native
`mc_mvp.History` events and snapshots occupy their original tables. Additional
append-only tables retain raw custody, accepted extraction inputs, provider calls,
and session envelopes. The core and native World IR are unchanged.

`advance(sources, *, evaluation_time, checkpoint)` admits a list of raw sources,
then compiles at the explicit integer time. `ensure_queries(queries, *,
evaluation_time)` adds immutable named query selectors over retained claims,
without another extraction. An empty query list is valid. Queries are not inferred
from evaluation cases, and are not automatically generated. Evaluation time may
stay equal or advance; use saved snapshots for historical reads. The checkpoint
is an audit label, not semantic evidence or an order key.

`current()` and `snapshot(snapshot_id)` return detached envelopes. A session with
no successful compilation raises `ValueError` from `current()`; an unknown
snapshot raises `KeyError`. Envelopes contain:

- `snapshot_id`: the actual native `History.save_snapshot` digest, equal to the
  digest of `world` with `execution_stats` removed.
- `history_id`: one persisted UUID for the session, independent of the changing
  native `world.history_head` and `world.history_prefix`.
- `world`: complete native compiler output, including assessments, support
  environments, receipts, dimensions, source envelopes, dependencies, semantic
  context and version references, time, semantic digest, and actual execution
  reuse/recompute statistics.
- `evaluation_time`, `checkpoint`, `queries`, `query_resolution`,
  `accepted_source_count`, and `source_type`.

A delivery with identical source IDs/content is idempotent and does not call the
extractor again. If it produces the same native snapshot, the original envelope
is returned unchanged, including its original checkpoint and execution stats;
the new delivery checkpoint and actual invocation statistics remain in the audit.
Every completed candidate compilation has a separate `executions` entry, so
duplicate delivery does not hide the cost or reuse statistics of a real run.
Reusing a source ID with any
changed envelope field is rejected. Query IDs also cannot be repurposed.

## Raw source and extraction provider

The entire accepted raw envelope is retained:

```json
{"id":"source-17","content":"Original source text", "available_at":10,
 "media_type":"text/plain", "source_system":"inspection-feed"}
```

`id`, `content` and `available_at` are required. `content` is nonempty text;
`available_at` is an integer no greater than evaluation time. The other two
fields are optional nonempty strings. Other envelope fields are rejected;
operational facts belong in the content. `source_system` is custody identity for
one revision stream, not a grant of trust. Omit it when independent sources must
not share revision order; absent it, each source ID forms an independent stream.

The provider exposes:

```python
provider_info = {"kind": "model", "name": "requested-model", "version": "observed-version"}
def extract(source, *, contract):
    return parsed_json_response
```

`kind` must be `model` or `scripted_test_double`. Optional provider fields are
preserved. `ScriptedExtractor(responses_by_source_id)` is an explicitly labeled
engineering test double. It provides no scored model evidence. The label is a
provider declaration, not proof that a model was actually invoked; a genuine
runtime must independently capture and qualify its calls.

The supplied contract is a JSON object built from `EXTRACTION_CONTRACT` in
`extraction.py`, plus `prior_admissions`. That registry contains actual earlier
accepted source IDs, stream identities, source digests, source-quoted claims, and
aliases. Earlier validated entries in the same batch are available to subsequent
calls, but the batch remains uncommitted until all entries pass. The registry has
no evaluator answers. It lets a model bind natural corrections to an existing
source/claim ID. It is a bounded-history implementation, not token-budget-aware
retrieval; a provider must report a context-size failure rather than silently
drop evidence.

Before the provider runs, an `extraction_started` audit entry records the exact
source, contract, provider declaration and call ID. Completion records the raw
JSON response or exception type/message. Optional JSON-serializable
`extractor.last_call` is copied as `provider_capture`, supporting runtime prompt,
response, submission, usage, and artifact references. Credentials should never be
placed in that metadata. Non-JSON provider metadata is flagged, not represented
as valid capture. A process crash can leave a started call or received batch
without a terminal status; this means incomplete work, never accepted evidence.

## Source-bound response schema

Every response requires both arrays, even if empty:

```json
{
  "schema_version": "mc-extraction/1",
  "source_id": "source-17",
  "claims": [{
    "id": "door-state",
    "subject": "door-7",
    "predicate": "open",
    "value": false,
    "scope": "site-a",
    "valid_time": [10, 20],
    "revision": 3,
    "quote": "Door 7 remains closed from time 10 until time 20."
  }],
  "aliases": [{
    "id": "door-name",
    "alias": "west entrance",
    "entity": "door-7",
    "scope": "site-a",
    "valid_time": [10, 20],
    "revision": 1,
    "quote": "Door 7 is the west entrance during this interval."
  }],
  "omissions": []
}
```

The sample quotes must actually occur in the input content. IDs are unique
within the source across claims and aliases. `value` can be any JSON value.
`scope`, subject/property/name fields and quotes are nonempty strings.
`valid_time` is an explicit half-open `[integer_start, integer_end_or_null]`
interval; an end must exceed the start. `revision` is an explicit integer.
Optional `omissions` is a list of explanations and `provider_metadata` is a JSON
object. Unexpected schema fields are rejected.

Claim validity and revisions must be justified by content. Unknown time is not
defaulted to an infinite interval, and delivery time is not occurrence time. The
provider can omit an unsupported claim and explain why. The structural validator
requires exact quote presence but **does not establish semantic entailment**,
temporal interpretation, correct identity, or reliable model behavior. Semantic
extraction fidelity needs independent review and real runtime qualification.

All extracted claims and aliases are native `proposal` events: asserted,
provisional, trust unreported, never measured or promoted to validated. The raw
record has no operational assertions. Each proposal retains its original model
declaration, exact supplied contract, source record reference, and extraction
contract version. Atomic assertions retain their exact source citation and the
original extracted claim. A source can remain accepted with zero operational
claims, preserving omissions without inventing knowledge.

## Revision, correction, identity and queries

Within one source stream and the same entity/property/scope, native integer
revision keys order writes. Arrival order never overrides them. Equal revisions
retain competing values; independent source streams remain independent. A late
lower revision cannot replace a higher revision. Expiry of a later revision does
not resurrect an earlier value. Stale native rows retain their historical value
and support but are not established.

A claim may add `correction_of: {"source_id": "earlier-source", "claim_id":
"earlier-local-claim"}`. The target must exist in accepted sources or the current
validated batch, have the same stream/entity/property/scope, and have a lower
revision. Wrong-entity, wrong-scope and cross-source corrections are rejected.
The correction never deletes the old input. Higher source-local revisions may
also express ordinary updates without a correction pointer.

Query schema is `{id, subject, predicate, scope?, value_path?}`; scope defaults to
`shared`, and optional `value_path` selects a dotted object field using the native
query operation. Semantic scope is encoded in the native predicate selector, so
facts in another scope cannot satisfy a query. All assessments here use the
native `shared` reference point. This is not a general multi-observer visibility
mapping.

Aliases resolve **query subjects** one hop to literal canonical entity IDs in
the same semantic scope. Claims keep their literal subject; the pipeline never
retroactively merges entities or silently canonicalizes ambiguous claim text.
The provider must use a canonical subject only when the source supports it.
At each evaluation, alias revisions and validity select current targets. A
unique active target resolves the query. Multiple active targets are ambiguous;
no active target after an alias declaration is unresolved. Both produce a native
unresolved selector with no factual support. Native alias-query annotations and
the recorded semantic context preserve the identity evidence. They do not
fabricate operational claim support. Transitive aliases, alias-to-alias chains,
entity merges, probabilistic identity and automatic name normalization are not
implemented; encountering such an in-envelope requirement remains a transfer
failure under the separately frozen scope rules.

## Atomicity, custody and limits

Before provider calls, the complete JSON batch is copied into the audit, including
malformed source envelopes. Non-JSON Python objects are outside this API. All
responses, corrections, the full candidate native history, and its compiler
result are validated before an accepted history mutation. The session builds the
candidate using the real `History.append` and `Compiler.compile`, then stores its
events, native snapshot, accepted sources, session envelope and acceptance audit
in one SQLite transaction. Rejection cannot leave a partial accepted history.

The audit hash chain, native history hash chain, source payload digests, native
snapshot digests, complete session-envelope custody seals and SQL update/delete
guards are verified on reads/reopen. Evaluation time is checked against the
native world, and native prefix/head references must still exist in history.
The accepted source and saved-envelope sets must exactly match their audit
custody seals, detecting deletion of a source row or the latest envelope even
when an earlier envelope remains. Seals cover query metadata and all saved
execution statistics as well as the world itself.
An optimistic transaction head check rejects a concurrent writer rather than
clobbering a different history. No automatic retry discards or masks a provider
call. This is local integrity and crash protection, not a signature, immutable
remote log, OS sandbox, or defense against a database owner who rewrites all
corresponding data and hashes.

`audit()` returns `sources`, `batches`, completed `extraction_calls`, `executions`, and the full
ordered `entries` (including started calls). Rejected batches retain raw custody
and provider evidence while `current()` stays at the last accepted snapshot.
Native replay remains available through `History(directory/history.sqlite3)`.
The implementation scans bounded history and audit; scalability claims are not
made. Actual native reuse statistics are preserved, with full recomputation when
the semantic context or evaluation time changes.

Each execution records its actual native `execution_stats`, checkpoint, time,
snapshot ID, and a unique execution ID. Nanosecond timings use `perf_counter_ns`:
`compile_elapsed_ns` covers the compiler call; `history_clone_elapsed_ns` covers
loading/rebuilding the candidate history, context selection and appended inputs;
`verification_elapsed_ns` covers the initial session integrity check. Scan counts
give the retained prefix length, compiler input history length, and the history,
audit, and snapshot entries examined by initial verification. These are bounded
input sizes, not CPU instruction counts or a claim that core append validation
visits each event only once. The audit status `candidate_compiled` establishes
execution, not admission; a successful batch acceptance separately links its
execution ID. This entry is written before the final transaction, so a concurrent
head rejection cannot erase completed computation. Provider token usage is
recorded only when the provider exposes it in captured metadata.

Verification commands (PowerShell, using the supplied runtime):

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -X utf8 -m unittest discover -s semantic_core/mc_world/tests -p test_pipeline.py -v
python -B -X utf8 -m unittest discover -s semantic_core/tests -v
python -B -X utf8 -m unittest discover -s semantic_core/mc_world/tests -v
```
