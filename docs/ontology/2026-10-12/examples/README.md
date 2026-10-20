# Ordinary compiler examples

These are synthetic source assertions and explicit evidence/computation inputs.
They contain no authored derived Core, Grounding, HealthFact, Coverage Record or
ExplanationFan. They are examples of the compiler contract, not measurements of
a real deployment.

Each scenario has `source.ttl` and `inputs.json`; `manifest.json` supplies the
frame, evaluation time and optional advance. Run from the repository root after
installing `semantic_core/requirements-ontology.txt`:

```console
PYTHONPATH=semantic_core PYTHONDONTWRITEBYTECODE=1 python -B docs/ontology/2026-10-12/run_examples.py --output /tmp/mc-ordinary-examples-new
```

Choose a fresh output path. The runner persists source custody and snapshots,
saves full queries and projections, then starts a separate Python process to
replay every snapshot. Output includes SQLite histories, replay receipts and
all qualifications. A source fixture or a simulated trajectory is never presented
as a current observed world state.

The core/defense case demonstrates required sets → computed core → grounding →
dated health → all five coverage dimensions and reference lenses. The state
cases demonstrate explicit write ordering/threading and first-use consumption.
The reconstruction case enumerates finite cycles to a declared depth before
ranking with all five score terms. The attribution case preserves scoped ambient
exclusion rather than relabeling it as a defended maneuver.
The two occurrence cases use the same concrete state compatibility and differ
only in whether supplier evidence supports a causal enabling statement. The
core/defense case explicitly selects the reference projection, preserving all
five dimensions alongside its scalar result.
The placement-transfer case demonstrates prevention, response and detection
across a computed core, with record-specific variation kept separate and an
unsupported component left unresolved. The chain-evidence-risk case flags
explicitly classified high-fabricability or low-robustness evidence relied on by
a sequence, independently of ranking. Unrelated adverse evidence is excluded;
the high numeric scoring feature on the third chain does not invent a risk
classification. The incident projection preserves these qualifications.
There are nine serialized scenarios and eleven saved snapshots.
