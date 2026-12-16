# Enterprise Navigator in Release 4

This guide documents the inherited source atlas viewer. The separate Release 4
review HTML shows typed records, placement evidence and pair comparisons.
Generate the source viewer from the compiler installation as described below.

## Release 2 correction

Partial roster means the procedure IDs differ from the catalog, even when
every supplied row has a placement. Filter by that label under Direct placement.
An imported session preview remains unverified.

All platforms counts each identity once. A rule on Windows and a gap on
Linux coexist. The grid and Markdown preserve the gap. Contradictory evidence
in the same scope is marked as a conflict. Sequence links use the scope of
the selected sequence, and an excluded step breaks the line. Open Sources &
guide for the ATT&CK terms.

The Navigator is a saved projection of published mappings and local evidence.
The default is [Enterprise mapping 725baefaebc5](ENTERPRISE.md). Open the
HTML in a modern browser with DecompressionStream support. Use **Direct
placement** or search names, definition titles and IDs. Expand a
parent using **+**, and choose a name. Follow a behavior to its procedure
examples, then open a citation to inspect a warrant and retrieval receipt.
Select **Use MC terms** for P, m and Q. External citation targets require
connectivity. The evidence already in the snapshot works offline.

## Generate and refresh

Install the review wheel in Python 3.12 or later. Each command writes one HTML
file, replacing the destination atomically. Use a dedicated output path outside
the immutable project releases.

```sh
mc-map navigator
mc-map navigator --root mappings --platform Windows --out windows.html
mc-map navigator --atlas local.json --atlas archive/releases --out compare.html
mc-map navigator --root mappings --select T1124=Enterprise --out baseline.html
mc-map navigator --no-examples --coverage site.json --environment Lab --out site.html
mc-map navigator --bundle enterprise-attack-20.1.json --out checked.html
mc-map navigator --demo --out demonstration.html
```

```python
from pathlib import Path
from mc_atlas import render_navigator, write_navigator

# A string for another local application. No workspace or map file links.
html = render_navigator(root=None)
# The file API returns a Path and computes relative links to published maps.
path = write_navigator(Path("views/research.html"), root="mappings",
                       examples=True, atlases=[], evidence=[], select={},
                       platform="", environment="", demo=False, bundle=None)
```

Both functions accept the options shown. Pass a list of paths or dictionaries
for `evidence`, a list of JSON, project, releases or digest paths for `atlases`,
and an optional local relative `gallery` link. For the string API use
`output=Path(...)` to anchor links. Move linked maps together with the file to
preserve relative paths. Copying just the HTML retains the matrix and details.
Sharing it also shares **all embedded evidence and alternate revisions**.

## Source selection

- Default discovery reads the installed corpus and `mappings/<ID>/releases/CURRENT`.
  It never reads drafts. Run `mc-map publish ID` after review, then regenerate.
  Use `--no-examples` to omit the installed base, `--examples-only` to start
  with the three fixtures, or `--corpus DIR` to select an independent resource.
  Python accepts enterprise=False or a resource directory. A missing workspace
  is empty. Every tagged entry has an embedded connected map. Optional
  publication links depend on the original project directory.
- The existing reader verifies publication manifests and file hashes, checks
  `mc-tag-atlas/1` or historical `mc-procedure-atlas/1` structure, and checks
  the catalog pin. A bare JSON file lacks publication authentication. Supplying
  the full bundle additionally reconciles complete procedure rosters, identities,
  revisions and citation edges. A partial exchange can fail that stricter check.
- One projection per direct ID is active. Precedence runs from bundled to
  workspace to explicit inputs in command order. An identical per-entry payload
  shares a key. Alternatives remain selectable under **Sources & guide**.
  Use `--select ID=SOURCE` repeatedly or a Python dictionary. A unique source
  label, release digest prefix or projection digest prefix selects a revision.
  Ambiguity fails generation. A digest directory pins an older release.
