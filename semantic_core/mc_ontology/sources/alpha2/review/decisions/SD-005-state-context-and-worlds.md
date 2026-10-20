# SD-005 — StateContext, modeled worlds, and EvaluationContext name repair

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Introduce `StateContext`, `World`, and `WorldKind` so actual, lab, simulated, hypothetical and counterfactual state can coexist without accidental conflation.

A StateContext may bind world, environment entity, Scope, EvaluationContext, branch identifier, knowledge cutoff and population scope.

## EvaluationContext naming

Alpha.1 renamed legacy `EvaluationContext` to the too-broad qualified name `mc.context.Evaluation`. Alpha.2 changes it to `mc.context.EvaluationContext` to preserve the original meaning and free `mc.evaluation.*` for actual result semantics. The registry records the alpha.1 name/IRI as a prior alias; compatibility declares exact class equivalence during the pre-RC migration window.

## Time distinction

Evaluation/world time, evidence time and knowledge cutoff remain separate fields. A branch/counterfactual label never updates actual-world state.
