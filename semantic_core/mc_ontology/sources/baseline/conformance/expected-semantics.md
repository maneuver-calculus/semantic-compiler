# M1–M6 expected-outcome semantics — acceptance suite for mc-core 0.4.20.2

Banner (verbatim, `spec_info.py`, exit 0):
`MC-SPEC 0.4.20 · 141 clauses · sha256 65b2c0f51cf7 · extracted 2026-08-11 · FINAL FOR 0.4.X, VERIFIED`

Task `W5-m16-expected-semantics` · wave 5 · cluster M16 · corpus sha256
`65b2c0f51cf7` (MC-SPEC 0.4.20, 141 clauses) · ontology revision `0.4.20.2`
(legacy 0.4.20.1 acceptance suite, amended to 0.4.20.2 ruled semantics).

> **0.4.20.2 amendment (Phase 4B-i · opus-modeler · cluster `legacy-vectors-0.4.20.2`
> · 2026-08-14).** Seven vectors were brought up to the ruled 0.4.20.2 semantics;
> each carries a per-vector "**0.4.20.2 amendment**" note below with its ruling.
> Summary — **V-C8-1 / V-C8-6**: fixtures add `mc:validationStatus mc:validated` on
> the observing face (RC-10 validation gate, pkg-0.8 row 41, `mc.ttl:1161`).
> **V-C8-3**: checks the deterministic SHA-256 `mc:ForcedFact` IRI `r-c8-2` now
> mints (RC-12 + RC-13, rows 45 + 47) rather than a fixture-asserted `v:ff1`.
> **V-C7-1**: fixture restructured to the RC-07 posture join path (row 44 (b)) so
> `r-c7-1` fires. **V-C7-2**: adds `mc:includesMember` and promotes
> `mc:occupiesCell` / `mc:coverageGapCell` to live checks (RC-06). **V-FIN-2 /
> V-FIN-3**: `conforms` left unset because `r-fin-2` / `r-fin-3` were downgraded to
> `sh:Info` (RC-14, row 43). The runner wires `r-c2-4-canonical-maneuver.rq` into
> `DERIVATION_ORDER` before `r-c8-2`. Rulings: `logs/decision-log.md` 2026-08-14.

This document is the **human-auditable** statement of what each acceptance
vector must derive, must refuse to derive, and its SHACL verdict. Its machine
companion is `build/vectors/expected.json`. Every expectation carries its clause
grounding (clause ID + byte-verbatim operative sentence).

The vectors **realize the spec's own worked examples** (the reference intrusion
M1–M6, controls C1–C2, faces f_edr/f_corr/f_net), not invented ones. The
scenario backbone was extracted programmatically from the 19 corpus clauses that
mention M1–M6 / C1–C2 / the faces / the health cascade. R-7 scope: Black Basta is
RETIRED — no operational content; the reference intrusion is fully abstract
(§1.2: *"The reference intrusion used throughout (maneuvers M1–M6, controls
C1–C2, purpose-neutral primitives) demonstrates that the entire calculus runs
without tradecraft content."*).

## Ground rules for reading this file

- **Ellipsis convention.** Quotations are byte-verbatim from
  `tools/mc-spec/assets/clauses.jsonl`; `…` marks elision of intervening spec
  text; no words inside a quoted span are altered. A clause ID with no quote is a
  cross-reference, never a paraphrase of what it says.
- **Sole spec read path.** The corpus (`tools/mc-spec/assets/clauses.jsonl`) is
  the only source consulted for what the spec says. Construct names
  (`mc:faceHealth`, `mc:EvaluationContext`, `mc:SourceStatusFact`,
  `mc:denotesSameManeuverAs`, …) are read from the read-only substrate
  `build/mc.ttl`; the corpus grounds the *concept*, `mc.ttl` supplies the *name*.
- **Authorship gate.** This author writes no rules and no TBox. Every expected
  DERIVED fact names the rule from `build/rules/` that produces it, by rule id.
  Where the producing rule is **DEFERRED** (enumerated but not authored this
  wave, per `build/rules/INDEX.md`), the expectation is **flagged as a gap**, its
  intended fact recorded under `_meta.pending_derived` / `_meta.pending_absent`
  in the JSON (never in the live `derived`/`absent` contract), with the owning
  rule named. A scenario that cannot be grounded in a clause is not invented — it
  is flagged.

## expected.json schema (the deposit idiom, with file cites)

The machine form reproduces the frozen deposit's idiom. Schema, cited to the
deposit reference runner and payload (read READ-ONLY):

- Top level is a JSON object. Keys beginning `_` are annotation and are **skipped
  by the runner** — `deposit/0.2.1/conformance/run_conformance.py:72`
  (`sorted(k for k in expected if not k.startswith("_"))`). Every other top-level
  key is a vector id.
- Per vector, the **contract** is exactly three optional keys, matching
  `deposit/0.2.1/conformance/expected.json` (e.g. lines 4–7, 16–19, 20–23):
  - `conforms` — boolean expected SHACL verdict; checked at
    `run_conformance.py:83-84` (`if "conforms" in spec and conforms != spec["conforms"]`).
  - `derived` — object mapping an **mc: predicate local-name** (string) to a list
    of `[subject, object]` CURIE pairs; each pair MUST be present after the stack,
    checked at `run_conformance.py:86-89` as `(expand(s), URIRef(MC+pred), expand(o)) in data`.
  - `absent` — same shape; each pair MUST NOT be present, checked at
    `run_conformance.py:91-94`.
- CURIEs expand via `run_conformance.py:26-29` (`expand()`): `mc:` →
  `https://maneuvercalculus.org/ontology/core#`, `v:` →
  `https://maneuvercalculus.org/conformance#`. **Consequence (a hard idiom
  limit):** predicate keys are always `mc:`, and both members of a pair are IRIs —
  the idiom **cannot express a triple whose object is a literal**
  (`expand("true")`/`expand("6.8")` would mint a bogus IRI, not a literal). Facts
  whose payload is a literal (`mc:plausibilityScore`, `mc:collapsesStates`,
  `mc:diagnosticValue true`) are therefore **not machine-checkable under this
  idiom** — flagged per scenario and stated in prose only.
- The reference stack is `owl-rl → shacl-af → owl-rl` (`run_conformance.py:44-53`;
  order from `deposit/0.2.1/manifest.yaml`); `derived`/`absent` are read off the
  post-stack graph. This repo's rule stratum runs the same CONSTRUCT bodies as
  standalone `.rq` files into a **separate derived graph** (`build/rules/INDEX.md`
  STEP 2), so a `derived` pair is satisfied when the union `substrate ∪ derived`
  contains it.

