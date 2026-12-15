# Semantic runtime and research interfaces

This directory contains the native compiler, source-locked ontology compiler,
maintained-world integration and Research SWSS. The native admission contract
remains bounded at 0.2.0; retained adapter and practitioner paths are historical,
unqualified interfaces. See the [package overview](../README.md) and
[known limitations](../KNOWN_LIMITATIONS.md) for the supported release scope.

Use Python 3.12+ with the appropriate [environment profile](../DEPENDENCIES.md), following
[setup and bounded verification](../SETUP.md). Keep environments and output outside
the extracted package. Native examples, from this directory in that environment:

```
python -B -m mc_mvp demo --output ../../mc-native-demo
python -B -m mc_mvp compile --history ../../mc-native-demo/s17.history.json --time 100
```

Programmatic entry points: `History`, `Compiler.compile`, `Compiler.incremental`,
`History.replay`, `project`, and fixture builders in `mc_mvp.fixtures`.
Times are explicit integer logical timestamps in a declared fixture clock, never
wall-clock reads. Valid intervals are half-open `[start, end)`; null end is open.
All source inputs, proposals, semantic contexts, and derived snapshots are
immutable canonical JSON. SHA-256 identifiers bind bytes, not semantic truth.

Only a versioned mapping rule admits an atomic assertion into World IR. Source
envelopes and LLM proposals do not become factual world claims merely by entry.
The shared IR contains derived reference-point assessments; target projection
only selects already-computed results and applies its declared presentation rule.
See `IMPLEMENTATION_GAPS.md` for retained native limits; historical rebinding
references do not imply that omitted experiment assets are part of this package.
