"""Bind the exact two MC files to a release run. No network, Git, extraction or upload."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

REPO = "maneuver-calculus/semantic-compiler"
ALPHA = r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)a(?:0|[1-9]\d*)"
HEX = r"[0-9a-f]{64}"


def check(value, expression):
    if type(value) is not str or not re.fullmatch(expression, value, re.ASCII):
        raise ValueError("invalid release identity")
    return value


def names(version):
    stem = "maneuver_calculus-" + check(version, ALPHA)
    return stem + "-py3-none-any.whl", stem + ".tar.gz"


def snapshot(dist, version, commit, run_id, artifact_id):
    """Call only after the metadata, source and artifact checks have passed."""
    expected = names(version)
    if (dist.is_symlink() or not dist.is_dir()
            or {p.name for p in dist.iterdir()} != set(expected)):
        raise ValueError("unexpected file set")
    files = {}
    for name in expected:
        path = dist / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
            raise ValueError("expected regular nonempty files")
        with path.open("rb") as src:
            files[name] = hashlib.file_digest(src, "sha256").hexdigest()
    return {
        "schema": 1, "repository": REPO, "project": "maneuver-calculus",
        "version": version, "tag": "v" + version,
        "commit": check(commit, r"[0-9a-f]{40}"),
        "run_id": check(run_id, r"[1-9]\d*"), "attempt": 1,
        "artifact_id": check(artifact_id, r"[1-9]\d*"), "sha256": files,
    }


def encode(receipt):
    return (json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def verify(receipt, expected_digest, **context):
    """The expected digest must come from the reviewed run summary, outside dist."""
    if receipt.is_symlink() or not receipt.is_file() or receipt.stat().st_size > 4096:
        raise ValueError("invalid receipt")
    raw = receipt.read_bytes()
    if digest(raw) != check(expected_digest, HEX):
        raise ValueError("wrong receipt digest")
    actual = snapshot(**context)
    if encode(actual) != raw:
        raise ValueError("wrong context or changed bytes")
    return actual


def remote_status(expected, rows):
    """Rows are (filename, sha256) pairs from a successful, complete remote listing."""
    found = set()
    for name, sha in rows:
        if name in found or name not in expected or expected[name] != check(sha, HEX):
            raise ValueError("remote conflict")
        found.add(name)
    if not found:
        return "absent"
    return "exact" if found == expected.keys() else "partial"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["record", "verify"])
    parser.add_argument("--dist", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    for field in ("version", "commit", "run-id", "artifact-id"):
        parser.add_argument("--" + field, required=True)
    parser.add_argument("--expected-digest")
    ctx = vars(parser.parse_args())
    mode, path, pin = (ctx.pop(k) for k in ("mode", "receipt", "expected_digest"))
    if mode == "verify":
        info = verify(path, pin, **ctx)
    else:
        if pin is not None or path.resolve().is_relative_to(ctx["dist"].resolve()):
            raise ValueError("invalid record target")
        info = snapshot(**ctx)
        with path.open("xb") as dst:
            dst.write(encode(info))
    wheel, source = names(info["version"])
    print("wheel_sha256=" + info["sha256"][wheel])
    print("sdist_sha256=" + info["sha256"][source])
    print("receipt_sha256=" + digest(encode(info)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError):
        sys.exit("STOP: release files, receipt or identity failed verification")
