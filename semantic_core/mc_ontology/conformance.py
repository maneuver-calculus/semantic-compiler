"""Evaluate frozen ontology fixtures using the consumer-supplied environment."""
import argparse
from . import _exports

__getattr__ = _exports("mc_ontology.conformance")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    return __getattr__("main")(["--output", args.output])


if __name__ == "__main__":
    raise SystemExit(main())
