# SR-004 — ManeuverInstance

**Status:** open semantic/name review; migration itself preserves the 0.4.20.1 meaning.

- Legacy IRI: `https://maneuvercalculus.org/ontology/core#ManeuverInstance`
- 0.5 alpha IRI: `https://maneuvercalculus.org/ontology/runtime/ManeuverInstance`
- Qualified name: `mc.runtime.ManeuverInstance`

## Why this is flagged

Instance altitude is explicitly disjoint from occurrence; migration preserves that distinction.

## Migration rule

Do not merge, split, broaden, narrow, or redefine this concept as part of the naming migration. Any semantic change requires a separate decision record and a new compatibility analysis.
