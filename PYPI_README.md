# Maneuver Calculus

**Research Alpha Release 4 · 0.1.3a4 · 15 December 2026**
The frozen mapping is r4-20261215-2 from 0.1.3a4. Supply a whole report or an isolated passage to an authorized agent. Start with `mc-map report instructions`. The installed tools check and replay authored decisions offline. Fresh interpretation needs an agent and no built-in remote service. See [report review](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/REPORTS.md), [production and restoration](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/PRODUCTION.md) and [frozen replay](https://github.com/maneuver-calculus/semantic-compiler/blob/v0.1.3a4/PRODUCTION_FROZEN.md). The reference material below describes the underlying revision.

R4-E01 excludes only the send-file link on membership 13215 from evidence-sensitive use. The frozen ledger retains all 9,035 links. The 9,034 remaining links do not establish occurrence.


Maneuver Calculus (MC) is a research alpha for semantic compilation, maintained
worlds, research custody and evidence-backed maneuver mapping. It includes the existing native compiler,
source-locked ontology compiler, persisted world API, and Research SWSS.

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

Run `mc-map navigator --demo --out demo.html` for deterministic synthetic
implementations, rule links, telemetry, assessment and test results. Research
mode keeps missing evidence unknown. The compiler and ontology identities
are unchanged.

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
raise `mc_ontology.OntologyDependencyError`. See [tested environments](https://github.com/maneuver-calculus/semantic-compiler/blob/main/DEPENDENCIES.md).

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
remains a separate operation. See MAPPING.md and TYPED_MAPPING.md in the source distribution.

## Existing developer workflows

The import names remain `mc_mvp`, `mc_rules_visibility`, `mc_world`,
`mc_ontology`, `research_swss`, `mc_adapter`, and `mc_practitioner`.
The distribution also includes `mc_atlas` and `mc_corpus`.

Run the supplied native demo from any working directory:

```sh
python -I -B -X utf8 -m mc_mvp demo --output ./mc-demo
```

The existing authoring runner admits your Turtle through
`WorldSession.admit_ontology`, saves the snapshot, query, and incident projection,
and replays the persisted result in a fresh process:

```sh
python -I -B -X utf8 -m author_case --source ./my-case.ttl --context urn:my-project:context --at 10 --out ./my-case-run
python -I -B -X utf8 -m author_case --replay ./my-case-run
```

Use a fresh output directory for a new authored case. Optional `--inputs`,
`--requests`, and `--advance-to` retain their existing meanings. Application
integration uses `mc_world.pipeline.WorldSession` and its `admit_ontology`,
`query_ontology`, `project_ontology`, and `advance` methods. Native applications
use `mc_mvp.Compiler` and `mc_mvp.History`.

Research SWSS retains its existing CLI:

```sh
python -I -B -X utf8 -m research_swss --world ./mc-research init
python -I -B -X utf8 -m research_swss --help
```

Its fixture contains invented repositories and a public-literature curator
snapshot. Local initialization and the supplied native demo make no provider
calls. Live model integrations need your own explicit configuration.

Package documentation and examples are installed as resources beside the modules.
Use `importlib.resources.files("mc_ontology")` to locate its `README.md`,
`examples`, and byte-pinned `sources` directory. The same resource API locates
`mc_world/PIPELINE_API.md` and `research_swss/README.md`.

## Research status and identity

`0.1.3a4` versions this Python distribution. It preserves the existing native
`mc-mvp-core/1.0.1` and ontology `mc-ontology-core/0.3.1-public.2` identities.
Current semantic rules and source pins are unchanged. Ontology admission and replay
support `mc-ontology-core/0.3.1-public.2`; the three pre-publication runtimes are
excluded and older identities receive a clear unsupported-version error. Replay
under an older identity requires its corresponding archived package. Packaging
does not confer full MC-SPEC conformance.
The source-governance acceptance gate and the unqualified status of historical
model adapters remain as documented in the source release. Research records and
ontology instance graphs remain separate workflows.

Two known ontology defects remain open:

- Equivalent detector-face identities can cause a declared dependency to be
  ignored and permit unsupported absence-based elimination, including a falsely
  forced explanation.
- An unrelated health computation can introduce another evaluation context and
  suppress valid reconstruction paths; the resulting search is marked incomplete.

Native receipt, typing, key, cache, and observability limitations also remain.
Review the
[known limitations](https://github.com/maneuver-calculus/semantic-compiler/blob/main/KNOWN_LIMITATIONS.md)
before interpreting results. `full_ontology_verified` remains false.

The public repository is a derivative of the reviewed research-alpha candidate.
Repository metadata, documentation, and release automation have changed; current
runtime code and ontology source pins retain their reviewed identities. The
[source identity record](https://github.com/maneuver-calculus/semantic-compiler/blob/main/SOURCE_IDENTITY.md)
distinguishes the original candidate evidence from this repository.

Copyright 2026 Jacob Schorr. Licensed under Apache-2.0; the full `LICENSE` and
`NOTICE` are included. Source and issue tracking are available through the
[project repository](https://github.com/maneuver-calculus/semantic-compiler) and
[issue tracker](https://github.com/maneuver-calculus/semantic-compiler/issues).
