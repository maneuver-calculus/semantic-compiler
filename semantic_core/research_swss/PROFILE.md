# Research SWSS M1 executable profile

Profile: **`research-swss-app/0.1-m1`**. Adapter: **`research-swss-native-adapter/0.1-m1`**. Prepared 2026-10-06. This application profile wraps primary native **`mc-mvp-core/1.0.1`**, admission `0.2.0`, MC-SPEC `0.4.20`, ontology `mc-core/0.4.20.2`, mapping/visibility/policy `1.0.1`. It neither promotes yardstick v026 nor repairs or certifies the native engine's general perspective semantics. No frozen code, source manifest or historical evidence changes are required.

## Evaluation matrix

| Request | Supported behavior / boundary |
|---|---|
| Finite shared witness | Explicit string witness keys; two declared predicates; separate existential activity, same-identity conjunction, and independently selected direct transmission evidence. Transmission never follows from read/connect alone. |
| Native `query` | Exact subject/predicate selectors, optional explicit value path. Atomic assertions retain validity and independent qualification dimensions. |
| Native `all`, `any`, `copy`, `report` | Topologically ordered acyclic rules; all-of environments and alternative environments retained exactly. Copy/report have one input; no arbitrary annotations/operators or rule code. |
| Native identity join | Direct query inputs with explicit, nonempty string keys. Missing/null, Boolean/integer, list/object keys are refused before invoking the compiler. Multi-value native joins are refused because native 1.0.1 inspects one value; the finite witness operation uses isolated per-assertion selectors and explicit equality grouping instead. |
| Hypothetical | Immutable selected base revisions plus declared withdrawal or assumption of other authorized persisted assertion revisions. Branch-only interpretation and receipts, no accepted source/model/assertion mutation. Assumptions retain original status in the delta and are never author approval. |
| Exact absence/completeness | Unsupported. No-match means no binding in the declared authorized inputs; it is not evidence of nonexistence or exhaustive corpus/literature coverage. |
| Substitution, equivalent concepts/mappings | Unsupported, including reviewed organizational mappings. Concept grouping does not authorize predicate substitution, historical influence or theorem transfer. |
| Other native operations | Unsupported: policy, compare, diagnostic, arbitrary code and function/perspective semantics are outside this checked profile. |
| Publication, learning/mastery, scientific ratification | Unsupported. Checked support is not scientific truth, empirical validation, author knowledge or approval of a definition. |

Native inputs must be explicitly authored bindings on persisted assertion data:

```json
{"native":{"subject":"fixture","predicate":"Read","value":{"process":"P42"},"valid_time":[0,200],"qualifiers":{"trust":"trusted"}}}
```

Bindings do not come from executing source text or lexical extraction. Source statement, user intended meaning, approved definition and empirical result may be evaluated as *attributed declared inputs*. Candidate/agent interpretation/unknown status is excluded and qualification becomes `incomplete`. Approval status is preserved; native admission dimensions are a separate axis. Omitted dimension overrides explicitly map to the profile's declared authored-input defaults (all native GOOD dimensions); that is a task assumption, not an independent source reliability determination. Empirical-result labels do not manufacture native measured test receipts; input provenance remains `asserted` in this profile. Every usable checked result requires one whole active environment with all seven GOOD dimensions, rather than combining independent dimension maxima from different environments.

At most 1,000 selected assertion bindings and 128 caller-authored rules are supported. Generated finite-witness rules are bounded by those input limits. Time is an explicit integer, validity is half-open, and every input's validity is required. The independent synthetic oracle pins evaluation time 100 and validity `[0,200)`.

## Task interface and use receipts

`evaluate_task(store, task, principal='owner')` returns persisted use-record data. Required task fields are `operation_id`, `evaluation_time`, `selected` (persisted assertion IDs), and `query`; `id`, `profile`, `mode`, `model_id`, `model_revision`, and declared `coverage` provide the remaining qualification context. Mode defaults to checked; profile defaults to this profile. Model selection, when provided, must name both ID and exact revision.

