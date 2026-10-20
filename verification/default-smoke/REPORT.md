# Package verification

completed

Package integrity, explicit dependencies, one authored required-yields snapshot and a fresh-process replay; only explicitly selected additional checks.

Total elapsed: 29.268s. Configured total budget: 120s; per-check limit: 60s.

| Check | Status | Seconds | Reason |
| --- | --- | ---: | --- |
| payload-before | PASS | 0.196 | Manifest membership, path safety and all payload hashes match |
| runtime | PASS | 0.667 | Process exited successfully |
| independent-authoring | PASS | 14.162 | Process exited successfully |
| independent-computation | PASS | 0.000 | Check completed |
| independent-replay | PASS | 14.060 | Process exited successfully |
| payload-after | PASS | 0.176 | Check completed |
| ordinary-examples | SKIPPED | 0.000 | Not selected; opt in with --examples, --tests, --source-conformance or --full |
| native-tests | SKIPPED | 0.000 | Not selected; opt in with --examples, --tests, --source-conformance or --full |
| ontology-world-tests | SKIPPED | 0.000 | Not selected; opt in with --examples, --tests, --source-conformance or --full |
| research-swss-tests | SKIPPED | 0.000 | Not selected; opt in with --examples, --tests, --source-conformance or --full |
| source-conformance | SKIPPED | 0.000 | Not selected; opt in with --examples, --tests, --source-conformance or --full |

Generated source and requests: authored-source.ttl, authored-requests.json. Query, snapshot, history and replay receipt: authored-case/. See report.json for the exact expected result and input hashes.

A skipped check is not a pass. Requested diagnostic failures also return nonzero. Full source conformance remains unqualified. Final integrity is always attempted after admission, including after timeouts or failed checks.
