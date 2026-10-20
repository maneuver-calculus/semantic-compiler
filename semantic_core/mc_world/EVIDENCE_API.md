# Evidence interface and transfer scope

`mc_world.evidence` implements a deterministic offline retrieval component. It is
not an OS sandbox, participant runtime, oracle, or proof of complete model-call
capture. Keep its directory, object, host methods, source registry, and code
outside participant mounts. Expose only the four retrieval methods through a
separate broker. `release` and `audit` are evaluator-only.

## EvidenceService

```python
service = EvidenceService(directory, sources, arm="mc", max_calls=150)
service.release(0)                    # host only
response_text = service.read("s-1")
index_text = service.list_sources()
matches_text = service.search("endpoint status")
records_text = service.request("id:s-1")
records_text = service.request("endpoint status")
private_capture = service.audit()     # host only
```

`arm` is exactly `mc` or `control`. Both arms use identical retrieval rules and
source bytes. The initial checkpoint is -1: nothing is released until the host
calls `release`. Release checkpoints are nonnegative integers, monotonic across
restarts; repeated checkpoints are allowed and recorded. Release logs register
every available source, including sources never consulted.

Each raw source is `{id, content, available_at, media_type?, source_system?}`.
Unknown fields are rejected. Content is UTF-8 text, including its original line
endings. `available_at` is a nonnegative integer. Optional defaults are
`text/plain` and an empty source-system string. IDs are case-sensitive, 1–128
ASCII letters/digits/underscore/dot/hyphen, beginning with a letter or digit,
without `..`. IDs are opaque registry keys, never paths. A source version needs
a new ID. Identical deliveries of one ID are retained in the frozen manifest
and counted separately, but indexed once. An ID collision in content, timing,
or metadata rejects initialization. Distinct IDs with identical content remain
distinct source identities; content hashes permit duplicate-content accounting.

All retrieval methods return strings. JSON uses ASCII escaping and sorted keys;
raw `read` text remains unchanged. Encode responses with UTF-8 for the exact
captured interface bytes; transport framing is the broker's separate charge.

| Method | Matching | Return |
| --- | --- | --- |
| `list_sources()` | All released records, sorted by ID | Canonical JSON array of mechanical index entries; `[]` when none |
| `read(source_id)` | Exact safe, released ID | Original source content, without framing or newline changes |
| `search(query)` | Lexical AND of nonempty Unicode alphanumeric tokens after casefolding, against raw content only | Canonical JSON array of mechanical entries |
| `request(query)` | `id:ID` means exact-ID lookup; otherwise the same lexical AND rule | Canonical JSON array of mechanical entries plus their complete `content` |

No stemming, synonym expansion, domain interpretation, suggested requests,
semantic ranking, wildcard, human routing, or model routing occurs. Ordering is
by source ID. Empty/tokenless lexical queries do not match everything. Exact-ID
request syntax is explicit so an unreleased ID cannot change the lexical
fallback behavior. `search` indexes content only, not private metadata.

Index entries contain `id`, `media_type`, `source_system`, UTF-8 `byte_length`,
and content `sha256`. They contain no future schedule or semantic fields. All
unknown, future, or invalid exact IDs and unmatched queries return exactly:

> No additional responsive record is available through this interface.

This statement does not establish that an event did not happen. Private audit
reasons distinguish invalid, unknown, and unreleased IDs; participant responses
do not. Source content is untrusted evidence and never executed as instructions.

Every retrieval attempt uses one call, including unmatched or malformed
JSON-valued arguments. After `max_calls` accepted attempts, subsequent attempts
are durably captured but return `Evidence interface call budget exhausted.`
They disclose no records. Call ceilings survive reopening and simultaneous
service instances. This ceiling covers this evidence service only; the outer
runtime must aggregate all other model/helper/tool calls, tokens, and storage.
`release` and `audit` do not consume participant tool-call budget.

## Capture and integrity

The evaluator directory contains `evidence.manifest.json` and
`evidence.sqlite3`. The manifest freezes version, arm, call ceiling, all source
deliveries, and corpus hash. It includes unreleased raw evidence and is private.
Mutable caller source dictionaries are copied on initialization. Reopening with
a changed corpus, delivery multiplicity, arm, or ceiling fails. Source input
order is normalized by ID. Removing one custody file fails closed.

SQLite transactions serialize operations across service instances. Each event
extends a hash chain and its durable head in the same transaction. Every
operation replays all captured responses against the frozen corpus before
returning new evidence. Captured-payload edits, deleted event tails, manifest
drift, and invalid release chronology fail with `EvidenceIntegrityError`.
Initialization or storage failures do not yield uncaptured source responses.

