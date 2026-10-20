# SD-004 — ObservationWindow and qualified absence

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Introduce `mc.evidence.ObservationWindow` as the bounded evidence-acquisition context required to interpret negative observations.

A window can name target, StateContext, start/end time, telemetry source/shared collection resource, required fields, immutable query reference, completion status and returned evidence.

## Status vocabulary

`complete`, `partial`, `failed`, `not_collected`, `pending`.

## Safety invariant

A complete window may support the narrower claim that no matching observation was returned under that collection/search contract. It does not by itself prove the underlying behavior did not occur. Partial, failed, not-collected or pending windows cannot license a qualified negative observation.
