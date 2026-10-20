# SD-008 — Operational and CAPABILITY integration boundary

**Status:** implemented as a separate extension ontology in 0.5.0-alpha.2.

## Decision

Keep product/workflow objects out of mc-core. `generated/extensions/capability-operational.ttl` defines:

- generic `CapabilityContract` plus Scenario/Sensor/Detector/Control/Tool contracts;
- `MappingContract` and explicit mapping-strength vocabulary;
- `Requirement`, `Plan`, `DecisionPolicy`, `Deployment`, and `MissionRun`.

These objects bind to core behavior/state/evidence/context/evaluation semantics but do not redefine them.

## Key distinctions

- a scenario contract is not a maneuver;
- a deployed capability is not the same as catalog presence;
- an accepted API/tool operation is not evidence that its intended effect occurred;
- a plan is not an occurrence;
- a customer decision policy does not alter maneuver identity or technical evidence;
- mission/tool runtime status is not a substitute for independent `EvaluationResult` objects.