```json
{"id":"witness","operation_id":"example-task-1","mode":"checked","profile":"research-swss-app/0.1-m1","evaluation_time":100,"selected":["read","connect"],"query":{"op":"shared_witness","answer":"same","predicates":["Read","Connect"],"witness_key":"process","transmission_predicate":"ContentObservedAt"}}
```

`query.answer` is `activity`, `same` or `transfer`. The generic form is `{ "op":"rules", "rules":[...], "outputs":["result"] }`, with supported rule fields and operators from the matrix. A hypothetical adds `branch:{id,base_head,withdraw:[selected IDs],assume:[other assertion IDs]}`. `base_head` must match the internal current store head at evaluation entry. Persisted branch data retains the exact selected base revisions, optional model revision and explicit delta; it does not expose the global native head. Recording branch/use activity may advance custody history while leaving accepted base objects and prior use results unchanged. Reusing an existing branch ID requires a separate revision operation and is refused by the ordinary store parent contract.

Use record ID is `use:<operation_id>`. One ResearchStore/WorldSession transaction persists branch, if any, and use. The result has `qualification` separately from `answer`; results include native dimensions, environments, intervals, receipts, explicit checked support and witness bindings. The receipt carries native/profile versions, exact permitted-input digest, selected revisions, source-origin map, coverage/inspection limits, typed dependencies and measured invocation counts. Elapsed time is not measured; provider calls/tokens are zero. Unsupported requests receive a persisted refusal when the transaction is authorized; a conflicting/rejected transaction retains the proposed receipt under the store's audit contract. Same request/operation ID reuses the accepted use; changed requests are refused.

`exact` means exact evaluation of this supported fragment and declared inputs. It says nothing about literature completeness. The separate coverage object defaults to explicit native bindings only, with no exhaustive repository/literature claim. Supplied coverage remains the caller's declared coverage, not an evaluator certification.

## Authorization, lineage and impact

The task service authorizes selected assertions and their exact referenced source revisions **before** constructing an ephemeral native history. Inaccessible and nonexistent selections receive the same generic boundary. Global heads/counts/support IDs are absent from visible use data; hidden conflicting atoms never enter inference. Permission dependencies on all source/assertion revisions ensure prior use records disappear after revocation. No result cache exists in M1, so there is no reusable cache lacking a policy epoch. Returned uses are read through current authorization again after commit.

Native support retains original revision IDs. Common source lineage stays in `origin_map`; copies/derived summaries cannot become additional independent origins merely by having different occurrence IDs. `independent_origin_count` counts declared source origins in the permitted projection, not independent scientific confirmations. Default independent source identity never follows from byte equality. Derived summaries lacking accepted explicit native input status are excluded.

Application dependency types distinguish uses, native conjunctive premises/alternatives, permission, membership, query conditions, author artifacts and scene pins. Membership is not warrant. Query conditions retain subject/predicate and searched authorized-input scope; newly matching data triggers recomputation without needing a prior positive edge. Actual unchanged neighbors retain their result. Unrecognized/unbounded impact is stale. Recompute must re-run authorization and native support evaluation; application dependency lists do not implement a second warrant calculus.

Every evaluated input set compares a clean native compile with incremental recomputation from the same context's empty-input prefix. Native environments, original source records, and the canonical base remain unchanged. This is bounded deterministic verification, not a production streaming qualification.

## Independent fixture provenance

[Witness oracle](fixtures/witness/oracle.json) retains the 24 finite combinations of activity/same/transfer, P42/P43 identity, transfer presence and trusted admission. Its source is the bundled unchanged [Ancestry evaluator](fixtures/witness/ancestry-core.js), SHA-256 `f351a37c8e86b72a36ecd7bd8906f029dd5024937102b433fe52d213fd842408`. The expected references were pinned before implementing the adapter and remain unchanged in this publication revision. The oracle preserves only the opaque parent archive hash as earlier provenance; its origin points to the included evaluator. This is finite executable evidence, not scientific acceptance or a general preservation proof.
