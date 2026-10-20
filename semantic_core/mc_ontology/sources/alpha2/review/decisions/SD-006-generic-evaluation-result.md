# SD-006 — Generic scoped EvaluationResult

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Introduce `mc.evaluation.Result` and a generic status vocabulary independent of domain-specific verdicts.

A result can name subject, StateContext, exact inputs, evidence, assumptions, unresolved dependencies, validity conditions, invalidators, evaluator revision, search bounds/completeness, generic status and a separate typed verdict.

## Generic statuses

`supported`, `refuted`, `conflicting`, `unresolved`, `inapplicable`, `outside_model`, `unsupported`.

## Boundary

Execution success, behavior occurrence, prevention, detection, collection, restoration, mapping, or control-effect verdicts are not collapsed into the generic status. Domain extensions may define typed verdicts while retaining the common result envelope.
