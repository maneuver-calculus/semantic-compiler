# SR-011 — realizesPrimitive

**Status:** open semantic/name review; migration itself preserves the 0.4.20.1 meaning.

- Legacy IRI: `https://maneuvercalculus.org/ontology/core#realizesPrimitive`
- 0.5 alpha IRI: `https://maneuvercalculus.org/ontology/world/tool.realizes_maneuver`
- Qualified name: `mc.world.tool.realizes_maneuver`

## Why this is flagged

Legacy name says primitive but its declared range is ManeuverRecord; new name follows the declared range while flagging for review.

## Migration rule

Do not merge, split, broaden, narrow, or redefine this concept as part of the naming migration. Any semantic change requires a separate decision record and a new compatibility analysis.
