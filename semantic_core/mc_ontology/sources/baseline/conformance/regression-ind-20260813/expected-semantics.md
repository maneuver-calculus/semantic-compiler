# Lane C regression vectors — human companion

Banner (verbatim, `spec_info.py`, exit 0):
`MC-SPEC 0.4.20 · 141 clauses · sha256 65b2c0f51cf7 · extracted 2026-08-11 · FINAL FOR 0.4.X, VERIFIED`

Task: `wd-3.3.0.md` Lane C ("regression vectors, sonnet-verifier, cheap") of the
0.4.20.2 repair build. Agent: sonnet-verifier. Cluster: regression-vectors.

Machine companion: `expected.json` (this directory). Runnable copies:
`build/conformance/regression-ind-20260813/{vectors.trig,expected.json,run_conformance.py}`.
Full per-vector rationale, source citations, and status notes live as
comments directly in `build/conformance/regression-ind-20260813/vectors.trig`
— this document is a navigable summary, not a duplicate.

## What this is

47 vectors (38 from the family's first pass + 9 added this pass), transcribed/
constructed from three sources:

1. The independent test bundle at `reviews/independent-test-20260813/bundle/`
   — 22 of its 170 top-level assertions FAILED against the frozen
   `mc-core-0.4.20.1-deposit.zip` (input sha256
   `2d4179524a0f60dc2ea703a1c466d2a6ccf6a8c2d356920ed7df1714e42f16f1`). All 22
   are transcribed (`V-REG-<test_id>`), each carrying its review-stated
   expected/actual/basis verbatim.
2. `reviews/.../bundle/docs/mc-core-0.4.20.1-patch-acceptance-checklist.md`
   — per-RC "Required targeted cases" NOT already covered by the 22, for
   RC-01, RC-02, RC-03, RC-04, RC-05, RC-06, RC-07, RC-08, RC-09, RC-10,
   RC-12, RC-13 (`V-REG-RC0<n>-*`). Coverage is intentionally partial across
   the checklist's 14 RCs — RC-11's targeted cases are covered in place (see
   below); other bullets of RC-02/03/05/07/09/10/12 beyond the named examples,
   and all of RC-14 beyond FIN-001/002, remain open (logged below, not
   silently dropped).
3. `reviews/.../bundle/independent_tests.py` — the independent suite's OWN
   fixture-construction code, used as the antecedent-scaffold source (the
   suite source IS the spec for these fixtures, per task instruction) for
   every posture-dependent vector rebuilt this pass, plus C8-005/C8-006/
   C8-013/C8-006B/C8-008/RC07-IN-PROFILE-ACCEPTED/RC10-VALIDATED-LIVE-
   ELIMINATES/RC12-DISTINCT-CANONICAL-NO-INTERSECT.

### This pass (posture merge + task-2/task-3 completion)

The posture cluster merged into the substrate (`mc:DeploymentPosture`,
`mc:deploysDefender`, `mc:namesPosture` range-closed — commit `2c6a72c`), and
all 13 repair-cycle rules (12 modified + `r-c2-4` new) are cure-verified
PASS-WITH-FINDINGS (commit `47619df`). On that basis:

- The 11 posture-blocked `TODO(Lane A)` vectors (`V-REG-C7-006/007/008/011/
  012`, `FIN-005`, `X-002`, `V-REG-RC08-NO-CANDIDATES/-ZERO-DEPLOYED/-ONE-
  DEPLOYED/-MULTI-DEPLOYED`) are rebuilt with the real merged posture path and
  the `mc:breaksManeuver` tether the cured `r-c7-1` requires, per
  `reviews/independent-test-20260813/retest-fixture-amendments-lane-d.md`.
- `V-REG-C8-005/C8-006/C8-013` (RC-10) are rebuilt from `ok-literal` to `ok`:
  the full antecedent scaffold is extracted verbatim from
  `independent_tests.py`'s own `elimination_fragment()` helper / literal
  fixture, not invented.
- `V-REG-C8-006B` (RC-11) and `V-REG-C8-008` (RC-12) are rebuilt from `stub`
  to `ok`: their producing rules (`r-c8-1`'s discriminating limb; `r-c2-4`)
  are now authored, closing the reason both were stubbed.
- 9 new vectors added for checklist targeted cases the family's first pass
  left open: `V-REG-RC02-ROLE-IDENTITY`, `V-REG-RC03-DUPLICATE-VALUES`,
  `V-REG-RC05-MISSING-STATUS/-SOURCE-UNREPORTED/-SOURCE-DOWN/-SOURCE-UP`,
  `V-REG-RC07-IN-PROFILE-ACCEPTED`, `V-REG-RC10-VALIDATED-LIVE-ELIMINATES`,
  `V-REG-RC12-DISTINCT-CANONICAL-NO-INTERSECT`.

`python3 build/conformance/regression-ind-20260813/run_conformance.py`:
**47/47 PASS, zero stubs remaining.**

## THE central finding: the repo was a moving target during this task

Lane B (opus-modeler) landed rule repairs in the SAME working tree,
concurrently with this vector family being built. A `diff -q` sweep of all 23
`build/rules/*.rq` files against the frozen `deposit/0.4.20.1/rules/` baseline
was run four times over the course of the task:

| Check | Rules differing from frozen deposit (= already repaired) |
|---|---|
| 1 (task start) | 1 of 23: r-c2-1 |
| 2 (mid-task) | 6 of 23: + r-c2-3, r-c6-1, r-c7-3, r-c8-1, r-c8-2 |
| 3 (near end) | 9 of 23: + r-c8-4, r-fin-2, r-fin-3 |
| 4 (final) | same as 3, reconfirmed |

`build/mc.ttl` and `build/shapes.shacl.ttl` stayed byte-identical to the
frozen deposit throughout. A new posture construct (`build/mc-posture.ttl`,
`build/shapes-posture.ttl`, `build/rules/r-c2-4-canonical-maneuver.rq`) also
appeared mid-task as untracked files — Lane A/Lane B work in progress, not
read by or relied on by anything in this vector family.

**Consequence for every claim in this family**: a comment saying a rule is
"still pre-repair" or "byte-identical to the deposit" describes the state at
the moment it was written. `vectors.trig`'s top-of-file banner and each
affected group header carry a "STATE AT FIRST WRITE" / "STATE AT FINAL
VERIFICATION" pair recording both snapshots plus what was re-verified by hand
against the live rule text at the end (not just "the harness stayed green,"
which can be true for the wrong reason — see the RC-06 correction below).
Before trusting any specific repair-state claim in this family, re-run:
`diff -q deposit/0.4.20.1/rules/<name>.rq build/rules/<name>.rq`.

**Because of this, task 6's positive controls deliberately favor the FROZEN
`deposit/0.4.20.1/rules/` copies** wherever the corresponding `build/rules/`
file had already moved past the defect by the time it was checked — frozen
files cannot go stale mid-session the way `build/rules/` demonstrably did
three times over. See the Positive Controls section below.

## Two methodology corrections caught mid-task (both logged, both fixed)

1. **V-REG-RC06-TWO-SCOPES, wrong relation.** First draft assumed
   `mc:includesMember` relates a Scope to a GridCell (`scope
   includesMember cell`). The ALREADY-REPAIRED `r-c7-3-coverage-gap-cell.rq`
   actually joins Scope to the OCCUPYING DefenderManeuver
   (`?scope mc:includesMember ?action`) — stated explicitly in the rule's own
   comment. The first draft produced a spurious `[FAIL]` against a correct
   harness; rebuilt around the real relation once caught.
2. **V-REG-C8-009 + the three RC-13 edge-case vectors, wrong cardinality.**
   First draft used TWO separate `mc:Explanation` individuals, each positing
   ONE record. Under `r-c8-2`'s "posited by EVERY surviving explanation" test,
   neither record was posited by both survivors, so the rule (correctly, on
   that input) forced NEITHER — it never reproduced the review's collision at
   all (0 output where the review's evidence showed a merged node with two
   `rdfs:seeAlso` targets). Traced by hand against the rule text and fixed:
   ONE surviving Explanation posits BOTH full record IRIs, so both are
   trivially "posited by every survivor" and both get forced — reproducing
   the exact disclosed shape.

Both are recorded as `deviations` in the run-log entry and as inline
`vectors.trig` comments at the corrected vector, not silently absorbed.

## A dead check, caught by positive-control-first (project memory)

`V-REG-RC01-DISJOINTNESS-CLOSURE` (RC-01 checklist bullet 3: "RDFS/OWL
closure yields no ConditionPattern/ConditionState disjointness conflict")
was first designed as: run `owlrl.DeductiveClosure(owlrl.OWLRL_Semantics)`,
then assert no individual is inferred `rdf:type owl:Nothing`. Per the
project's own standing practice (absence-checks need a proven detector before
they're trusted), this was verified on a minimal textbook example FIRST —
two disjoint classes, one individual typed both — and the pinned
`owlrl==7.6.2` **did not** produce the `owl:Nothing` inference at all. The
check would have silently reported "no conflict" whether or not one existed.
Recorded as an environment finding in
`reviews/independent-test-20260813/pinned-engine-env.txt` (Finding 3), and
the actual vector check was rebuilt on a direct co-typing query (any
individual with both `rdf:type mc:ConditionPattern` and
`rdf:type mc:ConditionState`), proven against the same textbook conflict case
first, then run clean on the real vector.

## Status vocabulary and inventory

See the final assistant response for the full id → source → status table (47
rows) and the positive-control results (9 demonstrations across both passes,
all matching the review's stated "actual" or the cured rule's own logic
byte-for-byte or value-for-value where checked). Status values: `ok`
(exercisable, checked — either fully automated via `expected.json`'s
derived/absent schema, or `ok` with a documented manual check where the
schema cannot express the assertion, e.g. an `sh:ValidationResult` count by
`sourceShape`/focus, or an `rdf:type` membership check). No vector in this
family carries `ok-literal`, `stub`, or `blocked-on-posture` any longer as of
this pass — every one that was previously flagged that way is either rebuilt
`ok` or, for the small number of checklist bullets deliberately left for a
later pass (see Open items), simply not yet built (not present in the family
at all, not present-and-broken).

## Open items (left for someone else)

- Checklist targeted-case bullets for RC-02, RC-03, RC-05, RC-07, RC-09,
  RC-10, RC-12 beyond the one named example each built this pass, and all of
  RC-14 beyond FIN-001/002, were not built this pass — task-3 coverage was
  scoped to the task's named examples (RC-02 role-identity, RC-03
  duplicate-value, RC-05 unreported/sourceUnreported/sourceDown/sourceUp,
  RC-07 in-profile-accepted, RC-10 validated+live-eliminates, RC-11
  spanning/discriminating/sibling [covered via the C8-006B rebuild], RC-12
  alias-intersection) plus RC-08's full four-way state matrix (already
  required by task 1's posture rebuild).
- `run_conformance.py`'s `expected.json` schema has no way to assert "no
  sh:ValidationResult at severity X with sourceShape Y", an exact `sh:value`
  SET for a given focus node, or an `rdf:type` membership check — only the
  coarse `conforms` boolean (any violation anywhere) or `mc:`-namespaced
  derived/absent triples. 14 vectors in this pass (every rebuilt posture
  vector plus RC07-IN-PROFILE-ACCEPTED, C8-008, RC12-DISTINCT-CANONICAL-NO-
  INTERSECT) needed manual `rdflib` inspection instead of an automated
  harness-level assertion — all 14 independently re-verified (see run-log);
  the harness itself reports these as trivial auto-PASS (no `derived`/
  `absent`/`conforms` keys to fail), which is why the manual re-verification
  matters and is not optional. Worth a harness extension if this family sees
  continued use.
- `r-c2-4-canonical-maneuver.rq` (RC-12's canonical-representative rule) is
  authored on disk but NOT wired into `run_conformance.py`'s
  `DERIVATION_ORDER` (confirmed by grep — no match). `V-REG-C8-008` and
  `V-REG-RC12-DISTINCT-CANONICAL-NO-INTERSECT` therefore assert
  `mc:canonicalManeuver` directly as a fixture given (matching how the oracle
  itself exercises `r-c8-2`), rather than deriving it through the full
  pipeline. Wiring `r-c2-4` into `DERIVATION_ORDER` was out of this task's
  scope (`build/rules/` and this harness's derivation order were both treated
  as not-to-touch) — left for whoever owns the harness next.
