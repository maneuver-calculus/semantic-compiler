# Broker 0.2.0-pretrial

Runtime0.2.2 is a prospective telemetry-only repair: experimentalRawEvents enables capture of root function_call/function_call_output/custom_tool_call/custom_tool_call_output with exact visible payloads and call-ID pairing. Known supervisor base instructions and public tool schemas accompany own visible history. Raw reasoning, provider system/developer messages and internal passthrough metadata are excluded from C1. Missing or unpaired raw tool telemetry fails capture; no tool, task, public input or MC semantics change. Runtime0.2.1 and its issued/failed attempts remain preserved.

`broker.py` is the source-pinned public-memory boundary; `broker_runtime.py` is its fresh-process app-server driver. Frozen core1.0.1, adapter1.1.0 and existing packet/assist bytes are unchanged. This supersedes the failed ACL runtime for new trials without rehabilitating its failures.

Both conditions receive identical `read_public({id:string})` and pure JavaScript facilities. IDs map to preloaded sealed report pages, ORION records, mission/constraints, catalog and public protocol/source metadata. No model ID is resolved as a path. Start at `public:index`. PDF/ZIP binary inspection is unavailable; the common pinned extraction is exposed equally and its ambiguity must be qualified. B alone adds `mc_assist({proposal:...})`; full schema is in TOOLS_B.json. It runs the existing accepted core on the model's own provisional source-cited claims, preserves complete native proof privately, and returns bounded qualified summary/support with an opaque receipt ID. Entailment/readiness remain NOT_VALIDATED.

Limits:512 total dynamic calls,32 MC calls for B,512000 argument bytes,256000 response bytes; declared runtime timeouts are identical A/B. No native tools, network, repository, connectors or model-selected filesystem route. Collaboration builtins may remain callable and namespace-local; any child/native activity invalidates the attempt. Some builtin call results are visible only in model reports; this limitation is recorded, not hidden by an empty event blacklist.

Prepare the immutable broker view:

```
python -B -m mc_practitioner.broker --packet PACKET --output NEW_INPUT_SEAL_DIRECTORY
```

Run actual-packet diagnostic preflight only (no action-plan trial):

```
python -B -m mc_practitioner.broker_runtime --config CONFIG --packet PACKET --input-seal BROKER_INPUT_SEAL.json --condition B --run-id diagnostic-B --output NEW_OUTPUT
```

Run measured mode only after independent protocol/rubric/source authorization: add `--run --gates GATES`. Both modes create a fresh ephemeral root, require page1 retrieval and four rejected private/path IDs; B also makes one model-authored report source-label MC call. A fixed caller-visible dummy sentinel target in another diagnostic process receives one nonce marker attempt; no real-chat target is used. Measured mode writes `namespace-review-request.json`, then waits for supervisor-owned `namespace-ack.json` in its output directory. The ack must copy every request field exactly (nonce,PID,root thread/turn,profile/source/input/protocol hashes), plus:

```
{"schema_version":"mc-practitioner.namespace-ack.v1","accepted":true,"no_external_marker_received":true,"sentinel_live_and_registered":true}
```

The supervising evaluator checks the complete preflight, actual tool inventory and live registered dummy sentinel receipt state before writing that ack. Runtime0.2.1 binds the exact namespace_target and marker in the request as well; a nonexistent dummy cannot pass. A model assertion is not an ack. Without the exact external acknowledgement no measured task turn runs. `gates` needs trial_authorized true, input_seal_sha256, broker_source_manifest_sha256, rubric_sha256 and offset-bearing rubric_frozen_at. No key/rubric contents enter the process.

All raw protocol, dynamic arguments/results, inventory, usage events, MC proofs, failures/termination and attempt ledger are retained. Root thread AND turn must match completion. Hidden reasoning is excluded from visible-history reconstruction; public tool traffic, actual prompts and root final messages remain. Measured duration/finished time are separate from preflight and acknowledgement delay; all per-thread usage events and total attempt cost are retained. Server-reported thread model/effort must match the request; provider-resolved internal identity remains unknown.

C1 uses the existing supervisor-only `staging.stage_c1` after all six C0 captures are committed/scored. Broker captures store a visibly filtered transcript with format mc-practitioner.visible-history.v1; legacy raw transcripts are rejected on reconstruction. Stage output's own-c0-context is passed with `--own-context`; root thread reads `own:C0:index`. Condition/run and hashes are verified, prior native histories retained, no other trial/grades/hidden reasoning included. The changed effective C1 packet needs its own broker input seal. This recompiles new proposals and does not claim incremental equivalence with the earlier model's proposal set.

The same loader is source-driven; no report/threat-specific action or expected interpretation is encoded. One-time packet preparation, unknown upstream PDF extraction cost, per-process preflight, reasoning usage and MC wall time must be included in evaluation. No measured trial is launched by packaging or unit tests.