- **Preview atlas JSON** adds session-only data. This convenience check covers
  the catalog digest and basic structure. Use the CLI for full checks. Reset
  drops previews and restores initial scope, selections and filters. The guide
  exports Markdown containing the selected maps, current scope and evidence.
  Theme choice persists where storage is available.
- Research includes `ROOT/evidence/*.json` and repeated `--coverage` inputs.
  Demo defaults to the three original maps and replaces supplemental inputs with the synthetic
  provider. It ignores workspace evidence and rejects explicit coverage.
  Neither mode calls a server or a model.

## Reading the lenses

Each tactic header and parent pools all in-scope direct and child entries.
Search, tactic visibility and **Mapped only** change the visible rows. They
preserve the population used by each header. Select a header or **Inspect
scope and source records** to audit identities, sources and the fraction.

| Lens | What is counted |
| --- | --- |
| Maneuver mapping | Entries with a selected map among direct catalog entries. Cells show direct placement state. A parent with no direct examples can have mapped children. Missing means a roster exists without a supplied map. |
| Implementation variants | Descriptions on memberships. Explicit implementation counts and strips appear separately where supplied. |
| Observability | Distinct modeled identities with available telemetry. A negative implementation assessment, explicit gap, or unavailable telemetry for every mapped observable supports a gap. |
| Detection coverage | Distinct modeled identities with an explicitly related rule. The edge band counts identities with a scoped spanning rule. |
| Detection robustness | Identities with a supplied rule assessment of 4 or 5 on the application scale. Dots show the highest supplied assessment. |
| Validation | Identities with a recorded result, including failed tests. Open the grid for outcomes. |
| Maneuver chains | Identities whose maneuver appears in a selected authored sequence. An ordered ribbon and matrix lines show the supplied path. |

Implementation fractions use the union of scoped canonical identities. Unknown
identities remain in the denominator. With no relevant assessments the cell
reads **Unknown**. A partial fraction measures recorded reach only. Unmarked
identities have no implied failure. A rule can be mapped despite unavailable
telemetry. Test flags, outcomes and modeled reach remain independent. A parent
strip summarizes children while its fraction also includes direct records.

## Application input · mc-implementation-evidence/1

The following illustrates the shape of a file. The synthetic marker prevents
accidental use as research. Supply original records and omit that marker for
research. Each array is optional. Files can reference records across files.
A repeated record must match exactly within its kind. Conflicting definitions
and dangling targets fail generation.

```json
{
  "schema": "mc-implementation-evidence/1",
  "synthetic": true,
  "implementations": [
    {"id":"clock-a","name":"Clock API","technique":"T1124","maneuver":"urn:lab:clock","atlas_core":"T1124-clock"},
    {"id":"clock-b","name":"Calendar display","technique":"T1124","maneuver":"urn:lab:clock"}
  ],
  "observables": [
    {"id":"urn:lab:trace","spans":["urn:lab:clock"]},
    {"id":"urn:lab:display","implementations":["clock-b"]}
  ],
  "telemetry": [
    {"id":"feed","observable":"urn:lab:trace","environment":"Lab","status":"available"}
  ],
  "rules": [
    {"id":"rule-a","observables":["urn:lab:trace"],"spans":["urn:lab:clock"],
     "conditions":["Clock read recorded"],"robustness":4,"precision":"Moderate","tested":true}
  ],
  "validations": [
    {"id":"run-a","implementation":"clock-a","rule":"rule-a","result":"pass","environment":"Lab"}
  ]
}
```

Here the rule reaches both modeled variants. Only clock-a has a result. See
T1124 in the demo for a related worked example and T1053.005 for the
prototype's six alternatives with two rule links.

- **Scope** applies independently to each record. Optional `platforms` is a
  list of catalog names. Optional `environment` names one environment. Absent
  restrictions are general. All platforms forms the union after joining each relationship on
  a common platform. Conflicting availability is flagged and excluded from
  the positive tally. A grid diamond requires actual scoped spanning support.
  Select a platform for a narrower claim. Named environments stay separate,
  defaulting to the first sorted name. Entries with only excluded implementations
  or excluded catalog platforms appear outside scope. Published memberships
  retain their original roster and have no invented platform labels.
