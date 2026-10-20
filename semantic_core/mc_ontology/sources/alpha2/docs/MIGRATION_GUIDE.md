# Migration guide — 0.4.20.2 / 0.5 alpha.1 to 0.5.0-alpha.2

## 0.4.20.2 semantic declarations

Use `tools/migrate_0_4_to_0_5.py` for IRI migration. `registry/all-iri-map.json` contains every active 0.4.20.2 semantic/support IRI mapped to the structured 0.5 namespace. The core preservation audit proves that the migrated rc2 graph is retained except for the two declared domain broadenings on `pattern.operator` and `pattern.required_value`.

The compatibility ontology is opt-in; loading it is a consumer decision.

## Alpha.1 EvaluationContext repair

Alpha.1 named the legacy EvaluationContext concept `mc.context.Evaluation`. Alpha.2 changes the qualified name/IRI to `mc.context.EvaluationContext` so `mc.evaluation.*` can represent actual result semantics. Use `tools/migrate_alpha1_to_alpha2.py`; the compatibility graph declares exact class equivalence for this pre-RC rename.

## Unary state

Do not rewrite legacy ConditionState/ConditionPattern records blindly. They remain legal unary specializations. If a consumer wants explicit generalized bindings, run `tools/promote_unary_state.py` on named records. The promotion is additive and deterministic. Anonymous records are reported and left unchanged rather than silently assigned invented stable IDs.

## Qualified-name changes after minting

Alpha.2 introduces stable concept IDs. Going forward, changing a label, qualified name, classification or navigation path does not by itself create a new concept. Canonical RDF IRIs are explicitly stored and are not automatically recomputed from future qname changes. A semantic replacement requires a new concept ID and an explicit compatibility relationship whose strength is independently justified.

## Executable artifacts

Graph-level IRI substitution is insufficient for SHACL/SPARQL because executable queries can contain IRIs in string literals. Alpha.2 migrates those query literals separately. The completeness audit verifies no active SHACL/rule query retains the `core#` namespace.
