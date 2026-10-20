# SD-007 — StateView is a projection

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Add `mc.projection.StateView` as a subclass of `NamedProjection`, not as a second state store.

It can declare StateContext, coordinates, entities/population, knowledge cutoff and resolution-policy identifier. Matrix, tensor, timeline, diff and foveated representations should consume the same graph substrate through declared projections rather than become competing canonical state models.

## Invariant

A StateView may select/regroup existing facts/claims according to an explicit policy; it must not invent state semantics that the substrate does not represent.
