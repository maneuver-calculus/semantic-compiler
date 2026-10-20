# MC 0.5 Naming, Identity, Classification, and Registry Contract

**Release:** 0.5.0-alpha.2  
**Semantic baseline:** mc-core 0.4.20.2-rc2  
**Status:** semantic alpha; explicit changes are recorded in `review/decisions/`.

## 1. Four identities are separate

Every semantic declaration has four independently managed surfaces:

1. **`concept_id`** — stable registry identity. Once minted, a rename or reclassification does not change it.
2. **`qualified_name`** — authoring/navigation name. It may change without semantic replacement.
3. **`canonical_iri`** — RDF identifier. Initial minting may follow a qualified name, but after minting it does not automatically move when the qualified name changes.
4. **`classifications[]`** — zero or more non-entailing organizational tags. Classification is not subclassing, containment, ownership, or identity.

`mc.context.EvaluationContext` demonstrates the rule: alpha.1 used the overly broad qualified name `mc.context.Evaluation`; alpha.2 changes the name/IRI during the pre-RC migration window and records the alpha.1 alias. Future post-mint renames should normally preserve the canonical IRI and change only the qualified name/aliases.

## 2. Qualified names are not graph edges

A path such as `mc.state.coordinate.ArgumentBinding` is an address for people, registries, code generators, and navigation. Dots do not assert `rdfs:subClassOf`, part-of, dependency, exclusivity, or any other graph relation. Formal relations live only in the formal axiom registry/RDF.

## 3. Classifications are orthogonal and many-valued

A term may be classified simultaneously by module, layer, declaration kind, discipline, altitude, or other approved dimensions. Consumers must not infer ontology axioms from a classification tag.

## 4. The semantic registry is authoritative

The 0.5 semantic registry is a bundle rather than one monolithic file:

- `registry/term-registry.yaml` — stable concept identities, names, classifications, documentation, compatibility, and provenance.
- `registry/formal-axioms.nt` — canonical formal RDF axioms for mc-core/foundation/projection semantics.
- `registry/extension-axioms.nt` — canonical formal RDF axioms for operational/integration extensions.
- `registry/support-registry.json` — SHACL/support identifiers, kept separate from world/model concepts.
- `generated/shacl/shapes-0.5.0-alpha.2.ttl` and `generated/rules/` — executable constraint/rule artifacts referenced by the release manifest.

Generated Turtle/JSON-LD, language-name maps, the viewer, and compatibility exports are rebuildable surfaces. A consumer must not treat a generated SDK name or hierarchy as semantic identity.

## 5. Compatibility rules

Legacy-to-0.5 mappings are explicit; consumers may not guess by string similarity. Exact logical equivalence is asserted only where the migration preserves meaning. Semantic generalizations introduced in alpha.2 use explicit subclass/subproperty relationships and decision records rather than false `owl:equivalentClass` claims.

The legacy unary state model remains valid:

- `mc.state.Variable` is a unary specialization of `mc.state.CoordinateDefinition`.
- `mc.state.ConditionState` is a legacy unary specialization of `mc.state.CoordinateFact`.
- `mc.state.ConditionPattern` is a legacy unary specialization of `mc.state.CoordinatePattern`.

No claim is made that every generalized coordinate can be losslessly represented as a legacy unary state.

## 6. Module boundary

The core/foundation ontology owns state, maneuver, evidence, context, evaluation, defense, detection and projection semantics. Product workflow objects such as scenario contracts, mapping contracts, operational plans, deployments, requirements, decision policies, and mission runs live in `generated/extensions/capability-operational.ttl` and are not constitutive maneuver primitives.

## 7. Rendering and encoding

The semantic symbol table carries `concept_id`, qualified name, IRI, kind, classifications and compatibility aliases. It is suitable as input to future encoding profiles, but this release does not define a new CBOR identity encoding. Reversible serialization work must preserve the registry identities and may not substitute a digest for the primary semantic payload.
