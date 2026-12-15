"""Run the census acquisition, source inspection and local atlas publication."""
import argparse
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    a=sub.add_parser("acquire")
    a.add_argument("--bundle",type=Path,required=True)
    a.add_argument("--work",type=Path,default=Path(".atlas-work"))
    i=sub.add_parser("inspect")
    i.add_argument("--work",type=Path,default=Path(".atlas-work"))
    i.add_argument("--technique")
    i.add_argument("--pdftotext")
    b=sub.add_parser("publish")
    b.add_argument("--work",type=Path,default=Path(".atlas-work"))
    b.add_argument("--inputs",type=Path,default=Path("atlas_inputs"))
    b.add_argument("--out",type=Path,default=Path("atlas"))
    b.add_argument("--technique",action="append")
    v=sub.add_parser("verify")
    v.add_argument("path",type=Path)
    v.add_argument("--bundle",type=Path,help="reconcile IDs, revision identities and citation edges to the pinned bundle")
    r=sub.add_parser("render",help="rebuild the two views locally from published JSON")
    r.add_argument("snapshot",type=Path)
    r.add_argument("--out",type=Path,required=True)
    run=sub.add_parser("run",help="connect census, acquisition, source review validation and publication")
    run.add_argument("--bundle",required=True,type=Path)
    run.add_argument("--work",type=Path,default=Path(".atlas-work"))
    run.add_argument("--inputs",type=Path,default=Path("atlas_inputs"))
    run.add_argument("--out",type=Path,default=Path("atlas"))
    run.add_argument("--offline",action="store_true",help="require all captured editions and receipts locally")
    run.add_argument("--pdftotext",help="path to Poppler pdftotext for native PDF extraction")
    from .tagging import configure
    configure(sub)
    args=p.parse_args()
    if args.op=="tag":
        from .tagging import execute
        try:
            execute(args)
        except (ValueError,KeyError,TypeError,OSError) as exc:
            p.error(str(exc))
        return
    if args.op=="run":
        from .acquire import acquire, read_one, digest
        from .inventory import TECHNIQUES
        from .inspect_sources import inspect,parse_edition
        from .release import publish
        import shutil
        from threading import BoundedSemaphore
        from urllib.parse import urlsplit
        import json
        acquire(args.bundle,args.work,args.offline)
        for file in sorted(args.inputs.glob("*.json")):
            if not (file.name.endswith(".alternates.json") or file.name.endswith(".recovery-attempts.json")):
                continue
            for record in json.loads(file.read_bytes()):
                url=record["url"]
                if args.offline:
                    if not (args.work/"receipts"/(digest(url.encode())+".json")).is_file():
                        raise ValueError("missing alternate recovery receipt for offline replay")
                    receipt=json.loads((args.work/"receipts"/(digest(url.encode())+".json")).read_bytes())
                else:
                    host=urlsplit(url).hostname
                    receipt=read_one(url,{host}, {host:BoundedSemaphore(1)},args.work)
                if receipt.get("edition"):
                    parse_edition(receipt,args.work,args.pdftotext or shutil.which("pdftotext"))
        inspect(args.work,pdftotext=args.pdftotext)
        print(publish(args.work,args.inputs,args.out,list(TECHNIQUES)))
    if args.op=="render":
        import json
        from .checks import check
        from .render_html import render as html
        from .render_md import render as markdown
        data=json.loads(args.snapshot.read_bytes())
        check(data)
        args.out.mkdir(parents=True,exist_ok=True)
        (args.out/"atlas.html").write_text(html(data),encoding="utf-8")
        (args.out/"atlas.md").write_text(markdown(data),encoding="utf-8")
    if args.op=="publish":
        from .release import publish
        from .inventory import TECHNIQUES
        print(publish(args.work,args.inputs,args.out,args.technique or list(TECHNIQUES)))
    if args.op=="verify":
        from .release import verify
        print(verify(args.path,args.bundle)["release_id"])
    if args.op=="inspect":
        from .inspect_sources import inspect
        inspect(args.work,args.technique,args.pdftotext)
    if args.op=="acquire":
        from .acquire import acquire
        acquire(args.bundle,args.work)

if __name__=="__main__":
    main()
