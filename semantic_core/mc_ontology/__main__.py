"""Inspect the consumer-managed environment without installing anything."""
import argparse
from importlib import metadata
import json
from . import TESTED, OntologyDependencyError, require_ontology


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        require_ontology()
    except OntologyDependencyError as error:
        parser.exit(1, str(error) + "\n")
    actual = {name: metadata.version(name) for name in TESTED}
    print(json.dumps(dict(installed=actual, matches_tested_versions=actual == TESTED), indent=2))
    return int(actual != TESTED)


if __name__ == "__main__":
    raise SystemExit(main())
