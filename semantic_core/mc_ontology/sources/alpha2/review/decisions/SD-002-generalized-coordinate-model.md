# SD-002 — Generalized coordinate state model

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Generalize the unary `(entity, StateVariable, StateValue)` machinery to an n-ary coordinate grammar:

- `CoordinateDefinition`
- `coordinate.Argument`
- `CoordinateFact`
- `CoordinatePattern`
- `coordinate.ArgumentBinding`

Argument identity carries semantic role. An optional argument position exists only for deterministic display/serialization and must not substitute for the argument's identity.

## Legacy bridge

- `StateVariable rdfs:subClassOf CoordinateDefinition`
- `ConditionState rdfs:subClassOf CoordinateFact`
- `ConditionPattern rdfs:subClassOf CoordinatePattern`
- legacy variable/value properties are subproperties of generic fact/pattern properties where semantics are direct.
- operator and required-value domains are widened from `ConditionPattern` to `CoordinatePattern`.

No reverse equivalence is asserted. Generalized coordinates may be n-ary and therefore cannot always be represented in the old unary form.

## Semantics

A coordinate definition may declare named arguments, admitted values, allowed operators, persistence policy and applicability scope. A fact binds coordinate arguments to concrete entities; a pattern binds them to Roles.

This permits relationships such as `effective_permission(subject, operation, resource)` and `session_between(endpointA, endpointB, protocol)` without inventing a second relation-state model.
