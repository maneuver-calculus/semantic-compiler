> **0.5.0-alpha.2 disposition:** RESOLVED by `review/decisions/SD-002-generalized-coordinate-model.md`. `ConditionState` is retained without destructive redefinition as the legacy unary specialization of `mc.state.CoordinateFact`; legacy ABox records may be explicitly promoted with `tools/promote_unary_state.py`. The generalized coordinate model does not assert owl:equivalentClass between the old and broader abstraction.

# SR-001 — ConditionState

**Status:** open semantic/name review; migration itself preserves the 0.4.20.1 meaning.

- Legacy IRI: `https://maneuvercalculus.org/ontology/core#ConditionState`
- 0.5 alpha IRI: `https://maneuvercalculus.org/ontology/state/ConditionState`
- Qualified name: `mc.state.ConditionState`

## Why this is flagged

Name retained conservatively because the definition distinguishes it from the retired StateFact read-model.

## Migration rule

Do not merge, split, broaden, narrow, or redefine this concept as part of the naming migration. Any semantic change requires a separate decision record and a new compatibility analysis.
