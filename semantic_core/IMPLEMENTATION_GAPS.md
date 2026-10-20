# Implementation gaps and scope

## Delivered bounded baseline

Admission contract 0.2.0 is implemented for the two frozen acceptance fixtures.
The baseline reproduces the S17 teaching oracle using source records and rule
qualifications, then adds missing-attribute checks. The macro cases are authored
synthetic instantiations of contract §1.5; no real run or independent macro oracle
was supplied. The source record is never equated with factual world truth.

## Deliberate limits

- This is not a full implementation of the 141-clause MC-SPEC, OWL-RL closure,
  invariant-core estimation, generalized reconstruction or the canonical
  ontology conformance suite. It binds the applicable frozen-contract clauses.
- Full 0.5 migration, generalized belief/ATMS, private per-reference-point engines,
  production streaming, extra targets and complete visibility calculus remain
  explicitly deferred by the frozen contract. The current rule graph is finite
  and acyclic. Logical clocks are explicit integer values in a declared domain.
- The N2 narrowing of §7.1.2 is a declared frozen-contract extension. No canonical
  spec/ontology file was patched and no ontology deposit stamp is asserted.
- Input source qualifiers are explicit fixture/source assertions. They are not
  independent real-world verification of a source's honesty or empirical face
  validation. Synthetic measurement tests remain labeled synthetic.
- Candidate explanations, plausibility and fan consensus are not used by these
  bounded fixtures; the engine does not claim a generalized reconstruction API.
  A7's diagnostic requests are separate outputs; no live discriminating test runs.
- A local SQL owner can defeat database triggers or rewrite files. The hash chain
  detects ordinary corruption; it is not a signed or externally anchored ledger.
- Incremental work scans inputs for dependency fingerprints; only derived-rule
  recomputation is incremental. Performance claims beyond small fixtures are not
  made. Historical snapshots persist when `save_snapshot` is called explicitly.
- The existing external MC library was inspected read-only. Its persistence module
  explicitly excludes reconstruction replay; its admission module uses model
  review/check receipts for a different workflow contract. No existing dirty work,
  workflow semantics or external source files were copied or changed.

## Deferred external dependencies

Actual execution provider interface/runtime, real execution provider scenario catalog, real execution
infrastructure, selected final Black Basta/APT41 source corpora and credentials:
`DEFERRED_EXTERNAL_DEPENDENCY`. Fixtures, catalog references and measurements used
here are `DRY_RUN_STUB` / synthetic; no real execution provider capability is represented.

## Findings classification

No new genuine frozen-contract representational gap identified in this bounded
implementation. Windows extractor LF/CRLF hashing and SQLite handle closure were
implementation/tooling bugs, documented and fixed locally. The absence of a real
macro run is missing external data, not permission to fabricate a measured run.
Independent WS2 conformance remains required; the tests here are author tests.
