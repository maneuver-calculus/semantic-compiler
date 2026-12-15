"""Command line entry point for the bounded corpus pipeline."""
import argparse
import json
from pathlib import Path
from . import study
from .pipeline import run
from .publish import resolve, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compare = sub.add_parser("study", help="run all three documented selections and publish the comparison")
    compare.add_argument("--root", type=Path, default=Path("."))
    compare.add_argument("--store", type=Path, default=Path(".evidence"))
    compare.add_argument("--bundle", type=Path, help="derive all three slices directly from the pinned full bundle")
    compare.add_argument("--replay-from", type=Path, help="replay the editions recorded by this study")
    build = sub.add_parser("run", help="build a documented technique sample from intake through publication")
    build.add_argument("--technique", choices=["T1124", "T1082", "T1614.001"], default="T1124")
    build.add_argument("--store", type=Path, default=Path(".evidence"))
    build.add_argument("--out", type=Path, default=Path("releases"))
    build.add_argument("--bundle", type=Path, help="pinned Enterprise STIX bundle for a custom selection")
    build.add_argument("--selection", type=Path, help="selection manifest to use with --bundle")
    mode = build.add_mutually_exclusive_group()
    mode.add_argument("--replay-from", type=Path, help="reprocess exact editions pinned by a verified release")
    mode.add_argument("--replay", action="store_true", help="use previously captured source responses")
    for name in ("verify", "packet"):
        p = sub.add_parser(name)
        p.add_argument("snapshot", type=Path, help="release directory or its parent containing CURRENT")
    for p in (build, compare):
        p.add_argument("--transport", choices=["urllib", "curl"], default="urllib",
                       help="standard HTTPS client used for live retrieval")
    args = parser.parse_args()
    if args.command == "study":
        path = study.build(args.root, args.store, args.bundle, args.replay_from, args.transport)
        paths = study.read_cases(path)
        print(json.dumps({"study":str(path), "releases":{k:str(v) for k,v in paths.items()}}, indent=2))
        return
    if args.command == "run":
        if bool(args.bundle) != bool(args.selection):
            parser.error("--bundle and --selection must be given together")
        path = run(args.store, args.out, args.replay, args.replay_from, args.bundle, args.selection, args.technique, args.transport)
        print(json.dumps({"release": str(path), "counts": verify(path)["counts"]}, indent=2))
        return
    path = resolve(args.snapshot)
    manifest = verify(path)
    if manifest.get("kind") == "study":
        study.read_cases(path)
    if args.command == "packet":
        print((path / "packet.md").read_text(encoding="utf-8"))
    else:
        print(json.dumps({"verified": manifest["release_id"], "counts": manifest["counts"]}, indent=2))


if __name__ == "__main__":
    main()