**Annotation keys added by this suite** (all under `_meta`, ignored by the runner
— they never touch the contract): `clauses` (grounding IDs), `rules` (producing
`build/rules/*.rq` ids), `gap` (null or the flagged limitation),
`pending_derived` / `pending_absent` (facts blocked on a DEFERRED rule),
`ablation_of` (the baseline this vector ablates). A single top-level `_END`
sentinel key (an empty object, `_`-prefixed so the runner skips it) marks the
append point and is not a vector.

## Disposition legend — which stratum produces each headline

AUTHORED this wave (`build/rules/INDEX.md`, 13 KNOWN members) — an expected
DERIVED fact keyed to one of these is machine-live now:

| rule id | derives | clause |
|---|---|---|
| `r-c2-1-core-membership.rq` | `mc:alignsToCore` | §4.4.5.1, §2.3 |
| `r-c6-1-health-ladder.rq` | `mc:faceHealth` (4-row Kleene, first-match) | §8.2 |
| `r-c8-1-elimination.rq` | `mc:eliminates` (SPANNING limb + observability gate) | §11.3, §8.8, §7.2.1 |
| `r-c8-2-forced-fact-intersection.rq` | `mc:forcedFact` (+`mc:ForcedFact`) | §11.3, §11.4 |
| `r-c8-3-plausibility-rollup.rq` | `mc:plausibilityScore` (literal — see idiom limit) | §11.2 |
| `r-c8-4-diagnostic-counterfactual.rq` | `mc:eliminatesIfAbsent` (+`mc:diagnosticValue`) | §11.2.2 |
| `r-c8-5-empty-fan-detection.rq` | `mc:fanStatus` → `mc:fanEmpty`/`mc:fanPopulated` | §11.1.2 |
| `r-c8-6-completeness-claim-should.rq` | advisory `sh:Info` (SHOULD-NOT-rely) | §11.3 SHOULD |
| `r-c7-1-profile-bounds-record.rq` | `sh:Violation` (record⊆profile) | §10.5.2 |
| `r-fin-1-collapse-semantic-match.rq` | `sh:Violation` (undeclared collapse) | §10.5.3, §12.1 |
| `r-fin-2-projection-no-silent-drop.rq` | `sh:Violation` (undeclared drop) | §12.1 |
| `r-fin-3-projection-order-declared.rq` | `sh:Violation` (undeclared reorder) | §12.1 |
| `r-fin-4-states-separable.rq` | `sh:Info` designGap/configGap separable | §10.5.3 |

DEFERRED (enumerated in `INDEX.md`, NOT authored this wave — headline is
rule-pending; flagged per scenario, never silently asserted):

| headline | producing rule (owner) | clause |
|---|---|---|
| `mc:satisfies` / availability (state-threading) | C3 §3.3.1 rule — DEFERRED | §3.3, §3.4, §4.2 |
| `mc:establishes`, `mc:canUnlock` | C4 rules — DEFERRED (rule-stratum, not owl:propertyChainAxiom; `mc.ttl:388` F-C4-4(b)) | §6.1, §6.2 |
| `mc:groundingRole` (spanning/discriminating) | C5 §7.2.1 rule — DEFERRED (read by `r-c8-1`) | §7.2.1 |
| `mc:denotesSameManeuverAs` / `mc:canonicalManeuver` | C2 canonical-key — **O-2**, DEFERRED | §4.4.2 |
| DISCRIMINATING elimination route | reads deferred C2 element-tier (`r-c8-1` HONEST SCOPE) | §11.3, §4.4.5.3 |
| `mc:occupiesCell` / `mc:coverageGapCell` (grid) | C7 §9.2–§9.4 — DEFERRED (input-end) | §9.2, §9.3, §9.4 |
| coverage verdict `mc:coverage` covered/notCovered | projection (§10.1.2); coverage-record derivation DEFERRED | §10.1 |

## Scenario index (20 vectors)

