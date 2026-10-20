# Bounded decision adapter — v0.2.1 engineering implementation

`DecisionAdapter(directory, world_reader=None, snapshot_reader=None)` records a
commitment before accepting prose. Its public calls are:

```python
adapter.commit_control(commitment, checkpoint="checkpoint-label")
adapter.commit_mc(commitment, decision_rule, decisive_conditions,
                  checkpoint="checkpoint-label")
adapter.reassess(recommendation_id, checkpoint="checkpoint-label")
adapter.publish(commitment_id, prose, checkpoint="checkpoint-label")
adapter.events                 # detached, verified ledger records
adapter.verification_stats     # actual reopen snapshot reads, evaluations, duration
```

Both arms submit exactly `recommendation_id`, `action`, `status`, `scope`, and
`key_basis_refs`. The first three are nonempty strings, scope is a nonempty
string/object, and references are a list of strings. Control requires no world
reader, decision rule, conditions, evaluation, snapshot, or graph. It has no MC
extension. Additional submitted commitment fields are rejected rather than
silently trusted.

MC alone supplies a bounded declarative rule and condition selectors. The adapter
loads current values itself. A service wires trusted callbacks to
`WorldSession.current` and `WorldSession.snapshot`; participants cannot submit or
replace these callbacks. Both callbacks are required for MC. The current callback
returns `{snapshot_id, history_id, world, ...}`. The snapshot callback takes an ID
and returns the persisted envelope or native World IR. Snapshot digests exclude
`execution_stats`, matching `History.save_snapshot`.

## Condition and rule grammar

```json
{
  "decisive_conditions": [
    {"id": "selected-condition", "assessment_id": "shared:selected-query", "equals": true}
  ],
  "decision_rule": {
    "version": "mc-decision-rule/1",
    "when": {"condition": "selected-condition", "requires": "true"},
    "then": {"action": "agent-selected-action", "status": "agent-selected-status"},
    "otherwise": {"action": "agent-selected-alternative", "status": "agent-selected-alternative-status"}
  }
}
```

`when` is a leaf as above, `{"all": [node, ...]}`, or `{"any": [node, ...]}`.
A leaf requires either `"true"` or `"false"`; there is no permissive Boolean
negation of uncertainty. Bounds are 32 named conditions, 128 tree nodes, depth 8,
and 1–32 children per operator. All declared conditions must occur in the rule;
every referenced condition must be declared. Rules contain no executable code or
case-specific branches. `equals` accepts a JSON scalar, including strings,
booleans and explicit null. Composite native values require a registered scalar
query projection. Boolean/numeric equality is type-sensitive.

The adapter computes a condition's effective state as `true`, `false`, `unknown`,
`contested`, or `stale`, retaining original values and qualification dimensions.
Supported singleton equality is true and supported singleton inequality is false.
At least one whole support environment must be active, fresh, observable, clear,
available, valid at the native evaluation time, and validated or provisional.
Explicitly untrusted support is unusable. Unreported trust is allowed as a bounded
operational use of source-asserted/provisional evidence; its qualifier remains
unreported, and this does not certify the claim or upgrade trust. This policy is
needed for the pipeline's native proposal interpretation.

Native uncertainty sentinel strings (`Unknown`, `unmodeled`, `unreported`,
`undetermined`, case-insensitive), missing/unusable support, and composite values
remain unknown. Contested and stale states remain explicit. Neither unknown,
contested nor stale meets a true or false prerequisite. `all` is false if any
child is false, true if all are true; `any` is true if any is true, false if all
are false. Other results retain uncertainty, preferring contested then stale then
unknown when several occur. Only true selects `then`. The submitted action/status
must exactly match the selected branch. This validates the submitted rule's
bounded result; it does not establish that the rule or selected premises are
appropriate to the real task.

## Bindings, continuity and capture

The MC extension contains exactly `decision_rule`, `decisive_conditions`,
`state_snapshot`, `condition_state_bindings`, and `rule_evaluation`. Each condition
binding preserves its native assessment, receipt, value, dimensions, reference
scope, evaluation time, history head/prefix, stable history identity and snapshot
identity. Current/persisted snapshot equality, semantic and snapshot digests,
receipt digest, native context/time/fingerprint, and assessment identity are
checked. The native scalar selector and source receipt determine the consumed
value; arguments cannot supply an evaluated value or authoritative binding.

