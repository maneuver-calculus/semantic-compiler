# Gap audit — 0.5.0-alpha.2

## Result

For the semantic/architecture changes requested in the alpha.1 review, the package has **no known unimplemented requested ontology change**. The local completeness audit has no FAIL result. One external engine gate remains deliberately unexecuted and therefore prevents representing this alpha as a stamped/final conformance release.

## Remaining release gate

**Full staged MC conformance execution:** `owlrl` and `pyshacl` are not installed in the build environment. The package therefore does not claim an OWL-RL + SHACL/SPARQL acceptance result. See `conformance/EXTERNAL_ENGINE_GATE.md`.

## Deliberate non-core boundaries — not missing implementations

The following are intentionally outside mc-core rather than accidentally omitted:

- Windows/Linux/macOS/cloud/vendor-specific Entity taxonomies and coordinate catalogs;
- a universal IT ontology or exhaustive state population;
- executable validation platform scenario procedures, credentials, secrets or production tool authority;
- execution service scheduling, retries, fencing, tenancy and authorization enforcement;
- customer-specific ranking values and product policy;
- quantitative Threat Debt measurement semantics;
- combined-rule STP-5 assurance;
- model-relative necessity/completeness proofs.

The first four have explicit extension/domain-pack seams. The last three remain stronger research gates from the CAPABILITY build plan rather than prerequisites for this state substrate.

## Domain content still to be authored

`domain-packs/capability-minimum/manifest.yaml` records the twelve required state families and representative coordinate obligations. It is a **requirements manifest**, not a claim that every OS/network/identity/telemetry coordinate has already been semantically ratified. Populating those coordinate catalogs is domain-content work over the now-complete generalized coordinate grammar; doing so inside mc-core would violate the architecture being implemented.

## Pre-existing alpha.1 naming reviews

`SR-001 ConditionState` is resolved by SD-002: the legacy concept is retained as the unary specialization of `CoordinateFact` and can be explicitly promoted.

SR-002 through SR-013 are retained as historical/pre-existing vocabulary review items. They were not silently decided by this semantic upgrade. Their existence does not indicate that the requested state/evidence/context/evaluation changes are half-implemented; it indicates that unrelated vocabulary questions remain reviewable instead of being hidden by the migration.

## No silent success states

The package does not equate:

- unknown with false;
- not collected with not observed;
- source/tool success with behavior occurrence;
- configuration acceptance with effective deployment;
- observation absence with behavior absence;
- a plan with an occurrence;
- a hypothetical/counterfactual context with actual state;
- a qname hierarchy or classification with ontology hierarchy;
- a compatibility mapping with semantic equivalence unless the exact relation is explicitly asserted.