| id | cluster | headline | stratum |
|---|---|---|---|
| V-C2-1 | C2 | M3 & M6 — two records, one shared non-trivial core (`alignsToCore`) | `r-c2-1` |
| V-C2-2 | C2 | incidental-only difference denotes the same maneuver (`denotesSameManeuverAs`) | DEFERRED (O-2) |
| V-C3-1 | C3 | state-threading — M3 blocked at start, available after M2 opens the channel | DEFERRED (C3) |
| V-C4-1 | C4 | `canUnlock` M3→M4 (M3 postcondition admin dominates M4's required admin) | DEFERRED (C4) |
| V-C4-2 | C4 | flip M3 postcondition admin→user ⇒ the M3→M4 edge vanishes (absent) | DEFERRED (C4) |
| V-C5-1 | C5 | grounding fixes the role — spanning (core) vs discriminating (variation) | DEFERRED (C5) |
| V-C6-1 | C6 | health cascade BASELINE (C1 up) — f_edr/f_corr/f_net all live | `r-c6-1` |
| V-C6-2 | C6 | health cascade ABLATED (kill C1) — f_edr blind, f_corr blind, f_net survives | `r-c6-1` |
| V-C7-1 | C7 | profile bounds the record — break reading exceeds the profile ⇒ defect | `r-c7-1` |
| V-C7-2 | C7 | three §10.5.3 states separable where coverage is reported (grid occupancy) | `r-fin-4` |
| V-C8-1 | C8 | elimination-by-absence, SPANNING, face healthy ⇒ eliminates the core's fan | `r-c8-1` |
| V-C8-2 | C8 | same silence, observing face BLIND ⇒ eliminates nothing (observability gate) | `r-c8-1` |
| V-C8-3 | C8 | forced facts — backward intersection over the surviving fan (`forcedFact`) | `r-c8-2` |
| V-C8-4 | C8 | plausibility is read-only — orders the fan, eliminates nothing | `r-c8-3` |
| V-C8-5 | C8 | empty fan reported as empty, not resolved to the nearest candidate (`fanEmpty`) | `r-c8-5` |
| V-C8-6 | C8 | diagnostic counterfactual — which observation would split the fan | `r-c8-4` |
| V-C8-7 | C8 | completeness-claim SHOULD limb — no claim ⇒ advisory SHOULD-NOT-rely | `r-c8-6` |
| V-FIN-1 | FIN | undeclared collapse of the three §10.5.3 states ⇒ violation | `r-fin-1` |
| V-FIN-2 | FIN | projection silently drops a derived fact in scope ⇒ sh:Info advisory (RC-14) | `r-fin-2` |
| V-FIN-3 | FIN | projection reorders sequenced facts undeclared ⇒ sh:Info advisory (RC-14) | `r-fin-3` |

---

<!-- BEGIN SCENARIOS -->
## V-C2-1 — C2 · M3 and M6 are two records that align to one shared core

**Input facts.** Two `mc:ManeuverRecord` individuals `v:M3`, `v:M6` that
*require different things* (distinct required-sets), both of whose required
elements satisfy one shared **non-trivial** `mc:InvariantCore` `v:coreK`
(non-trivial in ≥1 component). A trivial core `v:coreTriv` = ⟨∅,∅,∅⟩ is also
present, to exercise the guard.

**Expected DERIVED.** `mc:alignsToCore(v:M3, v:coreK)` and
`mc:alignsToCore(v:M6, v:coreK)` — produced by **`r-c2-1-core-membership.rq`**
(CONSTRUCT `?r mc:alignsToCore ?c`, gated on a non-trivial `?c`).

**Expected ABSENT (MUST NOT be asserted).**
- `mc:alignsToCore(v:M3, v:coreTriv)` — the trivial core MUST NOT be reported
  (r-c2-1's non-trivial `FILTER EXISTS`; this absence is a real guard, whose
  positive control is the two derived edges above proving the rule fires).
- `mc:denotesSameManeuverAs(v:M3, v:M6)` — M3 and M6 are distinct records
  (different required-sets), so they are not the same maneuver.

**Expected SHACL verdict.** Conforms **True** (well-formed; no violating shape).

**Ablation twist.** None defined by the spec for this case.

**Grounding.**
- §4.4.1: *"the maneuver (record) — a single Hoare-triple record (§4.1); and the
  invariant core (class) … M3 and M6 are different maneuvers that align to the
  same core."*
- §4.4.2: *"Two records requiring different things are distinct maneuvers. Two
  records requiring the same things are the same maneuver, however their
  incidental elements differ."*
- §4.4.5.3: *"A record aligns to every core its required elements satisfy, not to
  one."* and *"A core MUST be non-trivial in at least one component to be named,
  and the trivial core MUST NOT be reported as a core a record belongs to."*

## V-C2-2 — C2 · an incidental-only difference denotes the same maneuver

**Input facts.** Two `mc:ManeuverRecord` individuals `v:recH1`, `v:recH2` with
**identical required-sets**, differing only in incidental elements (a hash, a
path, a tool name) carried at the occurrence altitude (§13.1).

**Expected DERIVED.** `mc:denotesSameManeuverAs(v:recH1, v:recH2)` (and its
canonical-key companion `mc:canonicalManeuver`) — the two records are the same
maneuver. **GAP — rule-pending:** the canonical-key derivation is **DEFERRED
(O-2)** per `build/rules/INDEX.md` (C2 `mc:canonicalManeuver`/
`mc:denotesSameManeuverAs`, "record-identity, deferred"); no authored rule this
wave collapses incidental-only duplicates. Recorded under
`_meta.pending_derived`, not asserted in the live contract.

**Expected ABSENT.** None machine-live now — the canonicalization that would let
us assert the collapse is itself the pending derivation.

**Expected SHACL verdict.** Conforms **True** (no authored shape flags
incidental-only duplication this wave).

**Ablation twist.** None.

**Grounding.**
- §4.4.2: *"A hash, a path, a tool name, an invocation string — a record
  differing from another only in these is not a second maneuver, and it MUST NOT
  be recorded as one. Concrete values of that kind belong at the occurrence
  altitude (§13.1)"*.
- §13.1: *"the occurrence instantiates exactly one maneuver type, uses exactly
  one implementation variant, and carries its own grounded required and yielded
  states."*

## V-C3-1 — C3 · M3 is blocked at the start and available after M2 threads the channel

**Input facts.** `v:M2` whose postcondition yields `channel = established`; `v:M3`
(escalate) whose precondition requires `channel ⊒ none` (established); the start
state `v:s0` = {access=user, foothold=none, channel=none}; and the threaded state
`v:s1` = `v:s0` after running `v:M2` (channel now established). An
`mc:EvaluationContext` `v:ec1` carries the reading time (§3.4.2) — present as a
structural input; the state-threading read is *at* a stated context.

**Expected DERIVED.** `mc:isAvailableIn(v:M3, v:s1)` — M3 becomes available once
M2's postcondition is threaded into state (availability is §4.2's question over
the whole precondition, read against `v:s1`). **GAP — rule-pending:** the
satisfaction/availability derivation is **DEFERRED** (`build/rules/INDEX.md`: "C3
`mc:satisfies` (reflexive-or-reach, §3.3.1 …) DEFERRED"; availability reads it).
Recorded under `_meta.pending_derived`.

**Expected ABSENT.** `mc:isAvailableIn(v:M3, v:s0)` — M3 is blocked at the start
(no step has supplied its required channel). Recorded under
`_meta.pending_absent`; **this absence is vacuous until the C3 rule lands** — its
only real positive control is the pending derived fact above, so the whole vector
is rule-pending, not a live test (the checks-need-positive-controls discipline).

**Expected SHACL verdict.** Conforms **True** (well-formed threading; no shape
fires).

**Ablation twist.** The spec's own contrast *is* the pair (blocked at s0 /
available at s1); no separate ablation.

**Coordination.** Awaits the C3 satisfaction/availability rule (owner: C3
rule-stratum sub-wave). `mc:satisfies` (ConditionState → ConditionPattern) is the
lower-layer edge; `r-c2-1` already reads it as an input for core membership.

**Grounding.**
- §4.2: *"A maneuver is available in state s exactly when s satisfies P (§3.3)."*
  and *"From the start state access=user, foothold=none, channel=none, is M3
  (escalate) available immediately? No. M3 requires channel ⊒ none (established),
  which no step has yet supplied. M3 stays blocked until M2 opens the channel and
  threads that postcondition into state."*
- §3.4: *"Running a maneuver threads its postcondition into the state: each
  yielded pattern sets its variable to its value, and the updated state is what
  the next availability check reads."* and *"This is why M3 is blocked at the
  start and available after M2: nothing has supplied its required channel yet."*
- §3.3: *"Satisfaction verdicts are derived — computed from the orders, never
  authored per case."*

## V-C4-1 — C4 · canUnlock M3→M4 (the postcondition establishes the precondition)

**Input facts.** `v:M3` whose postcondition pattern yields `access = admin`;
`v:M4` whose precondition pattern requires `access ⊒ admin` (opDominates). M3's
yielded `admin` satisfies M4's required `admin` under the operator, so the
yields∘establishes∘requires composition holds M3→M4.

**Expected DERIVED.** `mc:canUnlock(v:M3, v:M4)` — the composed enablement edge;
its lower-layer support is `mc:establishes(p_Y3, p_R4)`. **GAP — rule-pending:**
`mc:canUnlock` and `mc:establishes` are **DEFERRED** (`build/rules/INDEX.md`; and
`mc.ttl:388` F-C4-4(b) confirms canUnlock is realized in the **SPARQL rule
stratum, NOT `owl:propertyChainAxiom`** — so it is not OWL-RL derivable and no
authored rule produces it this wave). Recorded under `_meta.pending_derived`.