- **Implementations** require `id` and `technique`. Optional `maneuver` is an
  explicitly shared identity, such as a canonical ontology core IRI. Optional
  `atlas_core` points to a local definition in the active technique. It is a
  display cross-reference. Supplemental facts are independent of mapping
  revisions. Check their applicability when switching revisions. Use
  `equivalent_to` to reference another implementation with the same maneuver
  identity. Aliases collapse within a roll-up. Evidence stays attached to its
  declared record. Repeated names, descriptions and membership edges never
  establish equivalence.
- **Observables and rules** can list specific `implementations` and/or
  `spans` maneuver IDs. A spanning rule must cite an observable spanning that
  same maneuver. Shared observables alone authorize no reach. Conditions are
  descriptive data. Rule `robustness` is an optional integer 1–5 assessment,
  `precision` a label and `tested` a boolean. No rule is executed or graded here.
- **Telemetry** targets an `implementation`, an `observable`, or their
  intersection. Status is `available`, `unavailable` or `unknown`. Explicit
  `gaps` require `id`, `implementation`, `kind` of `rule` or `telemetry`, and
  `basis`. Contradictions remain inspectable. Each validation names one
  related implementation and rule, with a nonempty result.
- **Chains** require an ID and ordered `steps` of at least two maneuver IDs.
  For multiple visible placements a line uses the first visible representative
  or its collapsed parent. The ribbon links all scoped placements. Hidden
  steps break the line. Execution success is outside this projection.
- **Ontology** accepts existing `mc_ontology.grounding` result envelopes in
  `groundings`, keyed by `grounding`. Exact core or observable IRIs connect
  them to records for inspection. Role, grade premises, joint constitution
  and qualifications stay in the original result. Spanning reach still needs
  explicit application edges. No compilation or formal admission takes place.
  Additional record provenance is retained in source details.

## Maintenance and verification

`mc_atlas.navigator.matrix.derive(bundle)` uses the mapping inventory's active
collection and the ordered STIX matrix, phases and subtechnique-of relations.
The shipped `enterprise.json` is its projection. Regenerate and compare it
when updating the pin. `mc_atlas.corpus` caches up to 48 checked snapshots per
process keyed by file metadata. A new CLI process rereads the selected inputs
and writes a full document. It does no acquisition, screening or compilation.
The browser
decompresses exact mapping details on demand and keeps a bounded detail
cache. Markdown export expands all selected evidence and can exceed 100 MB. `inputs.py`
indexes relationships, `engine.js` scopes and aggregates them, and `app.js`
renders the common surface. Add a lens with a label and hit predicate in the
engine. The display still rebuilds scoped roll-ups in memory on filter changes.

From an installed environment run the mapping tests and optional Playwright
browser test. Node enables the engine unit test. The last browser argument
is an optional compatible atlas file for preview testing.

```sh
python -m unittest discover -s release_tests/mapping/tests -v
mc-map navigator --out enterprise.html
node release_tests/mapping/check_enterprise.cjs enterprise.html
mc-map navigator --examples-only --out research.html
mc-map navigator --demo --out demo.html
mc-map export T1124 --out preview.json
node release_tests/mapping/check_navigator.cjs research.html demo.html preview.json
```

### Sources

- [MITRE ATT&CK Enterprise v20.1](https://github.com/mitre-attack/attack-stix-data/tree/f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7/enterprise-attack), copyright 2015–2026 The MITRE Corporation. MITRE ATT&CK and ATT&CK are registered trademarks of The MITRE Corporation.
- Center for Threat-Informed Defense, Detection Coverage Calculator and Antonia Feffer, [Beyond the Heatmap](https://ctid.mitre.org/blog/2026/09/10/summiting-the-pyramid-2026/), September 10, 2026.
- Supplied Implementation-Level Navigator package 0.1.0, December 14, 2026, the background whiteboard 0.15.0 and its cited MC-SPEC 0.4.19 draft. Published maps retain their own baseline metadata.
