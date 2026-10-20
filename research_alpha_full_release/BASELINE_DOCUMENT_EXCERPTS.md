# Quoted recovered-baseline documentation

> Historical r1 baseline record. Current r3 compiler/profile identities, changed pins and verification scope are defined by the root SOURCE_IDENTITY.md and RELEASE_NOTES.md. The inherited assertions below are not fresh r3 acceptance evidence.

Baseline commit: `4cb5e6cef5e017912b9fcebb05ef0113a810c10d`.

Personal working-branch names and path selectors have been replaced with generic wording. Opaque source hashes below identify the original full blobs, not these edited excerpts.

These are limited quotations supporting the requirements reconciliation. They are evidence from the recovered baseline, not new instructions, current release test results, or ratification of source proposals. The complete historical documentation and its transitive experiment/evidence archive are intentionally not included in the distribution. Source hashes cover the complete Git blob bytes; quoted spans identify their original one-based lines. Link syntax within code blocks is preserved as source text and is not portable package navigation. Use the package setup guide for current execution commands.

All reported runs below are inherited evidence for the named historical implementation and platform. No suite was rerun to create these excerpts. Later release verification is reported separately.

## Current state

Source: `docs/CURRENT_STATE.md` at `4cb5e6cef5e017912b9fcebb05ef0113a810c10d`. Git blob: `9c2ef5b7c675fe1f97475c98b6626af37443d1bc`. Full-blob SHA-256: `fb3bc5b71cd3daad36c802506c299293fb29c9cc9c896c5b14e960d3ad07c48b`.

Original lines 3-7:

````text
## Ontology source-review continuation — 2026-10-13

Runtime remains **`mc-ontology-core/0.3.1`**. The latest [handoff](ontology/2026-10-13-source-review/README.md) corrects D1's stale verification prose and D2's prescriptive empty-survivor encoding. The [current map](ontology/2026-10-13-source-review/REQUIREMENT_MAP.md) has **284 rows: 224 verified, 49 represented-only, 11 partial**; all 213 required runtime rows retain finite evidence. Completed suite evidence is inherited from the unchanged 243-file runtime, not claimed as rerun.

Versioned baseline and alpha example candidates make every added premise reviewable; [source decisions](ontology/2026-10-13-source-review/SOURCE_DECISIONS.md) remain unratified. Normal-input verification and fresh replay are recorded separately from static fixture checks and inherited full suites. The first public candidate attempt was rejected for authoring a derived dominance edge; its evidence is retained and the public supplement instead declares an explicit order premise. Frozen sources, historical runtime copies and earlier handoffs remain unchanged. **The full required gate remains open at `REQ-SOURCE-GOVERNANCE-05`.** No new source release, full acceptance or Git operation is implied.
````

## Source decisions

Source: `docs/ontology/2026-10-13-source-review/SOURCE_DECISIONS.md` at `4cb5e6cef5e017912b9fcebb05ef0113a810c10d`. Git blob: `801f2718608b8c8864e7d54ef73d89c625aa6232`. Full-blob SHA-256: `e31603b1cdad8b3205ce8fb695ba62a4684a4f03ff18e3a03199833e8a4fa51e`.

Original lines 1-7:

````text
# Source decisions for the ontology continuation

**2026-10-13 · nine unanswered decisions in three groups · proposed, not accepted.**

Concrete source-correction candidates and separately declared public-invocation witnesses are ready for source-owner review. The outstanding questions concern what missing premises mean, how the examples should be used, and who may adopt them. No recommendation below is a user selection; every selection and ratification is **null / unanswered**. No next source release number is chosen.

The governing target remains **MC-SPEC 0.4.20 + final mc-core 0.4.20.2 + alpha.2**, executed by `mc-ontology-core/0.3.1`. The original full-ontology goal and `REQ-SOURCE-GOVERNANCE-05` remain open pending authoritative source decisions and the applicable acceptance evidence. This package is not an acceptance decision.
````

## Development setup

Source: `docs/DEVELOPMENT.md` at `4cb5e6cef5e017912b9fcebb05ef0113a810c10d`. Git blob: `e40427ee7bf85304fa46e85900ba6c8f6848e870`. Full-blob SHA-256: `28ffbe5f3f71688a13c152ff13ea82e275569ec70a7e54de358b7ac00af9893c`.

Original lines 8-9:

````text
- Python **3.12+** as the common development baseline. Core/viewer documentation permits 3.11+, and the packager permits 3.10+, but 3.12 covers the maintained-world documentation's stated requirement.
- Legacy core/world imports and the viewer use the standard library. The source-locked ontology path and expanded native/world test suites require the pinned ontology dependencies below.
````

Original lines 15-15:

````text
Clone the repo, then verify `python --version`. On systems exposing only `python3`, use that name consistently. On Windows without Python on `PATH`, select your installed interpreter or Codex's locally available bundled interpreter; do not copy an original user's absolute path from a historical README.
````

Original lines 23-23:

````text
Activate `.venv/Scripts/Activate.ps1` in PowerShell or `source .venv/bin/activate` in bash/zsh. `.venv/` is ignored by Git.
````

Original lines 27-39:

````text
The opt-in `mc-ontology-core/0.3.1` path executes the reconciled baseline and
alpha.2 assets and the versioned ordinary-input producers. Historical 0.1.0, 0.2.0 and 0.3.0
contexts dispatch to their respective byte-frozen replay packages. Install the dependencies
in your selected Python environment
before running the expanded native/world suites:

```console
python -m pip install -r semantic_core/requirements-ontology.txt
```

The pins are RDFLib 7.6.0, OWL-RL 7.6.2, pySHACL 0.40.1 and PyYAML 6.0.3.
The implementation session used a separate ignored `.venv-ontology` environment;
it is not a checked-in runtime. Legacy `mc-mvp-core/1.0.1` execution stays
````

## Recovery evidence

Source: `docs/ontology/recovery-2026-10-19/README.md` at `4cb5e6cef5e017912b9fcebb05ef0113a810c10d`. Git blob: `408582ee6af500b03043273c40a8625cfcc54956`. Full-blob SHA-256: `24a8726a0d9fcd4e69aae31513dd41aec35743fb1f3503da45242a77e5f792a2`.

Original lines 11-11:

````text
The identities remain distinct: native `mc-mvp-core/1.0.1`, current ontology `mc-ontology-core/0.3.1`, and the maintained-world package's older `0.2.1-dev` label / primary v0.2.5 yardstick identity. The ontology target remains MC-SPEC 0.4.20 + final mc-core 0.4.20.2 + ontology 0.5.0-alpha.2. No frozen source or semantic-version manifest was regenerated.
````

Original lines 15-15:

````text
Use the original recovery revision in a fresh directory when reproducing this historical result. Use Python 3.12+; the recovery verification uses Python 3.12.14. Use a short Windows checkout directory, such as `C:\mc-recovery`: the longest existing relative path is 189 characters. Static inspection found no case-insensitive collisions or Windows-reserved filenames; this is not a Windows execution test. From the new checkout root, in PowerShell:
````

Original lines 53-57:

````text
No external ontology source repository is needed for the recovered runtime. The 140 current source assets and all three frozen replay packages are included. Python itself and package distributions are external prerequisites. [The resolved dependency file](requirements-resolved.txt) is copied unchanged from the acceptance archive and pins all nine observed packages; [the direct requirements](../../../semantic_core/requirements-ontology.txt) remain unchanged. Wheels, environments, credentials and local app configuration are excluded. Native structured admission and replay require no model provider; authenticated model experiments remain a separate setup and were not repeated for recovery.

The broader upstream distribution manifests describe 74 paths absent from both the existing implementation and acceptance runtime. Those omitted historical distributions/build/viewer files are not new recovery omissions or dependencies of the inspected ordinary runtime. This branch does not claim a complete upstream distribution. The existing source-governance gate remains open; finite test success is not universal semantic conformance.

The old native authority manifest still names hashes from before the ontology integration for `mc_mvp/engine.py` and `mc_mvp/history.py`. Legacy `mc_adapter.adapter.verify_core()` enforces that old manifest. This pre-existing compatibility limitation is preserved, not hidden by rewriting historical hashes. Older copied documentation also contains stale version prose and original machine paths; use the commands above for fresh verification.
````

Original lines 67-81:

````text
Tested implementation commit: `37ce759c7aeff7c58027d15a1e9b06bfd4e1cf70`. This was a separate clean Git clone made with `--no-local`, with its own Git objects and a new Python 3.12.14 environment. All 3,740 recovered files and 871 acceptance-runtime pins matched before testing. All recovered bytes remained unchanged after testing. Module imports resolved within the fresh clone. The final follow-up commit adds only this handoff and verification evidence; it does not change tested implementation, tests, source assets or prior evidence.

| Check | Fresh result | Evidence |
|---|---|---|
| Native suite | 344 tests; exit 0; 0 skips | [Native log](verification/native-full.log) |
| World suite | 278 tests; exit 0; 1 skip(s) | [World log](verification/world-full.log) |
| Ordinary and portable examples; original review probes; reviewed, successor and requirement cases; retained review controls; historical 0.3 replay | Per-command exits in receipt; maintained runner passed: True | [Full receipt](verification/receipt.json) |
| Source-candidate proposals | 55/55 checks passed; 7 ordinary snapshots; 0 failures | [Candidate receipt](verification/source-candidates-receipt.json) |
| Frozen source conformance | FAIL retained: 44/45 baseline active assertions; 19/20 active vector statuses; 9/9 separately pending assertions; 2/5 alpha fixtures | [Actual conformance output](verification/source-conformance.json) |
| Legacy adapter | 0 test bodies ran; 2 class-setup errors; exit 5 | [Adapter log](verification/mc_adapter-tests.log) |
| Legacy practitioner | 34 tests: 26 passed, 7 errors and 1 failure; exit 1 | [Practitioner log](verification/mc_practitioner-tests.log) |

The legacy errors stop at the existing native-manifest hash guard for `mc_mvp/engine.py`; the practitioner broker failure follows the same gate by source tracing, although its public error masks the detailed cause. These are preserved compatibility failures, not missing recovered files. No code or frozen authority manifest was changed to make them pass. No model calls ran. The full set of results is therefore **not uniformly green**; this is a source recovery with explicit known limitations.

The world suite's Windows-only skip is declared in [test_isolation.py](../../../semantic_core/mc_world/tests/test_isolation.py); macOS execution does not verify Windows-specific process containment. All nine pinned dependency packages were separately downloaded as Windows x64 / Python 3.12 compatible wheels ([availability receipt](verification/windows-dependency-availability.json)). That confirms dependency availability, not installation or test execution on Windows. Windows must run the commands above.
````
