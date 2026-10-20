# build/rules/ — the O-1 SPARQL rule stratum (mc-core 0.4.20.1)

Wave 5 · task `W5-o1-rule-stratum` · corpus sha256 `65b2c0f51cf7`
(MC-SPEC 0.4.20, 141 clauses, FINAL FOR 0.4.X, VERIFIED) · ontology
revision `0.4.20.1`.

Substrate this stratum reads (content-complete, never edited by this
task): `build/mc.ttl` `6c5ad0359fb4…` (4277 stmts) ·
`build/shapes.shacl.ttl` `32b33b0e711e…` (1634 stmts).

The corpus is the sole spec read path; every rule header quotes its
operative sentence byte-verbatim from `tools/mc-spec/assets/clauses.jsonl`
with its clause ID.

---

## STEP 2 — the execution idiom found in the frozen deposit (READ ONLY)

**Cites.** The deposit runs a *staged reasoning stack*, not a bag of
standalone queries:

- `deposit/0.2.1/conformance/run_conformance.py:44-53` `run_stack()`:
  for each pipeline step, `owl-rl` runs
  `owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(data)` and
  `shacl-af` runs `pyshacl.validate(data, shacl_graph=shapes,
  advanced=True, inplace=True)`.
- Pipeline order comes from `deposit/0.2.1/manifest.yaml:31-42`
  (`reasoning.pipeline`), default `["owl-rl", "shacl-af", "owl-rl"]`;
  `manifest.yaml:34-36` names the stateful stratum: *"The stateful
  stratum that exceeds OWL-RL (SHACL-AF): establishes-from-value-
  domination, operator-based satisfaction, four-valued health/blinding,
  coverage."*
- The rules themselves live INSIDE `deposit/0.2.1/shapes.shacl.ttl` as
  SHACL-AF `sh:SPARQLRule` nodes — e.g. `shapes.shacl.ttl:209-212`
  `sh:rule [ a sh:SPARQLRule ; sh:prefixes … ; sh:construct """
  CONSTRUCT { $this mc:establishes ?b . } … """ ]`, attached to a shape
  and fired over its `sh:targetClass`/`$this`.
- `deposit/0.2.1/conformance/expected.json` + `vectors.trig` are the
  portable contract: named-graph vectors, each with `derived` (triples
  that MUST appear) and `absent` (triples that MUST NOT), plus a
  `conforms` verdict — the runner checks the post-stack graph against
  them (`run_conformance.py:83-95`).
- `deposit/0.2.1/reconstruct.py` is a *reference solver* (Python
  forward-backward search), explicitly "reference-implementation, not
  framework" (`reconstruct.py:22-25`) — NOT the rule idiom; the rule
  idiom is the SHACL-AF `sh:construct` bodies above.

**Idiom in one line.** A rule is a SPARQL `CONSTRUCT` body; the stack
materialises it, interleaved with OWL-RL closure, and a SHACL pass
validates the result against the vectors.

**The extension this stratum takes (flagged, not silent).** The task
mandates standalone `.rq` files in `build/rules/`. I author each rule as
a standalone `PREFIX … CONSTRUCT { … } WHERE { … }` query — byte-for-byte
the same SPARQL that would sit inside a deposit `sh:construct`, but
liftable and reviewable on its own. Two deliberate departures from the
deposit, both required by this repo's rules:

1. **Separate derived graph, never in-place.** The deposit uses
   `inplace=True`, materialising derivations INTO the data graph. This
   repo's §2.3 discipline (task STEP 3) requires "the derived graph is a
   separate output graph, never written into `mc.ttl`." So the runner
   (`verify_rules.py`) executes each `.rq` via `rdflib` `graph.query()`
   and unions the results into a SEPARATE `derived` graph; `mc.ttl` is
   read-only input. A `.rq` derivation lifts into the deposit harness as
   the `sh:construct` of a `sh:SPARQLRule`; a `.rq` *check* (the
   anchor-only / semantic-match rules) lifts as a `sh:SPARQLConstraint`
   whose `sh:select`/CONSTRUCT emits `sh:ValidationResult`.
