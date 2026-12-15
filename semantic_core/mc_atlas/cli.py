"""Explore reviewed maps, edit maneuver assignments and publish local evidence atlases."""
import argparse
import json
from pathlib import Path
import webbrowser

from . import MappingCorpus, MappingProject, examples, verify
from .project import FORMATS
from .tagging import CACHE


def parser():
    p = argparse.ArgumentParser(prog="mc-map", description=__doc__,
                                epilog="Start offline with mc-map examples, then mc-map open T1124.")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("examples", help="list installed examples and counts")
    listing = sub.add_parser("list", help="list every exact Enterprise technique and mapping state")
    listing.add_argument("--json", action="store_true")
    search = sub.add_parser("search", help="find local definitions and procedures")
    search.add_argument("query")
    validate = sub.add_parser("verify-corpus", help="reconstruct and verify the installed corpus")
    validate.add_argument("--bundle", type=Path)
    validate.add_argument("--corpus", type=Path)
    view = sub.add_parser("open", help="open a published or installed connected map")
    view.add_argument("technique")
    view.add_argument("--no-browser", action="store_true", help="only print the local path")

    for cmd in (listing, search, view):
        cmd.add_argument("--root", type=Path, default=Path("mappings"))
        cmd.add_argument("--atlas", type=Path, action="append", default=[])
        cmd.add_argument("--select", action="append", default=[], metavar="ID=SOURCE")
        cmd.add_argument("--corpus", type=Path)

    nav = sub.add_parser("navigator", help="generate the offline Enterprise Navigator")
    nav.add_argument("--root", type=Path, default=Path("mappings"))
    nav.add_argument("--bundle", type=Path, help="verify against the full pinned Enterprise bundle")
    nav.add_argument("--out", type=Path, default=Path("navigator.html"))
    nav.add_argument("--atlas", action="append", default=[], type=Path, help="JSON or release (repeatable)")
    nav.add_argument("--select", action="append", default=[], metavar="ID=SOURCE")
    nav.add_argument("--coverage", action="append", default=[], type=Path, help="evidence JSON (repeatable)")
    source = nav.add_mutually_exclusive_group()
    source.add_argument("--no-examples", action="store_true", help="only workspace and explicit mappings")
    source.add_argument("--examples-only", action="store_true", help="use original fixtures as base")
    source.add_argument("--corpus", type=Path, help="directory containing the Enterprise resource pair")
    nav.add_argument("--demo", action="store_true")
    nav.add_argument("--platform", default="")
    nav.add_argument("--environment", default="")

    for name, help_text in (
        ("example", "copy a bundled project into a new workspace folder"),
        ("init", "create a project from the pinned Enterprise catalog"),
        ("screen", "screen cited sources for review, retrieving uncached reports online"),
        ("status", "validate the draft, report counts and refresh the review queue"),
        ("preview", "render the current draft without publishing"),
        ("publish", "build a verified local release and portable map ZIP"),
        ("verify", "verify a project's publication or an explicit release directory"),
        ("export", "copy a published file or draft review to a new file"),
        ("import-review", "validate and replace the draft from a review JSON file"),
    ):
        cmd = sub.add_parser(name, help=help_text, description=help_text)
        cmd.add_argument("technique", metavar="ID_OR_PATH" if name == "verify" else "ID")
        cmd.add_argument("--root", type=Path, default=Path("mappings"),
                         help="parent of project directories (default: mappings)")
        cmd.add_argument("--bundle", type=Path, help="pinned Enterprise ATT&CK 20.1 JSON")
        if name in ("screen", "publish"):
            cmd.add_argument("--cache", type=Path, default=CACHE, help="shared response store (default: .atlas-work)")
        if name == "init":
            cmd.add_argument("--installed", action="store_true", help="offline revision from the installed map")
            cmd.add_argument("--from-atlas", type=Path, help="restore decisions from atlas JSON or a release directory")
        if name in ("export", "init"):
            cmd.add_argument("--corpus", type=Path)
            cmd.add_argument("--select", action="append", default=[], metavar="ID=SOURCE")
            cmd.add_argument("--atlas", type=Path, action="append", default=[])
        if name == "screen":
            cmd.add_argument("--offline", action="store_true", help="require cached receipts and editions")
            cmd.add_argument("--pdftotext", help="optional path to the native PDF text extractor")
        if name == "export":
            cmd.add_argument("--format", choices=FORMATS, default="json")
            cmd.add_argument("--out", type=Path, help="new file (default: ID-filename)")
        if name == "import-review":
            cmd.add_argument("path", type=Path)
    return p


