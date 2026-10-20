# MC 0.5 domain-pack boundary

MC 0.5 keeps the constitutive state grammar small. Operating-system, identity, memory, network, telemetry, cloud, business-service, and mission-specific coordinate definitions belong in versioned domain packs that consume the core `CoordinateDefinition` / `CoordinatePattern` / `CoordinateFact` grammar.

A domain pack must declare its semantic-registry release, supported state families, coordinate definitions, entity types/classifications, evidence adapters, constraints, mappings, and conformance fixtures. A domain-pack classification is organizational metadata; actual ontology relations remain explicit RDF axioms.

The `capability-minimum` manifest records the twelve state families required by the CAPABILITY use cases and the representative coordinate obligations from the build analysis. It deliberately does **not** pretend that a universal IT coordinate catalog has been ratified inside mc-core.