Return values contain a generated `commitment_id`, the five-field `commitment`,
arm/checkpoint/sequence, and MC's extension where applicable. Every replacement
retains `supersedes`. An MC replacement requires a fresh explicit `reassess` of the
previous rule at the replacement checkpoint and actual current snapshot. This
applies even if the new rule removes an old blocker or state happens to be
unchanged. A reassessment preserves old selected conditions, new native bindings,
changed values/states/qualifications, unchanged blockers and the inherited result.
Conditions in an already satisfied alternative subtree are not reported as active
blockers. The amendment record compares prior, inherited and replacement results, rule and
condition changes, and commitment changes. Its generated reason explains the
mechanical revision; it does not claim to recover an author's private rationale.

Changing a recommendation ID cannot skip this obligation. Before any MC commitment
at a changed checkpoint or snapshot, every latest existing MC recommendation must
have a fresh inherited-rule reassessment. Same-checkpoint, same-snapshot independent
new recommendations are allowed. The new commitment retains the IDs of required
inherited reassessments; superseded historical versions do not add obligations.

Publishing requires the operative unsuperseded commitment. MC publishing at a
later checkpoint or changed snapshot first requires a fresh inherited-rule
reassessment. If its action/status changes, a replacement commitment is required.
Any intervening world update invalidates the earlier reassessment binding. Control
publishing requires a commitment at that checkpoint and has no rule obligation.
All publication versions are retained. Free-form prose is labeled
`semantic_consistency: NOT_AUTOMATICALLY_VERIFIED`; semantic reversal in prose
needs the independent frozen scoring/review process. The adapter does not pretend
to infer arbitrary prose meaning.

`decisions.sqlite3` stores a canonical hash chain with SQL UPDATE/DELETE guards.
Rejected operations retain input/error (including ordinary callback exceptions such
as OSError) and any state reads/evaluations already
performed, including failed prose attempts. Accepted calls also retain exact
current-world reads/evaluations. Outer event IDs bind the complete captured event;
commitment/reassessment/publication IDs bind their payloads. Actual epoch-nanosecond
start/record times and a measured pre-write duration are recorded. The latter
excludes final SQL write/commit; full latency must be measured by the enclosing
service. On reopen, the entire ledger chain and every sealed historical MC
snapshot/binding are revalidated. Reopen's additional snapshot reads and evaluation
costs are exposed in `verification_stats`; they are integrity checks, separate from
new decision operations.

## Actual probe evidence and limits

Tests use native `History` on SQLite, real `Compiler` evaluations and persisted
snapshot replay, not fabricated world fixtures. The initial RED command failed
because `mc_world.decision` did not exist. Subsequent RED probes caught missing
failure-state capture, missing historical-binding validation on reopen, uncertainty
sentinels satisfying negative prerequisites, and provisional/unreported-trust
support being incorrectly rejected. These were repaired before GREEN.

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -X utf8 -m unittest discover -s semantic_core/mc_world/tests -p test_decision.py -v
```

Coverage includes minimal control commitments, pre-commit prose refusal, forged
fields, action/status mismatch, all/any, supported false versus unknown/conflict/
stale, scalar strings, preserved provisional qualifications, remaining independent
blockers, no-op reassessment, decisive change, rule/condition amendments, restart,
missing receipts, stale snapshot/reassessment rejection, SQL guards and hash-chain
tampering. Root integration supplies the separate raw-source-update-to-decision
probe; these module tests alone do not certify extraction semantics, runtime
isolation, scored agent behavior, operational improvement or G15 in its entirety.

The service must serialize world mutation with decision calls; ledger transactions
alone are not a cross-database world lock. Snapshot callbacks must implement trusted
currentness and native replay rather than accept participant-supplied envelopes.
Ordinary guards/digests detect intact-chain corruption, not a privileged owner
rewriting the entire ledger or truncating/replacing all evidence. Directory/file
isolation and external custody anchors remain deployment obligations. No external
services, signatures, model providers, or live security actions are implemented.
