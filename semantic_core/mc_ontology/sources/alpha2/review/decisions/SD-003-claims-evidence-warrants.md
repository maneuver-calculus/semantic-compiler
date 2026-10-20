# SD-003 — Claims, evidence, and warrants

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Introduce general `EvidenceItem`, `Claim`, `Warrant`, and `ClaimBasis` semantics in `mc.evidence.*` while retaining existing specialized evidence/reconstruction objects.

## Required distinctions

- proposition ≠ claim about proposition;
- evidence ≠ claim;
- provenance kind (asserted/measured/derived) ≠ evidentiary support status;
- support and refutation may coexist;
- explicit report, observed-and-interpreted, derived, assumed and hypothesized claims remain distinguishable.

## Provenance

Evidence items can carry source identifiers, exact locators, producer/tool, separate event/observation/acquisition/ingestion times, revision and lineage.

## Boundary

The module defines how evidence bears on claims. It does not claim that generic provenance alone proves a proposition or supplies domain-specific warrants.
