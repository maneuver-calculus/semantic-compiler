# SD-010 — Stable concept identity, classification, and authoritative registry

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Every semantic term receives an immutable `concept_id` independent of its qualified name, RDF IRI and classifications. Every support/validation identifier receives a separate `support_id`.

Every term may carry multiple non-entailing classifications. The RDF graph is the only source of ontology relationships; registry navigation/classification never implies subclassing or containment.

The authoritative semantic registry is the combination of the term registry, canonical formal axiom registries, support registry, SHACL and rule artifacts named by the manifest. Generated RDF and language-name maps are reproducible views.

## Regeneration

`tools/regenerate_from_registry.py` reconstructs generated RDF and language name maps from the authoritative 0.5 registry without reading the 0.4 baseline. `tools/build_alpha2.py` is the migration/development builder that creates the authoritative registry from the pinned rc2 baseline plus the explicit semantic decisions.
