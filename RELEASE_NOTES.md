# Release 4 · 0.1.3a4 · 15 December 2026

Release 4 adds offline replay and verification of agent-authored judgments
for whole reports and passages. Start with `mc-map report instructions`.
An authorized agent supplies the interpretation. The tools check the
decisions against the supplied text and evidence. Historical reconstruction
requires separately authorized inputs. The frozen mapping remains unchanged.
See the [report guide](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/REPORTS.md).

This revision uses the bundled 0.5.0-alpha.2-public.2+fixtures.1 model.
It retains the four fixture corrections and all original membership identities.
The new evidence ledger records 274 multi-type placements, 1,221 flagged
placements and 318 controls. The typed view now contains 8,755 illustrations
and 9,035 links. A separate comparison identifies each deliberate change.
Source acceptance remains open. This research alpha packages the frozen
`r4-20261215-2` selection with updated release tooling and documentation.

**Evidence correction R4-E01.** The frozen export retains the Uroburos
`send-file` link at membership 13215. The evidence supports a destination
write but does not establish transmission of an existing file. Exclude
this link from evidence-sensitive analyses unless independent evidence
establishes transmission. The export contains 9,035 links, or 9,034
after this exclusion. All 132,496 type comparisons are unchanged.

Of the 318 controls, 139 revisit earlier process-state holds.
The review adds 166 links and removes two. The single example of T1074-record
does not establish local storage, so that projection is on hold. Seven records
change. The new comparison finds 158 contributing pairs, 60 pairs with a
contradiction and one pair in both sets. Coverage remains 99 supplied requirements
out of 430. Consult [the mapping guide](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/TYPED_MAPPING.md) for the evidence
policy and [source acceptance](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/SOURCE_GOVERNANCE.md) for governance.

The source scanner distinguishes 18 public path examples within the exact
pinned catalog. Both file and finding digests must match. Edited catalogs
receive the usual checks. The aggregate scan budget accommodates the larger
distribution, while individual file and archive limits are unchanged.

## Historical Release 4 · 0.1.2a4 · 15 December 2026

This local patch adds one shared entity to the V-C3-1 channel example,
completes the generalized occurrence and StateView declarations and gives
the unary and promoted migration examples identical variable and write
metadata. It retains all previous source expectations and the rejection
control. The release checks now require the corrected outcomes, count all
assertions and verify three separate advisories.

The compiler's bundled 0.5 model, rules, shapes and mapping decisions
are unchanged. The profile suffix is `+fixtures.1`. Use this build's own
receipt for replay. [Source acceptance](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/SOURCE_GOVERNANCE.md) is still open.
No public release or upstream adoption is claimed.

## Historical Release 4 · 0.1.1a4 · 15 December 2026

This local release completes the individual review of the 1,249 actor-related
placements and 366 remaining exclusions from Release 3. The review admits
367 placements, specializes two, withdraws one, retains 67 and records a
specific hold on 1,178. The complete mapping now has 8,591 illustrations,
8,871 links and 364 records. The source atlas is unchanged.

The wheel and source archive carry the pipeline and the complete typed
selection. Review evidence remains attached to placements. The source archive
also includes the offline reader generator, cross-release comparison and
receipt checker. See [the guide](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/TYPED_MAPPING.md) for the exact scope,
provenance, authoring contract and rollback. The compiler continues to use
its bundled 0.5.0-alpha.2-public.2 semantic model. Availability is undetermined.
The retained source-conformance failures remain open.

## Historical Release 3 · 0.1.0a4 · 15 December 2026

This local alpha includes the typed mapping, authoring decisions, build,
reader and verification commands in the wheel. The source distribution adds
fixtures and release checks. The unchanged atlas and the native compiler
retain their independent identities. See [TYPED_MAPPING.md](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/TYPED_MAPPING.md).

The selection has 8,225 illustrative placements and 8,467 links. The
December 15 candidate had 8,132 and 8,370. Earlier overlays and receipts
are incompatible. The qualifying native result does not imply an occurrence.
The local comparison checks named arguments without claiming general
coordinate satisfaction. Individual review of the broader screen remains open.

## Prior release · 0.1.0a3

## Release 2 correction · 14 December 2026

This build validates imported passage identities and report totals, labels
partial rosters, isolates returned summaries and respects platform scope in
Navigator. The ATT&CK license accompanies the distribution and new reports.
The original Enterprise revision and compiler identities are unchanged.

**Native API limitations.** An annotation-only change can leave an incremental
query or absence result stale and prevent replay. Use full compilation for
these cases. Missing or null identity keys can match in direct native joins.
Validate both keys before compilation. Historical adapter and practitioner
verification paths are archival and require unavailable authority material.

## Dependency-free public wheel · December 14, 2026

