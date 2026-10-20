# Migration summary — rc2 to 0.5.0-alpha.2

- rc2 core triples: **4,298**
- alpha.2 core triples: **8,467**
- registered rc2 semantic IRIs mapped: **452 / 452**
- alpha.2 semantic registry entries: **632** (**180** additions beyond rc2)
- alpha.2 support/validation registry entries: **103**
- inherited mapped triples absent from alpha.2: **2**
- additive/changed alpha.2 triples in graph diff: **4,171**

The two inherited triples intentionally removed are the legacy `rdfs:domain ConditionPattern` assertions on `mc.state.pattern.operator` and `mc.state.pattern.required_value`; both domains are broadened to `CoordinatePattern`, while `ConditionPattern` remains a subclass. No other inherited rc2 triple is absent in the graph-isomorphic diff.

The full executable migration audit is in `tests/completeness-audit.*`.
