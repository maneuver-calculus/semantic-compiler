# Source identity and package closure

This public repository has the derivative identity
**mc-research-alpha-2026-10-20-r5-public-repository**. The Python distribution
is **maneuver-calculus 0.1.3a4**. Its inventory is measured against the reviewed r5
candidate, identified by source-manifest SHA-256
`42a72bd50188145364da698a6babcb5342a26a8abee69d8cb232d7dd47cad99a`.

The repository changes public documentation, package project links, release
configuration, and publication checks. The mapping alpha builds on public commit
`69197e621fac28648cd5214f54b006421429c17c`. It adds the supplied tagging pipeline,
reader, renderer and reviewed projects in two additional module roots.
The December 14 handoff archive has SHA-256
`ad0cdcc7fa44daee049bcc0a671dfc91372203000e3011ef77c98effa418f70c`.
The original three portable map ZIPs and frozen comparison atlas are retained in
`release_tests/mapping/`. Reviewed projects under `mc_atlas/data/examples/` preserve
the original publication manifests. Their implementation hashes identify the
historical build. Newly published projects record the installed implementation.
The legacy profile paths are historical source labels and are never opened. The reviewed current runtime, 140 ontology
source assets, Research SWSS fixtures and semantic
component identities are preserved. Public repository files and newly built
wheel/sdist metadata are not byte-identical to the original candidate.
New artifacts require their own recorded hashes and verification results.

## Original evidence and current inventory

The original candidate's inventories are preserved without modification:

- [provenance/r5/MANIFEST.json](provenance/r5/MANIFEST.json) identifies the reviewed
  r5 source payload. Its SHA-256 is the comparison identity above.
- [provenance/r5/CHANGES.json](provenance/r5/CHANGES.json) retains the r5 change
  inventory and its recorded parent provenance.

These historical inventories describe their original release; paths within them
are original release-relative paths, not paths relative to `provenance/r5/`.
They must not be regenerated to describe this repository.

The root [MANIFEST.json](MANIFEST.json) identifies the public derivative's current
source inventory. The root [CHANGES.json](CHANGES.json) records differences from
the preserved r5 candidate. The wheel has its standard `RECORD` inventory, and the
sdist also contains standard build-generated metadata.

For maintained repository changes, stage the intended tracked files, run
`python -I -B scripts/update_source_manifest.py`, and stage its updated root
manifest/change record. Review those changes with the implementation or
publication update. This process updates only the public derivative inventory;
it preserves the r5 evidence. The exact source verifier needs a clean Git archive
export because Git metadata and local build outputs are outside that inventory.
See [SETUP.md](SETUP.md).

## Semantic component identities

| Component | Identity |
| --- | --- |
| Python distribution | `maneuver-calculus/0.1.3a4` |
| Mapping | `mc-tag-review/1`, `mc-tag-atlas/1`, reader for `mc-procedure-atlas/1` |
| Native compiler | `mc-mvp-core/1.0.1` |
| Current ontology compiler | `mc-ontology-core/0.3.1-public.2` |
| Ontology source profile | `MC-SPEC/0.4.20+mc-core/0.4.20.2+mc-ontology/0.5.0-alpha.2-public.2+fixtures.1` |

The ontology source manifest remains
`d967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612`.
The current runtime and source pins preserve current snapshot and replay identity.
The native compiler's current-only ontology dispatch is retained from r5.

The three pre-publication ontology runtimes `0.1.0-public.2`, `0.2.0-public.2`,
and `0.3.0-public.2` were removed in r5. Those and other unsupported ontology
identities receive an explicit error before execution. Archived r3 or r4 packages
are needed for those three identities; `-public.1` identities require r2, and
original unsuffixed identities require r1. Older snapshots are never silently
assigned the current compiler.

## Retained research provenance

The r5 candidate removed 495 historical runtime files while retaining 350 files
under seven runtime package roots. Its change record describes that reduction
and its r4 parent. The earlier r3 publication derivative neutralized private
source-file references and personal annotations while retaining source decision
qualifications. The current runtime's
[PUBLIC_DERIVATION.json](semantic_core/mc_ontology/PUBLIC_DERIVATION.json) preserves
that source provenance. Pins do not retrospectively approve source decisions or
establish broader ontology conformance.

The repository research corpus contains invented repositories and synthetic
source records. The separate ancestry fixture contains retained public-literature
material. These reviewed fixture bytes remain unchanged. No personal workspace
inventory or private research document capture is added to this repository.

[verification/README.md](verification/README.md) labels retained r3 evidence.
It does not certify later packaging, dispatch changes, or a new machine. Public
repository build and installed-check results come from the corresponding workflow
run or newly recorded local verification. The recovered implementation's upstream
commit is retained in the historical provenance; this repository has its own Git
history.

## Release verification and limits

The public source repository and Python distribution have separate release
records. The corresponding GitHub release workflow records the built artifact
hashes, installed checks, and upload result. The Release 4 research kit and public distributions have separate artifact identities. See
[PUBLISHING.md](PUBLISHING.md) for the publisher identity and release trigger.

The Apache 2.0 [license](LICENSE) and [NOTICE](NOTICE) are preserved. Known
ontology defects, native limitations, source-governance decisions, and unqualified
historical adapter gates remain as described in
[KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and [RELEASE_NOTES.md](RELEASE_NOTES.md).
Documentation, packaging, installation, and finite replay checks do not resolve
those limitations.

## Initial Release 4 selection

Release 4 builds on the verified Release 3 source inventory with manifest
SHA-256 `90766336c5ce0ae28f5ca5d1642e95f16fc69bf8f13be63e80c059348301b0b1`.
This was the 0.1.1a4 packaging baseline. The repository's original r5
comparison in CHANGES.json is retained. The typed selection has its own
integrity manifest and predecessor hashes in data/r4/authoring.json.

## Release 4 fixture revision

The 0.1.2a4 derivative starts from the local Release 4 0.1.1a4 selection.
The ontology source manifest moves from
`f1a2c0b130fa473a75f5cbc40d54894dbf3de6f5cb498c54cc0913a8d91565ec` to
`d967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612`.
The profile covers example bytes. Its digest therefore changes even though
the engine and model have the same identity. Original examples and the October
proposal records are in release_tests/fixture_history. See
[SOURCE_GOVERNANCE.md](SOURCE_GOVERNANCE.md) for the scope of adoption.

## Release 4 evidence revision

Build 0.1.3a4 derives from the 0.1.2a4 fixture revision. Profile, compiler
and historical atlas bytes are unchanged. The mapping revision is
r4-20261215-2. Its predecessor hashes are in authoring.json under review_parent.
The native inspection must use the new overlay and matching receipt.
Portable atlas files replace local path hints with content identifiers.
Their manifest records both original and derivative digests.