The standard installation has no Python package requirements or extras.
Consumers supply a separate ontology environment for graph execution,
authoring and replay. The previous YAML dependency was removed. The source
identity and implementation receipts are preserved. Missing libraries now
fail before admission writes. The historical baseline adapter takes an
explicit callback. See [environments and verification](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/DEPENDENCIES.md).

## Enterprise Navigator · 0.1.0a3

The default offline corpus is Enterprise ATT&CK 20.1 mapping release
`725baefaebc5`. It covers all 619 entries with direct procedures. Another
87 active entries have no direct examples. The 17,636 relationships include
16,988 placed and 648 unresolved. Local definitions remain proposals.

```sh
mc-map list
mc-map open T1614
mc-map navigator
```

Open navigator.html, filter direct placement or search a definition, and
select a technique to follow its procedure links and evidence. In Python,
`mc_atlas.MappingCorpus().atlas("T1614")` loads one checked map.
See [Enterprise quickstarts](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/ENTERPRISE.md) for editing and verification.

Run `mc-map navigator --demo --out demo.html` for deterministic synthetic
implementations, rule links, telemetry, assessment and test results. Research
mode keeps missing evidence unknown. The compiler and ontology identities
are unchanged. See the [Navigator guide](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/NAVIGATOR.md) for scope, identities and source selection.

Release 2 adds checked alternate-edition warrants, compressed per-map
loading, offline local publication against frozen evidence, and a direct
placement filter. Platform joins now use a common platform before pooling,
grid marks reflect actual spanning edges and conflicting telemetry is
shown separately. The original examples retain their release identities.

## Maneuver mapping alpha · December 14, 2026

This local release candidate adds `mc-map`, `mc_atlas` and `mc_corpus` to
`maneuver-calculus`. Install the review wheel with Python 3.12 or newer, then
run `mc-map examples` and `mc-map open T1614.001`. See the
[mapping quickstart](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/MAPPING.md) for an end-to-end project.

- Explore and copy three reviewed projects. Their 583 procedures link to
  26 proposed maneuvers through 768 tags. All 784 citation edges and six
  unresolved cases remain visible.
- Inspect a roster, screen public reports, edit `mc-tag-review/1` decisions,
  preview the draft and publish locally. The verified output includes an
  interactive map, evidence atlas, Markdown, JSON and a portable ZIP.
- Read and export published results through `MappingProject`. Roster and
  evidence checks protect against revision drift and inconsistent assignments.
- Keep existing native semantics and 140
  ontology assets unchanged. The distribution version advances independently
  of the native and ontology compiler identities.

Existing users need no data migration. The catalog and raw publisher cache
are separate inputs for new studies. The supplied decisions can be replayed
and rendered offline. Source access, title matching and passage selection
limit coverage. A proposed maneuver does not establish formal availability,
execution or success. Existing [compiler limitations](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/KNOWN_LIMITATIONS.md)
remain open.

### Priorities for subsequent releases

1. Improve evidence-store portability and recovery for changed publisher
   editions, with regression tests for refreshed locators and review conflicts.
2. Add a narrowly scoped bridge from reviewed definitions to formally authored
   ontology inputs and measure where human decisions are still needed.
3. Evaluate cross-technique identity reconciliation and incremental updates
   against additional reviewed studies before expanding coverage.

## Previous release · 0.1.0a2

