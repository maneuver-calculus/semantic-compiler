# Reproduce the reviewed Enterprise 20.1 mapping

**Research Alpha Release 4 · 15 December 2026.** The producer regenerates revision
`r4-20261215-2` from the earlier `r4-20261215-1` ledger, the approved Enterprise
source selection, controlled source editions and 16 saved decision files. The
first two stages cover the earlier creation of the atlas. The final five stages
apply and check the reviewed revision. A new report never enters this pipeline.

## Access and restoration

Use the matching wheel and restored source, with Python 3.12 and no network.
A separate authorized research kit, excluded from the distribution, supplies the three manifests in `frozen/` and the full stored
receipt. Each manifest is independently pinned in `mc_atlas.production_frozen`.
Obtain these **read-only** inputs from the authorized campaign custodian.

* `PRIOR` points to the 16-file `mapping` directory extracted from
  `MC-Release-4-0.1.2a4.zip` with SHA-256
  `f16e87952cbed69011218ddeaa6ec4665d893660455da508021b95f8930fe29b`.
* `REVIEWS` points to the controlled decision release for `r4-20261215-2`.
  The exact six controls, three final judgments and seven supplement batches
  are listed as `review-*` inputs in `approved.json`. The custodian can supply
  just those JSONL files. No historical script, model, prompt or private driver
  archive is required. Missing approvals cannot be reconstructed from the final atlas.
* `AUTHORIZED_ROOT` contains `.atlas-catalog/enterprise-attack-20.1.json`,
  `mappings/<technique>/catalog.json` for the 619 populated techniques and
  `.atlas-work/{objects,parsed,receipts}` for the 547 reviewed editions. Preserve
  original compressed bytes. The catalog roster digest covers the sorted
  technique-to-file-hash map and the edition store digest covers the sorted
  relative-path-to-file-hash map under `.atlas-work`. Both use compact UTF-8
  JSON. The audit verifies exact edition bytes, receipt, citation, parser,
  block, offsets and supplementary text anchors separately.
* For upstream restoration, obtain the checked Enterprise agent-review packet
  `MC-Enterprise-v20.1-Agent-Review-725baefaebc5.zip` with SHA-256
  `ce103cc615768167f2373806ecfe03bfad6220859307f7debade7ed5c2db1a5f`.
  Run `python -IB "$SRC/scripts/build_enterprise.py" "$PACKET" restored`
  outside the source tree, in the installed environment. Compare
  `restored/enterprise.zip` and `restored/enterprise-manifest.json` with the
  installed `mc_atlas/data` files. Their hashes are pinned in the tool list.

Set `KIT`, `SRC` and the three controlled directory variables to absolute
physical paths. Work in a new private directory on a volume authorized for
source material. Keep the queues, prior ledger, review files and all generated
work inside this directory. No symlinks. Do not add the workspace to a ZIP.

```sh
set -eu
umask 077
python -IB "$SRC/scripts/r4_frozen_inputs.py" "$KIT/frozen" \
  "$PRIOR" "$REVIEWS" "$KIT/evidence/native.json.gz" frozen
mc-map production prepare frozen/intake.json run/packet --source-root "$AUTHORIZED_ROOT" > prepare.json
mc-map production replay frozen/approved.json run/generated --source-root "$AUTHORIZED_ROOT" > replay.json
mc-map production verify frozen/check.json run/proof --source-root "$AUTHORIZED_ROOT" > verify.json
python -IB "$SRC/release_tests/mapping/test_frozen_producer.py" \
  frozen run/generated "$AUTHORIZED_ROOT" > negative-checks.json
```

The Python entry point is `mc_atlas.production.run(stage, manifest, out, source_root=...)`.
A frozen prepare independently exposes the ten queues and controls plus the
catalog. Replay recreates those exact files before applying saved decisions.
The sibling directory `generated` is mandatory for verify. Stage outputs are
published locally by one directory rename only after all checks pass. A
mismatch leaves the installed mapping and prior successful output unchanged.
Restore the complete earlier wheel, manifests and associated authorized inputs
in a separate environment to revisit earlier results. Never edit a pin to
accept changed bytes.

## Stage and source inventory

| Stage | Historical implementation | Delivered implementation and evidence |
|---|---|---|
| P1 | Campaign CORPUS.md, TAGGING.md, brief.py, agent-review build and restore | scripts/rebuild_review_packet.py partition, MappingProject.initialize, screen with offline=True, candidates, campaign.brief, checks.passage_id. Synthetic intake exercises the project interface. The pinned campaign packet supplies prior work. |
| P2 | campaign/author.py Project and group, recorded batch decisions, validate.py | campaign.Project and group, tagging.validate, import_review, project verification and export, scripts/build_enterprise.py restore. The 49 retained Discovery maps cover 3,426 rows and the 570 later maps cover 14,210. |
| P3 | inputs.py, extract_controls.py | production_frozen_queues._assignment, queues, catalog_for and extract_controls. One census feeds both passes. Keep the original row order, branch priority, exclusions and text truncation. |
| P4 | model_update.py, scope_links.py | production_frozen_delta.update_model and scope_links including read_cases, decorate and transform. Preserve all model edits, review-specific exceptions, dispute branches, per-target support, prior hashes, restrictions, fields and coordinates. |
| P5 | stage.py, adjust.py | production_frozen_runner._generate and _summary, typed_build.generate, typed_conditions and typed_evidence. Compare the independently compiled input to the generated overlay and the staged pin to its expected digest. No source patching. |
| P6 | prebuild.sh, native_checks.sh | production_frozen_runner._verify uses byte-identical copies of release_tests/compare_review_revision.py and verify_review_sources.py, then Reader.native. Fresh compilation, the independent native audit and scope checks run separately below. |
| P7 | build_all.sh, runner.sh, kitprep.py, finish_pack.py, archive.py, portable_proof.py, package_smoke.py, restore_source.py | Local wheel and source build, scripts/installed_profile.py, r4_snapshot.py, r4_portable.py, Reader.export and the kit restore procedure. Consult the kit run log for actual execution and limitations. |

