# CAPABILITY operational extension boundary

The CAPABILITY objects needed to complete the planned missions are intentionally separate from mc-core. They reference MC behavior, state, evidence, context and evaluation semantics without making product workflow concepts constitutive primitives of Maneuver Calculus.

## Capability contracts

The extension defines a common `CapabilityContract` with specializations for scenario, sensor, detector, control and tool contracts. Contracts can name context, behavior, operational requirements, evidence obligations, implementation references and exact revisions.

No executable attack procedure, production credential, or tool authority is embedded in the ontology by this contract.

## Mapping contracts

`MappingContract` records source, target, mapping kind and semantic-loss notes. Baseline mapping kinds are exact, approximate, partial, proxy, lossy and unresolved. A shared ATT&CK tag or field name therefore cannot silently become an equivalence assertion.

## Requirements, plans and decisions

`Requirement` represents mission/customer/protected-objective obligations and acceptance warrants. It is distinct from `mc.maneuver.Objective`.

`Plan` represents intended work plus requirements, verification and restoration obligations. It is not evidence that work occurred.

`DecisionPolicy` is the named/versioned customer or product decision layer over evidence-qualified technical conclusions. It does not alter maneuver identity or technical evidence.

## Deployment and mission run

`Deployment` binds a capability revision to a StateContext, targets and an evidence-qualified effective-state claim. Catalog presence, configured state and effective deployment remain distinct.

`MissionRun` is a durable product/application execution record linked to a Plan, StateContext and independent `EvaluationResult` objects. Tool return status does not substitute for mission outcome verification.

## Product authority boundary

MC/this extension can describe authorization/evidence records, but product runtime authorization, secrets, tenant isolation, scheduling, retries, recovery and side-effect fencing remain runtime responsibilities. An ontology assertion never grants execution authority.
