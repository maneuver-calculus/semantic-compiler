# Runner path audit — deposit/0.4.20.2 (2026-08-14)

Mechanical audit of all three conformance runners in this package for
repo-relative vs. package-relative path resolution, done before running any
of them. **Result: zero edits needed to any runner's package copy.**

## conformance/run_conformance.py

```python
HERE  = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(HERE)
RULES = os.path.join(BUILD, "rules")
```
`HERE` = `deposit/0.4.20.2/conformance/`. `BUILD = dirname(HERE)` =
`deposit/0.4.20.2/` — the package root, where this package's own `mc.ttl`,
`shapes.shacl.ttl`, and `rules/` live. `expected.json` and `vectors.trig` are
read from `HERE` directly. Identical resolution logic to
`deposit/0.4.20.1/conformance/run_conformance.py` (E1 in that package's
README) — this package's directory nesting (`conformance/` one level under
package root) is the same shape, so it resolves correctly unedited.
Confirmed: `python3 conformance/run_conformance.py` from `deposit/0.4.20.2/`
exits 0, 20/20.

## conformance/ablation.py

```python
HERE  = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(HERE)
RULES = os.path.join(BUILD, "rules")
```
Same shape as above, same result. Confirmed: exits 0, 3/3.

## conformance/regression-ind-20260813/run_conformance.py

```python
HERE  = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(os.path.dirname(HERE))   # [E4] climbs TWO dirs
RULES = os.path.join(BUILD, "rules")
```
This runner lives one level deeper (`conformance/regression-ind-20260813/`),
so its own header ([E4], carried over from `build/conformance/
regression-ind-20260813/run_conformance.py`) climbs two directories instead
of one. `HERE` = `deposit/0.4.20.2/conformance/regression-ind-20260813/`;
`dirname(HERE)` = `deposit/0.4.20.2/conformance/`; `dirname(dirname(HERE))`
= `deposit/0.4.20.2/` — the package root, same target `mc.ttl`/`shapes.shacl.
ttl`/`rules/` as the top-level runner. The package's nesting depth
(`regression-ind-20260813/` one level under `conformance/`, which is one
level under package root) is byte-identical in shape to the source tree's
own nesting (`build/conformance/regression-ind-20260813/` under
`build/conformance/` under `build/`), so `[E4]`'s existing two-directory
climb lands in the right place with **no further edit**. Confirmed:
`python3 conformance/regression-ind-20260813/run_conformance.py` from
`deposit/0.4.20.2/` exits 0, 47/47.

## Conclusion (runner paths)

No path edits were made to any of the three runner package copies. This
package's directory shape was assembled specifically to preserve the
relative nesting each runner's existing `dirname(...)` chain already
assumes, rather than editing the runners to match a different shape — a
mechanical assembly choice, not an encoding choice, and reported here per
instruction rather than left silent.

## scripts/verbalize.py — corrigendum edits (2026-08-14, authorized)

`logs/decision-log.md`, 2026-08-14 "CORRIGENDUM AUTHORIZED (fable-main):
owl:versionInfo restamp to the ruled serial" (commits `7f37418`/`8208253`),
verbatim: *"Also authorized as tooling arbitration: the PACKAGE COPY of
verbalize.py gains the posture cluster in cluster_order and a
skos:exactMatch phrase (frozen 0.4.20.1 copy untouched; documented in
RUNNER-EDITS.md)."* Two edits, both to **this package's copy only** —
`deposit/0.4.20.1/scripts/verbalize.py` (the frozen deposit) was never
opened, let alone touched.

**Edit 1 — `cluster_order` gains `"posture"`:**
```python
# before
cluster_order = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "FIN"]
# after
cluster_order = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "FIN", "posture"]
```
Position determined mechanically, not by judgment: checked how the registry
itself orders clusters —
`python3 -c "import json; d=json.load(open('terms-registry.json')); seen=[]; [seen.append(m['cluster']) for m in d['terms'].values() if m['cluster'] not in seen]; print(seen)"`
→ `['C1', 'C3', 'C2', 'C4', 'C5', 'C6', 'C7', 'C8', 'FIN', 'posture']` —
`posture` is the last cluster in registry-insertion order, appended after
`FIN` (the same position `REPAIR-MANIFEST.md`'s own term-count enumeration
uses: "...+ 40 FIN + 5 posture"). `cluster_order` already places `FIN` last
among `C1..C8`; appending `posture` after it mirrors that same convention,
so `posture` is placed after `FIN` — no other reordering.

**Edit 2 — `skos:exactMatch` phrase added:**
```python
"http://www.w3.org/2004/02/skos/core#exactMatch":
    lambda s, o: f"skos:exactMatch → {_qn(o)}",
```
Inserted alphabetically within the existing SKOS block (between
`skos:definition` and `skos:inScheme`, matching that block's own A-Z
ordering). Style mirrors every other URIRef-valued predicate already in
the table that expresses an alias/equivalence relation between two named
things — `owl:equivalentClass → {_qn(o)}`, `owl:inverseOf → {_qn(o)}`,
`rdfs:subClassOf → {_qn(o)}` — rather than inventing new prose, since the
table's real, load-bearing convention (read directly from the file before
editing) is uniformly `qname → {_qn(o)}` for this predicate shape, not
free-text description.

**Result, both edits together:** regenerated
`inspector/mc-core-0.4.20.2-inspector.html` —
`python3 scripts/verbalize.py mc.ttl shapes.shacl.ttl -o inspector/mc-core-0.4.20.2-inspector.html --registry terms-registry.json --corpus <repo>/tools/mc-spec/assets/clauses.jsonl`
→ **459 cards (matches registry, was 454), 0 unmapped predicates (was 2,
`skos:exactMatch`)**, exit 0. Target met exactly, both counts.
