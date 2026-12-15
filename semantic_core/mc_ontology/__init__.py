"""Dependency-free contracts and explicit access to the frozen RDF implementation."""
from hashlib import sha256
from importlib import import_module, metadata, util
import json
from pathlib import Path

from ._engine import ONTOLOGY_CORE_VERSION

SOURCES = Path(__file__).with_name("sources")
TESTED = {"rdflib": "7.6.0", "owlrl": "7.6.2", "pyshacl": "0.40.1",
          "pyparsing": "3.3.3", "html5rdf": "1.2.1", "packaging": "26.3",
          "prettytable": "3.18.0", "wcwidth": "0.9.2"}


class OntologyDependencyError(ImportError):
    """An explicitly selected ontology operation lacks a provider dependency."""

    def __init__(self, missing):
        self.missing = tuple(missing)
        names = ", ".join(f"{name} (tested {TESTED[name]})" for name in self.missing)
        super().__init__("Ontology execution requires " + names +
                         ". Supply the ontology environment described in DEPENDENCIES.md "
                         "and run python -m mc_ontology to check it.")


def locked_profile():
    """Verify the current source identity without initializing an RDF graph."""
    raw = (SOURCES / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    for name, expected in manifest["files"].items():
        path = SOURCES / name
        if not path.is_file() or sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("ontology source lock mismatch: " + name)
    return {"id": manifest["target"], "digest": sha256(raw).hexdigest()}


def require_ontology():
    """Prepare the implementation before mutation. Preserve unrelated failures."""
    try:
        for name in TESTED:
            import_module(name)
        # The runtime records the installed direct versions in every receipt.
        for name in ("rdflib", "owlrl", "pyshacl"):
            metadata.version(name)
    except (ModuleNotFoundError, metadata.PackageNotFoundError) as exc:
        missing = exc.name
        if missing not in TESTED:
            raise
        raise OntologyDependencyError(
            name for name in TESTED if name == missing or util.find_spec(name) is None
        ) from exc
    # Keep the assets at their public path. The engine hashes all its sibling
    # Python files into the semantic digest, so its original bytes stay together.
    from ._engine import package
    package.SOURCES = SOURCES
    from ._engine import runtime
    return runtime


def compile_records(events, *, evaluation_time, profile):
    return require_ontology().compile_records(events, evaluation_time=evaluation_time, profile=profile)


def _exports(module):
    """PEP 562 forwarding keeps established public submodule imports lazy."""
    def resolve(name):
        if name.startswith("__"):
            raise AttributeError(name)
        require_ontology()
        implementation = import_module("._engine." + module.rsplit(".", 1)[1], __name__)
        return getattr(implementation, name)
    return resolve