2. **Checks emit `sh:ValidationResult`.** Where the anchoring shape is
   *anchor-only* (its comment says the constraint "is not SHACL-core-
   decidable; it lands at rule stratum (O-1)"), the `.rq` realises the
   semantic predicate and CONSTRUCTs a `sh:ValidationResult` referencing
   the anchoring shape. This mints no `mc:` construct (SHACL vocabulary
   only) and keeps the authorship gate clean.

Provenance per the ruled substrate idiom (mc.ttl:1015-1017, 1545,
3707, 687): a rule that derives a *reified fact node* stamps PF-1
(`mc:hasProvenanceKind mc:Derived`) and PF-2 (`mc:derivedInRun` →
`mc:DerivationRun`/`mc:ReconstructionRun`) on the node; a rule that
derives an *edge* on a `mc:relationProvenance mc:Derived` predicate
carries its provenance by residing in the derived graph (per-edge PF is
not part of the ruled idiom — RDF edges are unreified). Check rules
emit reports, not `mc:` facts, so carry no PF.

---

## STEP 1 — the enumeration (obligation → clause → source → rule file)

Complete sweep of the deferred-to-rule-stratum obligations across
`build/mc.ttl`, `build/shapes.shacl.ttl`, `sheets/ps-1.1.0-c*.md`,
`sheets/ps-1.0.0-fin.md`, `reviews/*.md`, and `logs/run-log.jsonl`
`open[]` items (grep `O-1|rule stratum|rule-stratum` + the run-log
`open[]` harvest).

**Scope reconciliation.** `docs/wd-2.9.0.md:40-44` (THE resume anchor)
scopes the W5 O-1 rule-stratum step to: *"O-1 SPARQL rule stratum
(opus; carries **C7 record⊆profile, C8 reconstruction rules incl. §11.3
SHOULD limb, FIN collapse semantic-match**)"*; the task adds **C6
health-ladder** and **C2 core-membership** (both confirmed marked
derived/O-1 in the substrate). Those are the **KNOWN members** — the
mandated authored set (`AUTHORED` below). The remaining per-cluster O-1
deferrals logged in W1–W4 are the *lower-layer input-end* derivations
(satisfaction, establishes, typing, grade, coverage-cells) that the
KNOWN members read; they are enumerated here and marked `DEFERRED`
(next rule-stratum sub-wave) or `FORK` (needs a formal ballot), each
with owner — no silent drop.

### Authored this wave (KNOWN members — 13 obligations, 13 files)

| # | obligation | clause(s) | source artifact | rule file |
|---|---|---|---|---|
| O1-C8-a | `mc:eliminates` — hard facts eliminate inconsistent explanations; elimination-by-absence health/grounding/observability-conditioned | §11.3, §11.2.2, §4.3.4 | mc.ttl:1147 `mc:eliminates`; run-log `W4-s5-c8-build` | `r-c8-1-elimination.rq` |
| O1-C8-b | `mc:forcedFact`/`mc:ForcedFact` — backward intersection over surviving fan; travelling qualifiers + PF-1/PF-2 | §11.3, §11.4 | mc.ttl:3707 `mc:ForcedFact`, 1398 `mc:forcedFact`; shapes `ForcedRelativityShape`,`ForcedFactProvenanceShape` | `r-c8-2-forced-fact-intersection.rq` |
| O1-C8-c | `mc:plausibilityScore` — read-only weighted combination; orders, never eliminates | §11.2 | mc.ttl:2101 `mc:plausibilityScore`; shapes `PlausibilityReadOnlyShape` | `r-c8-3-plausibility-rollup.rq` |
| O1-C8-d | `mc:eliminatesIfPresent`/`…IfAbsent`/`mc:diagnosticValue` — diagnostic counterfactual | §11.2.2 | mc.ttl:4208 `mc:DiagnosticObservation`,1048 `mc:diagnosticValue` | `r-c8-4-diagnostic-counterfactual.rq` |
| O1-C8-e | `mc:fanStatus mc:fanEmpty` — empty-fan detection (report as empty, not conclusion) | §11.1.2 | mc.ttl:4217 `mc:ExplanationFan`; shapes `EmptyFanDisciplineShape` | `r-c8-5-empty-fan-detection.rq` |
| O1-C8-f | §11.3 SHOULD limb — completeness-claim advisory (SHOULD-NOT-rely when run carries no claim) | §11.3 | mc.ttl:2461 `mc:runCompletenessClaim`; shapes `ForcedRelativityShape` | `r-c8-6-completeness-claim-should.rq` |
| O1-C7-a | record⊆profile cross-object containment (break/grounding readings MUST NOT exceed the profile) | §10.5.2 | shapes:1107 `ProfileBoundsRecordShape` | `r-c7-1-profile-bounds-record.rq` |
| O1-FIN-a | collapse semantic-match — `mc:collapsesStates` declaration matches actual §10.5.3 collapse (F-FIN-3 A) | §10.5.3, §12.1 | mc.ttl:599 `mc:collapsesStates`; shapes `CollapseDeclaredShape` | `r-fin-1-collapse-semantic-match.rq` |
| O1-FIN-b | projection no-silent-drop MUST limb — dropped derived fact in scope, undeclared | §12.1 | shapes:1157 `ProjectionNoSilentDropShape` | `r-fin-2-projection-no-silent-drop.rq` |
| O1-FIN-c | projection order-declared MUST limb — unsupported/undeclared reorder | §12.1 | shapes:1166 `ProjectionOrderDeclaredShape` | `r-fin-3-projection-order-declared.rq` |
| O1-FIN-d | three §10.5.3 coverage states separable where coverage is reported | §10.5.3 | shapes:1312 `StatesSeparableShape`; mc.ttl:1038 `mc:designGap`,700 `mc:configGap` | `r-fin-4-states-separable.rq` |
| O1-C6-a | `mc:faceHealth` — four-row Kleene health ladder, first-matching-row-wins | §8.2 | mc.ttl:1282 `mc:faceHealth` (marked `mc:relationProvenance mc:Derived`, O-1) | `r-c6-1-health-ladder.rq` |
| O1-C2-a | `mc:alignsToCore` — core membership by test (P* satisfied, m* included, Q* established) | §4.4.5.1, §2.3 | mc.ttl:182 `mc:alignsToCore` ("Rule stratum (O-1)") | `r-c2-1-core-membership.rq` |

### Enumerated and deferred (lower-layer / O-2 / fork — not authored this wave)

| obligation | clause(s) | source | disposition |
|---|---|---|---|
| C1 `mc:membershipComprehension` expression language | §14.2/§S4 | run-log `W1-*`; mc.ttl:1763 | **FORK** — expression language never balloted ("open item O-1, bound at the rule-stratum wave"); choosing SPARQL vs SHACL vs a DSL is underdetermined → a formal ballot (fork discipline), not improvised |
| C2 `mc:coreSubsumes` subsumption order | §4.4.5.3 | mc.ttl:824; run-log `W2-s5-c2-build` | DEFERRED (input-end) |
| C2 `mc:canonicalManeuver`/`mc:denotesSameManeuverAs` canonical-key | §4.4.2.1 | mc.ttl:423,994; `W2-s7b-c2-cures` | **O-2** (record-identity), deferred |
| C2 `mc:coreSupport`/`mc:coreStability` measures | §4.4.5.4 | mc.ttl:836,812 | DEFERRED |
| C2 P*/Q* estimator intersection | §4.4.4 | mc.ttl:786,798 | DEFERRED |
| C3 `mc:satisfies` (reflexive-or-reach, §3.3.1 no-join, operator test) | §3.3.1 | run-log `W2-s5-c3-build`; mc.ttl:2472 | DEFERRED (R-C2-1 reads it as input) |
| C3 `mc:contested` detection | §3.4.1.1 | run-log `W2-s5-c3-build` | DEFERRED |
| C3 default-open reachable range | §3.1.2 | ps-1.1.0-c3.md | DEFERRED |
| C4 `mc:establishes` operator test | §3.3/§S3 | run-log `W3-s5-c4-build`; mc.ttl:1205 | DEFERRED (R-C2-1 reads it as input) |
| C4 `mc:canUnlock`/`mc:canUnlockCore` | §6.2/§6.2.2 | mc.ttl:388,400 | DEFERRED |
| C4 reading-class population / disposition / transfer / §4.6.3 | §4.6.x | run-log `W3-s5-c4-build` | DEFERRED |
| C4 SD-C4-3 unsatisfied-clause routing | §4.6.4/§4.3.1 | `W3-s5-c4-build`; decision-log 2026-08-11 | **O-2 (C7)**, deferred (amendment applied; routing derivation is coverage-side) |
| C5 `mc:groundingRole` (spanning/discriminating) | §7.2.1 | mc.ttl:1468 | DEFERRED (R-C8-1 reads it as input) |
| C5 grade/`mc:gradeDisagreement`/`mc:isChokepointGrounding`/`mc:noTransferDemonstrated` | §7.x/§8.6/§15.4 | run-log `W3-s5-c5-build` | DEFERRED |
| C5 §10.1 unknown-reading escalation | §10.1/§10.4 | `W3-s5-c5-build` | DEFERRED |
| C6 source-unreported → no-health escalation (fuller) | §8.2.1 | mc.ttl:2632 | PARTIAL in R-C6-1 (escalation limb honest-scoped); fuller escalation DEFERRED |
| C6 test-node linkage | §4.4.3.1 | `W4-s6-c6-gate` | **O-2**, deferred |
| C7 `mc:occupiesCell`/`mc:cellBreaks`/`mc:breaksManeuver`/`mc:coverageGapCell` | §9.2/§9.3/§9.4 | mc.ttl:1866,433,375,858; `W4-s5-c7-build` | DEFERRED (input-end) |
| C7 five coverage-dimension derivations + across-face max; four profile-term derivations | §10.1 | `W4-s5-c7-build` | DEFERRED |
| C7 F-C2-1(b) fits-none/unmodeled/unknown + §4.6.4 attribution-time + §10.4 escalation | §10.4/§4.6.4 | `W4-s5-c7-build` | DEFERRED |

**Enumerated total:** 13 KNOWN (authored) + 21 deferred/fork lines
(covering the input-end C1–C7 families) = the complete O-1 sweep.
**Authored this wave:** 13 (all KNOWN members). **Gap stated:** the 21
deferred lines are the lower-layer input-end derivations + one fork
(C1 comprehension) + O-2 items; owners recorded above.

---

## Per-rule log (authored + self-verified)

All 13 rules pass their positive/negative fixture pairs (`verify_rules.py`,
15/15 incl. two ladder variants) and the 5-rule integration test
(`verify_integration.py`: chain PASS + pyshacl(substrate+fixture+derived)
Conforms **True**). Fixtures carry positive controls — the positive case
proves the rule can fire; the negative proves the guard/absence yields zero.

| rule file | sha256/12 | clause(s) | derives | fixture result |
|---|---|---|---|---|
| `r-c8-1-elimination.rq` | `86d68d43532e` | §11.3 | `mc:eliminates` (absence limb: observability gate + spanning reach) | POS eliminates; NEG blind-face → 0 |
| `r-c8-2-forced-fact-intersection.rq` | `0d73f45b1207` | §11.3,§11.4 | `mc:forcedFact`+`mc:ForcedFact` (PF-1/PF-2, backward intersection) | POS forces shared record; NEG no-share → 0 |
| `r-c8-3-plausibility-rollup.rq` | `982b1d7cca9a` | §11.2 | `mc:plausibilityScore` (read-only weighted combination) | POS 2·3+1·0.8=6.8; NEG no-weights → 0 |
| `r-c8-4-diagnostic-counterfactual.rq` | `b7c4bd20e455` | §11.2.2 | `mc:eliminatesIfAbsent`+`mc:diagnosticValue`+PF-1 | POS split flag; NEG blind → 0 |
| `r-c8-5-empty-fan-detection.rq` | `0578e3da0db0` | §11.1.2 | `mc:fanStatus` (fanEmpty/fanPopulated) | POS empty→fanEmpty; NEG populated → no fanEmpty |
| `r-c8-6-completeness-claim-should.rq` | `c24f4e7ab914` | §11.3 (SHOULD) | advisory `sh:Info` (SHOULD-NOT-rely) | POS claim-less→Info; NEG claim → 0 |
| `r-c7-1-profile-bounds-record.rq` | `1e3fc319fd2e` | §10.5.2 | `sh:Violation` (record⊆profile break-containment) | POS defect; NEG admitted cell → 0 |
| `r-fin-1-collapse-semantic-match.rq` | `0715b7c3fc0d` | §10.5.3,§12.1 | `sh:Violation` (declares-none over separable states) | POS mismatch; NEG declared → 0 |
| `r-fin-2-projection-no-silent-drop.rq` | `1a44a334e8cb` | §12.1 | `sh:Violation` (undeclared narrowing over derived facts) | POS violation; NEG declared → 0 |
| `r-fin-3-projection-order-declared.rq` | `7439d9304146` | §12.1 | `sh:Violation` (undeclared reorder over sequenced facts) | POS violation; NEG declared → 0 |
| `r-fin-4-states-separable.rq` | `05a8a880e110` | §10.5.3 | `sh:Info` designGap/configGap separable | POS both states; NEG occupied cell → 0 |
| `r-c6-1-health-ladder.rq` | `a7c741b44dff` | §8.2 | `mc:faceHealth` (4-row Kleene, first-match) +PF-1/PF-2 | POS live; NEG unreported source → 0; variants: blind, degraded |
| `r-c2-1-core-membership.rq` | `8e116d152ae1` | §4.4.5.1,§2.3 | `mc:alignsToCore` (P*∧m*∧Q* test) | POS aligns; NEG missing m* → 0 |

### Verification harnesses (self-test, not spec artifacts)
- `verify_rules.py` — per-rule positive/negative fixture pairs (rdflib CONSTRUCT).
- `verify_integration.py` — 5-rule chain + pyshacl conformance over
  substrate+fixture+derived (fresh disk re-parse; mc.ttl never mutated).

### Flags carried (occurrence/presentation-altitude stand-ins; na — W5 §13.1)
Every flag below is a documented extension (the deposit idiom / content-complete
substrate cannot express the tie without a construct that would breach the
authorship gate); all are read via standard RDF (`rdfs:seeAlso`) as fixture-
supplied stand-ins, never minted into the ontology:
- **R-C8-1 / R-C8-4**: HardFact→observing-Grounding evidence tie (HardFact
  individuation is na/W5). CANDIDATE SPEC ITEM: a first-class evidence tie.
- **R-C8-2**: ForcedFact→forced-record content link (no first-class
  ForcedFact-content predicate). CANDIDATE SPEC ITEM: `mc:forcesRecord`.
- **R-C8-3**: weight→published-quantity binding is deployment ABox (O-6), read
  via `rdfs:seeAlso`.
- **R-FIN-1/2/3**: the full semantic match reads the projection's RENDERED
  output arity (presentation altitude), not modeled as RDF; rules author the
  expressible declaration-layer half. R-FIN-3 reads a flagged record→sequenced-
  occurrence tie.
- **R-C6-1**: `mc:triggerPlusEnrichment` combinator + SD-C6-1 enrichment-
  unreported limb are undispositioned by §8's text (filed SD-C6-1); required/
  redundant/kOfN are covered.
- **R-C2-1**: `mc:satisfies` (domain ConditionState) is read at the requirement-
  pattern altitude as the deferred C3 §3.3.1 satisfaction; the exact
  requirement→state altitude is settled by the deferred C3 rule.
- **R-C7-1 / R-FIN-4**: grounding-dimension containment limb / §10.5.1
  reachability read the deferred C2 element-tier / C3 reachable-range.

---

## W5-o1b — the lower-layer rule sub-wave (10 rules; task `W5-o1b-lower-rules`)

This sub-wave authors the DEFERRED O-1 rules the 20 acceptance vectors
require — exactly the input-end derivations named in
`build/vectors/expected.json`'s `_meta.pending_derived` /
`pending_absent`, plus the two lower-layer supports needed to *derive*
those pending facts and the one task-named label. Nothing a vector does
not need is authored; the remaining deferred lines above keep their owners.

**Vector-required scope (confirmed against `expected.json` pending entries).**

| pending fact (vector) | rule authored here | reads (lower-layer) |
|---|---|---|
| `mc:denotesSameManeuverAs` (V-C2-2) | `r-c2-3-denotes-same-maneuver.rq` | — (extensional required-set match) |
| `mc:isAvailableIn` derived/absent (V-C3-1) | `r-c3-2-availability.rq` | `mc:satisfies` (r-c3-1) |
| `mc:canUnlock` derived/absent (V-C4-1/2) | `r-c4-2-canunlock.rq` | `mc:establishes` (r-c4-1) |
| `mc:groundingRole` derived/absent (V-C5-1) | `r-c5-1-grounding-role.rq` | `mc:elementTier` (r-c2-2) |
| `mc:occupiesCell` (V-C7-2) | `r-c7-2-occupies-cell.rq` | — |
| `mc:coverageGapCell` (V-C7-2) | `r-c7-3-coverage-gap-cell.rq` | `mc:occupiesCell` (r-c7-2) |

**Delta from the raw pending list (stated, per task).** Three lower-layer
supports are authored because a pending fact cannot be *derived* without
them — `mc:satisfies` (§3.3, the edge `mc:isAvailableIn` AND the already-
authored `r-c2-1` read), `mc:establishes` (§6.1, the edge `mc:canUnlock`
composes), `mc:elementTier` (§4.4.3.2, the tier `mc:groundingRole` reads
and the tier `r-c8-1`'s DISCRIMINATING limb needs). One further construct
is authored because the task names it though no pending entry references it
(literal-valued, not machine-checkable in the CURIE idiom): the §15.4
`mc:isChokepointGrounding` label (`r-c5-2`). `mc:canonicalManeuver` (the
deterministic within-group pick) stays DEFERRED O-2 — the vector needs the
grouping edge, not the pick.

**Row-37 gating (mc:membershipComprehension) — NOT gated.** The C2
`r-c2-3` rule does NOT need the row-37 fork resolved.
`mc:membershipComprehension` (mc.ttl:1763) is a `xsd:string` property on
`mc:Scope` for §14.2 scope membership-*by-comprehension*; record identity
(§4.4.2) is EXTENSIONAL required-set coincidence over a record's own P/m/Q,
carrying no comprehension expression. The fork is orthogonal; ballot draft
at `sheets/ballots/pending/row37-membership-comprehension-2026-08-13.md`.

### Authored this sub-wave (10 obligations, 10 files)

| rule file | sha256/12 | clause(s) | derives | fixture result |
|---|---|---|---|---|
| `r-c3-1-satisfies.rq` | `6ccde6d8bc7e` | §3.3, §3.3.1 | `mc:satisfies` (operator test opEquals/opDominates+/opSubsumes+) | POS transitive dominates; NEG common-ancestor → 0 |
| `r-c3-2-availability.rq` | `f61cfce1d699` | §4.2, §3.4 | `mc:isAvailableIn` (whole-precondition; W5-FLAG state membership) | POS state satisfies P; NEG blocked start → 0 |
| `r-c4-1-establishes.rq` | `d2cece58f4a8` | §6.1 | `mc:establishes` (yields-value satisfies requires under its operator) | POS establishes; NEG §6.2 flip → 0 |
| `r-c4-2-canunlock.rq` | `fb319b704f49` | §6.2 | `mc:canUnlock` (yields ∘ establishes ∘ requires; cycles legal) | POS canUnlock; NEG flip vanishes → 0 |
| `r-c2-2-element-tier.rq` | `263740d612c0` | §4.4.3.2 | `mc:elementTier` (core/variation/incidental) +PF-1/PF-2 | POS core+variation; NEG incidental→IncidentalTier |
| `r-c5-1-grounding-role.rq` | `0a802008fa4c` | §7.2.1 | `mc:groundingRole` (spanning/discriminating; component-less→none) | POS both roles; NEG component-less → 0 |
| `r-c5-2-chokepoint.rq` | `60dc647a7e2f` | §15.4 | `mc:isChokepointGrounding` true (m*-only, F-C5-3(a); idiom-limit literal) | POS m*+spanning; NEG P*-position → 0 |
| `r-c2-3-denotes-same-maneuver.rq` | `ce5f8c7b5e7b` | §4.4.2.1 | `mc:denotesSameManeuverAs` (symmetric, non-collapsing required-set match) | POS same-set both dirs; NEG different-set → 0 |
| `r-c7-2-occupies-cell.rq` | `396c8faa138f` | §9.3, §9.4 | `mc:occupiesCell` ((function,locus)→cell; deception fits none) | POS matched cell; NEG deception → 0 |
| `r-c7-3-coverage-gap-cell.rq` | `05e258dec2f4` | §9.4 | `mc:coverageGapCell` (scope-relative empty cells) | POS empty cell; NEG all occupied → 0 |

**Self-verification.** `verify_rules.py` EXTENDED (+10 fixture pairs; the
main-loop negative handler generalised with a `CUSTOM` label for the TOTAL
element-tier rule, whose negative control is "incidental → IncidentalTier,
never CoreTier/VariationTier"). Full run **25/25** (the prior 15 re-run with
no regression + 10 new). `verify_integration.py` EXTENDED: the chain is now
`r-c6-1 → r-c2-1 → r-c2-2 → r-c5-1 → r-c8-5 → r-c8-1 → r-c8-2` — r-c8-1's
formerly hand-supplied `mc:groundingRole mc:spanning` (C5) and the
`mc:elementTier` (C2) it rests on are now DERIVED by the chain; chain PASS +
pyshacl(substrate+fixture+derived) Conforms **True**.

### Deferred register — delta after W5-o1b

Now authored (were DEFERRED in the STEP-1 register above): C3 `mc:satisfies`
+ availability `mc:isAvailableIn`; C4 `mc:establishes` + `mc:canUnlock`; C5
`mc:groundingRole` + `mc:isChokepointGrounding`; C2 `mc:elementTier` (the
`mc:ElementTiering` tier) + `mc:denotesSameManeuverAs`; C7 `mc:occupiesCell`
+ `mc:coverageGapCell`. **Still DEFERRED** (no vector needs them; owners
unchanged): C2 `mc:canonicalManeuver` deterministic pick (O-2),
`mc:coreSubsumes`/`mc:coreSupport`/`mc:coreStability`/P*·Q* estimator; C3
`mc:contested`, default-open reachable range; C4 reading-class population /
disposition / transfer, SD-C4-3 routing (O-2 C7); C5 grade /
`mc:gradeDisagreement` / §10.1 unknown escalation; C6 fuller source-
unreported escalation, test-node linkage (O-2); C7 `mc:cellBreaks` /
`mc:breaksManeuver` / five coverage-dimension + profile-term derivations /
fits-none §10.4 escalation; C1 `mc:membershipComprehension` expression
language (**FORK**, row-37 ballot). §4.4.3.1 perturbation/estimation
required-verdict machinery (the tier's measured input) stays DEFERRED.

### Flags carried (occurrence/altitude stand-ins; W5)
- **R-C3-2 (availability)**: the world-state referent (`mc:isAvailableIn`
  range is left OPEN, mc.ttl:1659) has no first-class container tying a
  state to its member single-node `mc:ConditionState` facts (§3.4). The
  state→held-fact membership is read via `rdfs:seeAlso` (standard RDF, no
  mc: mint) as a FLAGGED fixture stand-in, the r-c8-1 evidence-tie
  precedent. CANDIDATE SPEC ITEM: a first-class world-state / state-
  membership node (owner: C3 world-state sub-wave).
- **R-C2-2 (element tier)**: reads the settled core-component /
  `mc:variationElement` membership structurally; §4.4.3.1's perturbation
  (measured) vs estimation (derived) required-verdict PATHS and the
  path-carrying MUST are the provenance of that INPUT and stay DEFERRED.
- **R-C7-2 (occupies cell)**: `mc:atFunction` × `mc:atLocus` join is exact
  for single-pair placements (vector/fixtures); for a placement recording
  multiple functions AND loci not performed together it over-approximates —
  the structural-edge base (`mc:invalidates`/`mc:evicts`/`mc:observesFace`)
  is the refinement (DEFERRED, C7 occupancy sub-wave).