def dispatch(args):
    command = args.command
    select = dict(pair.split("=", 1) for pair in getattr(args, "select", []))

    def corpus(root):
        return MappingCorpus(root=root, enterprise=args.corpus or True, select=select,
                             atlases=args.atlas, bundle=getattr(args,"bundle",None))

    if command == "verify-corpus":
        print(json.dumps(MappingCorpus(enterprise=args.corpus or True, bundle=args.bundle).verify()))
        return
    if command == "list":
        entries = list(corpus(args.root).techniques())
        if args.json:
            print(json.dumps(entries))
        else:
            for row in entries:
                print(f'{row["id"]:10} {row["state"]:11} {row["name"]}')
        return
    if command == "search":
        for hit in corpus(args.root).search(args.query):
            print(json.dumps(hit))
        return
    if command == "navigator":
        from .navigator import write_navigator
        print(write_navigator(args.out, root=args.root, bundle=args.bundle,
              examples=not args.no_examples, atlases=args.atlas, evidence=args.coverage,
              select=select, demo=args.demo, enterprise=False if args.examples_only else args.corpus,
              platform=args.platform, environment=args.environment))
        return
    if command == "examples":
        for item in examples():
            print(f'{item["technique"]:10} {item["name"]} · {item["procedures"]} procedures · '
                  f'{item["maneuvers"]} maneuvers · {item["memberships"]} tags · {item["unplaced"]} unresolved')
        return
    if command == "open":
        from .acquire import atomic
        from .tag_map import render
        library = corpus(args.root)
        key = library.resolve(args.technique)
        publication = library.paths.get(key)
        if publication and (publication / "map.html").is_file():
            path = publication / "map.html"
        else:
            path = (CACHE / "maps" / key / "map.html").resolve()
            atomic(path, render(library.atlas(args.technique)).encode())
        print(path)
        if not args.no_browser:
            webbrowser.open(path.as_uri())
        return
    if command == "verify" and Path(args.technique).is_dir():
        print(verify(args.technique, args.bundle)["release_id"])
        return

    project = MappingProject(args.technique, args.root, bundle=args.bundle, cache=getattr(args, "cache", CACHE))
    if command == "example":
        print(project.copy_example())
    elif command == "init":
        if (args.corpus or args.atlas or select) and not args.installed:
            raise ValueError("Use --installed for a corpus revision or --from-atlas for source screening")
        print(project.initialize(from_atlas=args.from_atlas, corpus=corpus(None) if args.installed else None))
    elif command == "screen":
        print(json.dumps(project.screen(offline=args.offline, pdftotext=args.pdftotext), indent=2))
    elif command == "status":
        print(json.dumps(project.status(), indent=2))
    elif command == "preview":
        print(project.preview())
    elif command == "publish":
        print(project.publish() / "map.html")
    elif command == "verify":
        print(project.verify()["release_id"])
    elif command == "export":
        target = args.out or Path(args.technique + "-" + FORMATS[args.format])
        if args.format == "review" or (not (select or args.corpus or args.atlas)
                                       and (project.folder / "releases/CURRENT").exists()):
            print(project.export(target, args.format))
        else:
            print(corpus(args.root).export(args.technique, target, args.format))
    elif command == "import-review":
        print(project.import_review(args.path))


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        dispatch(args)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
