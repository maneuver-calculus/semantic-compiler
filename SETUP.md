# Installation and bounded verification

## Install

Use Python 3.12 or newer in a dedicated virtual environment. From this checkout:

```sh
python -m pip install .
python -m pip check
```

PyPI publication is pending the owner's account setup and a separately approved
release. Once published, select this alpha explicitly with:

```sh
python -m pip install "maneuver-calculus==0.1.0a2"
```

For a built wheel, use
`python -m pip install ./dist/maneuver_calculus-0.1.0a2-py3-none-any.whl`.
Pip installs the nine pinned dependencies in [requirements.txt](requirements.txt).
Build tools are not runtime dependencies. No `PYTHONPATH` setting is needed after
installation. Run the existing commands from any working directory:

```sh
python -I -B -X utf8 -m mc_mvp demo --output ./mc-demo
python -I -B -X utf8 -m author_case --help
python -I -B -X utf8 -m research_swss --help
```

See [AUTHORING.md](AUTHORING.md) for an authored case. Keep `-X utf8` for ontology
execution, especially on Windows: some retained readers use Python's default text
encoding. `-I` ignores environment overrides, so the explicit flag is intentional.

The wheel includes the seven existing module roots, the `author_case` runner,
current ontology runtime and 140 source assets, examples, Research SWSS UI files,
and fixture blobs. Documentation and schemas outside those module roots are in
the source distribution. Older ontology identities are explicitly unsupported;
current-version replay remains available. See [SOURCE_IDENTITY.md](SOURCE_IDENTITY.md).

## Check an installed wheel

Create a fresh virtual environment without `--system-site-packages`. Install the
wheel normally with dependencies, without `--editable`, `--no-deps`, or a
`PYTHONPATH` override. Copy
[release_tests/verify_installed.py](release_tests/verify_installed.py) into a fresh
working directory outside the checkout. Using that environment's interpreter:

```sh
python -m pip check
python -I -B -X utf8 ./verify_installed.py --out ./mc-install-check
```

This checks installed import locations and dependencies, current ontology source
hashes, absence of retired runtime copies, explicit old-version refusal, the
native demo, an authored ontology result and fresh-process replay, and Research
SWSS initialization/restoration. No provider calls are made.

The shared budget is **120 seconds**, with **60 seconds per check**. Failures and
timeouts are recorded; independent checks continue while budget remains. Failed
or incomplete runs return nonzero. Every run requires a fresh output directory.
Dependency installation time is separate from the budget. This is the installed
workflow used by CI; its reports record which platform and interpreter ran.

## Verify a clean source export

`verify_package.py` checks an exact payload inventory. A Git checkout contains
`.git/`, and building or installing from it can add build metadata. Those extra
files are intentionally rejected by the archive verifier. Use a clean export of
a committed revision for this check:

```sh
git archive --format=zip --output ../source.zip HEAD
```

Extract `source.zip` into a new directory and run the commands below from that
extracted directory. Keep the virtual environment and outputs outside it. The
exported commit must include its current root `MANIFEST.json`; see
[source identity](SOURCE_IDENTITY.md) for how the repository inventory differs
from preserved candidate provenance. A Python sdist includes additional build
metadata and is checked through the build/installed workflow instead.

PowerShell:

```powershell
python -m venv ../mc-alpha-env
& ../mc-alpha-env/Scripts/python.exe -m pip install -r requirements.txt
& ../mc-alpha-env/Scripts/python.exe -I -B -S -X utf8 verify_package.py --python ../mc-alpha-env/Scripts/python.exe --out ../mc-alpha-check-01
```

macOS/Linux:

```sh
python3 -m venv ../mc-alpha-env
../mc-alpha-env/bin/python -m pip install -r requirements.txt
../mc-alpha-env/bin/python -I -B -S -X utf8 verify_package.py --python ../mc-alpha-env/bin/python --out ../mc-alpha-check-01
```

Choose a fresh output path each time and keep it short on Windows. Installation
requires a trusted package index or a separately prepared local wheelhouse.

## Source verification scope and budgets

| Selection | Included work | Per subprocess limit | Shared total budget |
| --- | --- | --- | --- |
| Default | Integrity, dependency/import/current-source pins, small SWSS capture/restore, one authored snapshot, result oracle and fresh replay | 60 seconds | 120 seconds |
| `--examples` | Default plus nine supplied scenarios and fresh replay | 300 seconds | 600 seconds |
| `--tests` | Default plus native/ontology tests, ontology-specific world tests and Research SWSS Python tests | 300 seconds per suite | 600 seconds |
| `--source-conformance` | Default plus source-fixture diagnostics | 300 seconds | 600 seconds |
| `--full` | All groups above | 300 seconds | 600 seconds |

Combining optional flags still gives one 600-second budget. Each subprocess gets
the smaller of its own limit and the remaining total budget. Cleanup and final
integrity/report writing can add a small, reported finalization overhead. A budget
limits attempted work; it does not promise every selected check will finish.
Repository-capture tests require Git. To override budgets explicitly:

```sh
../mc-alpha-env/bin/python -I -B -S -X utf8 verify_package.py --python ../mc-alpha-env/bin/python --out ../mc-alpha-check-02 --tests --timeout-seconds 30 --total-timeout-seconds 120
```

Both overrides must be positive seconds. Historical r3 results are retained in
[verification/README.md](verification/README.md); they are not results from a new
checkout, platform, or public-repository build.

## Read results and preserve evidence

The output directory contains logs and `report.json`. Source-check states are
`PASS`, `FAIL`, `TIMEOUT`, `ERROR`, and `SKIPPED`. A failed subprocess does not
cancel independent later checks. A timeout ends that subprocess's process tree;
checks not completed within it are not reported as passing.

Failed authoring skips its dependent oracle/replay. Exhausted budgets skip work
with an explicit reason. Unrequested optional groups are normal skips. Only an
actual completed run returns zero and prints `BOUNDED_PACKAGE_CHECKS_PASSED`.
Input/interpreter admission failures prevent package execution. Preserve failed
reports as well as successful ones.

The outer source verifier uses `-I -B -S` and the standard library for initial
payload checks. The selected dependency interpreter then runs with `-I -B -X utf8`.
Do not add `-S` to dependency execution: it disables installed site-packages.
Manifest hashes establish consistency, not publisher authentication. Finite checks
do not establish universal MC-SPEC conformance, full-suite success, or qualification
of legacy model adapters. The [known semantic limitations](KNOWN_LIMITATIONS.md)
remain in effect.
