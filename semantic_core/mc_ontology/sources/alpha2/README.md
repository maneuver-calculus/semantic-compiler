> Public derivative notice: this copy removes personal ballot attribution, retains vendor-neutral capability terminology, and uses a distinct `-public.2` compiler/source profile. It is not the original upstream byte-frozen package. Historical statements below describe the parent material; parent manifest hashes and the derivation boundary are recorded in `PUBLIC_DERIVATION.json` at the runtime root.

# Maneuver Calculus ontology 0.5.0-alpha.2

This release completes the structured-naming migration against **mc-core 0.4.20.2-rc2** and adds the first explicit 0.5 semantic expansion required for operational state modeling.

## What changed

Alpha.2 is no longer a name-only migration. Every semantic change is recorded under `review/decisions/` and is isolated from unchanged rc2 semantics.

The release adds:

- immutable **stable concept IDs** separate from qualified names, RDF IRIs, and classifications;
- independent many-valued **classification metadata** for every registered semantic term;
- an authoritative **semantic registry bundle** that can reconstruct core and extension RDF without the 0.4 source;
- rc2 `DeploymentPosture` / `deploysDefender` and the rc2 posture-shape repairs;
- first-class **Entity** and explicit occurrence **RoleBinding**;
- a generalized **n-ary coordinate** grammar (`CoordinateDefinition`, `CoordinateFact`, `CoordinatePattern`, argument definitions/bindings) while retaining the 0.4 unary state model as a specialization;
- general **EvidenceItem / Claim / Warrant** semantics;
- **ObservationWindow** for qualified collection/non-observation;
- **StateContext / World** semantics for actual, lab, simulated, hypothetical and counterfactual state;
- a generic scoped **EvaluationResult** model;
- **StateView** as a projection, not a second state truth store;
- a separate **CAPABILITY operational extension** for capability contracts, mappings, requirements, plans, deployments, decision policies and mission runs.

## Authoritative sources

The semantic source of truth is the registry bundle:

- `registry/term-registry.yaml`
- `registry/formal-axioms.nt`
- `registry/extension-axioms.nt`
- `registry/support-registry.json`
- `registry/validation-axioms.nt`
- `registry/rules/`
- `registry/classification-schema.yaml`

`tools/regenerate_from_registry.py` rebuilds RDF, SHACL, rules, documentation, Python/Lean symbol bindings and the encoding-facing semantic registry from that bundle without reading the 0.4 baseline.

## Baseline and compatibility

The package carries the recovered **0.4.20.2-rc2** source under `baseline/0.4.20.2/`. The old core namespace is completely mapped to structured 0.5 IRIs, including the two rc2 posture terms. The compatibility ontology is opt-in.

`mc.context.Evaluation` from alpha.1 is renamed to `mc.context.EvaluationContext`; its semantic identity is preserved and the alpha.1 IRI is linked in the compatibility ontology.

## Legacy unary state

`ConditionState`, `ConditionPattern`, and `StateVariable` are not deleted or silently redefined. They are retained as legacy unary specializations of the generalized coordinate substrate. `tools/promote_unary_state.py` can explicitly project named legacy ABox facts/patterns into the generalized binding representation; it refuses to invent stable bindings for anonymous nodes.

## Validation status

The package runs a local structural/semantic audit and custom positive/negative fixture checks using RDFLib. The original rc2 full staged suite requires `owlrl` and `pyshacl`; those modules are not installed in this execution environment, so the package does **not** claim that full external gate was rerun here. The migrated rules parse successfully and no executable rule text retains the legacy `mc:` namespace.

See `tests/completeness-audit.json` and `docs/GAP_AUDIT.md` for the exact gate status.

## Start here

1. Read `NAMING_AND_IDENTITY_CONTRACT.md`.
2. Read `docs/CHANGE_LEDGER.md`.
3. Inspect `registry/term-registry.yaml` or open `viewer/mc-ontology-0.5.0-alpha.2-viewer.html`.
4. Read `docs/STATE_MODEL.md` for the generalized coordinate model.
5. Run `python tools/audit_package.py`.
