# MC 0.5 generalized state model

**Release:** 0.5.0-alpha.2  
**Decision basis:** SD-001, SD-002, SD-003, SD-004, SD-005, SD-006, SD-007

## 1. Canonical substrate

MC remains graph-native. A qualified name is a registry/navigation name, not a containment or subclass assertion. State is represented through explicit graph objects and relations.

The generalized state grammar is:

```text
CoordinateDefinition
  ├─ argument -> CoordinateArgument *
  ├─ admits_value -> StateValue *
  ├─ allowed_operator -> Operator *
  ├─ persistence -> PersistenceKind ?
  └─ applicability_scope -> Scope ?

CoordinateFact
  ├─ coordinate -> CoordinateDefinition
  ├─ binding -> ArgumentBinding +
  ├─ value -> StateValue
  └─ context -> StateContext ?

CoordinatePattern
  ├─ coordinate -> CoordinateDefinition
  ├─ binding -> ArgumentBinding +    # binds arguments to schematic Roles
  ├─ pattern.operator -> Operator
  └─ pattern.required_value -> StateValue +
```

An `ArgumentBinding` binds exactly one coordinate argument using exactly one grounding mode:

- a concrete `Entity` for a `CoordinateFact`, or
- a schematic `Role` for a `CoordinatePattern`.

The fact/pattern SHACL shapes strengthen this further: fact bindings cannot use Roles and pattern bindings cannot use concrete Entities.

## 2. Unary compatibility

The 0.4 state machinery remains valid and is not silently redefined:

```text
StateVariable      subClassOf CoordinateDefinition
ConditionState     subClassOf CoordinateFact
ConditionPattern   subClassOf CoordinatePattern
```

Legacy properties project into the generalized grammar:

```text
state.variable.admits_value  subPropertyOf state.coordinate.admits_value
state.condition.variable     subPropertyOf state.fact.coordinate
state.condition.value        subPropertyOf state.fact.value
state.pattern.variable       subPropertyOf state.pattern.coordinate
```

The two legacy pattern properties whose domains had been `ConditionPattern`—`pattern.operator` and `pattern.required_value`—are intentionally broadened to `CoordinatePattern`. Those are the only inherited rc2 triples removed by the semantic upgrade; the completeness audit checks this explicitly.

`tools/promote_unary_state.py` can explicitly materialize generalized bindings for named legacy ABox records. It never deletes the unary representation and it refuses to silently skolemize anonymous legacy records.

## 3. Entity grounding

`mc.world.Entity` is the minimal concrete referent primitive. It can occupy a grounded semantic argument; more specific process/file/principal/memory/network/cloud types belong in domain packs.

Occurrence grounding is explicit:

```text
ManeuverOccurrence
  └─ occurrence.role_binding -> RoleBinding +

RoleBinding
  ├─ role -> Role
  └─ entity -> Entity
```

The existing `occurrence.binds_role` relation remains a convenience summary. It is not declared equivalent to the RoleBinding reification.

## 4. N-ary example

A permission relation no longer needs a second “relationship state” formalism:

```text
CoordinateDefinition: effective_permission
  argument: subject
  argument: operation
  argument: resource
  admits value: allowed

CoordinateFact:
  coordinate: effective_permission
  binding: subject -> Alice
  binding: operation -> Read
  binding: resource -> File42
  value: allowed
```

Unary `running(process)=true` and ternary `effective_permission(subject,operation,resource)=allowed` are instances of the same coordinate grammar.

## 5. World state versus knowledge

World propositions and knowledge about propositions are separate.

`CoordinateFact` describes a proposition about modeled state. `EvidenceItem`, `Claim`, and `Warrant` describe why an observer/system is entitled—or not entitled—to rely on a proposition.

```text
Claim
  ├─ proposition -> typed proposition
  ├─ context -> StateContext ?
  ├─ basis -> ClaimBasis
  ├─ supported_by -> EvidenceItem *
  ├─ refuted_by -> EvidenceItem *
  ├─ warrant -> Warrant *
  └─ assumption -> typed assumption *
```

Claim basis distinguishes reported, observed-and-interpreted, derived, assumed, and hypothesized claims. This is separate from the existing provenance distinction between asserted/measured/derived graph products.

## 6. Evidence and qualified absence

`EvidenceItem` is a source/observation unit with graph-native source and producer references plus locator, revision, lineage and distinct timestamps.

`ObservationWindow` records a bounded collection/search attempt:

```text
ObservationWindow
  ├─ target
  ├─ context
  ├─ starts_at / ends_at
  ├─ source *
  ├─ shared_resource *
  ├─ required_field *
  ├─ query_ref ?
  ├─ status
  └─ evidence *
```

Window status is complete, partial, failed, not-collected, or pending. A complete window can support a scoped claim that no matching observation was returned; it does not by itself prove that the underlying behavior did not occur.

## 7. State contexts and worlds

`StateContext` prevents actual, lab, simulated, hypothetical and counterfactual state from being silently mixed.

```text
StateContext
  ├─ world -> World
  ├─ environment -> Entity ?
  ├─ scope -> Scope ?
  ├─ evaluation_context -> EvaluationContext ?
  ├─ branch -> string ?
  ├─ knowledge_cutoff -> time ?
  └─ population -> Scope ?
```

`EvaluationContext` retains its original MC role as the explicit evaluation-time input. Alpha.1’s overly broad qualified name `mc.context.Evaluation` is repaired to `mc.context.EvaluationContext`; compatibility is explicit.

## 8. Evaluations

`mc.evaluation.Result` is a general scoped result envelope, not a single universal verdict. It can carry subject, context, exact inputs/evidence, assumptions, unresolved dependencies, validity conditions, invalidators, evaluator revision, bounded-search metadata, and a typed status.

Baseline statuses are supported, refuted, conflicting, unresolved, inapplicable, outside-model, and unsupported.

Domain/application extensions may define scenario-fidelity, behavior-occurrence, collection, detection, prevention, control-effect, restoration, mapping, or mission-specific evaluation kinds without changing the core result grammar.

## 9. Projections

`StateView` is a specialization of `NamedProjection`, not another truth store. It declares the context, selected coordinates/entities/population, knowledge cutoff, and deterministic resolution policy used to render a view.

Matrices, tensors, timelines, diffs, coverage reports, and foveated views should be projections over the same graph substrate.

## 10. Domain content boundary

The core does not mint a universal Windows/Linux/cloud/identity/network taxonomy. Domain packs use the generalized coordinate grammar. `domain-packs/capability-minimum/manifest.yaml` records the twelve state-family obligations required by the CAPABILITY use cases without pretending those names are already ratified universal coordinates.
