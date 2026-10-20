# WS5 local boundary — package mc-adapter/1.1.0

Publication derivative (r2): provider names, capture fields and archive paths use neutral identifiers. Historical version and acceptance statements below describe the recovered interfaces; they do not qualify this derivative as an operational adapter. The original authority guards remain in place.

The C0/C1 capture profile below remains **1.0.0**, with byte-identical capture
behavior and producer identity. The additive preformal ORION T0–T7 source-report
and source-claim revision API is documented in `FRONTIER_API.md`; it emits native
sidecar results and does not change the frozen WS6 A/B protocol. Version 1.0.0
source and its original manifest are sealed under
`excluded-research-fixtures/agent-output/ws5/history/adapter-1.0.0/`.

This package is a `DRY_RUN_STUB` boundary over accepted `mc-mvp-core/1.0.1`.
Its core manifest is pinned to
`b4d0a216a436a50721699f5fd1b433f22d63568d2b410d84a3a6261a52188b6e`.
No core file, schema, fixture or original manifest is changed. The separate
adapter manifest covers this package. Real execution provider transport, execution provider assets,
authorization and final CTI remain `DEFERRED_EXTERNAL_DEPENDENCY`.

## Runtime

Python 3.12, standard library only. Put `semantic_core` and the workspace root
on `PYTHONPATH`; the unchanged A path imports `experiment_harness.contract_stub`.
No evaluator module is imported by the runtime. No language model is invoked;
capture `model` and `effort` are null. Authoring agent identity is not runtime
producer identity. No costs, tokens or latency measurements are invented.

```powershell
$env:PYTHONPATH = "$PWD/semantic_core;$PWD"
$py = '../mc-alpha-env/Scripts/python.exe'
$release = 'excluded-research-fixtures/agent-output/ws6/validation/contract-self-test-v1/DRY-RUN-MISSION-001/public'
& $py -m mc_adapter capture --condition B --release "$release/C0" --output ./new-run/B-C0 --run-id example-001 --evaluation-time 1790686800
& $py -m mc_adapter capture --condition B --release "$release/C1" --output ./new-run/B-C1 --previous-output ./new-run/B-C0 --run-id example-001 --evaluation-time 1790686800
```

Repeat with `--condition A`, its own `A-C0` predecessor and the **same release,
run ID and evaluation time**. Output directories must not exist. C1 rejects
cross-condition, changed run, changed producer, changed mission/catalog/ORION,
or changed evaluation time. No capture from the other condition is consumed.

## Programmatic operations

- `load_release(directory) -> PublicRelease`: only the current directory's exact
  `input.json`, `orion.zip`, `manifest.json` are read as inputs. Returns immutable
  byte fields; `.data` and `.manifest` produce detached objects. Validates hashes,
  duplicate keys, bounded synthetic structure, release timing, private fields,
  exact registered ORION pin/member inventory, links and reparse points. Source
  metadata paths are strings and are never dereferenced.
- `compile_world(release, *, evaluation_time, history=None, previous_world=None,
  previous_release=None) -> Session`: accepted Compiler invocation and snapshot.
  Explicit epoch-seconds evaluation time is required. Optional prior history is
  only accepted when its entire prefix equals the deterministic C0 mapping and
  its recompiled world equals the supplied prior world. A standalone clean C1
  compile is supported for verification; a C1 capture still requires C0 lineage.
- `evaluate_mission(native_result) -> dict`: named source-content projection of
  core assessments only. The result carries hypothesis/interpretation, supplied
  mission questions, side-by-side scenario details, prerequisites, unknowns,
  conflicts, qualifications, native references, refusal causes and narrative.
- `ingest_observation(session, observation, current_release) -> Session`: requires
  exact membership in the C1 release; clones C0 history, appends the report and
  invokes incremental compilation. The original session remains unchanged.
- `explain_result(session, result_id) -> dict`: exact row, complete atomic support,
  source envelopes, recursive premise receipts, context and snapshot identity.
  Example ID: `shared:observation.effect` or `shared:candidate.0`.
- `make_capture(session, run_id, previous=None) -> mc-eval.capture.v1`: B producer
  identity, canonical prior capture hash, common cautious result projection.
- `runner.capture_run(...)` / CLI: A imports the exact WS6 pure baseline; B calls
  the core. Stores request, input, manifest, capture, native response, B World IR
  and B History, plus an exclusive hash-linked journal. `runner.read_bundle()`
  checks the journal and all current artifact bytes before returning data.

