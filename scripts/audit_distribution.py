"""Compare distribution members to the public manifest and enforce the runtime boundary."""
import argparse
import re
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = set("mc_adapter mc_atlas mc_corpus mc_mvp mc_ontology mc_practitioner "
               "mc_rules_visibility mc_world research_swss".split())
ARCHIVES = {"semantic_core/mc_atlas/data/enterprise.zip",
            *("release_tests/mapping/packets/" + i + "-map.zip" for i in ("T1082", "T1124", "T1614.001"))}
DEPENDENCIES = {"rdflib", "owlrl", "pyshacl"}
METADATA = {"METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt",
            "licenses/LICENSE", "licenses/NOTICE"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


# Reviewed module dispatch and one archival file loader. Re-review on change.
DYNAMIC = {
    'mc_adapter/verify.py': '5d12579c0b01d6ad5a5053b9fa48e57cac3aab67db01ce8d728cfc2a8ad11ba7',
    'mc_ontology/__init__.py': '46d107d299fab6948a189c351dad03380fa69951860d8c3356703f2859d3ea77',
    'mc_ontology/_engine/runtime.py': 'a1e9c8a498d61ca659ca8a8cce319d1da7820ca7f51c1d6d4dc32636ad32bcf4',
    'mc_ontology/_engine/contracts.py': '2acb6c623a5fe9213d025de9faf64192a03b421518bd62eb8ba88649f2ab5f6c',
}


def check_imports(name, raw):
    """Check static and literal dynamic imports. Nonliteral dispatch is reviewed separately."""
    if re.search(r'\b(import_module|__import__|spec_from_file_location|SourceFileLoader|exec_module|load_module|run_path|run_module|CDLL|PyDLL|find_spec)\b', raw.decode() if isinstance(raw, bytes) else raw):
        require(isinstance(raw, bytes) and sha256(raw).hexdigest() == DYNAMIC.get(name),
                'Unreviewed dynamic loader: '+name)
    imports = set()
    for n in ast.walk(ast.parse(raw, filename=name)):
        if isinstance(n, ast.Import):
            imports.update(a.name.partition(".")[0] for a in n.names)
        if isinstance(n, ast.ImportFrom) and not n.level:
            imports.add(n.module.partition(".")[0])
        if isinstance(n, ast.Call) and n.args and (getattr(n.func, 'attr', None) or
                getattr(n.func, 'id', None)) in {'import_module', '__import__'}:
            mod = n.args[0]
            if isinstance(mod, ast.Constant) and isinstance(mod.value, str) and not mod.value.startswith('.'):
                imports.add(mod.value.partition('.')[0])
    extra = imports - PACKAGES - sys.stdlib_module_names - {"author_case"}
    if name.startswith(("mc_ontology/_engine/", "mc_ontology/sources/")):
        extra -= DEPENDENCIES
    require(not extra, f"Unexpected imports in {name}: {sorted(extra)}")


def check_file(name, data, mode):
    path = Path(name)
    require(path.name.casefold() not in {'sitecustomize.py', 'usercustomize.py'}, name)
    require(not mode & 0o111, f"Executable file: {name}")
    require(not any(part.lower() in {'vendor', 'vendored', '_vendor', '__pycache__', 'node_modules',
                                    '.venv', 'site-packages', '.git'} for part in path.parts), name)
    require(path.suffix.lower() not in {'.db', '.sqlite', '.sqlite3', '.log', '.env', '.pyc',
            '.pyd', '.so', '.exe', '.dylib', '.dll', '.whl', '.pth', '.pyo', '.pem', '.key'}, name)
    if name in ARCHIVES:
        return
    require(b'\0' not in data and not data.startswith((b'PK\x03\x04', b'\x7fELF', b'SQLite format 3')), name)
    data.decode("utf-8")


def audit(folder):
    sys.path.insert(0, str(ROOT/'scripts'))
    import archives
    import lock_guard
    lock_guard.inventory(ROOT/'locks')
    manifest = json.loads((ROOT / "MANIFEST.json").read_bytes())
    expected = {k: v["sha256"] for k, v in manifest["files"].items()
                if not k.startswith("verification/") or k == "verification/README.md"}
    expected["MANIFEST.json"] = sha256((ROOT / "MANIFEST.json").read_bytes()).hexdigest()
    runtime = {k.removeprefix("semantic_core/"): v for k, v in expected.items()
               if k == "author_case.py" or (k.startswith("semantic_core/") and k.split('/')[1] in PACKAGES
                  and not (k.split('/')[2] == 'tests' and k.split('/')[1] != 'mc_ontology'))}
    seen = set()
    source, = folder.glob('*.tar.gz')
    with tarfile.open(source) as archive:
        for entry in archive:
            if entry.isdir():
                continue
            name = entry.name.split('/', 1)[1]
            require(entry.isfile() and name not in seen, name)
            seen.add(name)
            data = archive.extractfile(entry).read()
            check_file(name, data, entry.mode)
            if name in expected:
                require(sha256(data).hexdigest() == expected[name], name)
            else:
                require(name in {'PKG-INFO', 'setup.cfg'} or
                        (name.startswith('maneuver_calculus.egg-info/') and
                         name.split('/', 1)[1] in {'PKG-INFO', 'SOURCES.txt', 'dependency_links.txt',
                                                 'entry_points.txt', 'top_level.txt'}), name)
    require(expected.keys() <= seen, f"Missing source files: {expected.keys() - seen}")
    wheel, = folder.glob('*.whl')
    checked = set()
    archives.check(source, wheel, {n:(ROOT/n).read_bytes() for n in expected})
    with zipfile.ZipFile(wheel) as archive:
        require(len(set(archive.namelist())) == len(archive.namelist()), "Duplicate wheel entries")
        for item in archive.infolist():
            name = item.filename
            data = archive.read(item)
            check_file("semantic_core/" + name, data, item.external_attr >> 16)
            if name not in runtime:
                prefix, _, relative = name.partition('/')
                require(prefix == wheel.name.split('-py3-')[0]+'.dist-info' and relative in METADATA, name)
                continue
            checked.add(name)
            require(sha256(data).hexdigest() == runtime[name], name)
            if name.endswith('.py'):
                check_imports(name, data)
    require(checked == runtime.keys(), f"Missing runtime files: {runtime.keys() - checked}")
    print(json.dumps(dict(status="PASS", source=len(expected), runtime=len(runtime),
                          python=sum(n.endswith(".py") for n in runtime), archives=sorted(ARCHIVES))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    audit(parser.parse_args().directory)
