# Independent authoring

Use the [consumer-supplied ontology environment](DEPENDENCIES.md). Check it first with `python -m mc_ontology`.

Author ordinary instance Turtle using the vocabulary in the supplied source assets.
Optional JSON inputs use `mc-ontology-inputs/1`; optional requests use the ontology
API request schema. Inputs express declared premises and data, while the compiler
produces its supported derived results. Consult the existing
[ontology API and producers](semantic_core/mc_ontology/README.md) and
[nine serialized examples](docs/ontology/2026-10-12/examples/manifest.json).
Examples are starting points, not an allowlist of permissible cases.

After installing `maneuver-calculus`, save your own input files in your project
and run from any working directory:

```sh
python -I -B -X utf8 -m author_case --source ./my-case.ttl --inputs ./my-inputs.json --context urn:my-project:context --at 10 --advance-to 11 --out ./my-case-run-01
python -I -B -X utf8 -m author_case --replay ./my-case-run-01
```

No clone or `PYTHONPATH` setting is needed. The installed runner is the existing
`author_case.py`; the module invocation selects it from the Python environment.
The compiler APIs and CLI arguments are unchanged.

For the full source release, save your files outside the immutable package and
run from its directory as before:

```powershell
& ../mc-alpha-env/Scripts/python.exe -I -B -X utf8 author_case.py --source ../my-case.ttl --inputs ../my-inputs.json --context urn:my-project:context --at 10 --advance-to 11 --out ../my-case-run-01
& ../mc-alpha-env/Scripts/python.exe -I -B -X utf8 author_case.py --replay ../my-case-run-01
```

Omit `--inputs` or `--advance-to` when unneeded. `--requests` accepts a separate JSON
request file. Every new run requires a fresh output directory. The script admits
your source through `WorldSession.admit_ontology`, saves query and incident projection
results, optionally advances time, and replays saved snapshots in a new process.
The supplied required-yields Turtle is a small initial source you can copy and edit:
[required-yields.ttl](semantic_core/mc_ontology/examples/required-yields.ttl).
After pip installation, find that same unchanged file through
`importlib.resources.files("mc_ontology").joinpath("examples", "required-yields.ttl")`.
The resource API also exposes the ontology `README.md` and the complete `sources`
directory. `importlib.resources.files("mc_world").joinpath("PIPELINE_API.md")`
locates the installed world API documentation.

For application integration, use `WorldSession.admit_ontology`, `query_ontology`,
`project_ontology` and `advance`; native users can use [Compiler and History](semantic_core/API.md).
Receipts and claimed provenance are not external authenticity guarantees. Preserve
source identity and distinguish assertions from established assessments in authored data.

Research SWSS has its own [README](semantic_core/research_swss/README.md) and CLI.
After pip installation:

```sh
python -I -B -X utf8 -m research_swss --world ./mc-research init
python -I -B -X utf8 -m research_swss --help
```

For local CLI use with the full source release explicitly selected:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONUTF8 = '1'
& ../mc-alpha-env/Scripts/python.exe -P -B -X utf8 -m research_swss --help
```

Its bundled cross-repository research corpus contains invented repositories and
synthetic source files; the separate curator fixture contains public-literature
records. Research records and
ontology instance graphs remain separate paths. No provider integration is configured
or invoked by package verification; the local capture and replay paths need none.