The recovered functions take explicit paths and use scoped in-memory state.
The port closes streams, checks invariants outside assertions, sorts
supplements, and emits fixed UTF-8 line endings. The distributed producer uses no original private drivers or live campaign scripts. The independent oracle
`replay.sha256` has digest
`60a37d19484ea35285f1234bf676b241833cc91dee1b56e6cfdcf1af24f965b6`.
Its first 47 entries correspond to replay outputs and the last two to
`comparison.json` and `anchors.json` under proof. Verify also emits the
stored receipt summary. Expected digests are comparisons only. The source
distribution's `release_tests/mapping/selection-lock.json` records the original
driver, review and predecessor digests. The manifest tool entries record
the installed producer and corpus hashes.

## Historical origin hashes

~~~text
514478379f301cf56ee3b8da97bbce34f05bfc00734afb1568f5c14eb181a1a9  extract_controls.py
4d650439b9d227a74d55eb1ab3e5d94c6c9e32e859f1fa6e7b696586bab695f3  history/adjust.py
297e55019c560de46f2fc26f5c30f0698ac49a0999559d1768daf2cb0bd76afe  history/campaign/agent-review/build.py
3421f62c5e292b4f5c8381a2e709dacab6074c6b115a84a65a966248036f6c3b  history/campaign/agent-review/restore.py
ced4604e0734c90f6b2260513379dd725234c72e1e201f939594bb1fc0fa9b3c  history/campaign/author.py
6a2dc4b201e2477b8b00d19751e785a75bffa5f4ae69e202a62697d95fb44a26  history/campaign/batch.py
cd0e5b8396791725f72bd58f8e12df309e3acf8cb4f3bf00e8bc5a7525302e99  history/campaign/brief.py
9be7fff2814188297bf86bf8d39254bd33db0204bbb869ff839f14f0b5f5e791  history/campaign/read.py
2ea6ad9600d99c6fe15235968d377deb4b0db0b9ecf3c5bcf462e102e51bcf51  history/final-run/archive.py
a67a857bd2052a1324a3f7b6a323b29e6c25068b43d49ae112708be5fa4e9b08  history/final-run/build_all.sh
4e3015f1ed997d9d25036b460dcfbd91122f32f63e74ee9d87a1ccb800b3e675  history/final-run/finish_pack.py
d81eebe22eac3e74c9680d85d381506d24faca6a3925748e2d942ed175117409  history/final-run/kitprep.py
c7aee4ea1b761be7bf113b55180876972f4d2fb00696c1d06256fdad9fd11040  history/final-run/native_checks.sh
31e5384300dd6ae9b46655c4052782eb04849a18fe6bce91890a8ec4e32cf06e  history/final-run/package_smoke.py
80664a85e931c853d2131f43a04d77eb2698102e706b4e64025b149bfe794c63  history/final-run/portable_proof.py
e5e7c004aeb7178b3675980bd20cfb1e0a4057600be910fec937343c9ce276c9  history/final-run/prebuild.sh
c89bd345ef41bee5ca29560ccdfaef2c800fa7ee563aca6eb55421c0a599fd53  history/final-run/restore_source.py
622070072a53446780232510fc9143a15638dc6d56ae9ca4a53660ba7ba101fe  history/final-run/runner.sh
bea07edcf9b6232548837ec6ec0ac4ea13a1ba9f1ae9cf3cd557cdfc3a409c6e  inputs.py
655d5082135b4a1e3b94cc907f84265607049f126039b192d6a076bb6b825d59  model_update.py
16d6686a877db4128a874e8071d09c55a5da71970416a429ada858e117962e1b  scope_links.py
3afc930c952ebe6139e36cb67118ab7949aa729cd98dcad1f789b7bb422e4fc3  stage.py
~~~

## Interpretation and verification boundary

The reviewed update covers 274 multi-record cases, 1,221 flagged cases and
318 controls including 139 older holds. Its decisions admit 166, retain 467,
withdraw two and hold 1,178. Read individual reasons, checked evidence and
prior decision digests in the assessment on each generated placement. The
batch approvals record historical agent review. No independent human
adjudication, model version or prompt record is inferred. This procedure
does not repeat collection or regenerate the original agents' judgments.
Historical exposure to inaccessible editions and targeted rereads still
limits coverage.

`verified-frozen` checks the stored full receipt against regenerated assets.
The 547-edition source audit covers the review population. Fresh native
compilation is an additional release check. Provision the locked optional
compiler wheels as documented in DEPENDENCIES.md, then run in that environment.

```sh
python -IB "$SRC/release_tests/verify_r4.py" --compile fresh-native.json.gz
mc-map typed check-receipt fresh-native.json.gz
python -IB "$SRC/release_tests/check_r4_scopes.py"
```

The compiler qualification remains `full_ontology_verified=false`.
Availability is undetermined and occurrence is unassessed. Raw exports
preserve the 9,035 links, including R4-E01. The eligibility policy excludes
the qualified send-file link for evidence-sensitive use. See TYPED_MAPPING.md
and SOURCE_GOVERNANCE.md before interpreting report or comparison results.
