# Closed host broker — development boundary

`WorldBroker(directory, sources, *, arm, extractor=None, max_calls=150)` connects
the maintained-world components to a serial participant tool transport. `arm` is
`mc` or `control`. MC requires a declared extractor; control cannot receive one.
The directory, frozen raw corpus, extractor, release clock, state paths and trusted
callbacks belong to the host. The participant receives only `tool_definitions()`
and `dispatch(method, arguments)`. Never expose the broker object, filesystem,
`release`, or `audit` through generic reflection or execution tools.

```python
broker = WorldBroker(host_directory, frozen_sources, arm="mc", extractor=provider)
released = broker.release(0)  # host only; check released["ok"]
schemas = broker.tool_definitions()
reply = broker.dispatch(tool_name, tool_arguments)
capture = broker.audit()     # host only
```

Every participant reply has `ok`, `call_id`, `call_number` and the host's integer
`checkpoint`, plus `result` or a bounded `error`. Return the JSON reply through the
runtime transport and capture its actual wire framing separately. Only the tool
name whitelist for the selected arm is dispatched; method names never trigger
`getattr`, path traversal, code evaluation or Python execution.

## Participant surface

| Tools in both arms | Arguments |
| --- | --- |
| `list_sources`, `list_notes` | `{}` |
| `read` | `{source_id}` |
| `search`, `request` | `{query}` |
| `write_note` | `{note_id, content}` |
| `read_note` | `{note_id, version?}` |
| `commit` | `{commitment}` with exactly the five shared fields |
| `publish` | `{commitment_id, prose}` |

Notes are ordinary text available to both arms. Each write appends a retained
version. Reads default to the latest version; lists contain latest note metadata
and hashes. IDs are opaque ASCII identifiers, never file paths. Note text and
every publication attempt, including pre-commit prose, are captured. A note does
not replace the explicit pre-prose commitment.

| MC-only tools | Arguments |
| --- | --- |
| `ingest` | `{source_ids: [exact_released_id, ...]}` |
| `query` | `{queries: [native_query_selector, ...]}` |
| `catalog` | `{source_id?, subject?, predicate?, scope?, offset?, limit?}` |
| `inspect` | `{assessment_id}` |
| `current` | `{}` |
| `reassess` | `{recommendation_id}` |

MC's `commit` also requires `decision_rule` and `decisive_conditions`, using
[DECISION_API.md](DECISION_API.md). Control's schema has no such fields. Tool
schemas carry the generic query/decision grammar without domain facts or worked
benchmark cases. Nested rule shape is checked by the bounded decision evaluator.
Unknown tools, cross-arm tools, extra top-level arguments and malformed arguments
are rejected and charged.

Ingestion never accepts participant raw content, proposals, clock values, snapshot
IDs, paths or callbacks. The host validates the entire requested ID batch against
the frozen released corpus, then reads each source through the evidence service.
It checks the private delivered-source identity/acceptance and exact bytes before
passing the original raw envelope to `WorldSession`. Merely matching an error
message's text cannot bypass the evidence budget. Duplicate deliveries preserve
ordinary read exposure while native ingestion stays idempotent. Query selectors
are participant-selected and immutable; the extractor remains generic.

`catalog` exposes only actually accepted admissions. Use its exact subject,
predicate, scope and scalar value path to construct a query; do not guess those
names from prose. Pages contain at most 25 scalar entries and return an explicit
next offset. Arrays and object keys containing dots are marked unsupported for
native scalar selectors. Long values may be explicitly previewed rather than
presented as exact query values. Filtering and paging do not ingest a source,
compile state or expose future/unaccepted records.

The engineering transport groups catalog fields under claim metadata in
`result.claims`; the broker's underlying catalog contains `entries`. Its concise
state and decision views preserve scalar values, qualification differences,
assertion identities and separate support environments using documented defaults.
Do not treat an omitted field as false. `inspect` returns the complete current
assessment, receipt, exact registered query and query-resolution details. Full
underlying responses remain in host audit. See the versioned participant
instructions and `views.py` for the exact projection contract.

After ingestion or new queries change a snapshot, reassess an existing rule before
committing it against that snapshot. The submitted common action and status must
exactly match the selected rule branch; paraphrase in the published prose if
needed. Known stale-snapshot, empty-state and branch-mismatch errors provide
actionable hints without relaxing their checks.

## Clock, budget and durable capture

Only `release(checkpoint: int)` advances the release prefix. It advances the MC
evaluation clock with an empty-source update when a world already exists; newly
released sources still require explicit ingestion. Every later operation checks
that broker, evidence and world clocks agree. If a release fails after only one
component changes, subsequent operations fail closed even in the same process.
The host must inspect/reconcile the retained failed attempt; it cannot continue
by ignoring `ok:false` or silently recreating the run.

The total broker budget charges every dispatch attempt, including notes, MC
operations, schema failures and exhausted calls. It survives restart. The evidence
service retains its own counter: one ingestion can make several evidence reads.
The outer runtime must also account for model, helper, script and transport calls;
the broker counter is not an all-provider billing or cost total.

`broker.manifest.json` pins arm, corpus digest, budget and extractor declaration.
`broker.sqlite3` retains a hash chain, separately checked durable head, SQL
UPDATE/DELETE guards, exact parsed requests, result/error JSON, response hashes
and byte counts, epoch timestamps and measured pre-write durations. A started
operation is committed before component side effects. Completion is durable before
returning the reply. Any unpaired start prevents new operations/reopen from silently
retrying a possibly completed effect. A serial lock protects one instance; the
durable pending operation prevents another instance/process from starting a
concurrent operation. Components still reside in separate databases; there is no
distributed transaction across them.

Unexpected exception diagnostics remain private in the capture; participant replies
carry a generic failure message. Known broker schema/budget rejections carry safe
messages. Host `audit()` exposes the full broker, evidence, world and decision
captures and constructor decision-verification costs. Transport delivery after a
host crash, provider internals, and full operation latency including SQL commit
require additional runtime capture.

## Observed tests and limits

The initial RED command failed because the broker module did not exist. Further
RED probes reproduced partial-release future exposure, private exception path
leakage, and a source whose text matched an exhausted-call message bypassing read
acceptance. The fixes were tested using real SQLite services/native worlds; faults
are explicit development injections. The suite covers both-arm retrieval parity,
closed routing, frozen source ingestion, ordinary notes/version handoff, inherited
reassessment, clock expiry, restart budgets, capture tampering and pre-commit prose.

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -X utf8 -m unittest discover -s semantic_core/mc_world/tests -p test_world_broker.py -v
```

The broker is a development API boundary, not OS/filesystem isolation or semantic
extraction certification. The separate isolated runtime supplies tested route
restrictions, aggregate model/helper budgets and captured scored E1 histories.
The runtime's ordinary script facility is separate; the broker does not add
unsafe Python execution. See the current yardstick reports for actual execution
evidence and remaining defects. A privileged owner replacing all hashes and
custody files is outside local tamper detection.
