# Release notes — 0.5.0-alpha.2

## Baseline reconciliation

- Rebased alpha.1's structured naming onto mc-core 0.4.20.2-rc2.
- Added mappings for `DeploymentPosture` and `deploysDefender`.
- Migrated rc2 posture SHACL identifiers and all 24 SPARQL rule files.
- Preserved rc2 semantics except changes explicitly named below.

## Registry/identity changes

- Added immutable `concept_id` to every semantic registry term.
- Added `support_id` to every validation/support identifier.
- Added independent many-valued classifications.
- Added richer documentation/provenance/formal-registry metadata.
- Split semantic identity, qualified name, canonical IRI, and classification as separate dimensions.
- Added canonical formal axiom registries and reproducible registry manifests.

## Explicit semantic decisions

- SD-001: Entity and explicit role-to-entity grounding.
- SD-002: Generalized n-ary coordinate substrate; unary 0.4 state remains a specialization.
- SD-003: Claim/evidence/warrant semantics.
- SD-004: ObservationWindow and qualified collection status.
- SD-005: StateContext/World semantics and EvaluationContext naming repair.
- SD-006: Generic scoped EvaluationResult.
- SD-007: StateView as a read-only projection.
- SD-008: Operational/integration concepts are isolated in an extension ontology.
- SD-009: rc2 DeploymentPosture reconciliation.
- SD-010: stable identity/classification/registry contract.

## Intentional changes to inherited rc2 axioms

Two inherited property domains are widened from legacy `ConditionPattern` to generalized `CoordinatePattern`: the pattern operator and required-value properties. The old class is a subclass of the new generalized pattern, so old records remain in scope.

New subclass/subproperty bridges make the unary model readable through the generalized coordinate model. These are generalization relationships, not equivalence assertions.

## Known external gate

Full `owlrl -> SPARQL rules -> owlrl -> pySHACL` re-execution remains an external verification gate because `owlrl` and `pyshacl` were unavailable in the build environment. Structural preservation, mapping completeness, rule parsing, registry regeneration, positive/negative semantic fixtures, and package completeness are tested locally.

## Registry-generation completion

- Moved authoritative SHACL and SPARQL rule modules into the `registry/` bundle; `generated/` is now a distribution projection.
- Added a non-entailing classification schema with the twelve CAPABILITY state-family boundaries.
- Added an CAPABILITY minimum domain-pack requirements manifest instead of minting a universal IT taxonomy into mc-core.
- Added registry-generated human catalog, Lean symbol module, Python/Lean name maps, and encoding-facing semantic registry.
- Added a standalone alpha.2 registry/ontology inspector.

## Executable migration repair

Alpha.1’s graph-only IRI migration did not rewrite `core#` IRIs embedded inside SHACL SPARQL string literals and left the obsolete `PREFIX mc:` declaration in migrated rule files. Alpha.2 explicitly migrates executable query text. The local audit verifies that active SHACL/rule queries contain no legacy namespace and that all 24 rule queries parse.

The 0.4 TraceAnnotationShape also hard-pinned the prior ontology revision/corpus stamp. Alpha.2 replaces that release-specific validation with the 0.5 registry contract: each semantic class/property must carry exactly one stable concept ID, qualified name and target release plus either inherited specification-clause provenance or an explicit semantic-decision reference.

## Local audit result

Final package audit: **39 PASS / 0 FAIL / 1 NOT RUN**. The sole NOT RUN item is the external full staged OWL-RL + pySHACL engine gate described below.
