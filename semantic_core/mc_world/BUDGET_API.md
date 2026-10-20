# Aggregate product budgets

`ProductBudget(directory, history_root=arm_root, storage_limit=1024**3)` is a host component. Keep its methods, ledger and audit outside participant tools. It is shared by the participant runtime, every extraction helper, and `WorldBroker(..., budget=budget)`. The ledger lives inside the charged arm-history root. Shared read-only source storage should live outside that root; any copied raw sources inside it are conservatively charged.

This provides admission control for registered tool calls and accounting at provider-notification / host-operation boundaries. It does **not** claim a provider-side token hard stop or an operating-system disk quota. A single already-issued generation or host operation can cross a limit. Retain its full reported cost and classify the product as resource exhausted; do not truncate usage or label the missing product semantically incorrect.

## Host sequence

1. `begin_product(product_id, call_limit=150, token_limit=1_000_000)` before the product's release and model turn. Product IDs cannot be reused and an active product must be finished before another begins. Use the frozen 250-call initial E3/E4 or 200-call E4-audit exception only at its registered product.
2. `before_model_request(stream_id, request_id)` before each actual root/helper turn request. Use unique request IDs and a stable runtime-instance stream ID. A continued root keeps its stream ID and provider thread ID across checkpoints; each cold helper gets a fresh stream ID.
3. On every `thread/tokenUsage/updated`, call `record_usage(stream_id, params)`. It uses the provider's cumulative `inputTokens + outputTokens` deltas for the tuple `(stream_id, threadId)`. Duplicate snapshots contribute zero. Cached input is a subset, never added again; reasoning output is also not added again. `totalTokens` must equal input plus output. Null/malformed/regressing counters are retained as metering failures and block further work.
4. Charge each tool attempt before effects with `attempt_call(unique_call_id, channel=...)`. WorldBroker already does this for its closed dispatch, including rejected arguments and host-alignment failures. The transport separately charges model-visible computation wrappers and helper submission calls. Do not count duplicate raw/dynamic representations of the same model call twice. An `exec` wrapper and the dynamic broker calls it makes are separate calls. Nonroot or otherwise rejected calls that never enter WorldBroker also need charging.
5. Call `check()` after provider events and delivered host operations. It checks observed tokens/storage, a prior call-limit denial and invalid metering. The broker observes storage after each operation. Call admission itself denies calls above the aggregate call ceiling. `BudgetExceeded` means a resource outcome; `BudgetIntegrityError` means accounting is unusable. After an actual successful `turn/completed`, call `complete_model_request(request_id)`; never issue this marker for an interrupted request.
6. Stop/interrupt and drain the exact runtime before advancing to another product, so late usage is never attributed to a later checkpoint. `finish_product(completion_string)` records the result without converting resource exhaustion into a semantic verdict. Its summary includes incomplete metering, token overrun, storage overrun, observed attempts and admitted calls. Call `observe_storage()` after all final capture files have been flushed and retain `audit()` alongside them.

The database replays a chained event log with a sealed configuration and retained head. Ordinary reopen preserves product IDs, cumulative usage baselines and prior attempts. Truncation or a changed limit configuration fails closed. This is local custody verification; a privileged actor able to rewrite all files still needs an external anchor to be excluded.

## Ordinary persisted scripts and tables

Both arms have identical `write_note`, `read_note` and `list_notes` tools. The content is arbitrary UTF-8 text, including JavaScript source, CSV, JSON, prose or tickets. Every saved version survives restart and is addressable by its opaque note identifier and version. Tests verify byte-preserving Unicode JavaScript and CSV round trips in both arms. Participant pure JavaScript computation is supplied by the runtime's computation wrapper; this ledger does not add native shell/filesystem access. The runtime qualification must demonstrate that computation surface in both arms.

The MC-only persisted semantic world is additional treatment state. Control note content is not forced into a formal rule, condition schema or evaluator ontology.

## Limits of the implementation

- A denied tool attempt is captured and counted as attempted, but cannot perform its normal broker side effects. Already-issued model output may incur a final measured token overrun.
- Storage is measured over all files in the arm root, including captures and this budget ledger. Symlinks, junctions and reparse entries are rejected. Capture writes themselves have measurement granularity; the final observed count and any overrun are reported.
- A recorded model request with no following usage observation is `MISSING`, not zero-cost. A request with some usage but no observed completion is `PARTIAL`. A malformed counter is `INVALID`. Partial valid costs stay visible.
- Model/service latency, watchdog interruption, semantic accuracy and source exposure remain separate measurements. The 2-hour watchdog belongs to the runtime, not this resource ledger.
- The component does not itself release an experiment: effective namespace isolation, oracle warranting, exact packet seals, source pins, model configuration and family gates remain required.