**Expected ABSENT.** None live.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** None here; V-C4-1 is the **positive control** for V-C4-2's
edge-vanishes absence.

**Grounding.**
- §6.2: *"A canUnlock B exactly when some pattern A yields establishes some
  pattern B requires. canUnlock is the property chain yields ∘ establishes ∘
  requires. … edges MUST NOT be asserted."* (§6.1 cross-ref for the
  pattern-level establishes test.)

## V-C4-2 — C4 · flip M3's postcondition admin→user and the M3→M4 edge vanishes

**Input facts.** `v:M3flip` identical to `v:M3` except its postcondition yields
`access = user`; `v:M4` still requires `access ⊒ admin`. `user` does **not**
dominate `admin`, so nothing M3flip yields establishes M4's requirement.

**Expected ABSENT.** `mc:canUnlock(v:M3flip, v:M4)` — the edge vanishes. **GAP —
rule-pending:** DEFERRED as in V-C4-1. Recorded under `_meta.pending_absent`;
**this absence is vacuous until the C4 canUnlock rule lands** — its positive
control is V-C4-1 (also pending), so the pair becomes a live test only when the
rule exists (checks-need-positive-controls).

**Expected DERIVED.** None.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** This *is* the §6.2 flip — the spec's own worked ablation of
the enablement graph.

**Grounding.**
- §6.2: *"Flip M3's postcondition from admin to user and the M3→M4 edge vanishes,
  because user no longer dominates M4's required admin."*

## V-C5-1 — C5 · grounding fixes the role: spanning vs discriminating (and the chokepoint label)

**Input facts.** Three `mc:Grounding` individuals over the M3/M6 reference
intrusion: `v:gA` for observable `v:obsA`, grounded in a **component of the
shared invariant core**; `v:gB` for `v:obsB`, grounded in a **variation only M3
requires** (§4.4.4.1); `v:gU`, a grounding that **names no component**. `v:gA`,
being invariant-core grounding, is also a chokepoint (§15.4).

**Expected DERIVED.**
- `mc:groundingRole(v:gA, mc:spanning)` — fires whichever aligned record ran.
- `mc:groundingRole(v:gB, mc:discriminating)` — a sibling record clears it.
- `mc:isChokepointGrounding(v:gA, true-ish label)` — the surviving chokepoint use.

**GAP — rule-pending:** `mc:groundingRole` and the chokepoint label are
**DEFERRED** (`build/rules/INDEX.md`: "C5 `mc:groundingRole` … DEFERRED (R-C8-1
reads it as input)"; "grade/…/`mc:isChokepointGrounding` … DEFERRED"). Recorded
under `_meta.pending_derived`.

**Expected ABSENT.** `mc:groundingRole(v:gU, mc:spanning)` and
`mc:groundingRole(v:gU, mc:discriminating)` — a component-less grounding has **no
default reading** (it reads *unknown*, not spanning/discriminating). Recorded
under `_meta.pending_absent`.

**Expected SHACL verdict.** Conforms **True** (a component-less grounding is not
itself a violation; §7.2.1 forbids *grading from it*, a downstream read).

**Ablation twist.** None.

**Coordination (key).** C5's `mc:groundingRole` is the **input** to
`r-c8-1-elimination.rq` (spanning reach) and `r-c8-4-diagnostic-counterfactual.rq`
(spanning split) — both authored rules read `mc:groundingRole mc:spanning`. So
V-C8-1 / V-C8-2 / V-C8-6 supply `groundingRole` as a fixture-asserted input
exactly because this C5 rule is DEFERRED; when the C5 rule lands, those inputs
become derived.

**Grounding.**
- §7.2.1: *"An observable’s role follows from what it is grounded in, and the
  grounding MUST name which component it attaches to … Grounded in a component of
  the invariant core it is spanning: it fires regardless of which aligned record
  runs. Grounded in one record’s variation (§4.4.4.1) it is discriminating: a
  sibling record clears it."* and *"A grounding that names no component has no
  default reading. It is unusable: the observable MUST NOT be graded from it, and
  the grounding dimension of the coverage record (§10.1) reads unknown …"*.
- §15.4: *"“Chokepoint” survives in exactly one place: as a derived label on
  invariant-core grounding, naming the part of the mechanism that cannot change
  without changing the goal."*

## V-C6-1 — C6 · health-cascade BASELINE (C1 up): every face live

**Input facts.** Faces `v:f_edr` (combinator `required`, trigger source
`v:src_edr`), `v:f_corr` (combinator `k-of-n`, threshold k=2, over sources
including `v:src_edr`, three up), `v:f_net` (combinator `redundant`, trigger over
`v:src_edr` plus a second source). Control `v:C1` **up**. One
`mc:EvaluationContext` `v:ec1`. A `mc:SourceStatusFact` `v:ssf_edr` with
`mc:sourceAvailability = mc:sourceUp` at `v:ec1` (all sources up, all enrichment
up). Reified `mc:HealthFact` nodes `v:hf_edr`/`v:hf_corr`/`v:hf_net`, each keyed
`mc:healthOfFace` → its face and `mc:atEvaluationContext` → `v:ec1`.

**Expected DERIVED.** `mc:faceHealth(v:hf_edr, mc:live)`,
`mc:faceHealth(v:hf_corr, mc:live)`, `mc:faceHealth(v:hf_net, mc:live)` — the live
row (trigger satisfied with margin and all enrichment up). Produced by
**`r-c6-1-health-ladder.rq`** (CONSTRUCT `?hf mc:faceHealth ?val`; subject is the
HealthFact node, not the face).

**Expected ABSENT.** `mc:faceHealth(v:hf_edr, mc:blind)`,
`mc:faceHealth(v:hf_corr, mc:blind)` — no blind at baseline.

**Expected SHACL verdict.** Conforms **True**.

**Role.** This is the **positive control** for the cascade: it proves the ladder
can emit `mc:live`, so V-C6-2's flip to `mc:blind` is a real detection, not a
vacuous absence.

**Grounding.**
- §8.2: *"live trigger satisfied with margin and all enrichment up"* and *"The
  first row whose condition holds is the face’s status."*

## V-C6-2 — C6 · health-cascade ABLATED (kill C1): the exact §8.2 narration

**Input facts.** Ablation of V-C6-1: control `v:C1` is **killed**, which drops
`edr` telemetry — so the **SourceStatusFact read** now gives `v:ssf_edr`
`mc:sourceAvailability = mc:sourceDown` at `v:ec1`. Consequently `v:f_corr`'s
k-of-n has only one source up (falls below k=2); `v:f_net` still holds its second
(redundant) trigger source up.

