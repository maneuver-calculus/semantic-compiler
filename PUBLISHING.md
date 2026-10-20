# Release workflow and PyPI setup

The public repository is
[`maneuver-calculus/semantic-compiler`](https://github.com/maneuver-calculus/semantic-compiler).
The Python distribution remains **`maneuver-calculus==0.1.0a2`**.
Repository publication and PyPI publication are separate actions. Register the
Trusted Publisher below before releasing. Repository preparation alone does
not upload a distribution to PyPI.

## Distribution identity

| Field | Value |
| --- | --- |
| Python distribution | `maneuver-calculus` |
| Distribution version | `0.1.0a2` |
| Wheel | `maneuver_calculus-0.1.0a2-py3-none-any.whl` |
| Source distribution | `maneuver_calculus-0.1.0a2.tar.gz` |
| Python requirement | `>=3.12` |
| License | `Apache-2.0`; Copyright 2026 Jacob Schorr |
| Native compiler | `mc-mvp-core/1.0.1` |
| Ontology compiler | `mc-ontology-core/0.3.1-public.2` |

The public repository changes documentation, repository metadata, and release
automation from the reviewed r5 candidate. New builds therefore have new artifact
hashes. The version remains available for this unpublished candidate; the old
candidate hashes must not be presented as hashes of these new builds. See
[SOURCE_IDENTITY.md](SOURCE_IDENTITY.md).

## One-time PyPI account setup

The owner must register a GitHub Actions pending publisher in the PyPI account's
**Publishing** settings with these exact fields:

| PyPI field | Value |
| --- | --- |
| PyPI project name | `maneuver-calculus` |
| Repository owner | `maneuver-calculus` |
| Repository name | `semantic-compiler` |
| Workflow name | `publish.yml` |
| Environment name | `pypi` |

Enter only `publish.yml` in the workflow field, corresponding to
[.github/workflows/publish.yml](.github/workflows/publish.yml).
A pending publisher creates the project on its first successful publication;
registering it does not reserve the project name. If the owner already controls
the PyPI project, add the same publisher through that project's Publishing
settings instead. See PyPI's
[pending publisher guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
and [existing project guide](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).

The workflow uses GitHub OIDC with the `pypi` environment. It does not require a
long-lived PyPI API token in repository secrets. Configure any desired required
reviewers on the GitHub `pypi` environment before releasing.

## Build and check

Use Python 3.12 or newer in a dedicated environment. Build from a disposable
source copy; build tools generate files beyond the source manifest's inventory.
The default build creates an sdist and builds its wheel from that sdist:

```sh
python -m pip install build twine
python -m build --outdir ../dist .
python -m twine check --strict ../dist/maneuver_calculus-0.1.0a2-py3-none-any.whl ../dist/maneuver_calculus-0.1.0a2.tar.gz
```

In a second fresh environment, install the wheel with dependencies and run the
installed check from outside the checkout. Copy
`release_tests/verify_installed.py` into that working directory first:

```sh
python -m pip install ../dist/maneuver_calculus-0.1.0a2-py3-none-any.whl
python -m pip check
python -I -B -X utf8 ./verify_installed.py --out ./mc-install-check
```

The installed check verifies dependency/import identity, current source assets,
retired-version refusal, native execution, authored computation and fresh replay,
and Research SWSS initialization/restoration. It uses a 120-second shared budget
and makes no provider calls. [SETUP.md](SETUP.md) describes its scope and optional
source checks.

## Publish a reviewed release

The [publication workflow](.github/workflows/publish.yml) runs when a GitHub
release is **published**. Its tag must exactly match `v` followed by the version
in `pyproject.toml`: **`v0.1.0a2`** for this candidate. Creating a draft release or
pushing an ordinary commit is preparation, not a PyPI upload.

The workflow builds the artifacts, checks metadata, and tests the same wheel on
Ubuntu and Windows with Python 3.12. The publishing job uses those tested
artifacts after successful checks and any configured `pypi` environment approval.
PyPI must also accept the owner's publisher registration and project name.

Before publishing the GitHub release, review its commit, version, checks, and
artifact hashes, complete the owner's PyPI setup, and update any pending-publication
wording to reflect the intended release. Refresh the repository derivative
manifest using the maintained source-inventory workflow; preserve the original
records under `provenance/r5/`. Publishing the GitHub release initiates the upload.
No version tag or GitHub release is required merely to publish this source repository.

After a successful upload, check the released distribution in a fresh environment:

```sh
python -m pip install "maneuver-calculus==0.1.0a2"
python -m pip check
python -I -B -X utf8 -m mc_mvp demo --output ./mc-pypi-demo
```

Retain the workflow reports and actual artifact hashes with the release. Passing
installation checks does not resolve the documented semantic defects or establish
universal MC-SPEC conformance.
