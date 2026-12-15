# Whole-technique maneuver tagging

Use one project per technique or subtechnique. Each independent tag links a procedure to a local maneuver and records why. The connected map draws all overlaps directly from those links. There is no combination inventory, inferred sequence or global maneuver taxonomy.

## Workflow

Run from a writable directory with maneuver-calculus 0.1.0a3 and Python 3.12 or later. The example is T1614, System Location Discovery. Its 28 direct relationships in Enterprise ATT&CK 20.1 exclude the subtechnique T1614.001. Use another exact active ID to change scope. The SHA-256 pinned catalog lives at `.atlas-catalog/enterprise-attack-20.1.json`. An alternate copy can be supplied using `--bundle PATH` at each stage. The upstream URL and hash are in `mc_corpus/catalog.py`. All work goes under `mappings/<ID>/` by default. Use `--root DIRECTORY` consistently for a separate experiment.

1. Run `mc-map init T1614` once. This creates the pinned catalog roster, an editable review.json, and preview.html. Existing decisions cannot be overwritten by init. For an existing project resume with status.
2. Read catalog.json. Discover maneuver boundaries across the whole roster. Edit screen_terms in review.json to include relevant literal phrases and synonyms from the catalog. The initial technique title is only a seed. Empty terms on the three earlier techniques select their original topic screens.
3. Run `mc-map screen T1614`. This uses cached public reports where available, retrieves uncached bibliography URLs and checks document identity. It requires curl for public retrieval. Supply `--pdftotext PATH` when Poppler is outside PATH. Use `--offline` only with a complete receipt store. Unavailable sources retain their disposition.
4. Define maneuvers and review every relationship. Edit only review.json. Run `mc-map preview T1614` as decisions evolve. This refreshes the diagram without changing the published release. Use `mc-map status T1614` for counts and the outstanding review-queue.json. Run screen again if terms, targeted rereads or the screening code change.
5. Run `mc-map publish T1614`. Open the printed map.html. The same immutable release contains atlas.html, atlas.md, atlas.json and a manifest. The portable T1614-map.zip contains the release and authored review. Verify with `mc-map verify mappings/T1614/releases --bundle .atlas-catalog/enterprise-attack-20.1.json`.

## Decision rules

Read the exact procedure, its subject and its citations. Compare required context P, abstract mechanism m and result Q. Group materially equivalent transformations, and retain implementation differences as variants. Document inclusion and exclusion in boundary. Split materially different transformations. Avoid guessing prerequisites, occurrence or success. An open choice between mutually exclusive interpretations belongs in alternatives. Only independently justified memberships receive tags. A case may stay unresolved after full review.

Each maneuver needs a stable ID local to the technique. Prefix new IDs with the technique and a hyphen. Keep the maneuver vocabulary independent across techniques. The examples below illustrate syntax only.

```json
{"id":"T1614-example","name":"Short descriptive label","P":"Required context","m":"Abstract mechanism","Q":"Resulting state","boundary":"What belongs here and what distinguishes nearby maneuvers","unknowns":["Condition left open"]}
```

In each generated procedure preserve id, revision and subject. Set status to pending during review, placed with one or more tags, or unresolved with zero tags and a specific explanation in open. Record alternative interpretations as strings in alternatives. An open qualification is also allowed on a placed row. Publication rejects pending cases.

A tag may be as simple as

```json
{"id":"T1614-example","variant":"Implementation category","rationale":"Specific basis for this placement"}
```

Catalog support defaults to true. Add warrants as a list of candidate IDs for report support. Set catalog to false for a report-only tag. A warrant must belong to a claim recorded on the same relationship. One passage may inform several tags. Record exactly what each tag draws from it in that tag's rationale. Preserve a joint passage's element list at claim scope without assuming every element supports every target.

```json
{"id":"T1614-example","variant":"Implementation category","rationale":"What this source establishes for this maneuver","catalog":false,"warrants":["candidate-id"]}
```

## Evidence review

Review-queue.json holds candidate-bearing citation edges without a disposition. Consult `.work/<ID>.candidates.jsonl` for the complete screen, including unreachable and rejected documents. Review context and attribution. Each candidate has a w identifier tied to the original citation, edition, parser, locator and range. Record retained findings in the procedure's claims list. A claim may corroborate intent without supporting a particular placement. Valid support values are partial and supported. The only allowed element names are P, m and Q.

```json
{"w":"candidate-id","claim":"Scoped report finding in your own words","support":"partial","elements":["m"],"limit":"Remaining unknowns and attribution limits"}
```

If no passage warrants a claim, add a specific item to the procedure's notes list. Use kind challenge for attribution or scope challenges and note for insufficient evidence. Preserve document failures as failures. Do not create evidence for an unavailable report.

```json
{"citation_id":"exact edge ID","kind":"note","reason":"Why the selected passage is insufficient"}
```

The screen ranks up to four native-text blocks per matched edge. It cannot measure full-report recall. Inspect relevant neighboring blocks and follow up ambiguous cases. To target an additional block, add a top-level rereads array of objects with citation_id, edition, locator and reason and rerun screen. Existing imported cases retain their own recorded alternate editions. An empty review queue alone cannot establish complete source coverage.

## Reproduction

Run `mc-map examples` to list the three reviewed projects. Copy one with
`mc-map example T1124`. To restore a portable review, initialize a new
project from the pinned catalog, then use `mc-map import-review T1124 review.json`
with the saved review file. This replaces the local draft after validation.
A source replay needs the original receipts, publisher bytes and parser.
New retrievals can change editions and invalidate warrants. The original
response store is excluded from published packages.

The shared store defaults to `.atlas-work`. Select another directory with
`--cache PATH` on both screen and publish. The full catalog is available from
the [pinned Enterprise source](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7/enterprise-attack/enterprise-attack-20.1.json).
The loader enforces SHA-256
`539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5`.
When using a different working directory, specify the same paths explicitly.
