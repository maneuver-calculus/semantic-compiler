# Preformal ORION extension — mc-adapter/1.1.0

Publication derivative (r2): provider names, capture fields and archive paths use neutral identifiers. Historical version and acceptance statements below describe the recovered interfaces; they do not qualify this derivative as an operational adapter. The original authority guards remain in place.

This additive adapter mapping supports the eight registered ORION v0.3.1 defender
frontiers, T0→T1→T2→T3→T4→T5→T6→T7. It calls the accepted `mc-mvp-core/1.0.1`
without changing a core file, schema, frozen contract or C0/C1 A/B protocol.
It is a qualified synthetic source-report path, not a real execution provider integration.

## Exact current release interface

Provide one directory containing **only** `orion.zip` and `manifest.json`.
The manifest schema is:

```json
{
  "schema_version": "mc-adapter.orion-release.v1",
  "source_type": "DRY_RUN_STUB",
  "orion_version": "0.3.1",
  "frontier": "T2",
  "reference_point": "defender",
  "orion_sha256": "fb865354d659df021a77ee520f45330e76eb232cc04a8b1150ed9968b01b963c",
  "record_time_through": "2026-10-20T13:36:00Z"
}
```

`frontier.REGISTRY` pins exact ZIP bytes, stage, predecessor, time boundary and
member count. All eight pins were supplied by WS7 from the accepted WS3 builder's
emitted current caller ZIPs. Runtime never imports or reads that builder, original
private ZIP, evaluator registry, oracle, report or sibling release. Metadata is
also checked against the ZIP's current evidence manifest and exact member set.
Duplicate/private JSON fields, unsafe ZIP paths, links/reparse points, extra
release files and unregistered bytes fail closed. `expected_stage` is mandatory;
a registered future ZIP cannot satisfy an earlier release request.

The old `release.check_orion`, `load_release` and C0→C1 transition checks are
unchanged: those continue rejecting later ORION frontiers. Do not relabel a
frontier sidecar result as an `mc-eval.capture.v1` record.

## Operations

```python
from mc_adapter import (
    load_orion_frontier, begin_orion_frontier, advance_orion,
    save_frontier_session, load_frontier_session, explain_frontier_result,
)

t0 = load_orion_frontier(current_t0_directory, expected_stage="T0")
s0 = begin_orion_frontier(t0, evaluation_time=1792512000)
j0 = save_frontier_session(s0, new_t0_output)

# Only when T1 is actually released:
t1 = load_orion_frontier(current_t1_directory, expected_stage="T1")
s1 = advance_orion(s0, t1)
j1 = save_frontier_session(s1, new_t1_output, previous_journal=j0)
```

- `load_orion_frontier(directory, *, expected_stage) -> OrionFrontier`: detached
  immutable current ZIP/manifest bytes and exact registry validation.
- `begin_orion_frontier(frontier, *, evaluation_time, base_session=None)`:
  T0 only. Returns `FrontierSession` with canonical History, native World IR,
  current source-document state and source-selection state. With an existing
  frozen-profile Session, it clones that exact History and appends the new
  context. The base World IR is recompiled and checked first; its original prefix
  and session remain unchanged. Without a base it uses the same core with a
  new ORION-only History, not another engine.
- `advance_orion(session, frontier)`: registered next stage only. Revalidates the
  prior World IR and recorded frontier/source state, clones its History, appends
  changed source members and mappings, and invokes actual `Compiler.incremental`.
  Duplicate, skipped, regressed or misbound stage transitions are refused.
- `save_frontier_session(session, new_directory, *, previous_journal=None)`:
  exclusive native/world/history/source-state artifacts and hash-linked journal.
  Prior journal hashes, stage and semantic-history prefix must match before write.
- `load_frontier_session(directory)`: verifies journal and artifact hashes and
  reconstructs detached source state from canonical History.
- `explain_frontier_result(session, result_id)`: exact qualified row, full atomic
  supports, recursive premise receipts, raw source-member envelopes, recorded
  context and snapshot identity. Examples: `shared:frontier.retrieval`,
  `shared:frontier.effect`; source-currentness IDs are available in
  `native.source_claim_revisions[<source ID>].currentness.id` (prepend `shared:`).

The CLI only consumes a single current release and its own prior output:

```powershell
& $py -m mc_adapter.frontier_cli --release <T0-directory> --expected-stage T0 --output <new-T0-output> --evaluation-time 1792512000
& $py -m mc_adapter.frontier_cli --release <T1-directory> --expected-stage T1 --output <new-T1-output> --previous-output <T0-output> --evaluation-time 1792512000
```