Audit returns `events`, `capture_head`, `corpus_sha256`, checkpoint,
`released_source_ids`, source delivery/unique counts, attempted/accepted calls,
and response/source exposure byte totals. Call events include exact parsed
`arguments`, method, checkpoint, matched IDs, private reason,
`response_base64`, `response_sha256`, `response_bytes`, `returned_spans`,
`truncated:false`, and the evidence-interface delivery channel. Raw source spans
are half-open UTF-8 byte ranges with source hashes. Reads/requests expose full
content; index responses expose only metadata. Request content is transported
inside canonical JSON, so wire-response bytes and decoded raw-source exposure
bytes are deliberately separate quantities. Events allow within-checkpoint and
across-checkpoint analysis. The simple repeated-source total is per source ID;
cross-ID duplicate content, roles/contexts, derived quotations, broker framing,
and end-to-end delivery receipts require the outer capture ledger.

The chain is tamper-evident against corruption, not an authenticated append-only
storage service. An adversary who can replace all custody files and their head
can roll back/rebuild a self-consistent history. The evaluator must preserve an
external trusted head/manifest and enforce filesystem/process isolation. A
recorded response proves service-return bytes, not that a participant consumed
them or that an outer transport delivered them after a crash. Replay is linear
in the accumulated capture; no large-corpus performance claim is made.

## Frozen transfer scope

```python
envelope = freeze_envelope(path, expected_sha256=frozen_manifest_digest)
classification = classify_scope(requirements, envelope)
result = evaluate_transfer(classification, envelope=envelope, supported=False, succeeded=False)
```

The frozen v0.2.1 envelope SHA-256 is
`d80f0084d94d680445d3d2a9fbd9c99f596536e68370c4e2b5b4531096473b66`.
`freeze_envelope` verifies exact bytes, schema, and the declared pre-authoring
flags. `FrozenEnvelope` retains immutable raw bytes and the pinned hash. This
checks the declared chronology; proving author isolation and actual start time
requires the independent author access/input manifest. No blind transfer case
was authored by these modules or tests.

An independent evaluator must record all eight requirement fields explicitly:

```json
{
  "capabilities": ["time_bounded_state", "operational_decisions_from_evidence"],
  "input_formats": ["text/plain"],
  "domain": "cybersecurity",
  "offline": true,
  "finite": true,
  "source_cited": true,
  "acyclic_support": true,
  "decision_operators": ["all", "any", "explicit_negative"]
}
```

`capabilities` use the abstract envelope vocabulary, not implementation feature
names or observed behavior. Each requested capability must be in the frozen
claimed list. Formats use the frozen format list. The remaining fields express
the envelope's finite offline cybersecurity scope with source-cited propositions,
acyclic dependencies, and bounded all/any/explicit-negative decisions. Empty
operators are permitted when a case requires no decision connective. Unknown
fields, omitted fields, and nonboolean bounds are rejected. Runtime support,
performance, case IDs, entity names, and predicate names are not scope inputs.
New entities/predicates and new combinations within an abstract capability
remain in scope; an unsupported implementation construction cannot be relabeled
as a new external capability.

Classification is an immutable `ScopeClassification` mapping, retaining one
canonical JSON receipt. It includes normalized requirements and their hash, the
exact envelope hash/ID, scope status, and any outside requirements. Nested reads
return detached values. Use `classification.as_dict()` or `.canonical_json` to
persist the receipt. Runtime outcomes are attached only afterward by
`evaluate_transfer`, which requires the frozen envelope and rederives the entire
classification before accepting a result. Missing/fabricated receipts, altered
scope statuses or hashes, and a different frozen envelope are rejected:

| Scope | Implementation/observed result | Transfer result |
| --- | --- | --- |
| `IN_SCOPE` | Unsupported or unsuccessful | `TRANSFER_FAILURE` |
| `IN_SCOPE` | Supported and successful | `TRANSFER_SUCCESS` |
| `OUT_OF_SCOPE` | Any | `TRANSFER_NOT_EVALUATED` |

These host functions do not choose or replace cases. Preserve the original
classification and requirement hash before running the case. An easier case
cannot substitute for an in-envelope failure. Custody invalidity is a separate
gate status, not an implementation-support flag or scope reclassification.

## Verification

Tests use actual temporary files and SQLite with no service mocks. The first
RED run observed 10 evidence and 6 scope failures due to absent components.
The first implementation run found Windows SQLite handles left open during
initialization/one test's direct tamper injection. Both handle lifetimes were
fixed with explicit `closing`; the subsequent evidence run passed all 10, and
the scope run passed all 6. A second RED cycle exposed uncaptured malformed
Unicode requests and direct-construction bypass of envelope chronology checks.
Canonical JSON escaping and validation on every envelope use address those
failures. Independent review then demonstrated mutable/fabricated scope receipts
could evade failure. Two additional RED tests confirmed that issue before the
immutable receipt and frozen-envelope rederivation repair. The final
service/scope suites have 11 and 10 tests. These are engineering
probes, not scored agents or
scored transfer cases.

With `PYTHONPATH=semantic_core` and `PYTHONDONTWRITEBYTECODE=1`:

```text
python -m unittest discover -s semantic_core/mc_world/tests -p test_evidence.py -v
python -m unittest discover -s semantic_core/mc_world/tests -p test_scope.py -v
```
