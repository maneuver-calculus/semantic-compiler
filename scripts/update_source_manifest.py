"""Record or check the public derivative without rewriting preserved r5 evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "provenance/r5/MANIFEST.json"
PARENT_SHA256 = "42a72bd50188145364da698a6babcb5342a26a8abee69d8cb232d7dd47cad99a"
IDENTITY = "mc-research-alpha-2026-10-20-r5-public-repository"
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
DISTRIBUTION = {k: PROJECT[k] for k in ("name", "version")}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate tracked inventory without writing")
    args = parser.parse_args()
    parent_bytes = PARENT.read_bytes()
    if sha(parent_bytes) != PARENT_SHA256:
        raise ValueError("Preserved parent inventory changed")
    parent = json.loads(parent_bytes)
    names = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=ROOT
    ).decode("utf-8").split("\0")
    names = sorted(name for name in names if name)
    if "MANIFEST.json" not in names or "CHANGES.json" not in names:
        raise ValueError("Stage the intended source files before updating the manifest")
    if args.check:
        current = json.loads((ROOT / "MANIFEST.json").read_bytes())
        if current.get("python_distribution") != DISTRIBUTION:
            raise ValueError("Public manifest distribution differs from pyproject.toml")
        if current["ontology_source_manifest_sha256"] != sha((ROOT/'semantic_core/mc_ontology/sources/manifest.json').read_bytes()):
            raise ValueError("Ontology profile digest differs from source manifest")
        expected = set(names) - {"MANIFEST.json"}
        if set(current["files"]) != expected:
            raise ValueError("Public manifest membership differs from tracked files")
        for name in sorted(expected):
            data = (ROOT / name).read_bytes()
            item = current["files"][name]
            if item["sha256"] != sha(data) or item["bytes"] != len(data):
                raise ValueError("Public manifest content differs: " + name)
        if current.get("parent_source_manifest_sha256") != PARENT_SHA256:
            raise ValueError("Public manifest parent identity differs")
        print(f"Public source inventory verified: {len(expected)} files")
        return
    changed = []
    for name in names:
        if name in ("MANIFEST.json", "CHANGES.json"):
            continue
        data = (ROOT / name).read_bytes()
        old = parent["files"].get(name)
        if old is None or old["sha256"] != sha(data):
            changed.append({
                "path": name, "change": "added" if old is None else "edited",
                "sha256": sha(data), "bytes": len(data),
                "parent_sha256": old["sha256"] if old else None,
            })
    removed = [
        {"parent_path_sha256": sha(name.encode("utf-8")),
         "parent_sha256": item["sha256"]}
        for name, item in parent["files"].items() if name not in names
    ]
    write("CHANGES.json", {
        "distribution": IDENTITY,
        "parent_source_manifest_sha256": PARENT_SHA256,
        "change_scope": "Public repository, packaging, CI, maneuver mapping library, Enterprise Navigator, reviewed examples, dependency-free packaging and profile tests. Release 4 adds the reviewed typed mapping, historical producer, offline validation and agent-authored reports.",
        "changed_payloads": changed,
        "removed_payloads": removed,
        "excluded_from_change_list": ["MANIFEST.json", "CHANGES.json"],
    })
    manifest = {key: value for key, value in parent.items() if key != "files"}
    manifest.update(
        distribution=IDENTITY,
        python_distribution=DISTRIBUTION,
        ontology_source_manifest_sha256=sha((ROOT/'semantic_core/mc_ontology/sources/manifest.json').read_bytes()),
        components={**parent["components"], "mapping": "mc-tag-review/1 + mc-tag-atlas/1",
                    "navigator": "mc-implementation-evidence/1",
                    "producer": "mc-production/1", "agent_workflow": "mc-report-agent/1",
                    "typed_mapping": json.loads((ROOT / "semantic_core/mc_atlas/data/r4/summary.json").read_bytes())["overlay_sha256"],
                    "enterprise": json.loads((ROOT / "semantic_core/mc_atlas/data/enterprise-manifest.json").read_bytes())["release"]},
        parent_distribution=parent["distribution"],
        parent_manifest_sha256=PARENT_SHA256,
        parent_archive_sha256="78e333e3a82f3474b3ba6d9ec80d07ffab5857833769ed364c59158fc9d1bf41",
        parent_source_manifest_sha256=PARENT_SHA256,
        publication_status="Research alpha. Consult the tagged release and index for publication status.",
        change_scope="Added mapping, Enterprise corpus, Navigator, Release 4 typed selection, historical production and agent-authored report replay. Separated provider loading from frozen execution and retained source identities.",
        runtime_behavior_changes_by_packaging=True,
        runtime_behavior_change_scope="Adds mc_atlas, mc_corpus and mc-map. Explicit ontology dependencies, early admission checks and explicit adapter baseline injection.",
        files={},
    )
    for name in names:
        if name == "MANIFEST.json":
            continue
        data = (ROOT / name).read_bytes()
        old = parent["files"].get(name)
        manifest["files"][name] = {
            "sha256": sha(data), "bytes": len(data),
            "origin": "r5-byte-identical" if old and old["sha256"] == sha(data) else "public-repository-derivative",
            "parent_sha256": old["sha256"] if old else None,
        }
    write("MANIFEST.json", manifest)
    print(f"Public source manifest: {len(manifest['files'])} files; {len(changed)} changed or added")


if __name__ == "__main__":
    main()
