# Research alpha release

The only publishing route is [MC research alpha](.github/workflows/publish.yml).
Run it manually on protected main with the full reviewed commit and the exact
alpha version from pyproject.toml. Promotion defaults to false. Ordinary CI
and a dry dispatch have no publishing job. A dry run cannot be promoted.

## Prepare and test

Use Python 3.12. Review each changed path, the release notes, dependency locks,
generated inventories, legal notices and the intended public Git history before
making source visible. Stage the intended source paths before regenerating
CHANGES.json and MANIFEST.json with `python -IB scripts/update_source_manifest.py`.
Use a clean checkout for CI. Keep all maintainer review inputs outside the tree.

The [reusable workflow](.github/workflows/build-test.yml) runs on pull requests,
main pushes and candidate dispatches. It tests the whole export, runs the
source and browser suites, checks the dependency inventories against current
advisories, and builds the wheel from one sdist. Review lock pins in
scripts/lock_guard.py when updating locks. Review both the advisory and
the upstream version before any change. Every open advisory blocks, including
unknown severity. Assign the release maintainer to revisit it before retrying.
The public generic secret check uses exact content digests and specific JSON
fields to distinguish existing catalog and source checksums from API keys.
Any new finding requires review and a new clean run.

For local packaging from a disposable source copy, put the reviewed tools in a
separate fresh virtual environment and keep its wheelhouse outside the export.

```sh
python -IB scripts/update_source_manifest.py --check
python -IB scripts/lock_guard.py
python -m pip download --only-binary=:all: --require-hashes -r locks/release.lock -d ../tools
python -m pip install --no-index --find-links ../tools --only-binary=:all: --require-hashes -r locks/release.lock
python -m pip check
mkdir dist
python -m build --no-isolation --outdir dist
python -m twine check --strict dist/*
python -IB scripts/check_publication.py dist/*
python -IB scripts/check_release_tag.py --dist dist
python -IB scripts/audit_distribution.py dist
```

The standard profile installs that wheel offline without runtime dependencies
or extras. The ontology profile separately provisions the reviewed provider
wheels. Both run on Ubuntu and Windows. See [profiles](DEPENDENCIES.md) and
[scope](KNOWN_LIMITATIONS.md). CI compares the retained fixture mismatches
by case and actual result. A fix also requires a baseline review. A green
release gate does not imply full source conformance. The historical identity
probe, capability envelope, schedule builder and authority captures are
outside the public export.

## One-time setup

Protect main, require **Alpha release gate** from CI, restrict workflow, guard
and lock changes and protect release tags against replacement and deletion.
Enable push protection, secret scanning and immutable releases where available.
Permit only the intended finalizer to create release tags. Configure the
GitHub environment `pypi` with one required human reviewer and the single
custom deployment branch rule `main`. Set `MC_ALPHA_REVIEWER_ID` to that
user's numeric GitHub ID. Check bypass permissions and self-review eligibility.

Configure [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
for project `maneuver-calculus`, repository `maneuver-calculus/semantic-compiler`,
workflow `publish.yml` and environment `pypi`. Remove obsolete routes. No
stored upload token is needed. Verify a hosted dry dispatch and every setting
before the maintainer sets `MC_ALPHA_PUBLISH_ENABLED` to the literal `true`.

## Promote once

After green main push CI, dispatch a fresh run with promotion requested.
Use the summary to check the run ID, artifact ID and separate receipt SHA-256.
Independently compare both downloaded distributions against the approved
commit and retain them with release.json. Inspect the complete final public
surface. Approve the waiting deployment once only if every check agrees.
Cancel on drift, ambiguity or a wait approaching 24 hours. The workflow
cannot establish that a human performed the independent comparison.

The isolated publisher checks main, tag absence, version availability and
both file hashes again. A separate reader verifies the actual index bytes,
[attestations](https://docs.pypi.org/attestations/consuming-attestations/)
and a clean hash-pinned install. Only then may the GitHub writer create a
prerelease draft with the committed RELEASE_NOTES.md, both files, SHA256SUMS
and the canonical receipt. Check the published tag and all four downloads.

## Interrupted publication

Stop and preserve the original artifacts. Compare downloaded bytes, sizes
and names with the reviewed receipt. Freeze the version on any conflict.
Do not rerun a failed job or change a tag. When no upload occurred and no
draft or tag exists, start a new reviewed candidate. For a matching partial
or complete index upload, dispatch a recovery dry run on the same commit
and version with `recovery_run` and `retained_receipt` from the original
failed publication. The plan names the single missing file or says `none`
for GitHub-only recovery. Check the original receipt and retained bytes again.
Request a separate live recovery only for that plan. A matching incomplete
draft may be resumed. Existing tag, conflicting draft, expired artifacts or
main drift require maintainer investigation. Never rebuild to fill a partial
release. Retain the original pair and receipt beyond the 30-day artifact window.
