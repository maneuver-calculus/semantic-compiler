# Maneuver Calculus semantic compiler

**Research Alpha Release 4 · 0.1.3a4 · 15 December 2026**
The frozen mapping is r4-20261215-2 from 0.1.3a4. Supply a whole report or an isolated passage to an authorized agent. Start with `mc-map report instructions`. The installed tools check and replay authored decisions offline. Fresh interpretation needs an agent and no built-in remote service. See [report review](REPORTS.md), [production and restoration](PRODUCTION.md) and [frozen replay](PRODUCTION_FROZEN.md). The reference material below describes the underlying revision.

R4-E01 excludes only the send-file link on membership 13215 from evidence-sensitive use. The frozen ledger retains all 9,035 links. The 9,034 remaining links do not establish occurrence.


Maneuver Calculus (MC) is a research alpha for semantic compilation, maintained
worlds, research custody and evidence-backed maneuver mapping. This repository includes a native compiler, a
source-locked ontology compiler, a persisted world API, and Research SWSS.

The ontology workflow accepts authored Turtle and optional JSON inputs, computes
supported results, and preserves snapshots for query, projection, and replay.
Research SWSS provides a separate capture, review, and custody workflow for
research records. It does not automatically interpret those records through the
ontology compiler.

## Release 4 · 0.1.3a4

This revision uses the bundled 0.5.0-alpha.2-public.2+fixtures.1 model.
It retains the four fixture corrections and all original membership identities.
The new evidence ledger records 274 multi-type placements, 1,221 flagged
placements and 318 controls. The typed view now contains 8,755 illustrations
and 9,035 links. A separate comparison identifies each deliberate change.
Source acceptance remains open. See [R4-E01](KNOWN_LIMITATIONS.md) before
using the Uroburos link at membership 13215 as evidence. The original
research kit and the public distribution have separate artifact identities.

## Release 4 · reviewed maneuver records

The installed package includes the Enterprise source atlas and a separately
reviewed set of 364 maneuver records under the bundled 0.5.0-alpha.2-public.2+fixtures.1
model. Read conditions, inspect evidence, export decisions and reproduce the
selection offline. The ontology environment adds native compilation.

```sh
mc-map typed summary
mc-map typed show create-paused-process
mc-map typed explain create-paused-process suspend-process
mc-map typed verify
```

A contribution can coexist with a contradictory requirement. All occurrence
and availability claims remain open. See TYPED_MAPPING.md in the source
distribution for authoring, verification, receipt checks and rollback.

## Enterprise Navigator · 0.1.3a4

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
See [Enterprise quickstarts](ENTERPRISE.md) for editing and verification.

Run `mc-map navigator --demo --out demo.html` for deterministic synthetic
implementations, rule links, telemetry, assessment and test results. Research
mode keeps missing evidence unknown. The compiler and ontology identities
are unchanged. See the [Navigator guide](NAVIGATOR.md) for scope, identities and source selection.

## Install and run

Use Python 3.12+ in a fresh virtual environment. The wheel has zero
third-party runtime dependencies and no installation extras.

```sh
python -m pip install maneuver-calculus==0.1.3a4
python -m pip check
python -I -B -X utf8 -m mc_mvp demo --output ./mc-demo
```

Native compilation and replay, native maintained worlds, Research SWSS,
Enterprise mapping and Navigator run with the standard library. The wheel
also includes the current ontology engine and 140 source assets. For ontology
authoring, execution and replay, supply rdflib 7.6.0, owlrl 7.6.2 and
pyshacl 0.40.1 with their dependencies in a separate environment.
Run `python -m mc_ontology` to check compatibility. Missing dependencies
raise `mc_ontology.OntologyDependencyError`. See [tested environments](DEPENDENCIES.md).

## Explore maneuver maps offline

Start with a reviewed technique. Each connected map shows shared procedure
memberships. Select a name to inspect its evidence or a heading to read the
required context, mechanism and result.

```sh
mc-map examples
mc-map open T1124
mc-map example T1124
mc-map status T1124
mc-map export T1124 --out time-atlas.json
```

The three installed projects cover 583 direct procedure relationships and 768
memberships in 26 proposed maneuvers. Six cases remain unresolved. The
`mc_atlas.MappingProject` API and `mc-map` support editing, screening, publication
and exchange. Screening finds passages for review. Formal ontology admission
remains a separate operation. See the [mapping quickstart](MAPPING.md).

## Compiler and research workflows

Author a Turtle case in your own project, then admit and replay it:

```sh
python -I -B -X utf8 -m author_case --source ./my-case.ttl --context urn:my-project:context --at 10 --out ./my-case-run
python -I -B -X utf8 -m author_case --replay ./my-case-run
```

Each new case needs a fresh output directory. Start with
[authoring instructions](AUTHORING.md) and the
[required-yields example](semantic_core/mc_ontology/examples/required-yields.ttl).
For Research SWSS:

```sh
python -I -B -X utf8 -m research_swss --world ./mc-research init
python -I -B -X utf8 -m research_swss --help
```

The native demo, local research initialization, and supplied verification checks
make no provider calls.

## Research status

Two known ontology defects remain open:

- Equivalent detector-face identities can cause a declared dependency to be
  ignored and permit unsupported absence-based elimination, including a falsely
  forced explanation.
- An unrelated health computation can introduce another evaluation context and
  suppress valid reconstruction paths; the resulting search is marked incomplete.

[Known limitations](KNOWN_LIMITATIONS.md) also describes native compiler defects,
the open source-governance gate, and limits of the research workflows.
`full_ontology_verified` remains false. Finite examples, installation checks,
and replay checks do not establish universal MC-SPEC conformance.

Ontology admission and replay support `mc-ontology-core/0.3.1-public.2`.
The native identity remains `mc-mvp-core/1.0.1`. These component identities are
separate from the Python distribution version. Older ontology identities require
their corresponding archived package and receive an explicit unsupported-version
error here.

## Documentation and verification

- [Installation and bounded verification](SETUP.md)
- [Ontology API and producers](semantic_core/mc_ontology/README.md)
- [Native compiler API](semantic_core/API.md)
- [Maintained world API](semantic_core/mc_world/PIPELINE_API.md)
- [Research SWSS](semantic_core/research_swss/README.md)
- [Source identity and provenance](SOURCE_IDENTITY.md)
- [Release workflow and PyPI setup](PUBLISHING.md)

Recommended verification has a 120-second shared budget. Failures and timeouts
are recorded, later independent checks continue while time remains, and failed
or incomplete runs return nonzero. Broader suites are opt-in.

This public repository is a documented derivative of the reviewed r5 candidate.
Its mapping modules, documentation, repository metadata and automation are new.
The R4 fixture revision and its source pins are recorded in [source governance](SOURCE_GOVERNANCE.md).
The original r5 manifests are preserved under [provenance/r5](provenance/r5).
The root manifest identifies this repository derivative.

Current release checks run through
[GitHub Actions](https://github.com/maneuver-calculus/semantic-compiler/actions).
They build the distributions and check the installed wheel on Ubuntu and Windows
with Python 3.12. The retained r3 logs describe historical checks; see
[release notes](RELEASE_NOTES.md) for the evidence boundary.

Report reproducible issues in the
[public issue tracker](https://github.com/maneuver-calculus/semantic-compiler/issues).
Include the distribution version, exact command, a minimal synthetic input,
expected and actual results, and relevant logs. Remove private input and local
paths before sharing logs.

Copyright 2026 Jacob Schorr. Licensed under the [Apache License 2.0](LICENSE);
see [NOTICE](NOTICE).
