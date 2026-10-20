# Persisted-world experiment implementation

This package adds raw-source ingestion, a persisted native world, a decision adapter, an evidence service and a closed tool broker beside the unchanged MC core. The current implementation includes the v0.2.5 development-yardstick repairs: admitted-selector discovery, concise qualified-state responses, actionable workflow errors, partial extraction-identity guidance and configurable participant context management.

The [current development report](../../docs/yardstick/LATEST_REPORT.md) and [issue log](../../docs/yardstick/v022/ISSUES.md) record actual runs, implementation defects, repairs, costs and remaining limitations. The original [implementation report](../../docs/implementation/persisted-world-v021/REPORT.md) and [experiment design](../../docs/experiment-plans/2026-09-30-world-state-round/README.md) remain historical references. Ordinary development iterations use the practical yardstick; they do not require a new academic-style qualification release.

| Component | Contract |
| --- | --- |
| `pipeline.py`, `extraction.py` | [Persistent ingestion, source custody, corrections, aliases and native snapshots](PIPELINE_API.md) |
| `decision.py` | [Minimal common commitments and MC-only state coupling](DECISION_API.md) |
| `evidence.py`, `scope.py` | [Frozen retrieval and immutable transfer classification](EVIDENCE_API.md) |
| `broker.py` | [Host-controlled clocks, released-ID ingestion, ordinary notes and captured tools](BROKER_API.md) |
| `runtime.py` | Fresh captured model extraction helpers through the installed Codex app-server |
| `agent_runtime.py` | Actual development agents using the broker; no scored launcher |
| `scored_runtime.py`, `budget.py` | Versioned yardstick histories, aggregate participant/helper limits, context audit and retained interrupted attempts |
| `views.py` | Compact participant responses retaining values, qualifications, support environments and source identities; full native records remain in audit |
| `qualification.py` | Explicit scripted engineering fixture; evaluator material only |

Python 3.12 standard library is sufficient. Set `PYTHONPATH` to `semantic_core` from the repository root. Installed Codex credentials/runtime are needed only for model calls.

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -m unittest discover -s semantic_core/mc_world/tests -v
python -B -m mc_world development-probe --out new-development-attempt
python -B -m mc_world --help
```

Use fresh output directories: attempts are never overwritten. `development-probe` uses a declared test double. `model-extraction-probe` calls a real helper. `agent-development` calls a real participant and, for MC, real extraction helpers. The latter commands retain inputs, source pins, tool schemas, requests/responses, visible messages, native state, ordered commitments/prose and available usage. Private reasoning content is omitted. Requested/server-reported models are captured; provider-internal identity and billed money remain unknown.

For the current E1 yardstick, use [the versioned runner](../../docs/yardstick/v025/README.md). It executes a fixed snapshot so subsequent primary-source edits cannot alter a running attempt. Its ordinary control and MC arms share the same model, public cases, per-product limits and participant compaction policy. Outcome scoring uses unchanged obligations; implementation failures are logged and repaired between attempts. The primary source passed 150 tests after promotion from that snapshot.

Model runs require a local JSON configuration containing `codex`, `codex_home`, `model`, `effort`, and optional `timeout_seconds`/`max_calls`. Do not place credentials in that file. The runtime reads private Codex configuration only to disable registered MCP servers; it does not copy authentication data into the capture. An example configuration and exact development commands are in the report.

Source code is pinned at each actual model attempt and checked again after the turn(s). Production semantics use no benchmark case IDs. Tests, development fixtures, reports and design documents are evaluator-only; they are not legitimate participant documentation.

All model extraction remains provisional and source-asserted. Exact quotation membership is not entailment validation. Ordinary prose consistency and premise relevance still need evidence-based grading. Selector identity across unchanged copies remains unreliable despite the prompt repair. The isolated scored/yardstick runtime has tested route restrictions, process-tree containment and aggregate per-product limits; the broker alone is not an OS security guarantee. E1 has actual captured and scored histories. Fresh-agent handoff, larger E3 capacity and later transfer work remain separate implementation tasks. Compaction events are audited, but internal compaction charges may not be separately visible in provider usage.
