# Authoritative semantic registry bundle

The authoritative 0.5 release boundary is a **bundle**, not a single YAML file:

- `term-registry.yaml` / `.json`: stable concept IDs, qualified names, explicit canonical IRIs, classifications, human definition records, compatibility/provenance metadata.
- `formal-axioms.nt`: canonical core RDF axioms.
- `extension-axioms.nt`: canonical operational/integration extension RDF axioms.
- `support-registry.json`: validation/support artifact identities.
- `validation-axioms.nt`: canonical SHACL graph.
- `rules/`: exact SPARQL rule modules.
- `classification-schema.yaml`: non-entailing organizational axes, including the twelve state-family values.

`tools/regenerate_from_registry.py` reads this bundle without consulting the 0.4.x baseline and rebuilds distributable RDF, SHACL, rules, symbol bindings, a Lean symbol module, an encoding-facing semantic registry and a human catalog.

Stable concept identity, qualified naming, RDF identifier, label, classification and ontology graph relationships are separate fields. Nothing about a path such as `state/...` creates an OWL subclass or containment assertion.
