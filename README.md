# Maneuver Calculus semantic compiler

Maneuver Calculus (MC) is a research alpha for semantic compilation, maintained
worlds, and research custody. This repository includes a native compiler, a
source-locked ontology compiler, a persisted world API, and Research SWSS.

The ontology workflow accepts authored Turtle and optional JSON inputs, computes
supported results, and preserves snapshots for query, projection, and replay.
Research SWSS provides a separate capture, review, and custody workflow for
research records. It does not automatically interpret those records through the
ontology compiler.

## Install and run

Use Python 3.12 or newer in a dedicated virtual environment:

```sh
python -m pip install "maneuver-calculus==0.1.0a2"
python -m pip check
python -I -B -X utf8 -m mc_mvp demo --output ./mc-demo
```

The Python distribution is `maneuver-calculus`, version `0.1.0a2`.
For development, install from a checkout of this repository:

```sh
python -m pip install .
```

The installation includes the seven existing module roots, nine pinned
dependencies, the complete current ontology runtime and its 140 pinned source
assets, and Research SWSS fixtures. No `PYTHONPATH` setting is needed after
installation. Keep `-X utf8` for ontology workflows, especially on Windows.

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
Its documentation, repository metadata, and release automation have new bytes;
the reviewed runtime and source assets retain their identities and pins.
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
