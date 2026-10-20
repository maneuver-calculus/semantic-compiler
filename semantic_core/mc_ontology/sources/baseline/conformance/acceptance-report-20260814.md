# mc-core 0.4.20.2 — acceptance report (2026-08-14)

**Agent:** sonnet-verifier · **Cluster:** deposit-assembly-0.4.20.2
**Banner (spec_info.py, exit 0):**
`MC-SPEC 0.4.20 · 141 clauses · sha256 65b2c0f51cf7 · extracted 2026-08-11 · FINAL FOR 0.4.X, VERIFIED`

Mechanical task: assemble `deposit/0.4.20.2/` and verify it self-runs, entirely
from package-relative paths, with the package's own copies of every input.
Every command below was run with `cwd = deposit/0.4.20.2/` (this package's
own root), not the repo root — proving package-relative resolution actually
works, not just that the repo-tree copies work.

**CORRIGENDUM RE-RUN (2026-08-14, same day):** the assembly runs below (§§1-6)
were re-executed after `build/mc.ttl`'s 7 `owl:versionInfo` triples were
restamped `"0.4.20.1"` → `"0.4.20.2"` per the CORRIGENDUM AUTHORIZED entry in
`logs/decision-log.md` (commits `7f37418`/`8208253`) and the corrected file
copied into this package. All five checks below report **numerically
identical results** to the pre-corrigendum run (triple count unchanged —
`owl:versionInfo` edits change no count; rule/shape files untouched) — the
substantive change is that `mc.ttl`'s `owl:versionInfo` now correctly reads
`"0.4.20.2"` throughout (verified: `grep -c owl:versionInfo mc.ttl` → 7, all
`"0.4.20.2"`), which the final independent retest's `TBOX-005` assertion
checks directly (see `reviews/independent-test-20260813/retest-0.4.20.2-rc1.md`
"## FINAL DEPOSIT RUNS" for that result).

## 1. Suite 1 — legacy 20-vector acceptance suite

```
cd deposit/0.4.20.2
python3 conformance/run_conformance.py
```

Exit: **0**. Result: **20/20 vectors passed** (V-C2-1, V-C2-2, V-C3-1, V-C4-1,
V-C4-2, V-C5-1, V-C6-1, V-C6-2, V-C7-1, V-C7-2, V-C8-1..V-C8-7, V-FIN-1..3 —
all PASS).

## 2. Suite 2 — ablation battery

```
cd deposit/0.4.20.2
python3 conformance/ablation.py
```

Exit: **0**. Result: **3/3 PASS**:
- kill-C1 cascade (r-c6-1 → faceHealth): 3 → 0, disappears
- alignsToCore (r-c2-1): 2 → 0, disappears
- occupiesCell (r-c7-2): 1 → 0, disappears

Each ablation confirms the target fact is rule-derived (entailed), not
hand-asserted: dropping the rule makes the fact vanish.

## 3. Suite 3 — 47-vector regression family (regression-ind-20260813)

```
cd deposit/0.4.20.2
python3 conformance/regression-ind-20260813/run_conformance.py
```

Exit: **0**. Result: **47/47 vectors passed** (full list: V-REG-C2-ID-005/006,
V-REG-C2-INT-001, V-REG-C6-011/012, V-REG-C7-005..008/011/012,
V-REG-C8-005/006/006B/008/009/013, V-REG-FIN-001/002/005,
V-REG-RC01-DISJOINTNESS-CLOSURE, V-REG-RC01-INSUFFICIENT-VALUE,
V-REG-RC01-WRONG-OP, V-REG-RC01-WRONG-VAR, V-REG-RC02-ROLE-IDENTITY,
V-REG-RC03-DUPLICATE-VALUES, V-REG-RC04-K-EQ-N/K-GTN/K-LT1,
V-REG-RC05-MISSING-STATUS/SOURCE-DOWN/SOURCE-UNREPORTED/SOURCE-UP,
V-REG-RC06-TWO-SCOPES, V-REG-RC07-IN-PROFILE-ACCEPTED,
V-REG-RC08-MULTI-DEPLOYED/NO-CANDIDATES/ONE-DEPLOYED/ZERO-DEPLOYED,
V-REG-RC10-VALIDATED-LIVE-ELIMINATES,
V-REG-RC12-DISTINCT-CANONICAL-NO-INTERSECT, V-REG-RC13-DETERMINISM/
FRAGMENT-IRI/PERCENT-IRI/UNICODE-IRI, V-REG-X-001, V-REG-X-002 — all PASS).

