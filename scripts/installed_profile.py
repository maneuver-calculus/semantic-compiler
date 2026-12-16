"""Run the existing installed MC verifier in a fresh off-tree Python 3.12 venv."""
import argparse
import os
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv

COMMON = {"installed_assets", "mapping_examples", "native_demo", "research_init",
          "research_restore", "enterprise", "typed_mapping"}
SPECIFIC = {"standard": {"dependency_boundary"}, "ontology": {"ontology_authored", "ontology_replay", "typed_pilot"}}


def validate(report, profile, version):
    if (report["distribution"], report["version"], report["profile"], report["status"]) != (
            "maneuver-calculus", version, profile, "PASS"):
        raise ValueError("wrong installed verification result")
    names = [item["name"] for item in report["checks"]]
    if (not (COMMON | SPECIFIC[profile]).issubset(names) or len(names) != len(set(names))
            or any(item["status"] != "PASS" for item in report["checks"])):
        raise ValueError("incomplete installed checks")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile", required=True, choices=SPECIFIC)
    p.add_argument("--verifier", required=True, type=Path)
    p.add_argument("--wheel", required=True, type=Path)
    p.add_argument("--sha256", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--wheelhouse", type=Path)
    p.add_argument("--lock", type=Path)
    p.add_argument('--mapping', type=Path)
    a = p.parse_args()
    if (a.profile == "ontology" and (not a.lock or not a.wheelhouse)) or (
            a.profile == "standard" and (a.lock or a.wheelhouse)):
        p.error("provide both --lock and --wheelhouse only for ontology")
    if (a.wheel.is_symlink() or not a.wheel.is_file()
            or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}a(?:0|[1-9][0-9]*)", a.version)
            or a.wheel.name != f"maneuver_calculus-{a.version}-py3-none-any.whl"):
        p.error("unexpected wheel")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        wheel = root / a.wheel.name
        shutil.copyfile(a.wheel, wheel)
        with wheel.open("rb") as src:
            if hashlib.file_digest(src, "sha256").hexdigest() != a.sha256:
                p.error("wheel hash mismatch")
        script = root / "verify_installed.py"
        shutil.copyfile(a.verifier, script)
        venv.create(root / "env", with_pip=True)
        python = root / "env" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        def run(*args):
            subprocess.run([python, "-I", "-B", "-X", "utf8", *args], cwd=root, check=True, timeout=420)
        pip = ["-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir"]
        install = pip + ["install", "--no-index", "--only-binary=:all:"]
        if a.profile == "ontology":
            run(*install, "--find-links", a.wheelhouse.resolve(strict=True),
                "--require-hashes", "-r", a.lock.resolve(strict=True))
        run(*install, wheel)
        run(*pip, "check")
        if a.profile == "ontology":
            run("-m", "mc_ontology")
        run(script, "--profile", a.profile, "--version", a.version, "--out", root / "result")
        report = json.loads((root / "result/report.json").read_text(encoding="utf-8"))
        validate(report, a.profile, a.version)
        if a.mapping:
            mapping = a.mapping.resolve(strict=True)
            run('-m', 'unittest', 'discover', '-s', mapping/'tests', '-v')
            run(mapping/'check_tag_replay.py')
            run('-m', 'mc_atlas.cli', 'report', 'instructions')
            run('-m', 'mc_atlas.cli', 'report', 'schema')
            if a.profile == 'ontology':
                run(mapping.parent/'check_r4_scopes.py', '-v')
            cli = python.with_name('mc-map.exe' if sys.platform == 'win32' else 'mc-map')
            subprocess.run([cli, 'examples'], cwd=root, check=True, timeout=120,
                           env=dict(os.environ, PYTHONUTF8='1'))
        print(f"PASS {a.profile} {len(report['checks'])} checks wheel_sha256={a.sha256}")


if __name__ == "__main__":
    main()
