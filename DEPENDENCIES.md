# Runtime environments · Release 4

Use a dedicated Python 3.12+ environment. The public wheel has no runtime
requirements or installation extras. Install the wheel from a local file.

```sh
python -m pip install --no-index ./dist/maneuver_calculus-0.1.3a4-py3-none-any.whl
python -m pip check
python -m mc_mvp demo --output native-example
mc-map verify-corpus
mc-map navigator --out research.html
```

Native compilation, incremental updates, history, snapshots and native replay,
native maintained worlds, Research SWSS custody and exchange, the installed
Enterprise corpus, local mapping revisions and Navigator generation use the
standard library. The package includes all 140 pinned ontology assets. Check
their hashes without a graph engine via `mc_ontology.locked_profile()`.
Independent workflows such as reading a Git repository or screening new PDF
sources still need their respective external tools. MC never installs software.

## Consumer-managed ontology execution

RDF graph processing, inference, SHACL validation, ontology input validation,
admission, authored cases, ontology projections, source conformance, ontology
replay and recompiling a mixed world require a separately provisioned environment.
The three directly used libraries and five transitive packages tested together
on Python 3.12 are listed below.

| Purpose | Tested versions |
|---|---|
| Graphs, OWL RL inference and SHACL | rdflib 7.6.0, owlrl 7.6.2, pyshacl 0.40.1 |
| Parsing and HTML support | pyparsing 3.3.3, html5rdf 1.2.1 |
| Version handling and tables | packaging 26.3, prettytable 3.18.0, wcwidth 0.9.2 |

Provision these libraries independently under your own software policy.
[The ontology lock](locks/ontology.lock) is a tested reference for CPython
3.12 on Linux x86-64, Windows x64 and macOS arm64. From the extracted source,
with the approved wheels already available, an environment owner can run

```sh
python -m pip install --no-index --find-links /path/to/wheels --only-binary=:all: --require-hashes -r locks/ontology.lock
python -m pip check
python -I -B -X utf8 -m mc_ontology
```

The last command checks imports and reports actual versions. It returns a
nonzero exit status on missing libraries or version drift. Execution records
the provider versions. A different environment can change replay results.
No YAML parser is needed for the preserved source assets.

Catch `mc_ontology.OntologyDependencyError` for an unavailable dependency.
Its `missing` tuple identifies packages and its cause preserves the failure.
The compiler never substitutes another engine. Authoring checks availability
before creating an output directory. World admission and updates check before
any audit entries, callbacks or state changes. Other import failures propagate.

## Boundary and remaining work

MC defines the history, profile selection, carriers and result contracts.
The public mc_ontology package checks the environment on demand and forwards
explicit operations to one private implementation. Its 25 original Python
files live together in _engine because their hashes are part of the semantic
digest. Source assets retain their public paths. The boundary supplies that
location before loading the engine. Treat the provider directory as private.
Receipt source names remain the original logical names.

The compiler still selects one current version. Carrier validators and some
read-only lenses still share graph utilities. A subsequent release can separate
these utilities, define provider capability and receipt interfaces, and
version the binding of an independently distributed provider to its source
profile. Keep existing receipts and refusal of unsupported versions intact.

The historical adapter's condition A requires a trusted callable passed as
`baseline_capture=` to `mc_adapter.runner.capture_run`. It takes the original
four arguments (data, condition, run ID and prior capture). The excluded
experiment harness is never looked up on the import path. The standalone
adapter CLI cannot supply that private callback. Condition B is unchanged.

## Maintainer environments

Use separate fresh environments. [Development](locks/development.lock) reuses
the ontology lock for the complete Python unittest suite. Node enables the
JavaScript engine tests. Playwright is used only for the separate browser
harness. [Release tools](locks/release.lock) target Python 3.12 on macOS
arm64 and Ubuntu x86-64. [Publication checks](locks/security.lock) use
isolated Python with no third-party packages. Use --require-hashes and
--only-binary=:all: for each lock. Review dependency edges, platform markers
and artifact digests before changing pins. The build backend is independent
of package runtime metadata. Keep private policy terms and their results
outside the repository. See [SETUP.md](SETUP.md) for verification profiles.

Release verification uses a separate Linux environment from
[the provenance lock](locks/provenance.lock). Browser CI uses only the
integrity-locked test packages in locks/package-lock.json, installed with
scripts disabled, and the hosted runner's browser. The generic secret scanner
and workflow linter use checksum-pinned release archives. The advisory reader
is a standard-library script that checks every pinned Python and Node version.
None of these tools enter the MC runtime.
