# Enterprise mapping · Release 2

## Reading the roster

A selected map is `partial` when its relationship IDs differ from the catalog.
A complete roster with unplaced procedures is `unresolved`. Only a full roster
with every row placed is `complete`. The Python and JSON listings expose
`roster_complete` separately from the unplaced count, with null for entries
without a selected map. Offline editing permits partial work. A pinned bundle
comparison requires the exact roster. Membership evidence includes the parser
used in each passage ID. Validation checks internal identity and totals.
Confirming the publisher text requires the original edition.

Keep the ATT&CK terms in NOTICE with redistributed raw data and frozen maps.

Install the 0.1.0a3 wheel in a fresh Python 3.12+ environment. The independently
versioned research corpus ships inside the distribution. No post-install
reconstruction, database or server is required.

| Published scope | Count |
|---|---:|
| Active Enterprise ATT&CK 20.1 entries | 706 |
| Exact entries with maps | 619 |
| Completed procedure placements across the entire direct roster | 433 entries |
| At least one unresolved procedure | 186 entries |
| No direct procedure examples | 87 entries |
| Unique procedure relationships | 17,636 |
| Placed / unresolved | 16,988 / 648 |
| Proposed local maneuver definitions | 2,345 |
| Memberships | 24,506 |
| Citation references | 24,145 |
| Passage warrants | 13,939 |

## CLI quickstart

```sh
mc-map list
mc-map list --json
mc-map search "clock"
mc-map open T1614
mc-map export T1614 --out location.json
mc-map navigator --out enterprise.html
mc-map verify-corpus
```

Search returns JSON lines with an exact entry, projection digest, record
kind and ID. Open renders one connected map in the local .atlas-work directory
or uses a published map. Add --no-browser to print the path. Export accepts
json, map, html and markdown, with review reserved for project drafts.

## Python quickstart

```python
from mc_atlas import MappingCorpus, MappingProject, write_navigator

library = MappingCorpus()
print(library.revision)
entries = list(library.techniques())
atlas = library.atlas("T1614")
group, = atlas["techniques"]
for definition in group["cores"]:
    print(*(definition[k] for k in ("id", "P", "m", "Q", "boundary")))
for procedure in group["procedures"]:
    if not procedure["memberships"]:
        print(procedure["id"], procedure["catalog_open"])
    for tag in procedure["memberships"]:
        print(tag["core"], tag["variant"], tag["rationale"], tag["warrants"])
print(next(library.search("clock")))
for ref in library.references("T1614"):
    print(ref["relationship"], ref["definition"], ref["evidence"])
library.export("T1614", "location-map.html", format="map")
```

The returned dictionaries preserve mc-tag-atlas/1 field names. A citation
belongs to one procedure and carries its warrants. Resolve each membership
warrant by its w value within that procedure. A warrant's alternate_fetch
takes precedence over the citation fetch for its source receipt. The
references iterator does that join. A contextual warrant with no assigned
definition stays on the citation. Unresolved procedures stay in the roster.
A technique with no map has state empty or missing and atlas raises KeyError.

## Publish a local revision offline

Use a fresh workspace. The commands and Python example below are alternative
ways to perform the same operation.

```sh
mc-map init T1614 --installed --root studies
mc-map preview T1614 --root studies
# Edit studies/T1614/review.json locally before publishing.
mc-map publish T1614 --root studies
mc-map verify T1614 --root studies
mc-map navigator --root studies --out revised.html
mc-map navigator --root studies --select T1614=Enterprise --out baseline.html
```

```python
project = MappingProject("T1614", "research")
project.initialize(installed=True)
review = project.review()
review["maneuvers"][0]["name"] += " (local review)"
project.save_review(review)
project.preview()
publication = project.publish()
selected = MappingCorpus("research")
print(selected.resolve("T1614"), publication.name)
original = selected.atlas("T1614", "Enterprise")
write_navigator("updated.html", root="research")
```

The installed initializer freezes the source snapshot, its digest and the
published roster. It supports edits to local definitions, placements,
descriptive variants, rationales, alternatives, unresolved notes and links
to existing warrants on the same procedure. Evidence, receipt, reread and
screening inputs stay fixed. Publication checks the base, rederives membership
indices and affected counts, verifies the content-addressed release and
advances CURRENT after packet verification. Use a separate source-backed
project for new document acquisition or new claims. That workflow still
requires the pinned STIX bundle and source material.

## Resolution and reproducibility

- MappingCorpus() reads the installed base. Pass a workspace explicitly in
  Python. Commands and Navigator default to mappings. Only published CURRENT
  revisions override that base. Reopen the library after publication.
- Use atlases=[...] or repeat --atlas for bare exchanges, project folders,
  CURRENT roots or explicit digest directories. The last explicit input has
  precedence. Supply select={"T1614":"Enterprise"} or --select T1614=PREFIX
  to choose one unique source label, corpus, release or map digest. The
  versions dictionary exposes origins per exact entry. Ambiguity fails.
  Use MappingProject.initialize(corpus=selected) to edit a specific selection.
- For a separately installed resource, keep enterprise-manifest.json and
  enterprise.zip together. Pass the directory as enterprise=Path(...) or
  --corpus DIR. MappingCorpus(enterprise=False) omits the base. The original
  three examples remain accessible via examples(), example_map() and
  mc-map example. The default library uses one copy of their data.
- Each compact JSON member is read on demand. items() streams selected maps.
  Search scans the selected maps locally. verify() rechecks the whole base
  including the original scope hash, independent of workspace revisions.
  Supply --bundle PATH to verify-corpus for full STIX roster comparison.
  Integrity checks do not authenticate a publisher.
- For a reproducible source rebuild, use the original supplied partition
  and scripts/build_enterprise.py PACKET OUTPUT with semantic_core on
  PYTHONPATH. The packer checks every input checksum and the original release
  identity. It reconstructs mc-scope/1 in its published field order and
  writes only scope metadata and checked maps. Compression bytes can depend
  on the compression library. The manifest records both publication and
  local archive identities.

The research preserves reported findings, passage references and retrieval
metadata. Verbatim source bodies and publisher documents are absent. Of the
17,636 relationships, 10,292 have a passage-linked membership. The remaining
evidence and qualifications are inspectable. Recurrence of a description
does not establish a canonical implementation, effectiveness or execution
order. See [Navigator](NAVIGATOR.md) and [Release 3 handoff](RELEASE_3_HANDOFF.md).
