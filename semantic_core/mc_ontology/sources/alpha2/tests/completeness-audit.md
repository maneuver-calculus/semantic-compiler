# Completeness audit — 0.5.0-alpha.2

**Status:** PASS_WITH_EXTERNAL_GATE

PASS 39 · FAIL 0 · NOT RUN 1

| ID | Status | Check | Detail |
|---|---|---|---|
| `REG-001` | **PASS** | Semantic registry count | 632 semantic registry entries present |
| `REG-002` | **PASS** | Support registry count | 103 validation/support entries present |
| `REG-003` | **PASS** | Unique concept_id | all 632 values are unique |
| `REG-004` | **PASS** | Unique qualified_name | all 632 values are unique |
| `REG-005` | **PASS** | Unique canonical_iri | all 632 values are unique |
| `REG-006` | **PASS** | Registry record completeness | all semantic entries carry identity, naming, classification, documentation, formal and provenance fields |
| `REG-007` | **PASS** | Definition coverage | all semantic entries carry a non-empty definition |
| `REG-008` | **PASS** | Orthogonal classifications | all semantic entries carry multiple non-entailing classifications |
| `REG-009` | **PASS** | Rich definition records | key new semantic concepts include includes/excludes/examples/counterexamples |
| `BASE-001` | **PASS** | Complete rc2 semantic mapping | all 452 rc2 semantic IRIs have registry mappings |
| `BASE-002` | **PASS** | rc2 preservation with declared domain broadening | all rc2 axioms preserved except the two explicitly broadened CoordinatePattern domains; 4171 additive triples |
| `BASE-003` | **PASS** | rc2 posture reconciliation | DeploymentPosture and deploysDefender semantics are carried into 0.5 |
| `BASE-004` | **PASS** | alpha.1 EvaluationContext compatibility | alpha.1 mc.context.Evaluation maps explicitly to mc.context.EvaluationContext |
| `SEM-001` | **PASS** | Requested semantic concepts present | all requested core/foundation/projection/CAPABILITY-extension concepts are registered |
| `SEM-002` | **PASS** | Legacy unary bridge | legacy StateVariable/ConditionState/ConditionPattern remain valid specializations/projections into the generalized coordinate model |
| `SEM-003A` | **PASS** | Graph-native source | mc.evidence.item.source is an ObjectProperty to Entity |
| `SEM-003B` | **PASS** | Graph-native producer | mc.evidence.item.producer is an ObjectProperty to Entity |
| `SEM-004` | **PASS** | Operational extension boundary | CAPABILITY/integration/operation concepts live outside mc-core formal axioms |
| `SEM-005` | **PASS** | StateView projection placement | StateView is a NamedProjection specialization |
| `GEN-001` | **PASS** | Core generated from authoritative formal registry | generated core RDF is graph-isomorphic to registry/formal-axioms.nt |
| `GEN-002` | **PASS** | Extension generated from authoritative formal registry | generated extension RDF is graph-isomorphic to registry/extension-axioms.nt |
| `GEN-003` | **PASS** | SHACL generated from validation registry | generated SHACL is graph-isomorphic to registry/validation-axioms.nt |
| `GEN-004` | **PASS** | Rules generated from rule registry | all authoritative SPARQL rule bytes match generated rule bytes |
| `GEN-005` | **PASS** | Registry-only regeneration stability | registry-only regeneration reproduces core, extension and SHACL graphs without changing semantic registry |
| `GEN-006` | **PASS** | Full builder idempotency | authoritative registry bundle is byte-identical after a full rebuild |
| `EXEC-001` | **PASS** | No legacy namespace URI nodes in active artifacts | active core/extension/SHACL graphs contain no core# URI nodes |
| `EXEC-002` | **PASS** | No legacy namespace in executable SHACL | all executable SHACL query literals use 0.5 structured IRIs |
| `EXEC-003` | **PASS** | 0.5 identity/provenance SHACL target | TraceAnnotationShape targets structured 0.5 declarations and every target has ID/qname/release plus clause or semantic decision |
| `EXEC-004` | **PASS** | SPARQL rule parse | all 24 migrated rules parse with RDFLib SPARQL parser |
| `EXEC-005` | **PASS** | SPARQL rule namespace migration | all executable rule IRIs are explicit structured 0.5 IRIs; no live core# prefix or unresolved mc: terms |
| `EXEC-006` | **PASS** | Standalone RDF/SHACL migration tool | migrate_0_4_to_0_5.py rewrites executable SHACL query literals as well as RDF URI nodes |
| `FIX-001` | **PASS** | Generalized-state positive fixture | generalized coordinate/evidence/context/evaluation fixture satisfies the local contract checks |
| `FIX-002` | **PASS** | Generalized-state negative fixture | negative fixture exposes 7 independent contract violations |
| `FIX-003` | **PASS** | CAPABILITY extension positive fixture | CAPABILITY Requirement/Plan/Deployment/MissionRun fixture satisfies local contract checks |
| `FIX-004` | **PASS** | Explicit unary promotion | legacy ConditionState/ConditionPattern fixture explicitly promotes to generalized facts/patterns without deleting legacy triples |
| `DOM-001` | **PASS** | Twelve state-family classification boundary | classification schema contains exactly the 12 non-entailing state-family values |
| `DOM-002` | **PASS** | CAPABILITY minimum domain-pack obligations | CAPABILITY domain-pack requirements manifest covers all 12 state families exactly once |
| `GEN-007` | **PASS** | Registry-generated docs/Lean/encoding surfaces | catalog, Lean symbol module and encoding registry exist and carry all semantic registry entries |
| `VIEW-001` | **PASS** | Standalone ontology inspector | standalone alpha.2 viewer embeds the final registry and CoordinateDefinition concept |
| `EXT-001` | **NOT_RUN** | Full OWL-RL + pySHACL conformance dependencies | build environment lacks: ['pyshacl', 'owlrl']; no full-engine acceptance claim is made |

## External gate

Full OWL-RL + pySHACL execution remains required before a stamped/final release; local audit does not substitute for that engine-level acceptance.
