# Change ledger — MC ontology 0.5.0-alpha.2

This ledger is the completeness checklist for the requested 0.5.x upgrade. “Implemented” means the package contains the semantic declaration/tool/artifact; “verified local” means `tools/audit_package.py` has an explicit passing check. Engine-level OWL-RL/pySHACL acceptance is tracked separately and is not implied by local verification.

| ID | Requested change | Disposition | Primary artifacts / verification |
|---|---|---|---|
| CHG-001 | Rebase alpha.1 from 0.4.20.1 onto current recovered 0.4.20.2-rc2 | **Implemented · verified local** | `baseline/0.4.20.2/`; BASE-001..003 |
| CHG-002 | Carry rc2 `DeploymentPosture` and `deploysDefender` repairs | **Implemented · verified local** | `mc.defense.DeploymentPosture`, `mc.defense.posture.deploys`; BASE-003 |
| CHG-003 | Stable concept identity independent of qname/IRI/classification | **Implemented · verified local** | `concept_id` on all 632 terms; REG-003/006 |
| CHG-004 | Qualified names become navigation/authoring names, not ontology hierarchy | **Implemented** | `NAMING_AND_IDENTITY_CONTRACT.md`; explicit qname/IRI fields |
| CHG-005 | Canonical IRI stored explicitly and frozen independently from later qname changes | **Implemented** | Registry identity contract; `docs/MIGRATION_GUIDE.md` |
| CHG-006 | Independent many-valued classification layer | **Implemented · verified local** | `classifications`, `classification-index.json`, `classification-schema.yaml`; REG-008 |
| CHG-007 | Rich definition records (definition/includes/excludes/examples/counterexamples/risks/questions) | **Implemented for registry schema and key new semantic concepts · verified local** | term registry documentation records; REG-007/009 |
| CHG-008 | Registry bundle becomes authoritative semantic source boundary | **Implemented · verified local** | `registry/formal-axioms.nt`, `extension-axioms.nt`, `validation-axioms.nt`, `rules/`; GEN-001..006 |
| CHG-009 | Generate RDF, SHACL, rules, docs, language bindings and encoding registry from authoritative boundary | **Implemented** | `tools/regenerate_from_registry.py`; `generated/` |
| CHG-010 | First-class concrete referent / Entity | **Implemented · verified local** | `mc.world.Entity`; SEM-001/003 |
| CHG-011 | Explicit ManeuverOccurrence Role→Entity grounding | **Implemented · verified local** | `mc.state.RoleBinding`, `mc.runtime.occurrence.role_binding`; SEM-001 |
| CHG-012 | Generalize unary state into one n-ary coordinate grammar | **Implemented · verified local** | CoordinateDefinition/Argument/Fact/Pattern/ArgumentBinding; SEM-001/FIX-001 |
| CHG-013 | Coordinate argument identity separate from ordinal position | **Implemented** | `mc.state.coordinate.Argument`, `.argument.position` documented as display/serialization only |
| CHG-014 | Concrete fact argument binding vs schematic pattern role binding | **Implemented · verified local** | specialized SHACL binding shapes; FIX-001/002 |
| CHG-015 | Preserve legacy StateVariable/ConditionState/ConditionPattern instead of destructive rewrite | **Implemented · verified local** | subclass/subproperty bridges; SEM-002 |
| CHG-016 | Explicit additive promotion tool for legacy unary ABox records | **Implemented · verified local** | `tools/promote_unary_state.py`; FIX-004 |
| CHG-017 | General EvidenceItem | **Implemented · verified local** | `mc.evidence.Item`; graph-native source/producer; SEM-003A/B |
| CHG-018 | General Claim distinct from proposition/evidence | **Implemented · verified local** | `mc.evidence.Claim`; FIX-001/002 |
| CHG-019 | Explicit support, refutation, warrant and assumptions | **Implemented** | `claim.supported_by`, `claim.refuted_by`, `claim.warrant`, `claim.assumption` |
| CHG-020 | Claim basis distinguishes reported/observed-interpreted/derived/assumed/hypothesized | **Implemented** | `mc.evidence.ClaimBasis` vocabulary |
| CHG-021 | Evidence locator/lineage plus distinct event/observation/ingestion/acquisition time | **Implemented** | `mc.evidence.item.*` |
| CHG-022 | Qualified ObservationWindow for collection/search adequacy and non-observation | **Implemented · verified local** | `mc.evidence.ObservationWindow`; FIX-001/002 |
| CHG-023 | Separate observation completion states: complete/partial/failed/not-collected/pending | **Implemented** | `mc.evidence.ObservationStatus` vocabulary |
| CHG-024 | StateContext / World separates actual, lab, simulated, hypothetical, counterfactual worlds | **Implemented · verified local** | `mc.context.StateContext`, `World`, `WorldKind`; FIX-001 |
| CHG-025 | Explicit branch and knowledge cutoff semantics | **Implemented** | `mc.context.state.branch`, `.knowledge_cutoff` |
| CHG-026 | Repair alpha.1 `mc.context.Evaluation` naming collision | **Implemented · verified local** | `mc.context.EvaluationContext`; compatibility graph; BASE-004 |
| CHG-027 | Generic scoped EvaluationResult | **Implemented · verified local** | `mc.evaluation.Result/Status`; FIX-001/002 |
| CHG-028 | Keep coverage and other specialized results rather than collapse everything to one verdict | **Implemented by additive model** | Existing `CoverageRecord` retained; `EvaluationResult` is additive |
| CHG-029 | StateView lives in projection layer, not as a second truth store | **Implemented · verified local** | `mc.projection.StateView subClassOf NamedProjection`; SEM-005 |
| CHG-030 | Keep matrices/tensors/timelines/diffs as projections over the graph | **Specified** | `docs/STATE_MODEL.md`; no competing canonical storage model introduced |
| CHG-031 | CAPABILITY Scenario/Sensor/Detector/Control/Tool contracts stay outside mc-core | **Implemented · verified local** | `generated/extensions/capability-operational.ttl`; SEM-004 |
| CHG-032 | Versioned semantic MappingContract with exact/approximate/partial/proxy/lossy/unresolved kinds | **Implemented** | CAPABILITY/integration extension |
| CHG-033 | Operational Requirement distinct from maneuver Objective | **Implemented · verified local** | extension + FIX-003 |
| CHG-034 | Plan distinct from occurrence/evidence | **Implemented · verified local** | extension + FIX-003 |
| CHG-035 | DecisionPolicy separate from maneuver identity and technical evidence | **Implemented** | `mc.extension.operation.DecisionPolicy` |
| CHG-036 | Deployment distinguishes catalog capability from contextual/effective deployment | **Implemented · verified local** | extension + FIX-003 |
| CHG-037 | MissionRun distinct from tool success and linked to independent EvaluationResults | **Implemented · verified local** | extension + FIX-003 |
| CHG-038 | Twelve state families become non-entailing classification/domain-pack boundaries, not core superclass branches | **Implemented architecturally** | `classification-schema.yaml`; `domain-packs/capability-minimum/manifest.yaml` |
| CHG-039 | Universal IT taxonomy remains out of mc-core | **Implemented boundary** | `domain-packs/README.md`; no OS/vendor object explosion in core |
| CHG-040 | Migrate executable SHACL literals, not only RDF URI nodes | **Implemented · verified local** | EXEC-001..003 |
| CHG-041 | Migrate SPARQL rules off the `core#` prefix and parse them | **Implemented · verified local** | `registry/rules/`; EXEC-004/005 |
| CHG-042 | Replace 0.4 hard-pinned revision/corpus TraceAnnotationShape with concept-ID + provenance contract | **Implemented · verified local** | `validation/shape.trace_annotation`; EXEC-003 |
| CHG-043 | Preserve explicit compatibility rather than asserting unwarranted equivalence during semantic generalization | **Implemented** | compatibility graph only asserts exact legacy renames; unary generalization uses subclass/subproperty bridges |
| CHG-044 | Generate Lean-safe symbol surface without pretending RDF semantics were formally proved in Lean | **Implemented** | `generated/bindings/MCRegistry-0.5.0-alpha.2.lean` |
| CHG-045 | Generate encoding-facing semantic registry preserving concept ID/qname/IRI separately | **Implemented** | `generated/encoding/semantic-registry-0.5.0-alpha.2.json` |
| CHG-046 | Generate human semantic catalog from same registry | **Implemented** | `generated/docs/SEMANTIC_REGISTRY_CATALOG-0.5.0-alpha.2.md` |
| CHG-047 | Local completeness audit with positive, negative and migration fixtures | **Implemented · passing local** | `tests/completeness-audit.*`; `tests/fixtures/` |
| CHG-048 | Full staged OWL-RL + pySHACL release gate | **Not run here; explicitly release-blocking for stamped/final status** | `conformance/EXTERNAL_ENGINE_GATE.md`; EXT-001 |

## Interpretation

The only requested implementation gate not executed in this environment is CHG-048 because the required reasoning/validation engines are not installed. It is not converted to PASS, waived, or inferred from structural tests.
