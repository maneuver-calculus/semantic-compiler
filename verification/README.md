# r3 verification evidence

This directory is retained r3 evidence. Its historical versioned-replay checks
include runtimes removed in r5 and do not describe the current support contract.
`tested-payload-sha256.json` describes the original r3 run, not the later packaging
or dispatch edits. The root r5 source manifest records the current inventory.
The release bundle's separate top-level `verification/` directory contains fresh
installed-wheel checks for 0.1.0a2, current source hashes, and explicit rejection
of removed ontology identities.

The new default smoke command completed on Linux, Python 3.12.14, in **29.268 seconds**
with exit code **0** and `BOUNDED_PACKAGE_CHECKS_PASSED`. Its six selected checks passed;
five optional groups were explicitly not requested. The shared smoke budget was
120 seconds with 60 seconds per subprocess. This timing excludes dependency installation.

| Completed evidence | Result |
| --- | --- |
| Default smoke: integrity, runtime/source pins, authored result, fresh replay, final integrity | 6 passed in 29.268 seconds |
| Failure/timeout/budget CLI regressions | 12 passed in 3.388 seconds |
| Synthetic corpus, ancestry migration and preparation | 15 passed in 1.014 seconds |
| Versioned replay dispatch and placeholder-profile denials | 5 passed in 110.220 seconds |
| Finite synthetic witness evaluator | 24 expected cases matched |
| Corpus initialization | 89 records accepted in 0.437 seconds |

The five version/profile tests were separate targeted release checks, not part of
recommended smoke. No complete broad MC suite was run for r3. The supported source
and frozen inventories passed validation, and executable SPARQL rules plus runtime
modules other than identity declarations remain unchanged from r2. Known semantic
defects remain described in the root release notes and limitations.

## Matching authored input and output

`default-smoke/authored-source.ttl` and `authored-requests.json` are the verifier's
own generated inputs. `authored-case/query-01.json`, `snapshot-01.json`, `incident-01.json`,
`replay.json` and `world/history.sqlite3` come from that same completed run, with their
bytes unchanged. The captured world is synthetic test data. The default uses a
single snapshot at logical time 10; there is no time advance in the smoke check.

The exact expected semantic result is in `default-smoke/expected-result.json`:
required pattern `urn:alpha-independent:yielded`, with lost continuation
`urn:alpha-independent:target`. The verifier checks these independently declared
expectations. Fresh worlds have fresh history IDs; compare the expected semantic
result rather than byte-comparing a fresh world's identifiers with this recorded
history. The saved history can be replayed from an external working copy using
`author_case.py --replay CASE_DIRECTORY` as described in AUTHORING.md. Do not run
replay against the immutable copy inside this package, because it writes its receipt.

## Reading the records

`default-smoke/report.json` is the actual run report. Environment/output locations
in that report and runtime logs are replaced with `<PACKAGE>`, `<OUTPUT>` and
`<ENV_PYTHON>` for portability. This normalization does not edit the authored source,
requests, semantic outputs or synthetic history. The report names the manifest used
for the completed smoke run. Evidence was appended afterward; the enclosing final
manifest pins the finished archive payload.

`tested-payload-sha256.json` pins every non-evidence payload file exercised by that
run. Packaging checks these bytes are unchanged after adding evidence; only
`verification/`, `CHANGES.json` and the enclosing release manifest are finalized
subsequently. `release-check.json`, `fixture-checks.json`, `ontology-source-checks.json`,
the focused logs and verifier regression results describe the remaining completed
checks. Historical timing context is separately labeled and is not a fresh test.

Timeout regressions exercise POSIX descendants and preserve an unrelated process.
The Windows tree-termination branch was not run on this host. These are finite
alpha checks, not full source conformance, a security certification or model-run evidence.