Continue the registered sequence. The explicit verification time is
2026-10-20 16:00:00 UTC; no wall clock or timestamps unlock a future release.
The CLI is not an OS sandbox. WS7 remains responsible for delivery isolation.

## Mapping rules and scope

`mc-adapter-orion-frontier/1.1.0` is stored in complete core History contexts.
Generic selectors copy source records by declared `predicate`/`type` equality,
explicit `supersedes`/`contradicts` field presence, or independent outcome field
presence. They use no source record, scenario or person ID lookup table.
Raw source members and original fields/caveats/timestamps remain immutable.
Exact source-member lineage accompanies normalized atomic field assertions.

Each selected source-report set has a generic core query. Nonempty supported
sets project to `SOURCE_REPORT_SUPPORTED`, with full trust, validation and other
dimensions, atomic environments and receipts. Empty current sets remain UNKNOWN
about the underlying event. This never means a missing event or test failure.
The declared stage-order domain only orders successive source-document snapshots;
it does not order competing world facts or use arrival order as a truth tiebreak.

The finite current-source-record member is also an explicitly enumerable scope
for **source-claim currentness only**. When an analytic `personally_operated` claim
first enters the released source, the adapter appends rules parameterized by that
supplied source ID. It retains the asserted claim, separately maps explicit
`supersedes` references, records completeness of that member's edge enumeration,
and uses core `absence` plus `policy` to derive:

- `PROVISIONAL_SOURCE_CLAIM_CURRENT`: that source claim exists and the current
  released record set supplies no explicit supersession edge for it.
- `SOURCE_SUPERSEDED`: a released source record explicitly supersedes that claim.

Neither status establishes personal operation, the truth of a replacement claim,
or a false premise. The original source assertion is retained and stays explainable;
its status as a current source interpretation changes. Completeness does not cover
the world, private records or future releases. Removal of a tracked claim or
supersession in a later registered view is refused rather than silently resurrected.

The T1 record IDs were unavailable at T0. Adding their currentness rules therefore
appends a new context at T1, which correctly causes core cache invalidation there.
Unchanged conclusion values/dimensions/supports remain equal; their context receipts
change. T2 then reuses the unchanged authentication row including its receipt.
All new rule bodies remain in History for exact prefix replay. The adapter does
not promise cache reuse across a context revision.

## Meaningful qualified revisions

- T0 supplies an alert association and attribution caveat, not the later Alice
  operator analytic claim. No T0 personal-operation conclusion is invented.
- T1 supplies that provisional source claim. T2 explicitly supersedes it. The
  core-derived currentness changes while its original claim/receipts and the
  separate authenticated-session evidence remain intact.
- T3 adds a supplied retrieval relation: it supports delivery through a session
  with the source caveat that ultimate human control/onward delivery is unproven.
- T4 reports execution and effect. Withheld telemetry/detector fields stay UNKNOWN.
- T5 reports telemetry true and detector false; these remain independent.
- T6 appends a synthetic control-change record. It does not rewrite old trial data.
- T7 adds a distinct trial reporting executed=true, effect=false, visibility=true,
  detector=true, validation=true. Old trial reports remain present under their
  own record IDs. No scenario-wide overwrite or causal efficacy claim is made.

Outcome selectors retain event/source/scenario IDs, time and notes and extract
only their own supplied boolean field. A missing field never defaults to false;
false detector match is not inferred from telemetry. No query-performed status or
complete MC test receipt is invented. All raw inputs remain asserted synthetic
reports; derived relations are qualified core query/policy results, not measured
facts. Native outcomes, validation reports and control-change reports are distinct.

## Preservation and validation

Version 1.0.0 source/result was sealed before editing in
`ws5/history/adapter-1.0.0/source-and-result.zip`, SHA-256
`0e3c1751023a54378287cd89078d2455745319896b025739287d894063420419`.
Its preservation manifest records all original source hashes and 105 prior evidence
files. New version verification compares all eight frozen-profile captures and
their native/journal artifacts byte-for-byte with v1, alongside source-core hashes,
full incremental/clean World IR equality, all historical prefixes, current-only
reads, negative release/stage cases and versioned source-claim revision tests.

```powershell
& $py -m unittest mc_adapter.tests.test_frontier -v
& $py -m mc_adapter.verify --output <new-capture-regression-directory>
& $py -m mc_adapter.verify_frontier --output <new-frontier-directory> --regression-output <new-capture-regression-directory>
```

These are preformal adapter tests. WS7 independently owns integration, provenance
adjudication and any experiment claims; no evaluator-private source enters runtime.
