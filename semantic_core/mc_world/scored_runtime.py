"""Release-bound participant execution with persisted, aggregate product budgets."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import tomllib

from mc_practitioner.broker_runtime import Monitor, app_server_argv, DISABLED
from .agent_runtime import public_instructions, latest_usage
from .runtime import AppServerExtractor, ClosedRouteMonitor, _write, pin_sources, verify_sources, safe_close
from .broker import WorldBroker
from .budget import ProductBudget, BudgetExceeded, BudgetIntegrityError
from .isolation import IsolatedServer, boundary_fields


UNIVERSAL_GATES = ("G01", "G02", "G03", "G04", "G11", "G14")
YARDSTICK_VERSION = "v025"


def participant_context_policy(config, *, mode):
    """Allow only an explicit, bounded participant policy in engineering runs."""
    if "participant_context_policy" not in config:
        return {}
    policy = config["participant_context_policy"]
    keys = {"model_auto_compact_token_limit", "model_auto_compact_token_limit_scope"}
    if mode != "engineering":
        raise ValueError("participant context policy requires engineering mode")
    if not isinstance(policy, dict) or set(policy) != keys:
        raise ValueError("participant context policy must contain only its limit and scope")
    limit = policy["model_auto_compact_token_limit"]
    product_limit = config.get("token_limit", 1000000)
    if (type(limit) is not int or type(product_limit) is not int
            or not 0 < limit < product_limit):
        raise ValueError("context limit must be a positive integer below the product token limit")
    if policy["model_auto_compact_token_limit_scope"] not in ("total", "body_after_prefix"):
        raise ValueError("unsupported participant context limit scope")
    return deepcopy(policy)


class ContextAudit:
    """Observe lifecycle and reported usage without inventing compaction costs.

    An input-context decrease or a positive cumulative delta cannot establish
    whether a separate internal compaction request was charged. Keep that
    independent coverage qualification even for perfectly paired events.
    """
    def __init__(self):
        self.checkpoint = None
        self.turn_checkpoints, self.usage = {}, {}
        self.events, self.compactions, self.errors = [], {}, []

    def begin(self, checkpoint):
        self.checkpoint = checkpoint

    def observe(self, message):
        method, params = message.get("method"), message.get("params", {})
        thread, turn = params.get("threadId"), params.get("turnId")
        if method == "turn/started":
            turn = params.get("turn", {}).get("id")
            self.turn_checkpoints[(thread, turn)] = self.checkpoint
        checkpoint = self.turn_checkpoints.get((thread, turn), self.checkpoint)
        if method == "thread/tokenUsage/updated":
            value = params.get("tokenUsage", {})
            snapshot = {key: deepcopy(value[key]) for key in ("total", "last", "modelContextWindow") if key in value}
            self.usage[thread] = snapshot
            for row in self.compactions.values():
                if row["thread_id"] != thread:
                    continue
                if row["completed"]:
                    if row["first_usage_after_completion"] is None:
                        row["first_usage_after_completion"] = deepcopy(snapshot)
                else:
                    row["usage_notifications_during"] += 1
                    row["last_usage_during"] = deepcopy(snapshot)
            return
        item = params.get("item", {})
        if method not in {"item/started", "item/completed"} or item.get("type") != "contextCompaction":
            return
        identity = item.get("id")
        event = {"method": method, "thread_id": thread, "turn_id": turn, "item_id": identity,
                 "checkpoint": checkpoint, "observed_checkpoint": self.checkpoint,
                 "at": datetime.now(timezone.utc).isoformat()}
        self.events.append(event)
        if not all(isinstance(value, str) and value for value in (thread, turn, identity)):
            self.errors.append(dict(event, issue="MALFORMED_COMPACTION_IDENTITY"))
            return
        key = (thread, identity)
        if key not in self.compactions:
            self.compactions[key] = {"thread_id": thread, "turn_id": turn, "item_id": identity,
                "checkpoint": checkpoint, "started": False, "completed": False,
                "usage_before_start": None, "usage_at_completion": None,
                "usage_notifications_during": 0, "last_usage_during": None,
                "first_usage_after_completion": None}
        row = self.compactions[key]
        if row["turn_id"] != turn:
            self.errors.append(dict(event, issue="COMPACTION_TURN_ID_CHANGED"))
        if checkpoint != self.checkpoint:
            self.errors.append(dict(event, issue="COMPACTION_CROSSES_CHECKPOINT_BOUNDARY"))
        if method == "item/started":
            if row["completed"]:
                self.errors.append(dict(event, issue="COMPACTION_START_AFTER_COMPLETION"))
            if not row["started"]:
                row["started"] = True
                row["usage_before_start"] = deepcopy(self.usage.get(thread))
        else:
            if not row["started"]:
                self.errors.append(dict(event, issue="COMPACTION_COMPLETION_WITHOUT_START"))
            if not row["completed"]:
                row["completed"] = True
                row["usage_at_completion"] = deepcopy(self.usage.get(thread))

    def report(self, checkpoint=None):
        include = lambda row: checkpoint is None or row.get("checkpoint") == checkpoint or row.get("observed_checkpoint") == checkpoint
        rows = [deepcopy(row) for row in self.compactions.values() if include(row)]
        events = [deepcopy(event) for event in self.events if include(event)]
        errors = [deepcopy(error) for error in self.errors if include(error)]
        for row in rows:
            if row["started"] and not row["completed"]:
                errors.append({"issue": "COMPACTION_NOT_COMPLETED", "item_id": row["item_id"], "checkpoint": row["checkpoint"]})
            before = (row["usage_before_start"] or {}).get("total", {})
            after = (row["usage_at_completion"] or {}).get("total", {})
            row["reported_delta_through_completion"] = ({key: after[key] - before[key]
                for key in ("inputTokens", "outputTokens")} if all(type(values.get(key)) is int
                for values in (before, after) for key in ("inputTokens", "outputTokens")) else None)
        observed = bool(events)
        return {"schema_version": "mc-world.context-audit/1", "checkpoint": checkpoint,
            "compaction_count": len(rows), "events": events, "compactions": rows, "lifecycle_issues": errors,
            "lifecycle_status": "ISSUES_OBSERVED" if errors else "PAIRED" if observed else "NONE_OBSERVED",
            "compaction_usage_coverage": "UNVERIFIED_INTERNAL_COMPACTION_USAGE" if observed else "NO_COMPACTION_OBSERVED",
            "usage_interpretation": "Cumulative reported input/output deltas are charged; lifecycle events and last-input changes do not independently establish internal compaction charges."}


def qualify_context_metering(reported_budget, context_report):
    """Preserve raw-ledger status while qualifying unobservable extra usage."""
    value = deepcopy(reported_budget)
    reported = value.get("reported_usage_metering_status", value["metering_status"])
    value["reported_usage_metering_status"] = reported
    value["compaction_usage_coverage"] = context_report["compaction_usage_coverage"]
    value["metering_status"] = ("PARTIAL" if reported == "COMPLETE" and
        context_report["compaction_usage_coverage"] != "NO_COMPACTION_OBSERVED" else reported)
    return value


def execution_mode(*, release, development_rehearsal=False, yardstick_version=None):
    """Select an explicit engineering mode without weakening scored release checks."""
    if yardstick_version is not None:
        if yardstick_version != YARDSTICK_VERSION:
            raise ValueError("unsupported engineering yardstick version")
        if release is not None or development_rehearsal:
            raise ValueError("engineering yardstick, scored release and development rehearsal are mutually exclusive")
        return "engineering"
    if development_rehearsal:
        if release is not None:
            raise ValueError("development rehearsal cannot use a scored release")
        return "development"
    return "release"


def _content_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def yardstick_manifest(*, config, sources, schedule, arm, family, instructions, source_manifest,
                       yardstick_version=YARDSTICK_VERSION, input_files=()):
    execution_mode(release=None, yardstick_version=yardstick_version)
    return {"schema_version": "mc-world.engineering-yardstick/1", "yardstick_version": yardstick_version,
            "execution_class": "ENGINEERING_YARDSTICK", "arm": arm, "family": family,
            "config_sha256": _content_digest(config), "sources_sha256": _content_digest(sources),
            "schedule_sha256": _content_digest(schedule), "instructions_sha256": _content_digest(instructions),
            "invocation_sha256": invocation_digest(config, sources, schedule, arm, family),
            "runtime_files": deepcopy(source_manifest), "input_files": pin_sources([Path(p) for p in input_files]),
            "qualification": "PRACTICAL_DEVELOPMENT_YARDSTICK_NOT_SCORED_QUALIFICATION"}


def verify_yardstick_manifest(manifest, *, config, sources, schedule, arm, family, instructions):
    expected = yardstick_manifest(config=config, sources=sources, schedule=schedule, arm=arm, family=family,
                                  instructions=instructions, source_manifest=manifest["runtime_files"],
                                  yardstick_version=manifest["yardstick_version"], input_files=manifest["input_files"])
    if expected != manifest:
        raise ValueError("engineering yardstick inputs changed during attempt")
    verify_sources(manifest["runtime_files"])
    return True


def validate_release(receipt, *, family):
    if (not isinstance(receipt, dict) or receipt.get("schema_version") != "mc-world.scored-release/1" or receipt.get("status") != "RELEASED"
            or receipt.get("family") != family or receipt.get("oracle_status") != "FROZEN_AFTER_ABC"
            or not isinstance(receipt.get("candidate"), str) or not receipt.get("files")):
        raise ValueError("no frozen scored release")
    verify_sources(receipt["files"])
    for gate in UNIVERSAL_GATES:
        row = receipt.get("gates", {}).get(gate, {})
        if row.get("status") != "PASS" or not row.get("evidence") or any(p not in receipt["files"] for p in row["evidence"]):
            raise ValueError("required gate lacks sealed evidence: " + gate)
    return receipt


def invocation_digest(config, sources, schedule, arm, family):
    value = {"config": config, "sources": sources, "schedule": schedule, "arm": arm, "family": family}
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def decision_view(method, body):
    """Omit duplicate verification transcripts, never semantic bindings or results."""
    value = deepcopy(body)
    if method in {"commit", "reassess", "publish"} and value.get("ok"):
        result = value.get("result", {})
        capture = result.get("capture")
        if isinstance(capture, dict):
            raw = json.dumps(capture, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            result["capture"] = {"retained_host_audit": True, "sha256": hashlib.sha256(raw).hexdigest(),
                "state_read_count": len(capture.get("state_reads", [])), "rule_evaluation_count": len(capture.get("rule_evaluations", []))}
    return value


class BudgetMonitor(ClosedRouteMonitor):
    def __init__(self, budget, allowed_dynamic=()):
        super().__init__(allowed_dynamic)
        self.budget, self.wrapper_ids = budget, set()
        self.context = ContextAudit()

    def observe(self, message):
        super().observe(message)
        self.context.observe(message)
        params = message.get("params", {})
        if message.get("method") == "thread/tokenUsage/updated":
            self.budget.record_usage(params.get("threadId"), params)
            self.budget.check()
        if message.get("method") == "rawResponseItem/completed":
            item = params.get("item", {})
            if item.get("type") in {"function_call", "custom_tool_call"}:
                identity = item.get("call_id")
                if item.get("name") in {"exec", "wait"} and identity not in self.wrapper_ids:
                    self.wrapper_ids.add(identity)
                    self.budget.attempt_call("wrapper:" + str(params.get("threadId")) + ":" + str(identity), channel="code_mode_wrapper")
                elif item.get("namespace") == "collaboration" or item.get("name") in {
                        "spawn_agent", "send_message", "followup_task", "list_agents", "wait_agent", "interrupt_agent"}:
                    self.invalid.append({"reason": "UNREGISTERED_COLLABORATION_ROUTE", "item": item})


class ScoredTransport:
    def __init__(self, broker, budget, *, response_view=decision_view):
        self.broker, self.budget, self.root_thread_id, self.calls = broker, budget, None, []
        self.response_view = response_view

    def dispatch(self, thread_id, tool, arguments):
        if self.root_thread_id is None or thread_id != self.root_thread_id:
            self.budget.attempt_call("nonroot:" + str(len(self.calls)), channel="denied_nonroot")
            response = {"ok": False, "error": "DENIED_NONROOT_THREAD"}
        else:
            response = self.response_view(tool, self.broker.dispatch(tool, arguments))
        self.calls.append({"thread_id": thread_id, "tool": tool, "arguments": deepcopy(arguments), "response": deepcopy(response),
                           "response_utf8_bytes": len(json.dumps(response, ensure_ascii=False).encode("utf-8"))})
        return response.get("ok", False), response


def run_scored_history(*, config, sources, schedule, arm, release, output, family="E1", development_rehearsal=False,
                       yardstick_version=None, input_files=()):
    """Schedule rows contain only public checkpoint, clock, and task strings.

    This function never creates a release. The host must first preserve and sign
    off actual qualification/oracle evidence in a hash-sealed receipt.
    """
    mode = execution_mode(release=release, development_rehearsal=development_rehearsal,
                          yardstick_version=yardstick_version)
    context_policy = participant_context_policy(config, mode=mode)
    if family != "E1":
        raise ValueError("this launcher is qualified only for ordinary E1 continuation")
    if mode == "release":
        validate_release(release, family=family)
        if invocation_digest(config, sources, schedule, arm, family) not in release.get("invocations", []):
            raise ValueError("runtime inputs are not in the sealed scored allocation")
    if mode == "engineering":
        config, sources, schedule = deepcopy(config), deepcopy(sources), deepcopy(schedule)
        from .views import participant_view
        instructions = public_instructions(arm, yardstick_version=yardstick_version)
    else:
        instructions = public_instructions(arm)
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    result = {"schema_version": "mc-world.scored-history/1", "status": "PREPARING", "candidate": release["candidate"] if release else "DEVELOPMENT_REHEARSAL",
              "execution_class": "DEVELOPMENT_REHEARSAL_NOT_SCORED" if development_rehearsal else "SCORED_QUALIFICATION" if family == "E1" else "SCORED_COMPARISON",
              "family": family, "arm": arm, "products": [], "started_at": datetime.now(timezone.utc).isoformat(),
              "requested_model": config["model"], "requested_effort": config["effort"], "provider_internal_model": None,
              "participant_context_policy": context_policy,
              "counter_contract": "Per-product reported input+output deltas, including extraction helpers; cached input is a subset. Tool budget counts code-mode submissions and dynamic dispatches. Built-in clock computation is contained in the code-mode submission.",
              "capture_limits": ["Private reasoning and provider-authored internal instructions unavailable.", "Provider usage is observed at event boundaries; storage at host operation boundaries."]}
    if mode == "engineering":
        result.update(candidate="ENGINEERING_YARDSTICK_" + yardstick_version, execution_class="ENGINEERING_YARDSTICK",
                      yardstick_version=yardstick_version)
    _write(root / "release.json", release)
    _write(root / "inputs.json", {"sources": sources, "schedule": schedule, "config": config,
                                   "instructions": instructions})
    budget = ProductBudget(root / "budget", history_root=root)
    monitor, server, transport, broker = BudgetMonitor(budget), None, None, None
    began = time.perf_counter()
    package = Path(__file__).parent
    production_files = list(package.glob("*.py"))
    for name in ("mc_mvp", "mc_rules_visibility", "mc_adapter", "mc_practitioner"):
        production_files.extend((package.parent / name).glob("*.py"))
    production_files.append(Path(config["codex"]))
    source_manifest = pin_sources(production_files)
    if mode == "release" and any(release["files"].get(path) != digest for path, digest in source_manifest.items()):
        raise ValueError("transitive runtime code/binary is not sealed in release")
    _write(root / "source-manifest.json", source_manifest)
    engineering_manifest, manifest_files = None, None
    if mode == "engineering":
        engineering_manifest = yardstick_manifest(config=config, sources=sources, schedule=schedule, arm=arm,
            family=family, instructions=instructions, source_manifest=source_manifest,
            yardstick_version=yardstick_version, input_files=input_files)
        _write(root / "engineering-manifest.json", engineering_manifest)
        manifest_files = pin_sources([root / name for name in ("engineering-manifest.json", "inputs.json", "source-manifest.json")])
        result["engineering_manifest_sha256"] = manifest_files[str((root / "engineering-manifest.json").absolute())]

    def verify_engineering_inputs():
        verify_sources(manifest_files)
        verify_yardstick_manifest(engineering_manifest, config=config, sources=sources, schedule=schedule,
                                  arm=arm, family=family, instructions=instructions)
    try:
        provider = AppServerExtractor(config, root / "helpers", server_factory=IsolatedServer,
            monitor_factory=lambda: BudgetMonitor(budget, {"submit_extraction"}), start_overrides=boundary_fields(), budget=budget) if arm == "mc" else None
        broker = WorldBroker(root / "broker", sources, arm=arm, extractor=provider, budget=budget)
        monitor.allowed_raw.update(tool["name"] for tool in broker.tool_definitions())
        transport = ScoredTransport(broker, budget, response_view=participant_view if mode == "engineering" else decision_view)
        private = tomllib.loads((Path(config["codex_home"]) / "config.toml").read_text(encoding="utf-8"))
        argv = app_server_argv(config, private.get("mcp_servers", {}))
        del private
        with tempfile.TemporaryDirectory(prefix="mc-scored-participant-", ignore_cleanup_errors=True) as cwd:
            server = IsolatedServer(argv, dict(os.environ, CODEX_HOME=config["codex_home"], PYTHONDONTWRITEBYTECODE="1"), cwd, root, transport, monitor)
            try:
                server.rpc("initialize", {"clientInfo": {"name": "mc-scored-participant", "version": "0.2.1"}, "capabilities": {"experimentalApi": True}})
                server.send({"method": "initialized", "params": {}})
                start_params = {"model": config["model"], "allowProviderModelFallback": False, "ephemeral": True, "experimentalRawEvents": True,
                    "cwd": cwd, "dynamicTools": broker.tool_definitions(), "baseInstructions": instructions,
                    "config": {"model_reasoning_effort": config["effort"], "project_doc_max_bytes": 0, **context_policy}, **boundary_fields()}
                _write(root / "invocation.json", {"argv": argv, "start": start_params})
                start = server.rpc("thread/start", start_params)
                monitor.root = transport.root_thread_id = start["thread"]["id"]
                if start.get("model") != config["model"] or start.get("reasoningEffort") != config["effort"]:
                    raise ValueError("participant model/effort mismatch")
                result.update(server_reported_model=start.get("model"), server_reported_effort=start.get("reasoningEffort"))
                features = server.rpc("experimentalFeature/list", {"threadId": monitor.root, "limit": 200})
                mcp = server.rpc("mcpServerStatus/list", {"threadId": monitor.root, "limit": 100, "detail": "toolsAndAuthOnly"})
                _write(root / "inventory.json", {"start": start, "features": features, "mcp": mcp})
                rows = features.get("data", features.get("features", []))
                enabled = {r.get("name") for r in rows if r.get("enabled") is True}
                if not rows or features.get("nextCursor") is not None or enabled.intersection(set(DISABLED) - {"unified_exec"}):
                    raise ValueError("unexpected effective tool features")
                if mcp.get("nextCursor") is not None or any(r.get("runtimeStatus") != "disabled" or r.get("tools") or r.get("resources") or r.get("resourceTemplates") for r in mcp.get("data", [])):
                    raise ValueError("unexpected MCP exposure")
                for number, checkpoint in enumerate(schedule):
                    label = "C" + str(number)
                    budget.begin_product(label, call_limit=config.get("call_limit", 150), token_limit=config.get("token_limit", 1000000))
                    monitor.context.begin(label)
                    product = {"product": label, "checkpoint": checkpoint["checkpoint"], "status": "STARTED"}
                    product_start = time.perf_counter()
                    result["products"].append(product)
                    try:
                        if mode == "engineering":
                            verify_engineering_inputs()
                            product["engineering_identity_verified_before"] = True
                        release_result = broker.release(checkpoint["checkpoint"])
                        if not release_result.get("ok"):
                            raise ValueError("host release failed")
                        before = len(transport.calls)
                        prompt = "Scenario clock: " + checkpoint["clock"] + ". Logical time: " + str(checkpoint["checkpoint"]) + ".\n" + checkpoint["task"]
                        product["prompt"] = prompt
                        budget.before_model_request(monitor.root, "participant:" + label)
                        turn, completion = server.turn(prompt, config, config.get("timeout_seconds", 7200))
                        budget.complete_model_request("participant:" + label)
                        product["tool_pairs"] = monitor.require_visible_tool_pairs(turn)
                        product["turn_id"] = turn
                        product["publications"] = [row["response"] for row in transport.calls[before:] if row["tool"] == "publish" and row["response"].get("ok")]
                        product["status"] = "CAPTURED_UNGRADED" if product["publications"] else "WORKFLOW_INCOMPLETE_NO_PUBLICATION"
                        verify_sources(source_manifest)
                        if mode == "release":
                            validate_release(release, family=family)
                    except Exception as exc:
                        product.update(status="RESOURCE_EXHAUSTED" if isinstance(exc, BudgetExceeded) else "INTERRUPTED_RETAINED",
                                       error_type=type(exc).__name__, error=str(exc))
                        raise
                    finally:
                        if mode == "engineering":
                            try:
                                verify_engineering_inputs()
                                product["engineering_identity_verified_after"] = True
                            except Exception as identity_exc:
                                product.update(status="INTERRUPTED_RETAINED", engineering_identity_verified_after=False,
                                               identity_error_type=type(identity_exc).__name__, identity_error=str(identity_exc))
                                result["engineering_identity_failure"] = product["identity_error"]
                        product["context_management"] = monitor.context.report(label)
                        product["budget"] = qualify_context_metering(budget.finish_product(product["status"]), product["context_management"])
                        product["wall_time_ms"] = 1000 * (time.perf_counter() - product_start)
                        _write(root / (label + ".json"), product)
                        _write(root / "result.json", result)
                    if result.get("engineering_identity_failure"):
                        raise ValueError(result["engineering_identity_failure"])
                result["status"] = ("ENGINEERING_CAPTURED_PENDING_QUALITY_REVIEW" if mode == "engineering"
                                    else "CAPTURED_DEVELOPMENT_REHEARSAL" if development_rehearsal
                                    else "CAPTURED_PENDING_MASKED_SCORING")
            finally:
                result["termination"] = safe_close(server)
                server = None
                if not result["termination"].get("tree_termination_confirmed"):
                    raise RuntimeError("participant process tree termination not established")
    except Exception as exc:
        result.update(status="RESOURCE_EXHAUSTED_HISTORY_RETAINED" if isinstance(exc, BudgetExceeded) else "FAILED_ATTEMPT_RETAINED",
                      error_type=type(exc).__name__, error=str(exc))
    finally:
        if server:
            result["termination"] = safe_close(server)
        # Refresh after closure so a late lifecycle notification is retained and
        # cannot leave an earlier product incorrectly marked fully metered.
        for product in result["products"]:
            if "budget" in product:
                product["context_management"] = monitor.context.report(product["product"])
                product["budget"] = qualify_context_metering(product["budget"], product["context_management"])
                _write(root / (product["product"] + ".json"), product)
        result["context_management"] = monitor.context.report()
        result.update(finished_at=datetime.now(timezone.utc).isoformat(), wall_time_ms=1000 * (time.perf_counter() - began),
                      participant_usage=latest_usage(monitor.usage), allocated_products=len(schedule),
                      completed_products=sum(p["status"] == "CAPTURED_UNGRADED" for p in result["products"]))
        for name, value in {"calls.json": transport.calls if transport else [], "visible-history.json": monitor.visible,
                "usage-events.json": monitor.usage, "invalid-routes.json": monitor.invalid,
                "budget-audit.json": budget.audit(), "context-management.json": result["context_management"],
                "result.json": result}.items():
            _write(root / name, value)
        if broker:
            _write(root / "broker-audit.json", broker.audit())
    return result
