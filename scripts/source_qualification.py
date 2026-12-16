"""Source-only reuse for a protected dispatch at the exact main CI commit."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone

REPO = "maneuver-calculus/semantic-compiler"
ROOT = Path(__file__).resolve().parents[1]
LANES = ("native", "browser", "conformance", "world0", "world1", "world2", "world3")
MAX_AGE = 6 * 3600
HEX = r"[a-f0-9]{64}"
MAIN = "refs/heads/main"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def output(key, value):
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as f:
        print(f"{key}={value}", file=f)


def fingerprint():
    # Exact Git commit binds code, tests, discovery, manifests, locks, and workflow.
    env = os.environ
    keys = ("GITHUB_SHA", "ImageOS", "ImageVersion", "RUNNER_ARCH", "RUNNER_OS")
    if not all(env.get(k) for k in keys) or env["RUNNER_OS"] != "Linux":
        return "unknown"
    def command(*args):
        return subprocess.check_output(args, text=True, timeout=10, cwd=ROOT).strip()
    try:
        if command("git", "rev-parse", "HEAD") != env["GITHUB_SHA"]:
            return "unknown"
        values = [env[k] for k in keys] + [
            sys.version, hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
            command("node", "--version"), command("npm", "--version"),
            command("google-chrome", "--version")]
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    if not all(values):
        return "unknown"
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def caller(env):
    need(env["GITHUB_REPOSITORY"] == REPO and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
         and env["GITHUB_REF"] == MAIN and env["GITHUB_REF_PROTECTED"] == "true"
         and env["GITHUB_RUN_ATTEMPT"] == "1"
         and env["GITHUB_WORKFLOW_REF"] == f"{REPO}/.github/workflows/publish.yml@{MAIN}"
         and env["GITHUB_WORKFLOW_SHA"] == env["GITHUB_SHA"]
         and re.fullmatch("[0-9a-f]{40}", env["GITHUB_SHA"]), "caller identity")


def verify(env, context, get, now):
    caller(env)
    need(env.get("FORCE_FULL") == "false", "fresh source requested or selection missing")
    need(re.fullmatch(HEX, context), "runner identity unavailable")
    sha = env["GITHUB_SHA"]
    branch = get("branches/main")
    need(branch["protected"] is True and branch["commit"]["sha"] == sha, "main drift")
    route = "actions/workflows/ci.yml"
    workflow = get(route)
    path = ".github/workflows/ci.yml"
    need(workflow["path"] == path and workflow["state"] == "active", "wrong producer")
    run, = get(route + "/runs?branch=main&event=push&per_page=1")["workflow_runs"]
    run_id = str(run["id"])
    need(re.fullmatch("[1-9][0-9]*", run_id) and run_id == env["MAIN_CI"],
         "main run changed")
    need(run["repository"]["full_name"] == run["head_repository"]["full_name"] == REPO
         and run["repository"]["id"] == run["head_repository"]["id"] == int(env["GITHUB_REPOSITORY_ID"])
         and run["path"] == path and run["workflow_id"] == workflow["id"]
         and run["event"] == "push" and run["head_branch"] == "main"
         and run["head_sha"] == sha and run["run_attempt"] == 1
         and run["status"] == "completed" and run["conclusion"] == "success",
         "CI identity, attempt or conclusion")
    started = datetime.fromisoformat(run["created_at"])
    ended = datetime.fromisoformat(run["updated_at"])
    need(started <= ended <= now and (now-started).total_seconds() <= MAX_AGE, "stale CI")
    page = get(f"actions/runs/{run_id}/attempts/1/jobs?per_page=100")
    jobs = {j["name"]: j for j in page["jobs"]}
    need(len({j["id"] for j in page["jobs"]}) == len(jobs), "duplicate job ID")
    need(len(jobs) == len(page["jobs"]) == page["total_count"], "ambiguous job list")
    expected = {"Alpha release gate", "Source proof " + context,
                "distributions / Alpha checks"}
    expected.update(f"distributions / source ({lane})" for lane in LANES)
    need(expected <= jobs.keys(), "missing qualification or different runner")
    need(all(not name.startswith(("Source proof ", "distributions / source ("))
             or name in expected for name in jobs), "unexpected source evidence")
    for name in expected:
        job = jobs[name]
        need(job["run_id"] == run["id"] and job["run_attempt"] == 1
             and job["head_sha"] == sha and job["head_branch"] == "main"
             and job["status"] == "completed" and job["conclusion"] == "success",
             "incomplete job")
        if name.startswith("distributions / source ("):
            lane = name.split("(")[1][:-1]
            for step in ("Provision the isolated development environment",
                         "Run " + lane, "Record source result"):
                hit, = [s for s in job["steps"] if s["name"] == step]
                need(hit["status"] == "completed" and hit["conclusion"] == "success",
                     "source step did not pass")
    return f"{run_id}.{sha}.{context}"


def api(route):
    body = subprocess.check_output(
        ["gh", "api", "--method", "GET", f"repos/{REPO}/{route}"],
        timeout=15, stderr=subprocess.DEVNULL)
    return json.loads(body)


def decision(env, context, get, now):
    try:
        proof = verify(env, context, get, now)
    except (ValueError, KeyError, TypeError, IndexError, OverflowError,
            AttributeError, subprocess.SubprocessError, OSError) as exc:
        # Optional reuse can fail. The mandatory main CI check is separate.
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        return "", "Full source checks required. " + reason.replace("\n", " ")[:120]
    return proof, f"Reusing source checks from protected main CI {proof.split('.')[0]} at {env['GITHUB_SHA']}."


def aggregate(env, results, proof):
    active = {k:v for k,v in results.items() if v}
    if proof:
        caller(env)
        run, sha, context = proof.split(".")
        need(re.fullmatch("[1-9][0-9]*", run) and sha == env["GITHUB_SHA"]
             and re.fullmatch(HEX, context) and active == {"reuse": proof}, "invalid reuse")
        return "reused"
    need(set(active) == set(LANES) and all(v == "unknown" or re.fullmatch(HEX, v)
         for v in active.values()), "missing or invalid source result")
    if (env["GITHUB_EVENT_NAME"] == "push" and env["GITHUB_REF"] == MAIN
            and env.get("GITHUB_REF_PROTECTED") == "true" and env["GITHUB_RUN_ATTEMPT"] == "1"
            and env["GITHUB_REPOSITORY"] == REPO and len(set(active.values())) == 1):
        return active["native"]
    return "unavailable"


def main(mode):
    env = os.environ
    if mode == "plan":
        proof, message = decision(env, fingerprint(), api, datetime.now(timezone.utc))
        output("proof", proof)
        print(message)
        with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
            print(message, file=summary)
    elif mode == "context":
        output("context", fingerprint())
    elif mode == "gate":
        output("basis", aggregate(env, json.loads(env["RESULTS"]), env["PROOF"]))
    else:
        raise ValueError("unknown mode")


if __name__ == "__main__":
    main(sys.argv[1])