The release version is `maneuver-calculus==0.1.0a2`, with public source at
[`maneuver-calculus/semantic-compiler`](https://github.com/maneuver-calculus/semantic-compiler).
Install this alpha in a dedicated Python 3.12+ environment:

```sh
python -m pip install "maneuver-calculus==0.1.0a2"
```

- Repository derivative identity is
  `mc-research-alpha-2026-10-20-r5-public-repository`. Public documentation,
  repository links, release automation, and publication checks distinguish this
  derivative from the reviewed r5 candidate.
- The current ontology implementation, its 140 pinned source assets, native
  compiler, Research SWSS fixtures, nine dependencies, and semantic component
  identities retain the reviewed r5 behavior.
- The root source manifest records this derivative. Original r5 inventories
  remain unchanged under `provenance/r5/`; original candidate artifact hashes do
  not identify newly built release artifacts.
- The GitHub release workflow builds an sdist and wheel, checks publication
  content and metadata, and checks the same installed wheel on Ubuntu and Windows
  with Python 3.12 before the PyPI upload. Its tag must match `v0.1.0a2`.

Current build, installed-check, and upload results belong to the corresponding
[GitHub Actions run](https://github.com/maneuver-calculus/semantic-compiler/actions).
The release workflow's artifact hashes identify that run's outputs. Confirm
published availability against the exact version on PyPI.

The retained `verification/` logs are historical r3 evidence. The r5/r4/r3
sections below preserve earlier release preparation and checks, including their
then-current publication status. They do not describe the result of the current
release workflow. The two semantic errata listed below and all
[known limitations](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/KNOWN_LIMITATIONS.md) remain open.

## Historical r5: Current ontology runtime only

- Removed the three pre-publication ontology runtime directories from the source,
  wheel, and source distribution: 495 files containing older implementations and
  duplicate source assets.
- Kept the complete current `mc-ontology-core/0.3.1-public.2` implementation and all
  140 ontology source assets byte-identical to r4. Source profile, pins, current
  snapshots/replay, existing developer APIs, and nine dependency pins are unchanged.
- Restricted ontology dispatch to the current identity. Removed or unknown older
  identities receive an explicit `ValueError`; no old snapshot is interpreted by
  a different runtime. Native compilation remains dependency-free.
- Updated checks to validate the current sources and verify that removed runtimes
  are absent and rejected. Existing authoring, query, projection, replay, and SWSS
  checks retain their 60-second per-check and 120-second shared default limits,
  with independent checks continuing after failures or timeouts.
- Updated installation instructions, distribution metadata, and source inventories
  for `maneuver-calculus 0.1.0a2`. Publication still requires owner approval.

Fresh results and exact artifact hashes are in the release bundle's top-level
`verification/` directory. Sections below describe earlier revisions; their
historical file counts and replay support do not describe the r5 payload.

## Historical r4: Python distribution support

- Added `pyproject.toml` for the `maneuver-calculus` distribution, version
  `0.1.0a1`, Python 3.12+, and Apache-2.0 license metadata.
- Reused `requirements.txt` as the single source of all nine exact runtime
  dependency pins. No new runtime dependencies were added.
- Preserved the seven existing import roots and all files beneath them,
  including namespace package `research_swss`, every ontology source asset,
  historical frozen files, examples, static UI files, and fixture blobs.
- Made the existing authoring runner installable as `python -m author_case`.
  Its source-directory bootstrap runs only when the adjacent source tree is
  present. Compiler APIs, CLI arguments, and semantic component identities are
  unchanged; all 845 files under the seven runtime roots are unchanged from r3.
- Added a bounded installed-package check using the existing native demo,
  required-yields authored case, fresh saved replay, and SWSS initialization and
  restoration. Defaults remain 60 seconds per check and 120 seconds total.
- Updated installation, authoring, build, and publication instructions. The wheel
  and source distribution are prepared for approval; no PyPI upload is performed
  by this revision.

Fresh build/installation results and exact artifact hashes are recorded in the
release bundle's top-level `verification/` directory. The source tree's existing
`verification/` directory retains the labeled r3 evidence below.

## Historical r3: Privacy and bounded verification

This update removes personal-file references and bounds the time spent on release
verification. It retains Apache 2.0 with **Copyright 2026 Jacob Schorr** and the
neutral platform names introduced in r2.

### r3 changes

- Replaced the captured workspace repository inventory and all its document blobs
  with a small, reproducible synthetic corpus. Placements and coverage now describe
  those invented inputs.
- Removed private-document references from the ancestry fixture and private
  ratification-file references from all current/frozen ontology source copies.
  Home-directory selectors in legacy scripts and API examples are replaced with
  generic placeholders or portable commands.
- Issued `-public.2` ontology compiler/profile identities and new source/frozen pins,
  recording r2 parent hashes without retaining private path inventories.
- Reduced recommended verification to a smoke check with 60 seconds per subprocess
  and 120 seconds total. Optional groups share 600 seconds total and allow at most
  300 seconds per subprocess, with explicit overrides.
- Added progress, per-check results and graceful continuation after failures or
  timeouts. Dependent work and work beyond the total budget receive explicit skip
  reasons. Failed or incomplete runs return nonzero.
- Replaced inherited authored-query evidence with the verifier's own matching
  authored inputs, queries, result oracle and replay evidence.

## Known semantic errata retained

1. Equivalent detector-face identities can cause a declared dependency to be
   ignored and enable unsupported absence-based elimination, including a falsely
   forced explanation.
2. An unrelated health computation can introduce an additional evaluation context
   and suppress valid reconstruction paths; the resulting search is marked incomplete.

These previously reproduced defects remain open. Native receipt/typing/cache/key
limitations and the source-governance gate remain in effect. The smaller smoke check
makes no full-suite or universal conformance claim. The publication cleanup does
not qualify historical model experiments.

## Historical r5 compatibility and evidence

Current `mc-ontology-core/0.3.1-public.2` snapshots remain supported. The removed
`0.1.0-public.2`, `0.2.0-public.2`, and `0.3.0-public.2` identities require an
archived r3 or r4 package. Use r2 for `-public.1` saved ontology identities and r1
for original unsuffixed identities. This derivative explicitly rejects unsupported
identities. See [source identity](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/SOURCE_IDENTITY.md) and
[verification](verification/README.md). The archive is prepared for distribution;
no public publication is performed by this update.
