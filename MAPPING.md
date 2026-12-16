# Maneuver mapping in 0.1.3a4

Use the connected maps to see which procedures share a maneuver, then follow a
membership to its implementation variant, rationale and evidence. Each tag
expresses one reviewed interpretation. A connecting line joins copies of the
same procedure. It makes no claim about execution order or success.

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

## First map in under a minute

Use Python 3.12 or newer in a fresh environment. From the directory containing
the review wheel, run the following once.

```sh
python -m pip install ./maneuver_calculus-0.1.3a4-py3-none-any.whl
python -m pip check
mc-map examples
mc-map open T1614.001
```

Use `--no-browser` to print the map path only. The examples work offline once
installed. Select a maneuver heading for P, m and Q. Search for a procedure,
press Enter, then choose **Inspect evidence**. **Reset** clears the focus.

| Enterprise ATT&CK 20.1 | Procedures | Maneuvers | Tags | Citation edges | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| T1614.001 · System Language Discovery | 42 | 5 | 66 | 49 | 1 |
| T1124 · System Time Discovery | 104 | 9 | 150 | 119 | 2 |
| T1082 · System Information Discovery | 437 | 12 | 552 | 616 | 3 |
| **Total** | **583** | **26** | **768** | **784** | **6** |

These reviewed examples preserve the December 10, 2026 evidence decisions.
The automatic maps were released December 14. Hand-illustrated examples and
linked source packets are available separately in the review package.

## Work with a copy

```sh
mc-map example T1614.001
mc-map status T1614.001
mc-map preview T1614.001
mc-map verify T1614.001
mc-map export T1614.001 --format json --out language.json
mc-map export T1614.001 --format review --out decisions.json
```

`example` copies a bundled project into a new `mappings/<ID>/` folder.
`preview` renders the editable review. `export` selects the last publication
for `json`, `map`, `html` (full atlas) and `markdown`. Only `review` exports the
working decisions. All exports require a fresh filename. To replace the draft
with a saved review for the same roster, use
`mc-map import-review T1614.001 decisions.json`. Review validation runs before
the replacement. Previous publications stay intact.

## Create a project

Download the [pinned Enterprise catalog](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7/enterprise-attack/enterprise-attack-20.1.json)
to `.atlas-catalog/enterprise-attack-20.1.json` in your working directory, or
pass `--bundle PATH` on each step that uses it. The loader checks SHA-256
`539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5`.
T1614 has 28 direct relationships. Its subtechnique T1614.001 has a separate roster.

```sh
mc-map init T1614
# Read mappings/T1614/catalog.json and edit screen_terms in review.json.
mc-map screen T1614
# Review the candidates and edit review.json. Repeat as needed.
mc-map status T1614
mc-map preview T1614
# After all decisions and candidate reviews are complete
mc-map publish T1614
mc-map verify T1614 --bundle .atlas-catalog/enterprise-attack-20.1.json
```

- **Inputs.** Use a writable working directory. `--root DIR` selects the parent
  of per-technique projects. `--cache DIR` selects the shared evidence store
  for screen and publish (default `.atlas-work`). Keep these paths consistent.
  Initialization, screening and publication require the full pinned catalog.
  Draft inspection uses the saved roster unless you pass a bundle.
- **Screen.** This is the network step. It uses curl for uncached public
  bibliography URLs and optionally Poppler's `pdftotext` for native PDF text.
  Specify its path with `--pdftotext PATH`. For replay use `--offline` with a
  complete receipt and edition store. Unavailable reports retain their disposition.
  Matching ranks passages for review. It assigns no tags.
- **Review.** Inspect `.work/<ID>.candidates.jsonl` and `review-queue.json` in
  the project. Define maneuvers and mark each procedure placed or unresolved.
  Review every candidate-bearing citation. See the [decision and evidence
  fields](semantic_core/mc_atlas/data/TAGGING.md) for worked JSON syntax.
  Rerun screen if terms or targeted rereads change. A null `awaiting_review`
  count means no current screen is available.
- **Publish.** The CLI prints the local map path. Each release contains
  `map.html`, `atlas.html`, `atlas.md`, `atlas.json` and `manifest.json` under
  `releases/<digest>/`. `CURRENT` selects the published snapshot. The project
  also receives `<ID>-map.zip` with that release and its review. Raw reports
  and the upstream catalog stay outside the ZIP.
- **Verify or restore.** `mc-map verify PATH` accepts a digest directory or
  a directory containing `CURRENT`. Verification checks hashes, scope, counts,
  memberships and evidence links. Add `--bundle` to reconcile against the
  catalog. `mc-map init T1614.001 --from-atlas language.json --root trial`
  restores decisions for a new project. A release directory adds manifest
  verification. For exact editable fields, use the review export. Atlas import
  can make shorthand defaults explicit. Rebuilding a source screen requires
  its original receipts and publisher bytes, which the examples omit.

## Python API

```python
from mc_atlas import MappingProject, read_atlas

project = MappingProject("T1124", workspace="trial")
project.copy_example()  # once, into a fresh directory
summary = project.status()
draft = project.review()
print(project.maneuvers()[0]["P"])
print(project.procedures()[0]["tags"])
# Modify draft here. Validation precedes the atomic save.
project.save_review(draft)
project.preview()

release = project.atlas()
group, = release["techniques"]
row = next(p for p in group["procedures"] if p["memberships"])
tag = row["memberships"][0]
maneuver = next(c for c in group["cores"] if c["id"] == tag["core"])
print(maneuver["P"], maneuver["m"], maneuver["Q"])
print(tag["variant"], tag["basis"], tag["rationale"])
print(row["citations"], tag["warrants"])

project.render("time-map.html")
saved = project.export("time.json")
assert read_atlas(saved) == release
assert project.verify()["release_id"] == project.release().name
```

`MappingProject(technique, workspace="mappings", bundle=None, cache=".atlas-work")`
also provides `initialize(from_atlas=...)`, `catalog()`, `screen(offline=True)`,
`candidates()`, `import_review(path)` and `publish()`. `screen()` defaults to online.
`publish()` returns the local release directory. The original
`python -m mc_atlas tag ...` and `python -m mc_corpus` entry points remain available.

Use `read_atlas(path, bundle=None)` as the integration boundary. It returns the
checked `mc-tag-atlas/1` or historical `mc-procedure-atlas/1` object. A bare
JSON file gets structural checks only unless a bundle is supplied. A directory
also gets manifest verification. Preserve procedure IDs, revisions, claim
locators, alternatives and source limits when adapting a record. Textual
P/m/Q definitions are proposals. [Formal ontology admission](AUTHORING.md)
requires separately authored inputs and checks.

## Reproduce the checks

Use the [installed and source checks](SETUP.md). The replay compares the three
snapshots and their portable packets with the original combined atlas, allowing
only the documented status, name and warrant-order normalization. With Node,
Playwright and Chromium available, the optional browser check runs offline.

```sh
TAG_MAPS_ROOT=semantic_core/mc_atlas/data/examples node release_tests/mapping/check_rosters.cjs
```

Set `ATLAS_PLAYWRIGHT` and `ATLAS_CHROMIUM` if the module or browser is outside
the default location. These tools are unnecessary for opening a map.
