> Public derivative notice: this copy removes personal ballot attribution, retains vendor-neutral capability terminology, and uses a distinct `-public.2` compiler/source profile. It is not the original upstream byte-frozen package. Historical statements below describe the parent material; parent manifest hashes and the derivation boundary are recorded in `PUBLIC_DERIVATION.json` at the runtime root.

# mc-core 0.4.20.2 — Deposit Package

**Ontology version:** mc-core 0.4.20.2
**MC-SPEC version:** 0.4.20
**Corpus hash:** 65b2c0f51cf7 (141 clauses; SD-C4-3 amendment 2026-08-11)
**Package assembled:** 2026-08-14
**Deposit approval: pending. DOI / archival publication: pending.**

---

## Identity

mc-core 0.4.20.2 is a conformance projection of MC-SPEC 0.4.20 into
OWL-RL / SHACL / SPARQL. It is the **repair serial** of mc-core 0.4.20.1,
answering the independent semantic test of 2026-08-13 (verdict HOLD; 22 failed
assertions → 14 root causes, all repaired without weakening — see
REPAIR-MANIFEST.md in this package). Under standing rule R-2 ("ontology-only
fixes bump the serial") the spec pin is unchanged and the serial moves:
`[spec-major].[spec-minor].[spec-patch].[ontology-serial]`.

The 0.4.20.1 deposit is preserved byte-frozen as the tested candidate
(sha256 `2d4179524a0f60dc2ea703a1c466d2a6ccf6a8c2d356920ed7df1714e42f16f1`)
and was never edited. It carries no stamp; this serial is the stamp target
(ruling row 40, confirmed pkg-0.9).

## Contents

```
deposit/0.4.20.2/
  mc.ttl                   TBox — 4308 RDF triples, 459 registry terms
  shapes.shacl.ttl         SHACL shapes + rule-anchor stubs — 1676 triples
  mc-policy.ttl            Policy-stratum home (R-6 scaffold; see file header)
  terms-registry.json      Minted-name registry (459 terms, 10 clusters)
  README.md                This file
  REPAIR-MANIFEST.md       Every repaired rule and minted term, with rulings
  CHECKSUMS.sha256         SHA-256 of every file in this package

  rules/                   24 SPARQL CONSTRUCT rules (INDEX.md: order + the
    INDEX.md               0.4.20.2 repair register; 13 rules repaired/new
    r-c2-4-…               this serial incl. the canonical-representative pick)
    …

  conformance/             SELF-VERIFYING, run from this package:
    run_conformance.py     Acceptance runner — 20 vectors, ruled semantics
    ablation.py            Ablation battery (3 cases)
    vectors.trig, expected.json, expected-semantics.md
    regression-ind-20260813/   47-vector regression family transcribed from
                           the independent review's fixtures + its runner
    acceptance-report-20260814.md   this serial's acceptance verdicts

  scripts/verbalize.py     Predicate-to-phrase generator + inspector builder
  inspector/mc-core-0.4.20.2-inspector.html
                           Full-ontology inspector — all 459 terms, all
                           statements verbalized, self-contained HTML
```

## Running the conformance suites

Dependencies: `rdflib`, `owlrl`, `pyshacl` (pinned reference environment:
rdflib 7.6.0 · owlrl 7.6.2 · pyshacl 0.40.1).

```bash
cd deposit/0.4.20.2
python3 conformance/run_conformance.py                          # 20/20 PASS
python3 conformance/ablation.py                                 # 3/3 PASS
python3 conformance/regression-ind-20260813/run_conformance.py  # 47/47 PASS
```

Full-graph validation: pyshacl over `mc.ttl` against `shapes.shacl.ttl`
reports **Conforms: True**; OWL-RL closure yields no `owl:Nothing` membership
and no non-reflexive `owl:sameAs`.

## Independent verification

The 2026-08-13 independent suite — amended only by documented, hunk-mapped
items reflecting ratified rulings (the amendment diff and per-item
adjudications live in the build repo's review record) — was run twice from
clean extractions against this serial's release candidates: **170 PASS /
0 FAIL / 1 INFO, identical assertion digests**. The final runs against this
exact archive are recorded in the build repo
(reviews/independent-test-20260813/).

## What changed from 0.4.20.1

See REPAIR-MANIFEST.md for the complete register. In one paragraph: the 14
root causes repaired (identity, thresholds, scope, posture, validation
gating, canonicalization, minting, proxy severity); the deployment-posture
cluster minted under ruling row 44(b) — mc:DeploymentPosture,
mc:deploysDefender, mc:postureCompletenessClaim, mc:namesPosture's range
closed (O-5) — with forks F-P-1/2/3 ruled; the revision-stamp convention
ruled last-touched (row 51); the clause-pattern cardinality shape authored
(row 52). Every construct entered through the authorship gate: clause text
quoted, forks balloted (pkg-0.8/pkg-0.9), cluster diffs signed 2026-08-14.

## mc-policy.ttl state

Unchanged R-6 scaffold: policy-stratum ontology node + the R-6 boundary
(§3.1.1 origin declarations, §3.1.2 reachable ranges). No deployment values —
the ABox workstream (Wave 2 F4 scoping) remains pending.

## Open items (none blocks a 0.4.20.2 construct)

1. **Amendment batch** — spec-text amendments (SD-C6-1 §8.2.1 generalization
   et al.) remain next-spec-version work, post-deposit, per the deposit-first
   ruling (row 39). The 0.4.20.2 rule stratum already implements the
   conservative enrichment-totality behavior the TBox declares.
2. **mc-policy.ttl ABox workstream** — scaffold only, as above.
3. **Legacy fixture completeness** — the minimal C7/FIN conformance fixtures
   emit substrate-completeness pyshacl violations in conforms-False/unset
   vectors (pre-dating 0.4.20.1; semantics-preserving; a cosmetic
   completion pass is a candidate for the next serial).

## Provenance

Built from the mc-core rebuild repo (bp-1.3.0 governance): independent-review
intake (bundle vendored, suite reproduced 0-diff), pkg-0.8 rulings 8/8, four
build lanes, sealed adversarial review (FAIL → cures by determination →
PASS-WITH-FINDINGS), posture merge, pkg-0.9 rulings 8/8 with both cluster
diffs SIGNED, and double clean retests at every stage. All 141 clauses remain
accounted for in the coverage ledger. The complete evidence chain (review
records, retest records, amendment diffs, decision log, run log) lives in the
repo, not this package.
