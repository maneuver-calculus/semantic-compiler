# Programmatic contract — mc-mvp-core/1.0.1

Use Python 3.12+ with the exact package dependencies in [requirements.txt](../requirements.txt).
Run with `semantic_core` on `PYTHONPATH`, or from that directory; follow [SETUP.md](../SETUP.md) for package verification.

```python
from mc_mvp import History, Compiler, project
from mc_mvp.fixtures import s17_history, correct_s17

history = s17_history()                    # optional SQLite path argument
compiler = Compiler()
world = compiler.compile(history, evaluation_time=100)
snapshot_id = history.save_snapshot(world)
correct_s17(history)                       # append, never mutate an old assertion
updated = compiler.incremental(history, world)
assert updated['semantic_digest'] == compiler.compile(history, evaluation_time=100)['semantic_digest']
assert history.replay(snapshot_id)['semantic_digest'] == world['semantic_digest']
view = project(updated, reference_point='defender', target='rich')
```

`History.append(kind, payload, record_time=...)` validates and detaches input. Kinds
are context, record and proposal. An atomic ID is globally unique and cannot be
updated. Record envelopes retain custody, artifact URI and parser version. LLM
proposals additionally retain source-record ID, model/version, prompt and
extraction contract; only an explicit mapping with `allow_proposals` can consume
one, and such interpretation remains at most provisional. A measured input needs
its complete test receipt; synthetic test receipts say `DRY_RUN_STUB`.

`compile(..., prefix=N)` reconstructs any historical prefix with its latest recorded
context and explicit evaluation time. Context contains complete rule bodies,
semantic/rule/mapping/policy version references, ordering domains, reference
points, and completeness declarations. It is an immutable input, not mutable
process configuration. Unknown core or visibility versions fail closed.
`History.replay(snapshot_id)` also compares the reconstructed artifact with the
stored historical artifact. SQLite snapshots and events reject UPDATE/DELETE.

Rules are an acyclic topological list. `query` is the versioned atomic-to-world
mapping boundary; `all` forms Cartesian products of complete conjunctive support
environments; `any` preserves alternatives. `copy` and `report` preserve support,
with separately carried annotations. `policy` evaluates a declared ordered table
under capability/runtime prerequisites. `compare` requires measured observation
and produces confirmatory/mismatch findings without invalidating premises.
`absence` uses an explicit enumerable completeness scope. `diagnostic` emits
named requests, and eliminates no explanation. No rule may run arbitrary code.
Every output row exposes atomic environments, intervals, independent dimensions,
rule/version, library revision, semantic-context ID, input fingerprint and premise
receipt IDs. Unresolved assessments have no factual support; their receipt names
the negative selector and their World IR names the exact history prefix.

Incremental compilation scans the bounded input history and recomputes query
fingerprints, then reuses unchanged derived nodes and recomputes changed dependency
closures. It is not production streaming. `execution_stats` lists actual reused
and recomputed assessment IDs and is excluded from semantic equality/digests.
At a changed evaluation time, all temporal qualifications are recomputed.

The shared World IR contains reference-point-qualified assessments. Typed access,
attribute exposure, deployed function state and observation testimony remain
separate. `mc_rules_visibility` owns the composition rule, separate from the
canonical ontology rules. The current bounded engine supports shared-default
reasoning profiles only; it records a pointer rather than inventing private
rule engines. Belief is unmodeled and does not follow from derivability.

`project` only narrows stored results and applies declared `atlas-status/1`
presentation. It declares its reference point, selected IDs and lexical ordering;
that order does not assert chronology. Flat targets refuse each row because they
cannot carry mandatory dimensions/support/receipt/intervals/provenance/annotations.
No target receives a default coverage verdict. The Atlas status is a UI label,
never the universal substrate status. Reports carry all their annotated unknowns.

The input schema and World IR schema are JSON Schema Draft 2020-12. Runtime
validation additionally checks hash-chain integrity, ID uniqueness, ordered
history, validity interval bounds, measured receipts and rule dependency order.
The extension signature file declares N1/N2 without modifying mc-core.

For WS5, author new context/rule inputs and immutable source records through this
API. Keep execution, effect, telemetry visibility and detector evidence in distinct
predicates. Route proposed engine/schema changes to WS1. Real execution provider
transport and catalog semantics remain `DEFERRED_EXTERNAL_DEPENDENCY`.

Version 1.0.1 preserves independent dimension summaries but establishes a result
only when a complete active environment is clear and observable. Equal values
retain alternative sources. Missing attributes are distinct from explicit null.
Observed-outcome measurement must be carried by the observed value itself.
The preserved baseline-code-1.0.0 archive is the executable replay authority for
old 1.0.0 contexts; the current engine refuses unsupported historical versions.
