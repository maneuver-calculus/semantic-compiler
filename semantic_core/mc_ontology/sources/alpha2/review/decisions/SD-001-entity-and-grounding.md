# SD-001 — Entity and explicit grounding

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Introduce `mc.world.Entity` as the minimal domain-independent referent type and restore explicit per-occurrence role grounding with `mc.state.RoleBinding` plus `mc.runtime.occurrence.role_binding`.

## Rationale

0.4.20.x could name a Role and could name the entity of a unary `ConditionState`, but the rebuild did not carry a first-class Entity class or a reusable Role→Entity binding node. That prevented a maneuver occurrence from expressing a complete reusable binding environment without relying on positional interpretation or duplicated state facts.

## Compatibility

- Existing `mc.runtime.occurrence.binds_role` remains valid as a convenience/summary edge.
- It is **not** declared equivalent to the new binding reification.
- Previously open ranges on the legacy unary entity and maneuver-instance machine properties are closed to `mc.world.Entity`.
- Domain-specific entity taxonomies remain extension/domain content.

## Acceptance

A concrete occurrence can bind multiple roles to concrete entities without encoding the binding in a name or list position, and entity grounding can be reused by state/evidence/operational modules.