`Session` contains `.history`, `.release_data`, `.native`. To reconstruct one for
explanation, use `History.read(bundle/'history.json')`, the saved `current-input`
and `native` objects after `read_bundle()` verifies their hashes. World snapshots
are canonical saved JSON; native contains the snapshot ID and execution stats.
`History.save_snapshot(world)` can register a loaded world before `History.replay`.
The verification program also reconstructs C0 directly from the saved C1 prefix.

## Mapping and epistemic scope

`mc-adapter-dry-run-mapping/1.0.0` stores all actual query/all/identity-join rule
bodies in canonical History context. There is no inference in response text and
no import of S17/macro answer fixtures. Mission and both catalog entries become
source envelopes and separately addressable fields. Every ORION JSON/JSONL row
retains its member/index, full content, timestamps, source visibility and notes.
They are **claims about supplied source content**, not admitted host truth.

Catalog BLOCK/ALLOW token parsing is `catalog-declaration-parser/1.0.0` and keeps
the exact declaration alongside its token. Selection uses literal requested
scenario identity and the core `all` identity join. It claims candidate status,
never semantic equivalence or real execution provider support. Unknown tokens and ambiguous
values remain UNKNOWN/refused. Catalog prerequisites never satisfy occurrence
queries. Supplied interpretation remains labeled `SUPPLIED_SYNTHETIC_INTERPRETATION`;
evidence requests are `SUPPLIED_MISSION_QUESTIONS`, not proven discriminators.

Observation fields are independently asserted: execution status, behavioral
effect, telemetry status and references, detector query status and outcome.
Their source says synthetic and lacks a complete test receipt. No measured
assertion or `compare` enforcement-mismatch result is manufactured. A supplied
ALLOW beside conditional BLOCK is not proof of enforcement failure.

Atomic qualifiers preserve unreported trust and provisional validation of source
statements. Full environments, dimensions, receipts, intervals and version data
remain in native World IR. `established` in that IR concerns source-content
support and does not certify an underlying event or real threat fidelity.
Only the shared source-content scope is used; supplied ORION defender visibility
labels are retained as content rather than turned into invented typed posture.

The minimal normalized capture intentionally emits `claims: []`. It preserves
the required supplied source strings and separate source-report values and emits
a native target refusal for additional claims whose richer qualification is not
represented by this minimal profile. No claim-recovery credit or outcome
inference is claimed. Native `qualified_mission_result.comparison_details` keeps
full scenario dimensions and support; capture comparison is `CANDIDATE_ONLY`.

## Time, release and persistence

History `record_time` is **canonical collection sequence**, explicitly declared
in context. It is not a replacement for the source record timestamp. Original
observation ISO record time and its UTC seconds are retained in the envelope;
observation valid time maps exactly to Unix UTC whole seconds `[start, null)`.
Untimed mission/catalog and ORION source-content availability starts at integer
0 with an open end. ORION's original occurrence times stay untouched inside its
rows and are not silently interpreted as macro observation validity.

Evaluation time `1790686800` (2026-09-29 13:00:00 UTC) is an explicit fixture input
after both synthetic observation times. C0 never receives observation payloads
regardless of that evaluation time. ORION remains T0; C0/C1 are separate release
checkpoints, not a chronology invented across the two streams.

Each bundle uses exclusive creation. C1 journal contains the preserved C0 event
and a new event linked by canonical event hash. Events include request, release
pin, versions, producer, artifact byte hashes, `execution provider action: NOT_INVOKED`,
null real execution provider execution reference and separately labeled synthetic report
handles/source IDs. A reported EXECUTED value never means the adapter executed.
Hashes detect changes relative to a saved journal; they are not signatures or
protection against a user who can replace and rehash the whole artifact set.

This loader is an inspected data boundary, **not OS isolation**. Runtime core
code/manifest integrity checks read registered code dependencies. Trusted local
code can still access other disk locations if modified. Model/tool-enabled WS7
runs require an independently enforced allowlist/sandbox and denied-canary test.
Manifests validate consistency, not authenticity of self-authored input manifests;
WS6 custody and exact sealed input digests establish evaluated-run input identity.

## Verification and handoff

```powershell
& $py -m unittest mc_adapter.tests.test_adapter -v
& $py -m mc_adapter.verify --output excluded-research-fixtures/agent-output/ws5/validation/new-run
```

The author verification creates eight capture bundles, per-mission reconstructed
clean/prefix World IR artifacts and equality receipts, explanation examples,
core author test logs and a byte-unchanged WS2 suite rerun in a new output root.
It reads no WS4 evaluator key, WS6 key or evaluator report for response creation.
These are development fixtures, not independently adjudicated efficacy results.
