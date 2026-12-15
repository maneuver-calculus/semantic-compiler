# Release 3 integration points

Release 2 resolves one checked mc-tag-atlas/1 per exact ATT&CK entry. Use
mc_atlas.MappingCorpus across consumers. The installed resource carries
Enterprise 20.1 release
`725baefaebc57f5d25e11d7d13666c4236d1cb8fd8dec6ee8c92c460fe6c861f`.
Its reconstructed mc-scope/1 SHA-256 is
`366d727b35520fabd739028f476ad3265ea180bae9209e76039fab7de9368db9`.

| Reference | Release 2 fields |
|---|---|
| Catalog | Bundle digest, exact technique ID, STIX ID and revision in techniques() |
| Mapping | versions[tid][key], origin corpus and individual publication digests, review digest when present |
| Local definition | Mapping digest, exact technique ID and cores[].id |
| Procedure | Relationship ID and revision |
| Membership | Local definition plus the relationship reference |
| Evidence | Citation ID, warrant ID, resolved fetch key and edition, parser, locator, offsets and block digest |
| Local revision | CURRENT selects a digest directory. derived_from records the source selection. |

The map key hashes compact, ordered UTF-8 JSON. Store the exact origin and key
alongside any downstream result. references(tid) yields membership joins.
Use atlas(tid) for unplaced rows, standalone evidence and full retained fields.
A bare file has no asserted corpus revision unless separately documented.

A subsequent application can join many qualified local definitions to a
canonical identity in a versioned crosswalk. Keep each P/m/Q text, boundary,
unknown, rationale and original evidence intact. No matching by label, shared
procedure or shared tactic is performed. Compiler enablement and typed
conditions remain future inputs. Authored chains and implementation evidence
use the existing separate application contract.

Implementation entry points are mc_atlas/corpus.py for selection,
revision.py for frozen revisions, checks.py for evidence integrity and
navigator/engine.js for scoped projections. The installed Enterprise data
is independent of the compiler and ontology versions. Reuse the corpus
reader directly outside the browser.