**Expected DERIVED.** `mc:faceHealth(v:hf_edr, mc:blind)` (its required trigger
drops), `mc:faceHealth(v:hf_corr, mc:blind)` (k-of-n falls below 2), and
`mc:faceHealth(v:hf_net, mc:live)` (f_net survives with margin). Produced by
**`r-c6-1-health-ladder.rq`**, reading the source availability off `v:ssf_edr`.
*Note:* the §8.2 cascade narration commits `f_net` only to **survives** (=
not-blind); its positive value `mc:live` is the vector's enrichment-margin
setting, grounded in §8.2's live row and consistent with the baseline. The
ironclad cascade claim for f_net is the ABSENT below.

**Expected ABSENT.** `mc:faceHealth(v:hf_net, mc:blind)` — f_net survives (its
trigger is redundant), so it is not blind.

**Expected SHACL verdict.** Conforms **True** (health is a derived value, read
off the dependency graph, not off C1's state directly — no shape violation).

**Ablation twist.** This vector **is** the ablation — killing C1 drives the
cascade. `ablation_of: V-C6-1`.

**Grounding.**
- §8.2: *"Killing control C1 drops edr telemetry. f_edr blinds (its required
  trigger drops); f_corr blinds (k-of-n falls below 2); f_net survives (its
  trigger is redundant). The statuses are read off the dependency graph, not off
  C1's state directly."* and *"blind the trigger requirement is unsatisfied under
  the combinator"*.
- §8.3: *"Killing a control a face's trigger needs blinds it; … Faces triggering
  off the dead source go blind; a face drawing only enrichment from it, holding a
  second source of its own, merely degrades."*
- §8.2.1 (the SourceStatusFact status set): *"A telemetry source carries three
  statuses, not two: up, down, and unreported"*.

## V-C7-1 — C7 · the profile bounds the record: a break reading that exceeds the profile

**Input facts.** A `mc:CoverageRecord` `v:rec` (occurrence altitude, §13.1) whose
**break dimension** reads a breaking placement at a cell `v:cell`, while the
type-altitude `mc:DefensiveDesignProfile` for the same behavior reports that cell
as admitting **no** breaking placement. The record thus exceeds the profile.

**Expected DERIVED.** None as `mc:` facts. The containment defect surfaces as a
SHACL result: **`r-c7-1-profile-bounds-record.rq`** CONSTRUCTs a
`sh:ValidationResult` (`sh:resultSeverity sh:Violation`, `sh:sourceShape
mc:ProfileBoundsRecordShape`, `sh:resultPath mc:breakDimension`, `sh:value ?cell`).

**Expected SHACL verdict.** Conforms **False** — the record-⊆-profile
break-containment check fires (§10.5.2 defect). The positive control is the
violation itself; the companion case (record reads a break only where the profile
admits one) is Conforms **True**.

**Expected ABSENT.** N/A (the defect is a verdict, not an mc: edge).

**Ablation twist.** None.

**Grounding.**
- §10.5.2: *"The coverage record is the profile evaluated against a posture, and
  MUST NOT exceed it. A break dimension reading placed at a cell the profile
  reports as admitting no breaking placement is a defect in one of the two and
  MUST be resolved rather than reported … the containment is a check, not a
  derivation."*

