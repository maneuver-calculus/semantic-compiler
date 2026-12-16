# Release 4 · Source conformance and acceptance

15 December 2026 · Local build 0.1.3a4 · REQ-SOURCE-GOVERNANCE-05 remains **partial**

The four failed expectations are fixed in the local fixture revision. All 45 active baseline assertions, nine separately tracked pending checks and five alpha expectations pass. This establishes agreement with the bundled tests. Closing the source requirement also needs an authoritative judgment that the tests and their premises correctly express the specification.

## What governs acceptance

MC-SPEC 0.4.20 §2.1.2 requires the fully abstract M1–M6 reference example to validate against **both** the specification and ontology. A divergence on any example blocks release under that clause. Read the bundled source in `semantic_core/mc_ontology/sources/spec/mc-spec-0.4.20.html`, lines 313–314. The same bundle contains the final 0.4.20.2 core and 0.5.0-alpha.2 ontology. The local suffix `+fixtures.1` distinguishes example changes without changing the underlying semantic rules.

The October source review classifies this as a required source-artifact obligation, separate from runtime tests. Its decision record contains nine unanswered items. Local implementation supplies technical evidence. No authority, publication destination, source version or ratification was selected by this build. The runtime still reports `full_ontology_verified = false`.

## Proposed route to closure

1. **Approve the scope and the premises.** Name the responsible source owner and target revision. Decide which examples are normative, which are bounded rule tests, and which exist for migration. Review the proposals below against the specification. Preserve old examples with their results and record any different choices explicitly.
2. **Establish the expected behavior independently.** Start with `baseline/conformance/expected-semantics.md`, `expected.json` and the corresponding clauses. Trace each M1–M6 obligation to its example inputs, premises, required and forbidden conclusions, provenance, and expected diagnostic. Check that the existing vectors collectively cover the reference example. Add witnesses only for uncovered obligations. A single monolithic scenario is unnecessary if accepted cases establish complete coverage. A machine-generated output cannot serve as its own expected answer.
3. **Resolve ambiguous verdicts.** Identify which negative cases must fail for a specific reason. Test that reason even when other omissions would also fail validation. Separate intentionally partial inputs from examples meant for ordinary use. Clarify the status of pending checks, information-level messages and any untested presentation obligations. Correct and version the affected source, model or implementation if it disagrees with the approved outcome. Re-run both positive and negative cases.
4. **Record acceptance against pinned bytes.** Rebuild source manifests and the profile, run the complete suite and applicable ordinary admission, query, projection and replay checks in clean environments. Record discrepancies and their dispositions, hashes and review sign-off. Link the accepted evidence to the requirement, update its status and regenerate the requirement map. Only the responsible owner can resolve the source decisions. Reassess any broader verification claim independently.

## What the local patch chose

| October decision | Local implementation and remaining judgment |
|---|---|
| B-D01 | V-C3-1 now declares one hypothetical channel entity shared by both state facts. Confirm that common identity is intended. |
| B-D02 | Keep the static rule vector separate from the ordered and unordered public examples. Public admission uses an explicit order seed in place of a derived edge and supplies write metadata. This demonstrates the bounded M3 availability case. It does not demonstrate an M2 execution or the whole M1–M6 example. |
| SRC-ALPHA-OCCURRENCE | The generalized positive adds a schematic record and implementation variant as structural witnesses. No observed action is asserted. |
| SRC-ALPHA-STATEVIEW | The same example declares a named, read-only selection preserving distinct facts and bindings. It specifies narrowing and resolution. Rendering the policy is outside this fixture. |
| SRC-ALPHA-UNARY-ORIGIN | Both legacy examples adopt the October proposal for a hypothetical platform origin. The old examples left it unspecified. This makes no assignment to any ATT&CK variable. |
| SRC-ALPHA-UNARY-ORDER | Both declare the dominance order kind and admit the example's true value. No extra domain values, ordering edges or comparison semantics are inferred. |
| SRC-ALPHA-UNARY-WRITE | Both use asserted example provenance and a singleton write key. Confirm this artificial ordering is appropriate for the example. |
| SRC-ALPHA-FIXTURE-ROLE | Keep the alpha negative, positive and extension controls and the unary conversion pair. Determine which are acceptance examples under §2.1.2 and which have only extension or migration roles. Alpha membership alone does not settle this. |
| B-D03 | Select the authority, version and publication target. Record approved premises, acceptance evidence and authorization. This local build leaves those choices open. |

## How to read the evidence

The baseline runner reports 20 successful vector statuses. Seventeen contain active assertions. Three have no active assertions. The release wrapper separately checks the expected advisory shape, focus and severity on V-C8-7, V-FIN-2 and V-FIN-3. The last two concern potential omission or reordering in a presentation. Their messages do not prove what a renderer actually showed.

Five baseline inputs return a negative graph verdict, unchanged from the parent. These are **not five new test failures**. V-C7-1 and V-FIN-1 expect nonconformance. V-C7-2 checks derived and absent facts. V-FIN-2 and V-FIN-3 check advisory behavior separately. The last three carry 18, 8 and 11 violations respectively. Before treating any as an ordinary positive example, resolve its incomplete record, projection or occurrence fields. The separate audit confirms the intended profile-bound and collapse-declaration violations in both rule receipts and validation results. It also confirms both state-separation advisories in V-C7-2. These checks guard against passing a negative test solely because an unrelated field is missing. The alpha negative also remains rejected as designed.

The original failing inputs, October decision snapshot, premise ledgers and public examples are in the source distribution under `release_tests/fixture_history/`. Historical references inside those documents use the original review tree. The original October results and decisions are distinct from this build's evidence. See the kit's `evidence/conformance.json`, `evidence/vector-audit.json`, `evidence/revision-check.log`, `evidence/fixture-delta.json` and `evidence/semantic-comparison.json` for this revision. The prior mapping and its native receipt remain bound to 0.1.1a4.