This runner (`conformance/regression-ind-20260813/run_conformance.py`) climbs
two directories (`dirname(dirname(HERE))`) to resolve `BUILD`, since it lives
one level deeper than the top-level `conformance/run_conformance.py`. Package
layout mirrors the source-tree nesting exactly (`build/conformance/
regression-ind-20260813/` → `deposit/0.4.20.2/conformance/
regression-ind-20260813/`), so this resolves correctly to the package root
with **no edit** — confirmed by the exit-0 run above. See
`conformance/RUNNER-EDITS.md` for the full path-audit of all three runners
(conclusion: zero edits needed in any of them).

## 4. Full-graph pyshacl validation

```
cd deposit/0.4.20.2
python3 -m pyshacl -s shapes.shacl.ttl -a mc.ttl
```

Output:
```
Validation Report
Conforms: True
```
Exit: **0**.

## 5. OWL-RL closure cleanliness

```
cd deposit/0.4.20.2
python3 -c "
import rdflib, owlrl
from rdflib.namespace import OWL, RDF
g = rdflib.Graph(); g.parse('mc.ttl', format='turtle')
n0 = len(g)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
n1 = len(g)
print(f'triples before: {n0}  after OWL-RL closure: {n1}  added: {n1-n0}')
print('owl:Nothing members:', len(list(g.subjects(RDF.type, OWL.Nothing))))
sameas = list(g.subject_objects(OWL.sameAs))
print('owl:sameAs total:', len(sameas), ' non-reflexive:', len([1 for s,o in sameas if s!=o]))
"
```

Output:
```
triples before: 4308  after OWL-RL closure: 7279  added: 2971
owl:Nothing members: 0
owl:sameAs triples total: 1660  non-reflexive: 0
```
Exit: **0**. **OWL-RL clean**: no `owl:Nothing` membership, no non-reflexive
`owl:sameAs`.

**Caveat, reported not silently dropped:** per
`reviews/independent-test-20260813/pinned-engine-env.txt` Finding 3
(2026-08-13/14, Lane C), the pinned `owlrl==7.6.2` `OWLRL_Semantics` ruleset
does not materialize `owl:Nothing` from `owl:disjointWith` + dual typing (the
OWL 2 RL `cax-dw` rule is not surfaced via this API/version) — so a bare
"0 `owl:Nothing` members" reading is not on its own proof of no disjointness
conflicts under this engine. The regression suite's
`V-REG-RC01-DISJOINTNESS-CLOSURE` vector (suite 3, above) uses the direct
co-typing check this finding recommends instead, and it PASSes. Reported
here per the standing rule (never assert past what was checked).

## 6. Environment versions (this run)

```
python3 -c "import sys, rdflib, owlrl, pyshacl; print(sys.version.split()[0], rdflib.__version__, owlrl.__version__, pyshacl.__version__)"
```
- Python: `3.12.10`
- rdflib: `7.6.0`
- owlrl: `7.6.2`
- pyshacl: `0.40.1`
- Host: macOS `26.6.1` (BuildVersion `25G76`), `sw_vers`

This matches `REPAIR-MANIFEST.md`'s stated pinned reference environment
(rdflib 7.6.0 · owlrl 7.6.2 · pyshacl 0.40.1) verbatim.

## Summary

| Suite | Result | Exit |
|---|---|---|
| conformance/run_conformance.py | 20/20 PASS | 0 |
| conformance/ablation.py | 3/3 PASS | 0 |
| conformance/regression-ind-20260813/run_conformance.py | 47/47 PASS | 0 |
| pyshacl (mc.ttl vs shapes.shacl.ttl) | Conforms: True | 0 |
| OWL-RL closure | clean (0 owl:Nothing, 0 non-reflexive owl:sameAs; caveat §5) | 0 |

All five checks run **from this package** (`cwd = deposit/0.4.20.2/`), using
only files present in the package. No repo-root path was required.