**0.4.20.2 amendment (RC-07 posture path; row 44 (b), decision-log 2026-08-14;
`r-c7-1` §10.5.2 firing condition; Lane D `retest-fixture-amendments-lane-d.md`
C7-006/C7-006A).** The cured `r-c7-1` (F1) fires only through the ruled join path
`?rec mc:recordForManeuver ?m ; mc:namesPosture ?p . ?prof mc:profileOf ?m .
?p mc:deploysDefender ?dm . ?dm a mc:DefenderManeuver ; mc:breaksManeuver ?m ;
mc:occupiesCell ?cell` with the profile admitting no `?cell`. The frozen fixture
used the OLD conflation (the covered maneuver was itself the `mc:occupiesCell`
subject and the `mc:recordForManeuver` target was a `mc:DefenderManeuver`) and had
no posture, so the cured rule could not fire. The fixture is restructured: a
covered `mc:ManeuverRecord` `v:m_c71`; a separate deployed `mc:DefenderManeuver`
`v:def_c71` that `mc:breaksManeuver v:m_c71` and occupies `v:cell_c71` (via
`r-c7-2`); the record's named posture `v:post_c71` (`mc:deploysDefender
v:def_c71`). The assertion — a deployed break exceeds the profile ⇒ §10.5.2 defect
⇒ Conforms **False** — is unchanged; the covered `mc:ManeuverRecord` is never the
subject of `mc:occupiesCell` (the RC-07 conflation this removes). Verified: `r-c7-1`
emits one `sh:Violation` (`sh:sourceShape mc:ProfileBoundsRecordShape`,
`focus=v:rec_c71`, `value=v:cell_c71`).

## V-C7-2 — C7 · three §10.5.3 states separable where coverage is reported (grid occupancy)

**Input facts.** A coverage report over a maneuver in which the three §10.5.3
states are distinctly present: a **design-gap** cell (`mc:designGap` — the profile
reports no breaking cell whose defeating value is reachable), a **config-gap**
cell (`mc:configGap` — placements available, none deployed), and a **deployed**
cell (the break dimension reads a placement). Grid framing: a defensive action
occupies a non-empty set of the nine §9.3 cells; a coverage gap is the set of
cells no action occupies (§9.4).

**Expected DERIVED.** **`r-fin-4-states-separable.rq`** CONSTRUCTs a
`sh:ValidationResult` at **`sh:Info`** severity (`sh:sourceShape
mc:StatesSeparableShape`) confirming the design-gap and config-gap states are
separably present (its negative — an occupied cell — yields zero).

**Expected ABSENT / GAP — rule-pending.** The grid-occupancy derivations
`mc:occupiesCell`, `mc:coverageGapCell` (and the `mc:coverage`
covered/notCovered verdict, itself a projection §10.1.2) are **DEFERRED**
(`build/rules/INDEX.md`: "C7 `mc:occupiesCell`/`mc:cellBreaks`/… DEFERRED
(input-end)"). Recorded under `_meta.pending_derived`; not asserted.

**Expected SHACL verdict.** The substantive output is an `sh:Info` advisory, not a
Violation. **Idiom limit (flagged):** the deposit's boolean `conforms` cannot
represent `sh:Info` severity (its truth under the runner depends on pyshacl's
info handling), so `conforms` is left unset for this vector and the behavior is
stated here — verify against the harness, do not assert a boolean.

**Ablation twist.** The spec's own contrast is the collapse: *"a single not
covered collapses them"* — tested as a violation in V-FIN-1.

**Grounding.**
- §10.5.3: *"Three states MUST be separable wherever coverage is reported, and a
  single not covered collapses them."* and *"The distinction is derivable — the
  profile supplies the first, the posture the second — so collapsing it is a
  reporting choice …"*.
- §9.4: *"A defensive action occupies a non-empty set of the nine cells, not
  necessarily one. … A coverage gap is correspondingly a set of cells no action
  occupies …"*.

**0.4.20.2 amendment (RC-06 scope-relative gap; `r-c7-3`; decision-log 2026-08-14
repair scope).** The repaired `r-c7-3` joins the occupier to the evaluated scope
via `mc:includesMember` (enumeration), so an out-of-scope occupier no longer closes
an in-scope gap. `v:env` now enumerates `v:action1` (`mc:includesMember`), which
makes its occupancy of `v:cellDeployed` close that cell's gap while `v:cellGap`
(occupied by nothing) stays a gap. The `mc:occupiesCell` and `mc:coverageGapCell`
derivations are **promoted from pending to LIVE machine checks**: DERIVED
`mc:occupiesCell(v:action1, v:cellDeployed)` and `mc:coverageGapCell(v:env,
v:cellGap)` (positive controls); ABSENT `mc:coverageGapCell(v:env, v:cellDeployed)`
(the negative control — the occupied, in-scope cell is not a gap). `conforms` stays
unset (the `r-fin-4` `sh:Info` idiom).

## V-C8-1 — C8 · elimination-by-absence, SPANNING, observing face healthy

**Input facts.** The §11.3 Face-A example. A shared core `v:coreK` that both `v:M3`
and `v:M6` align to (`mc:alignsToCore`, from `r-c2-1` or asserted). A detection
face `v:faceA` keying a condition on observable `v:obsA`, whose `mc:Grounding`
`v:gA` is `mc:groundingRole mc:spanning`, `mc:gradedAgainstCore v:coreK` (the C5
`groundingRole` supplied as fixture input — see V-C5-1). A `mc:HealthFact` `v:hfA`
for `v:faceA` with `mc:faceHealth mc:live`. An **absent** hard fact `v:hf_absA`
(`mc:hardFactKind mc:factAbsent`) tied to `v:gA` by `rdfs:seeAlso` (the W5-flagged
evidence tie). Explanations `v:explM3` (`mc:positsManeuver v:M3`) and `v:explM6`
(`mc:positsManeuver v:M6`), both using `v:coreK`; a control explanation
`v:explOther` positing a maneuver aligning to a **different** core.

**Expected DERIVED.** `mc:eliminates(v:hf_absA, v:explM3)` and
`mc:eliminates(v:hf_absA, v:explM6)` — the spanning silence eliminates every
explanation using that core. Produced by **`r-c8-1-elimination.rq`** (CONSTRUCT
`?hf mc:eliminates ?e`; observability gate `FILTER(?h = mc:live || ?h =
mc:uncertain)`; spanning reach over `mc:positsManeuver → mc:alignsToCore`).

**Expected ABSENT.** `mc:eliminates(v:hf_absA, v:explOther)` — an explanation not
using `v:coreK` is not eliminated (a real over-elimination guard; positive
control = the two derived edges).

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** Realized as V-C8-2 (drop the face's health).

**Grounding.**
- §11.3: *"Hard facts — present, absent, or a pinned position — eliminate every
  explanation inconsistent with them. … a spanning observable is expected
  whichever aligned record ran, so its absence eliminates every explanation using
  that core …"* — worked: *"Face A is grounded in a component of the core M3 and
  M6 both align to, so it is expected to fire whichever of them ran: its silence
  eliminates every explanation using that core."*
- §7.2.1 (grounding = spanning), §8.8 (validation observability).

**0.4.20.2 amendment (RC-10 validation gate; pkg-0.8 row 41 "All 14 RCs",
decision-log 2026-08-14; `r-c8-1` §11.3 / `mc.ttl:1161`).** The repaired `r-c8-1`
additionally requires the observing face to be `mc:validationStatus mc:validated`
(§11.3 "a signal missing from a face that was … never validated (§8.8) eliminates
nothing"). The fixture adds `v:faceA mc:validationStatus mc:validated`; the two
derived `mc:eliminates` edges are otherwise unchanged. (Without it the
observability gate fails and the spanning silence eliminates nothing.)

## V-C8-2 — C8 · same silence, observing face BLIND ⇒ eliminates nothing (observability gate)

**Input facts.** Ablation of V-C8-1: `v:faceA`'s health goes to
`mc:faceHealth mc:blind` (its source went down for the window). Everything else
identical.

**Expected DERIVED.** None — the observability gate `FILTER(?h = mc:live || ?h =
mc:uncertain)` in `r-c8-1` fails on a blind face, so the rule does not fire.

**Expected ABSENT.** `mc:eliminates(v:hf_absA, v:explM3)` and
`mc:eliminates(v:hf_absA, v:explM6)` — a signal missing from a blind face
eliminates nothing. **This is a live test:** its positive control is V-C8-1 (same
setup, healthy face → both edges derived), so the absence is caused by the
health flip, not by the rule never firing.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** This vector **is** the twist. `ablation_of: V-C8-1`.

**Grounding.**
- §11.3: *"elimination by absence MUST read the observing face’s health at the
  relevant time (§8.2) and an expected-observability check, and a signal missing
  from a face that was blind, degraded below the trigger, or never validated
  (§8.8) eliminates nothing."* — worked: *"Now suppose Face B’s source was down
  for the window in question. Its silence now eliminates nothing at all … because
  the observability condition fails."*

## V-C8-3 — C8 · forced facts are the intersection, run backward

**Input facts.** An `mc:ExplanationFan` `v:fan` whose surviving explanations all
posit a shared record/fact `v:ff1` ("whatever every survivor still shares"), and
some fact `v:ffNotShared` posited by only part of the fan. The reconstruction run
carries the travelling qualifiers (depth bound, library revision, §11.1/§11.4).

**Expected DERIVED.** `mc:forcedFact(v:fan, v:ff1)` with `v:ff1 a mc:ForcedFact`
(+ PF-1 `mc:hasProvenanceKind mc:Derived`, PF-2 `mc:derivedInRun`). Produced by
**`r-c8-2-forced-fact-intersection.rq`** (backward intersection over the
surviving fan).

**Expected ABSENT.** `mc:forcedFact(v:fan, v:ffNotShared)` — a fact only some
survivors agree on is not forced ("Rows with several live cells stay open").
Positive control = the derived shared forced fact.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** None.

**Grounding.**
- §11.3: *"Whatever every survivor still shares is forced."* and *"A row where
  only one cell stays live is forced: every surviving explanation agrees there.
  Rows with several live cells stay open, and no amount of plausibility closes
  them."*
- §11.4: *"What an intersection over a depth-bounded search establishes is forced
  within that bound …"* (the bound MUST travel).

**0.4.20.2 amendment (RC-12 + RC-13; rows 45 + 47, decision-log 2026-08-14).**
`r-c8-2` now intersects the surviving fan **by canonical maneuver identity**
(`COALESCE(mc:canonicalManeuver, self)`; `r-c2-4` gives the singleton `v:rec_shared`
its own self-canonical) and mints the `mc:ForcedFact` IRI as
`IRI(CONCAT(STR(?fan), "-forced-", SHA256(CONCAT(STR(?fan), "|", STR(?r)))))`
(row 47(a), verbatim). The vector no longer fixture-asserts `v:ff1`; it lets
`r-c8-2` **mint** the forced fact and the contract checks the ACTUAL minted IRI.
DERIVED `mc:forcedFact(v:fan, v:fan-forced-635641…a7a6f)` — SHA-256 of
`fan|rec_shared`; ABSENT `mc:forcedFact(v:fan, v:fan-forced-19f84be3…df620)` — the
IRI that WOULD be minted for the non-shared `v:ffNotShared`, never minted because
it is not posited by every survivor. This closes the contract-precision item
flagged 2026-08-13 ("ACCEPTANCE 20/20 PASS": the run had passed via a
fixture-asserted `v:ff1` edge).

## V-C8-4 — C8 · plausibility is a read-only readout: it orders, it never eliminates

**Input facts.** A fan with ≥2 survivors after a genuine spanning elimination
(as in V-C8-1) — a higher-plausibility survivor `v:explTop` and a
lower-plausibility survivor `v:explLow`. Each carries a `mc:plausibilityScore`
(declared weighted combination, §11.2 / §7.4).

**Expected DERIVED.** `mc:plausibilityScore` on each explanation (via
**`r-c8-3-plausibility-rollup.rq`**). **Idiom limit (flagged):**
`mc:plausibilityScore` is a `DatatypeProperty` with a **literal** object, which
the deposit's CURIE-pair idiom cannot express (`expand("6.8")` would mint a
bogus IRI). The ordering is stated here in prose and is not machine-checked in
`expected.json`.

**Expected ABSENT.** `mc:eliminates(v:hf_absA, v:explLow)` — plausibility MUST NOT
prune any member; the low-plausibility survivor stays in the fan. Positive
control = V-C8-1 (proves `mc:eliminates` genuinely fires on real grounds), so
this absence is meaningful.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** None.

**Grounding.**
- §11.2: *"Plausibility MUST be read-only ranking. It MAY order the fan; it MUST
  NOT eliminate any member. Adjacent scores are routinely coin-flip close;
  treating the top as a finding is nonconformant."*
- §11.4: *"A conformant implementation MUST assert as fact only what is forced."*

## V-C8-5 — C8 · an empty fan is reported as empty, not resolved to the nearest candidate

**Input facts.** An `mc:ExplanationFan` `v:fanE` with **no** `mc:hasExplanation`
members — no maneuver sequence in the library is consistent with the evidence
within the depth bound. A nearest inconsistent candidate `v:nearestCandidate`
exists but is out of the fan.

**Expected DERIVED.** `mc:fanStatus(v:fanE, mc:fanEmpty)` — the empty fan is
reported as such. Produced by **`r-c8-5-empty-fan-detection.rq`** (`FILTER NOT
EXISTS { ?fan mc:hasExplanation ?any }` → `mc:fanEmpty`).

**Expected ABSENT.**
- `mc:fanStatus(v:fanE, mc:fanPopulated)` — it is not populated (positive control:
  r-c8-5's other branch gives a populated fan `mc:fanPopulated`).
- `mc:forcedFact(v:fanE, v:nearestCandidate)` — an empty fan MUST NOT be resolved
  by reporting the nearest inconsistent candidate as forced.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** None.

**Grounding.**
- §11.1.2: *"Where no maneuver sequence in the library is consistent with the
  evidence, the fan is empty, and an empty fan MUST be reported as such rather
  than as a conclusion. … An empty fan MUST NOT be resolved by relaxing evidence
  until something survives, by widening the bound silently, or by reporting the
  nearest inconsistent candidate."*
- §11.4 (derived-verdicts-or-silence).

## V-C8-6 — C8 · diagnostic counterfactual: which observation would split the fan

**Input facts.** A fan with several survivors. A candidate
`mc:DiagnosticObservation` `v:diagObs` on observable `v:obsD` whose `mc:Grounding`
is spanning against a core (its absence would eliminate every route using it), and
whose observing face could make it (observability holds). A second candidate
`v:diagObsNull` that would confirm the favourite and eliminate nothing.

**Expected DERIVED.** `mc:eliminatesIfAbsent(v:diagObs, v:explToElim)` — the
observation that, made and found absent, would eliminate a survivor. Produced by
**`r-c8-4-diagnostic-counterfactual.rq`**. The rule also sets `mc:diagnosticValue
true`; **idiom limit (flagged):** that is a **literal** object, not expressible as
a CURIE pair — stated here in prose only.

**Expected ABSENT.** `mc:eliminatesIfAbsent(v:diagObsNull, v:explTop)` — an
observation confirming the favourite and eliminating nothing has no diagnostic
value. Positive control = the derived edge.

**Expected SHACL verdict.** Conforms **True**.

**Ablation twist.** None.

**Grounding.**
- §11.2.2: *"for each candidate observation, which survivors it would eliminate
  were it made and found present, and which were it made and found absent."* and
  *"A high-value observation is one that splits the fan, which is not the same as
  one that confirms the top-ranked explanation — an observation confirming the
  favourite and eliminating nothing has no diagnostic value at all."*

**0.4.20.2 amendment (RC-10 validation gate; pkg-0.8 row 41, decision-log
2026-08-14; `r-c8-4` §11.2.2/§11.3 / `mc.ttl:1161`).** The repaired `r-c8-4`
requires the observing face to be `mc:validationStatus mc:validated` (a
`neverTested` / `validationFailed` face makes no diagnostic counterfactual). The
fixture adds `v:faceD mc:validationStatus mc:validated`. Without it `r-c8-4` does
not fire, `v:diagObs` never receives its PF-1 (`mc:hasProvenanceKind mc:Derived`),
and `mc:DiagnosticObservationProvenanceShape` reports a violation (Conforms
**False**); with it, `mc:eliminatesIfAbsent(v:diagObs, v:explToElim)` is derived
and Conforms **True**.

## V-C8-7 — C8 · completeness-claim SHOULD limb: no claim ⇒ advisory SHOULD-NOT-rely

**Input facts.** A forced fact `v:ff1` (from V-C8-3) whose reconstruction run
carries **no** completeness claim (§4.3.3) — the conclusion is qualified by an
unstated scope.

**Expected DERIVED.** An advisory `sh:ValidationResult` at **`sh:Info`** severity
(`sh:sourceShape mc:ForcedRelativityShape`, `sh:resultPath
mc:runCompletenessClaim`) — SHOULD-NOT-rely. Produced by
**`r-c8-6-completeness-claim-should.rq`** (its negative — a run carrying a claim —
yields zero).

**Expected SHACL verdict.** The output is an `sh:Info` advisory (a SHOULD, not a
MUST). **Idiom limit (flagged):** the deposit's boolean `conforms` cannot
represent `sh:Info` severity, so `conforms` is left unset for this vector; the
advisory is stated here. Verify against the harness.

**Expected ABSENT.** N/A.

**Ablation twist.** None (the positive/negative pair is claim-absent vs
claim-present).

**Grounding.**
- §11.3: *"Where the library carries a completeness claim (§4.3.3), the claim is
  what the qualifier reads; where it carries none, the conclusion is qualified by
  an unstated scope and SHOULD NOT be relied on."*

## V-FIN-1 — FIN · a projection that collapses the three §10.5.3 states MUST declare it

**Input facts.** A projection `v:proj` (a lens over the coverage substrate) that
reads, in one declared scope, a record in a **design gap** (`mc:designGap`) and a
distinct record in a **config gap** (`mc:configGap`) — separable §10.5.3 states —
while declaring it collapses **no** states (`mc:collapsesStates` "declares-none").

**Expected DERIVED.** A `sh:ValidationResult` at **`sh:Violation`**
(`sh:sourceShape mc:CollapseDeclaredShape`, `sh:resultPath mc:collapsesStates`).
Produced by **`r-fin-1-collapse-semantic-match.rq`** — the declaration does not
match the derivable separability.

**Expected SHACL verdict.** Conforms **False**. Positive control: the companion
projection that **declares** the collapse produces no result → Conforms **True**.

**Expected ABSENT.** N/A.

**Ablation twist.** The collapse itself is the §10.5.3 failure mode ("a single
not covered collapses them"); V-C7-2 is the separable (conforming) counterpart.

**Grounding.**
- §10.5.3: *"Three states MUST be separable wherever coverage is reported, and a
  single not covered collapses them. … a projection that collapses it MUST
  declare that it does (§10.1.2)."*
- §12.1 (the projection rule).

## V-FIN-2 — FIN · a projection that silently drops a derived fact in scope

**Input facts.** A projection `v:proj2` that reads a record carrying a derived
coverage fact within its declared scope but declares no narrowing
(`mc:declaredNarrowing` absent) — it drops the fact silently.

**Expected DERIVED.** A `sh:ValidationResult` at **`sh:Violation`**
(`sh:sourceShape mc:ProjectionNoSilentDropShape`, `sh:resultPath
mc:declaredNarrowing`). Produced by **`r-fin-2-projection-no-silent-drop.rq`**.

**Expected SHACL verdict.** Conforms **False**. Positive control: the companion
projection that **declares** its narrowing → Conforms **True**.

**Expected ABSENT.** N/A.

**Ablation twist.** None.

**Grounding.**
- §12.1: *"A projection MUST NOT silently drop derived facts within its declared
  scope either. A view may narrow — that is what makes it a view — but the
  narrowing MUST be declared, so a reader can tell what was left out from what was
  never there."*

**0.4.20.2 amendment (RC-14; row 43 / rc14-proxy (a), decision-log 2026-08-14).**
`r-fin-2` was **downgraded from `sh:Violation` to `sh:Info`** advisory ("candidate
silent-drop — presentation not modeled") until a rendered-output model exists.
Because the full semantic match reads the projection's rendered output arity
(presentation altitude, not modeled as RDF), the rule cannot CONFIRM an omission,
only flag it. So the undeclared narrowing is now an ADVISORY, not a MUST-violation,
and `conforms` no longer goes False from `r-fin-2`. Per the established `sh:Info`
idiom (V-C8-7, V-C7-2), **`conforms` is left unset** for this vector (it was `False`
at 0.4.20.1, when `r-fin-2` emitted `sh:Violation`); the advisory emission is
verified against the harness (`sh:Info`, `sh:sourceShape
mc:ProjectionNoSilentDropShape`, `focus=v:proj2`), not as a boolean. The fixture is
unchanged — the vector still exercises the same undeclared-narrowing projection.
(The "Expected DERIVED / SHACL verdict" lines above describe the 0.4.20.1 behavior.)

## V-FIN-3 — FIN · a projection that reorders sequenced facts undeclared

**Input facts.** A projection `v:proj3` that reads sequenced facts
(`mc:stepIndex`) but presents them in an order the substrate does not support,
declaring no reordering.

**Expected DERIVED.** A `sh:ValidationResult` at **`sh:Violation`**
(`sh:sourceShape mc:ProjectionOrderDeclaredShape`, `sh:resultPath
mc:declaredNarrowing`). Produced by **`r-fin-3-projection-order-declared.rq`**.

**Expected SHACL verdict.** Conforms **False**. Positive control: the companion
projection that **declares** the reorder → Conforms **True**.

**Expected ABSENT.** N/A.

**Ablation twist.** None.

**Grounding.**
- §12.1: *"where the facts a projection reads are sequenced, the projection MUST
  NOT present them in an order the substrate does not support, and a reordering
  that changes what a reader would infer about sequence MUST be declared exactly
  as an omission is. A view that silently reorders asserts a chronology nobody
  derived."*

**0.4.20.2 amendment (RC-14; row 43 / rc14-proxy (a), decision-log 2026-08-14).**
`r-fin-3` was **downgraded from `sh:Violation` to `sh:Info`** advisory ("candidate
silent-reorder — presentation not modeled") until a rendered-output model exists.
As with V-FIN-2, the presented order is not modeled as RDF, so the rule flags but
cannot confirm a reorder. **`conforms` is left unset** for this vector (it was
`False` at 0.4.20.1, when `r-fin-3` emitted `sh:Violation`); the advisory emission
is verified against the harness (`sh:Info`, `sh:sourceShape
mc:ProjectionOrderDeclaredShape`, `focus=v:proj3`), not as a boolean. The fixture is
unchanged. (The "Expected DERIVED / SHACL verdict" lines above describe the
0.4.20.1 behavior.)

<!-- END SCENARIOS -->
