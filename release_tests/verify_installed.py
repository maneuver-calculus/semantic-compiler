"""Bounded validation of a non-editable maneuver-calculus wheel installation.

Run this script with the installed environment's Python, from any directory.
Checks import only installed modules; no repository path is added to sys.path.
Existing examples and commands are reused, with no external provider calls.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import textwrap
import time


EXPECTED_VERSION = "0.1.0a3"
PYTHON_FLAGS = ["-I", "-B", "-X", "utf8"]

COMMON = """
import json
from pathlib import Path
import sys

out = Path(sys.argv[1])

def require(condition, message):
    if not condition:
        raise ValueError(message)

def save(name, value):
    (out / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\\n', encoding='utf-8')
"""

ASSETS = r"""
import base64
import hashlib
from importlib import import_module, metadata
from importlib.resources import files
import re
import sysconfig

expected_dependencies = {
    'html5rdf': '1.2.1', 'owlrl': '7.6.2', 'packaging': '26.3',
    'prettytable': '3.18.0', 'pyparsing': '3.3.3', 'pyshacl': '0.40.1',
    'rdflib': '7.6.0', 'wcwidth': '0.9.2',
}
require(sys.version_info >= (3, 12), 'Python 3.12 or newer is required')
require(sys.prefix != sys.base_prefix, 'Use a fresh virtual environment')
dist = metadata.distribution('maneuver-calculus')
require(dist.version == '0.1.0a3', 'Unexpected distribution version: ' + dist.version)
prefix = Path(sys.prefix).resolve()
sites = {Path(sysconfig.get_path(key)).resolve() for key in ('purelib', 'platlib')}
require(all(path.is_relative_to(prefix) for path in sites), 'Site-packages is outside this environment')
require(Path(dist.locate_file('')).resolve() in sites, 'Distribution metadata is outside this environment')

def normalized(name):
    return re.sub(r'[-_.]+', '-', name).lower()

require('Requires-Dist' not in dist.metadata and 'Provides-Extra' not in dist.metadata,
        'Public dependency or extra detected')
expected_dependencies = expected_dependencies if profile == 'ontology' else {}
dependencies = {normalized(d.metadata['Name']): d.version for d in metadata.distributions()
                if normalized(d.metadata['Name']) not in {'pip', 'maneuver-calculus'}}
require(dependencies == expected_dependencies, 'Unexpected environment for '+profile+': '+repr(dependencies))

distribution_files = tuple(dist.files or ())
legacy_runtime_packages = {'_legacy_v010', '_legacy_v020', '_legacy_v030'}
legacy_entries = [str(member) for member in distribution_files
                  if any(part in legacy_runtime_packages for part in member.parts)]
require(not legacy_entries, 'Historical ontology runtimes remain in wheel RECORD: ' + repr(legacy_entries))

module_paths = {}
for name in (
    'mc_mvp', 'mc_rules_visibility', 'mc_world', 'mc_world.pipeline',
    'mc_ontology', 'mc_adapter', 'mc_practitioner',
    'research_swss.capture', 'research_swss.store', 'research_swss.exchange',
    'author_case', 'mc_atlas', 'mc_corpus',
):
    module = import_module(name)
    path = Path(module.__file__).resolve()
    site = next((site for site in sites if path.is_relative_to(site)), None)
    require(site is not None, 'Module imported outside installed site-packages: ' + name)
    module_paths[name] = path.relative_to(site).as_posix()
require(not any(Path(value).name == 'semantic_core' for value in sys.path if value),
        'An import added the source semantic_core directory to sys.path')

record_files = 0
for member in distribution_files:
    if member.hash is None:
        continue
    require(member.hash.mode == 'sha256', 'Unexpected wheel RECORD hash algorithm')
    path = Path(dist.locate_file(member))
    actual = base64.urlsafe_b64encode(hashlib.sha256(path.read_bytes()).digest()).rstrip(b'=').decode('ascii')
    require(actual == member.hash.value, 'Installed wheel RECORD mismatch: ' + str(member))
    record_files += 1
require(record_files > 0, 'Installed distribution has no hashed RECORD entries')

expected_profile = {
    'id': 'MC-SPEC/0.4.20+mc-core/0.4.20.2+mc-ontology/0.5.0-alpha.2-public.2',
    'digest': 'f1a2c0b130fa473a75f5cbc40d54894dbf3de6f5cb498c54cc0913a8d91565ec',
}
root = files('mc_ontology')
require(not any(root.joinpath(name).is_dir() for name in legacy_runtime_packages),
        'Historical ontology runtime directories remain in the installed package')
raw = root.joinpath('sources', 'manifest.json').read_bytes()
manifest = json.loads(raw)
require(hashlib.sha256(raw).hexdigest() == expected_profile['digest'], 'Source manifest identity mismatch')
require(manifest['target'] == expected_profile['id'], 'Source profile identity mismatch')
require(len(manifest['files']) == 140, 'Unexpected current ontology source asset count')
for relative, expected in manifest['files'].items():
    actual = hashlib.sha256(root.joinpath('sources', *relative.split('/')).read_bytes()).hexdigest()
    require(actual == expected, 'Ontology source hash mismatch: ' + relative)
require(import_module('mc_ontology.package').locked_profile() == expected_profile,
        'Current runtime source profile differs')

from mc_ontology import ONTOLOGY_CORE_VERSION
from mc_ontology.package import package
require(ONTOLOGY_CORE_VERSION == 'mc-ontology-core/0.3.1-public.2', 'Unexpected ontology runtime identity')
require(not set(sys.modules).intersection({'rdflib','owlrl','pyshacl'}), 'Eager provider import')
if profile == 'ontology':
    loaded = package()
    require(len(loaded.core) == 9109, 'Ontology core graph differs from the existing package')
    require(len(loaded.shapes) == 1929, 'Ontology shapes differ from the existing package')

from mc_mvp import Compiler, History
from mc_mvp.fixtures import context

rejected_historical_engine_versions = []
for version in ('mc-ontology-core/0.1.0-public.2', 'mc-ontology-core/0.2.0-public.2',
                'mc-ontology-core/0.3.0-public.2'):
    history = History()
    old_context = context([])
    old_context['ontology'] = expected_profile
    old_context['versions'].update(core=version, ontology=expected_profile['id'])
    history.append('context', old_context, record_time=0)
    try:
        Compiler().compile(history, evaluation_time=0)
    except ValueError as error:
        require('unsupported historical engine version' in str(error),
                'Unexpected historical-version rejection: ' + str(error))
    else:
        raise ValueError('Historical ontology engine was accepted: ' + version)
    rejected_historical_engine_versions.append(version)

save('installed-assets.json', {
    'distribution': dist.metadata['Name'], 'version': dist.version,
    'python': sys.version, 'dependencies': dependencies,
    'installed_module_paths': module_paths, 'record_hashes_verified': record_files,
    'ontology_profile': expected_profile, 'ontology_compiler': ONTOLOGY_CORE_VERSION,
    'source_assets': {'mc_ontology': len(manifest['files'])},
    'historical_ontology_runtimes_included': False, 'legacy_record_entries': len(legacy_entries),
    'rejected_historical_engine_versions': rejected_historical_engine_versions,
    'profile': profile, 'requires_dist': [], 'provides_extra': [],
    'core_triples': len(loaded.core) if profile == 'ontology' else None,
    'shape_triples': len(loaded.shapes) if profile == 'ontology' else None,
    'full_ontology_verified': False, 'provider_calls': 0,
})
print('Installed imports, dependency pins, wheel RECORD, current ontology assets and historical-version rejection passed')
"""

BOUNDARY = r"""
from mc_ontology import OntologyDependencyError, locked_profile, compile_records
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession
from mc_mvp import History
import pkgutil
from importlib import import_module
import mc_ontology
for item in pkgutil.iter_modules(mc_ontology.__path__):
    if not item.name.startswith('_'):
        import_module("mc_ontology." + item.name)
require(not set(mc_ontology.TESTED).intersection(sys.modules), "Unexpected dependency during discovery")
world = WorldSession(out / "standard-world", ScriptedExtractor({}))
first = world.advance([], evaluation_time=1, checkpoint="first")
world.advance([], evaluation_time=2, checkpoint="next")
require(History(world.path).replay(first["snapshot_id"])["semantic_digest"] ==
        first["world"]["semantic_digest"], "Unexpected maintained-world replay")
before = world.path.read_bytes()
for action in [lambda: compile_records([], evaluation_time=1, profile=locked_profile()),
               lambda: world.admit_ontology("", source_id="test", context="urn:test", evaluation_time=3)]:
    try:
        action()
    except OntologyDependencyError as error:
        require(set(error.missing) == set(mc_ontology.TESTED), "Incomplete missing dependency list")
        require(isinstance(error.__cause__, ModuleNotFoundError), "Missing import cause")
    else:
        raise AssertionError("Ontology execution must fail without its dependencies")
    require(world.path.read_bytes() == before, "World changed before dependency failure")
print("Standard world, replay, lazy discovery and atomic dependency refusal passed")
"""

AUTHOR = """
from importlib.resources import files
import runpy

source = files('mc_ontology').joinpath('examples', 'required-yields.ttl')
requests = out / 'required-yields-requests.json'
requests.write_text(json.dumps([{
    'operation': 'required_yields',
    'record': 'urn:required-yields:test:source',
    'library_scope': 'urn:required-yields:test:scope',
}], indent=2) + '\\n', encoding='utf-8')
# Run the existing module in this already-isolated direct child on every platform.
# The fixture is used unchanged; no repository location is consulted.
sys.argv = [
    'author_case',
    '--source', str(source), '--requests', str(requests),
    '--context', 'urn:alpha:independent-context', '--at', '10',
    '--out', str(out / 'authored-case'),
]
runpy.run_module('author_case', run_name='__main__', alter_sys=True)
"""

MAPPING = """
from mc_atlas import MappingProject, examples, read_atlas
from mc_corpus.catalog import load
load()
counts = {}
for item in examples():
    t = item["technique"]
    project = MappingProject(t, out / "maps")
    project.copy_example()
    require(project.preview().is_file(), "Missing draft preview")
    from mc_atlas.presentation import HTML_NOTICE, LICENSE
    from hashlib import sha256
    require(sha256(LICENSE.encode()).hexdigest() == "738144f7fb054722a4ef9d3367c51710341dc12fc574c6ac3a41daaaecd8bf5e",
            "Wrong Enterprise redistribution terms")
    original = (project.release() / "map.html").read_text(encoding="utf-8")
    require(project.render(out / (t + ".html")).read_text(encoding="utf-8") ==
            original.replace("</footer>", HTML_NOTICE + "</footer>"),
            "Changed connected map for " + t)
    data = read_atlas(project.export(out / (t + ".json")))
    require(data == project.atlas(), "Mapping export changed")
    group, = data["techniques"]
    counts[t] = [len(group["procedures"]), len(group["cores"]), group["counts"]["memberships"],
                 group["counts"]["unplaced"], group["counts"]["citation_edges"]]
require(counts == {"T1082": [437, 12, 552, 3, 616], "T1124": [104, 9, 150, 2, 119],
                   "T1614.001": [42, 5, 66, 1, 49]}, "Unexpected example census")
save("mapping-examples.json", counts)
"""

RESEARCH_RESTORE = """
from importlib.resources import files
from research_swss.exchange import export_world, import_world
from research_swss.server import STATIC
from research_swss.store import ResearchStore

store = ResearchStore(out / 'research-world')
original = store.all_records()
require(len(original) == 89, 'Bundled Research SWSS initialization record count differs')
payload = export_world(store)
(out / 'research-world-export.zip').write_bytes(payload)
import_world(payload, out / 'research-world-restored')
restored = ResearchStore(out / 'research-world-restored')
key = lambda row: (row['id'], row['revision'])
require(sorted(original, key=key) == sorted(restored.all_records(), key=key),
        'Research SWSS records differ after export and restore')
assets = files('research_swss')
static_files = sorted({value[0] for value in STATIC.values()})
for name in static_files:
    require(bool(assets.joinpath('static', name).read_bytes()), 'Missing UI asset: ' + name)
for name in ('ancestry-core.js', 'oracle.json'):
    require(bool(assets.joinpath('fixtures', 'witness', name).read_bytes()), 'Missing witness asset: ' + name)
save('research-restoration.json', {
    'records': len(original), 'exact_record_restoration': True,
    'static_assets': static_files, 'fixture_initialization': 'existing bundled synthetic and curator fixtures',
    'provider_calls': 0,
})
print('Research SWSS bundled initialization, exact export/restore and UI assets passed')
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_native(out):
    result = read_json(out / "native" / "summary.json")
    require(result["incremental_equals_full"] is True, "Native incremental/full mismatch")
    require(result["prefix_replay"] is True, "Native saved-prefix replay mismatch")
    require(result["source_type"] == "DRY_RUN_STUB", "Native fixture lost its synthetic qualification")
    return result


def verify_authored(out):
    case = out / "authored-case"
    snapshot = read_json(case / "snapshot-01.json")
    query = read_json(case / "query-01.json")
    incident = read_json(case / "incident-01.json")
    require(snapshot["world"]["ontology"]["compiler"] == "mc-ontology-core/0.3.1-public.2",
            "Authored workflow selected another compiler")
    require(query["validation"]["conforms"] is True, "Authored source did not conform")
    result = query["contexts"][0]["analyses"][0]["result"]
    require(result["required_patterns"] == ["urn:required-yields:test:yielded"],
            "Existing required-yields example returned different required patterns")
    require(result["patterns"][0]["lost_continuations"] == ["urn:required-yields:test:target"],
            "Existing required-yields example returned different lost continuations")
    require(incident["snapshot_id"] == snapshot["snapshot_id"], "Projection snapshot mismatch")
    require(incident["capture"]["frozen"] is True, "Incident projection is not frozen")
    return {"snapshot_id": snapshot["snapshot_id"], "required_patterns": result["required_patterns"],
            "lost_continuations": result["patterns"][0]["lost_continuations"], "provider_calls": 0}


def verify_replay(out):
    results = read_json(out / "authored-case" / "replay.json")
    require(len(results) == 1, "Expected one existing authored-case snapshot")
    require(results[0]["equal"] is True, "Fresh-process ontology replay mismatch")
    require(results[0]["compiler"] == "mc-ontology-core/0.3.1-public.2", "Replay compiler mismatch")
    return {"snapshots": 1, "equal": True, "fresh_process": True}


def code_command(code, out):
    return [sys.executable, *PYTHON_FLAGS, "-c", textwrap.dedent(COMMON + code), str(out)]


def positive_seconds(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("Timeout must be a finite positive number")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("standard", "ontology"), default="standard")
    parser.add_argument("--out", type=Path, required=True, help="fresh output directory")
    parser.add_argument("--timeout-seconds", type=positive_seconds, default=60.0,
                        help="maximum seconds per check (default: 60)")
    parser.add_argument("--total-timeout-seconds", type=positive_seconds, default=120.0,
                        help="shared budget for all checks (default: 120)")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        parser.error("--out must be a fresh directory")
    out.mkdir(parents=True)
    logs = out / "logs"
    logs.mkdir()
    python = [sys.executable, *PYTHON_FLAGS]
    checks = [
        ("installed_assets", code_command("profile = " + repr(args.profile) + "\n" + ASSETS, out), (),
         lambda root: read_json(root / "installed-assets.json")),
        ("mapping_examples", code_command(MAPPING, out), (),
         lambda root: read_json(root / "mapping-examples.json")),
        ("native_demo", [*python, "-m", "mc_mvp", "demo", "--output", str(out / "native")], (), verify_native),
        ("ontology_authored", code_command(AUTHOR, out), (), verify_authored),
        ("ontology_replay", [*python, "-m", "author_case", "--replay", str(out / "authored-case")],
         ("ontology_authored",), verify_replay),
        ("research_init", [*python, "-m", "research_swss", "--world", str(out / "research-world"), "init"],
         (), None),
        ("research_restore", code_command(RESEARCH_RESTORE, out), ("research_init",),
         lambda root: read_json(root / "research-restoration.json")),
    ]

    checks.append(("enterprise", code_command("from mc_atlas import MappingCorpus; print(MappingCorpus().verify())", out), (), None))
    if args.profile == "standard":
        checks = [item for item in checks if not item[0].startswith("ontology_")]
        checks.append(("dependency_boundary", code_command(BOUNDARY, out), (), None))

    def clean(value):
        if isinstance(value, bytes):
            value = value.decode("utf-8", errors="replace")
        value = value or ""
        for actual, replacement in sorted(
            ((str(out), "<OUTPUT>"), (sys.executable, "<ENV_PYTHON>"), (sys.prefix, "<ENV>")),
            key=lambda item: len(item[0]), reverse=True,
        ):
            value = value.replace(actual, replacement)
        return value

    started = time.monotonic()
    deadline = started + args.total_timeout_seconds
    results = []
    statuses = {}
    for name, command, dependencies, validate in checks:
        remaining = deadline - time.monotonic()
        displayed = list(command)
        if "-c" in displayed:
            displayed[displayed.index("-c") + 1] = "<inline installation validation>"
        row = {"name": name, "command": [clean(part) for part in displayed]}
        if remaining <= 0:
            row.update(status="SKIPPED", reason="total_budget_exhausted", duration_seconds=0.0)
        elif any(statuses.get(dependency) != "PASS" for dependency in dependencies):
            row.update(status="SKIPPED", reason="dependency_did_not_pass", dependencies=list(dependencies),
                       duration_seconds=0.0)
        else:
            limit = min(args.timeout_seconds, remaining)
            row["timeout_seconds"] = round(limit, 3)
            check_started = time.monotonic()
            stdout = stderr = ""
            try:
                completed = subprocess.run(command, cwd=out, capture_output=True, text=True,
                                           encoding="utf-8", errors="replace", timeout=limit, check=False)
                stdout, stderr = completed.stdout, completed.stderr
                row["exit_code"] = completed.returncode
                require(completed.returncode == 0, "Check process returned nonzero")
                if validate is not None:
                    row["result"] = validate(out)
                row["status"] = "PASS"
            except subprocess.TimeoutExpired as error:
                stdout, stderr = error.stdout, error.stderr
                row.update(status="TIMEOUT", error="Check exceeded its allotted time; direct child killed and reaped")
            except Exception as error:
                row.update(status="FAIL", error=clean(type(error).__name__ + ": " + str(error)))
            row["duration_seconds"] = round(time.monotonic() - check_started, 3)
            for stream, value in (("stdout", stdout), ("stderr", stderr)):
                path = logs / (name + "." + stream + ".txt")
                path.write_text(clean(value), encoding="utf-8")
                row[stream] = path.relative_to(out).as_posix()
        statuses[name] = row["status"]
        results.append(row)
        print(f"{name}: {row['status']} ({row['duration_seconds']:.3f}s)", flush=True)

    passed = all(row["status"] == "PASS" for row in results)
    report = {
        "distribution": "maneuver-calculus", "version": EXPECTED_VERSION, "profile": args.profile,
        "status": "PASS" if passed else "INCOMPLETE_OR_FAILED",
        "duration_seconds": round(time.monotonic() - started, 3),
        "per_check_timeout_seconds": args.timeout_seconds,
        "total_timeout_seconds": args.total_timeout_seconds,
        "checks": results, "provider_calls": 0, "full_ontology_verified": False,
        "scope": "Installed APIs, runtime assets and existing developer workflows; no full semantic regression suite",
        "isolation": "Fresh output cwd; child Python uses -I -B -X utf8; no repository import-path bootstrap",
        "timeout_cleanup": "Known checks create one direct child each; subprocess.run kills and reaps it on timeout",
    }
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("INSTALLED_PACKAGE_CHECKS_PASSED" if passed else "INSTALLED_PACKAGE_CHECKS_INCOMPLETE_OR_FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
