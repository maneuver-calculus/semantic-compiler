# mc-core 0.4.20.2 — Repair Manifest

Every rule repaired, every term minted, every shape touched this serial, with
the ruling that governs it. Rulings: pkg-0.8 return 2026-08-14T02:54:11Z and
pkg-0.9 return 2026-08-14T18:54:31Z (both verbatim in the build repo's
decision log; PENDING-RATIFICATION rows 40–55 terminal; cluster diffs S1/S2
SIGNED 2026-08-14).

## Rules repaired or authored (13)

| Rule file | Root cause(s) | Governing ruling |
|---|---|---|
| r-c2-1-core-membership.rq | RC-01 | F7 (signed ps-1.1.0-c4): state limb re-applies §3.3's operator test; no pattern-altitude mc:satisfies read |
| r-c2-3-denotes-same-maneuver.rq | RC-02, RC-03 | §3.2 four-component anatomy + DSP-6: patternRole in both containment directions; clause-grouped value-set comparison. Clause-boundary premise enforced by mc:ClausePatternCardinalityShape (row 52) |
| r-c2-4-canonical-maneuver.rq (NEW) | RC-12 | Row 45 (a): canonical representative = lowest full-IRI codepoint order within the denotesSameManeuverAs closure; singletons self-canonical (flagged interpretation) |
| r-c6-1-health-ladder.rq | RC-04, RC-05 | F-C2-1(b) (mc.ttl combinatorThreshold: "MUST NOT default to the permissive reading"): COALESCE removed, declared 1≤k≤n required; row 46 (a): totality guard extends to enrichment sources |
| r-c7-1-profile-bounds-record.rq | RC-07 | Row 44 (b) posture join + the DETERMINED §10.5.2 tether (?dm mc:breaksManeuver ?m; cure F1, reviewer-verified) |
| r-c7-3-coverage-gap-cell.rq | RC-06 | coverageGapCell domain mc:Scope: occupancy tested within the scope via mc:includesMember (enumeration; comprehension stays row-37(c) deferred) |
| r-c8-1-elimination.rq | RC-10, RC-11 | §11.3 encoding (signed ps-1.1.0-c8): validation gate (neverTested eliminates nothing, validationFailed blind); discriminating limb on groundsInComponent→variationElement→variationOfRecord |
| r-c8-2-forced-fact-intersection.rq | RC-12, RC-13 | Rows 45+47: intersection through mc:canonicalManeuver; ForcedFact IRI = IRI(CONCAT(STR(?fan), "-forced-", SHA256(CONCAT(STR(?fan), "|", STR(?r_canonical))))) |
| r-c8-4-diagnostic-counterfactual.rq | RC-10 | Same validation gate |
| r-fin-1-collapse-semantic-match.rq | RC-07 | Row 44 (b): config-gap limb mirrors r-fin-4's aggregate quantifier through the posture path |
| r-fin-2-projection-no-silent-drop.rq | RC-14 | Row 43 (a): sh:Violation → sh:Info advisory until rendered output is modeled |
| r-fin-3-projection-order-declared.rq | RC-14 | Row 43 (a): same downgrade |
| r-fin-4-states-separable.rq | RC-07, RC-08, RC-09 | Three-state MUST (signed ps-1.1.0-c7) + row 42 (a): three branches, typed CoverageStateValue emissions, aggregate config quantifier; break-only co-fire tolerated documented (row 53 a) |

## TBox terms minted (4) — all through the authorship gate

| Term | Ruling |
|---|---|
| mc:DeploymentPosture (owl:Class) | Row 44 (b); sheet ps-1.0.0-posture; §4.3.2 aggregate |
| mc:deploysDefender (DeploymentPosture→DefenderManeuver) | Row 44 (b); first range-DefenderManeuver property; cardinality RULED many-to-many, no axiom (F-P-1 a, row 48) |
| mc:namesPosture rdfs:range → mc:DeploymentPosture | Row 44 (b); closes C7 open item O-5 (the single merge REVISION, byte-logged) |
| mc:postureCompletenessClaim (DeploymentPosture→mc:Scope) | F-P-3 (b), row 50; name balloted in the option label; optional per §4.3.2 "any" |

Posture identity RULED shared-individual (F-P-2 a, row 49) — IRI-identity
comparability, no axiom needed.

## TBox statements added (2)

mc:designGap skos:exactMatch mc:stateNoPlacementAvailable ·
mc:configGap skos:exactMatch mc:statePlacementUnplaced — row 42 (a):
finding-label aliases of the typed values; nothing retyped.

## Shapes (3 touched/authored)

| Shape | Change | Ruling |
|---|---|---|
| mc:DeploymentPostureShape, mc:NamesPostureRangeShape (NEW) | Posture cluster well-formedness | Row 44 (b) |
| mc:TraceAnnotationShape | sh:hasValue "0.4.20.1" → sh:in ("0.4.20.1" "0.4.20.2") | Row 51 (a): last-touched stamp convention; extended per serial |
| mc:ClausePatternCardinalityShape (NEW) | minCount 1 / maxCount 1 on mc:clausePattern per mc:Clause | Row 52 (a): enforces the TBox's own "wraps exactly" text |

## Registry

453 → 459 terms (+DeploymentPosture, +deploysDefender, +DeploymentPostureShape,
+NamesPostureRangeShape, +postureCompletenessClaim, +ClausePatternCardinalityShape),
all status RATIFIED with their ruling rows.

## Verification chain

Sealed adversarial review: FAIL (1 blocking: r-c7-1 authored beyond ruling) →
cures by determination → PASS-WITH-FINDINGS, remainders swept. Internal:
acceptance 20/20 · ablation 3/3 · regression family 47/47 · pyshacl
Conforms True · OWL-RL clean · ci-gate GREEN (strict manifest). Independent:
the 2026-08-13 suite, amended by documented hunk-mapped items only,
170 PASS / 0 FAIL / 1 INFO ×2 digest-identical on this serial's candidates.

## Explicitly not in this serial

Spec-text amendment batch (row 39: next spec version, post-deposit) ·
mc:membershipComprehension expression language (row 37 c: amendment) ·
mc:Control / killed-control cascade (O-5-adjacent, deferred) · policy ABox
values (Wave 2 F4 pending) · rendered-output projection model (row 43's
advisory stands until modeled).
