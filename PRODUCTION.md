# Verify Release 4 mapping production

The distribution version is `0.1.3a4`. The mapping identifier is `r4-20261215-2`. Use a new directory and CPython 3.12.16. Verify the release checksums first. Work offline and keep protected inputs separate. Historical reconstruction requires separately authorized materials.

## Start with the synthetic review

From release_tests/mapping in the tagged source checkout run these commands with the matching installed wheel. No publisher reports or source credentials are needed.

```sh
umask 077
mc-map production prepare fixture/intake.json run/packet --source-root fixture/sources
cmp run/packet/packet.json fixture/screened-example.json
```

Inspect the two candidate edges. Aster's report attributes a returned reading to the requester. Birch's report leaves a request unanswered. Compare the reviewed decisions in `fixture/review.json` with the claims, offsets and limitations. The two historical stages used agent judgments. This synthetic case has its own independent agent review. No human adjudication is implied.

```sh
mc-map production replay fixture/approved.json run/generated --source-root fixture/sources
mc-map production verify fixture/check.json run/proof --source-root fixture/sources
```

Each stage needs a new output directory. Replay and verification expect their preceding sibling under the names shown. The fixture always ends at `verified-fixture`. Its synthetic catalog, identifiers and review date are isolated from other calls. The approved workflow regenerates the pending roster with `MappingProject.initialize`, imports a checked copy of each local edition into the temporary cache by content digest and screens offline. The HTML extractor is `atlas-html-blocks/1`. The saved delimited group tables select a warrant on the first procedure, record an issue on the second and explain the unused candidate. The code expands these tables, compares the exact reviewed JSON, imports the review and checks the local project export. Neither review nor an updated library is inferred from matching words.

## Rebuild the approved campaign

Use the authorized Enterprise 20.1 agent-review packet and separate campaign directory. Set `SRC` to the restored source root and run in a new private workspace.

```sh
python -IB "$SRC/scripts/build_enterprise.py" "$PACKET" restored --campaign "$AUTHORIZED_ROOT"
python -IB -c 'from pathlib import Path; from importlib.resources import files; a=files("mc_atlas")/"data"; assert all((a/n).read_bytes()==Path("restored",n).read_bytes() for n in ("enterprise.zip","enterprise-manifest.json"))'
```

The data-only restoration checks all packet members, reconstructs the original atlas in memory and verifies the publication digest. With `--campaign` it also rebuilds the active roster from the pinned bundle and checks the 619 original catalog and review pairs under `mappings/<ID>` against the exact partition. `scripts/campaign-lock.json` records the retained set and historical code digests. Empty scopes stay visible. The builder checks every map before promoting the two corpus files. No script from the input packet is run.

For authorized source-backed work in a new project, use `MappingProject` with a separate cache copy and the pinned bundle. The cache uses `receipts/<sha256-url>.json`, `objects/<sha256-edition>` and `parsed/<sha256-edition>.json.gz`. Check exact editions before screening. Keep existing parsed bytes for historical reconstruction. Native PDF screening uses `atlas-pdf-native/1` and requires the separate local text extractor for uncached PDF parsing. Never overwrite the historical cache. Terms select up to four matching blocks, with named rereads separate. Inspect missed or inaccessible citations explicitly. The agent may use `mc_atlas.campaign.brief(project)` and must read the necessary full context before authoring. The adapter preserves campaign group syntax including report-only tags prefixed by + and explicit claim selectors. Counts and references have meaning only in the frozen ordered roster. Validate and import a data file, never execute a decision script.

Continue with [P3 through P7](PRODUCTION_FROZEN.md) for the exact reviewed delta from 0.1.2a4, authorized evidence checks and full native checks. [Report review](REPORTS.md) uses an independent edition and decision set. The protected historical judgments are never passed to a fresh agent. Input access grants no redistribution rights.

### Independently recreate the review packet

For an authorized rebuild from the earlier completed campaign, request the original
`MC-Enterprise-v20.1-619-maps-2fe694498dda.zip` (SHA-256
`216ffd1d5a0f9344347f92728875efedae40703a30e0700600fec0b9f11308c8`)
and its `campaign/agent-review` folder containing the original README components
`Agent-Review.md` and `common.md` and inert `restore.py` resource.
Keep the resulting packet in the controlled workspace.

```sh
python -IB "$SRC/scripts/rebuild_review_packet.py" "$AUTHORIZED_ROOT" agent-packet.zip
cmp agent-packet.zip "$PACKET"
```

The partition port checks the original archive, keeps the original row order and source
deduplication, and reproduces all 630 members with the original compression settings.
The restoration above reads the data directly. It does not execute the packet's script.
See `mc_atlas/data/reports/CAMPAIGN.md` for the agent authoring exercise. The two
campaign routes meet at validated, evidence-bound decisions. A fresh agent submission
remains separate from the recorded approvals in the fixture and frozen manifests.
