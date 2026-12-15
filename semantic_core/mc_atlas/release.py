"""Verify source and catalog references and publish immutable, independently readable files."""
import errno
from importlib.resources import files
import json
import re
from pathlib import Path
import tempfile
from .acquire import atomic, digest
from .assemble import assemble,require
from .inventory import TECHNIQUES, build
from .checks import check
from .render_md import render as markdown

METHOD={
    "scope":"Every active direct uses relationship from an active group, campaign, malware or tool to the named active technique was included at its exact Enterprise collection revision. Parent and child techniques have distinct rosters.",
    "classification":"Case-specific agent interpretation groups entries when required context (P), abstract operation (m) and resulting state (Q) agree. Each overlapping membership counts once per procedure and core. Core identities are technique-scoped; cross-technique equivalence remains unadjudicated. Proposed prerequisites describe the core; they may be unverified for individual entries.",
    "evidence":"Catalog-only placements retain their original basis. Report-backed additions and challenges appear separately. One checked passage can support a narrower claim than the catalog procedure. ‘With report warrants’ counts distinct procedures with at least one retained source claim.",
    "recovery":"Each literal procedure citation URL was queued once across techniques, with HTTP references requested over HTTPS. The acquisition ledger records redirects, unavailable targets and content digests. Parsed editions are keyed by byte digest. Title checks used the bibliography and a document heading, page title or PDF opening.",
    "screening":"Native HTML blocks and PDF paragraphs were screened for technique-relevant wording. For each identity-matched citation edge, up to four candidate blocks were ranked using scope, topic and subject signals. A named follow-up also checked the Net reference paragraph to resolve an authority question. Source warrants are separately authored agent judgments with a resolvable passage locator and normalized offsets. A keyword match alone confers no support.",
    "limits":"Source coverage is bounded by access, title checks, native text and candidate selection. Open identities, scanned pages, figures, out-of-window passages, missing citations and unsupported attributions can conceal material evidence. Recall, independent human adjudication and formal MC conformance are unmeasured.",
    "profile":"The fragment profile uses MC-SPEC 0.4.20 §§4.1–4.3, mc-core 0.4.20.2 and the separate 0.5.0-alpha.2 vocabulary. These are proposed schematic cores. The reference atlas supplied the analytical structure, while this roster determined the number of groups. No paid services were used."}


def prepared(work,sources,techniques,store=None):
    data=assemble(work,sources,techniques,store)
    data["method"]=METHOD
    profile=json.loads((files("mc_corpus")/"sample"/"profile.json").read_bytes())
    data["mc_baseline"]=profile["referenced_baseline"]
    check(data)
    return data


def resolve(path):
    """Accept a digest directory or its parent, without following arbitrary pointer paths."""
    path = Path(path)
    pointer = path / "CURRENT"
    if pointer.is_file():
        name = pointer.read_text(encoding="ascii").strip()
        require(re.fullmatch("[0-9a-f]{64}", name), "invalid CURRENT release ID")
        path = path / name
    return path


def read_atlas(path, bundle=None):
    """Load an exchange JSON or verify a release directory before returning its data."""
    path = Path(path)
    if path.is_dir():
        return _verified(resolve(path), bundle)[1]
    data = json.loads(path.read_bytes())
    scope = [g["id"] for g in data["techniques"]]
    check(data, build(bundle, scope) if bundle else None)
    return data


def verify(path, bundle=None):
    return _verified(resolve(path), bundle)[0]


def _verified(path, bundle):
    manifest=json.loads((path/"manifest.json").read_bytes())
    body=json.dumps({k:v for k,v in manifest.items() if k!='release_id'},sort_keys=True).encode()
    require(digest(body)==manifest['release_id'] and path.name==manifest['release_id'],"invalid atlas manifest identity")
    expected_files={"atlas.json","atlas.html","atlas.md"}
    if manifest["schema"]=="mc-tag-atlas/1":
        expected_files.add("map.html")
    require(set(manifest["files"])==expected_files,"unexpected atlas file set")
    for name,sha in manifest["files"].items():
        require(digest((path/name).read_bytes())==sha, "atlas file hash differs: "+name)
    data=json.loads((path/"atlas.json").read_bytes())
    require(data["schema"]==manifest["schema"] and [g["id"] for g in data["techniques"]]==manifest["techniques"], "release scope mismatch")
    check(data, build(bundle,manifest["techniques"]) if bundle else None)
    return manifest, data


def publish(work,sources,out,techniques,*,tag_review=None,expected=None,store=None,update_current=True,revision=None):
    from .render_html import render
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    data=prepared(work,sources,techniques,store) if revision is None else revision
    if revision is not None:
        require(tag_review is not None and expected and "derived_from" in data, "missing revision inputs")
        check(data, expected)
    elif tag_review is not None:
        from .tagging import reconcile
        reconcile(data, tag_review)
        check(data, expected)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage=Path(tmp)/"release";stage.mkdir()
        for name,content in [("atlas.json",json.dumps(data,ensure_ascii=False,indent=2)+"\n"),
                             ("atlas.md",markdown(data)),("atlas.html",render(data))]:
            (stage/name).write_text(content,encoding="utf-8",newline="\n")
        if tag_review is not None:
            from .tag_map import render as map_html
            (stage/"map.html").write_text(map_html(data),encoding="utf-8",newline="\n")
        manifest={"schema":data["schema"],"techniques":techniques,"date":data["date"],
                  "files":{f.name:digest(f.read_bytes()) for f in stage.iterdir()},
                  "inputs":{f.name:digest(f.read_bytes()) for t in techniques for f in Path(sources).glob(t+"*.json")},
                  "implementation":{f.name:digest(f.read_bytes()) for f in Path(__file__).parent.glob("*.py")}}
        manifest["shared_modules"]={n:digest((files("mc_corpus")/n).read_bytes()) for n in ("catalog.py","sources.py")}
        if tag_review is not None:
            from .tag_map import ASSETS
            manifest["assets"]={n:digest((ASSETS/n).read_bytes()) for n in ("roster-shell.html","roster.css","roster.js")}
        named_rereads=Path(sources)/"targeted-passages.json"
        if named_rereads.is_file():
            manifest["inputs"][named_rereads.name]=digest(named_rereads.read_bytes())
        manifest["release_id"]=digest(json.dumps(manifest,sort_keys=True).encode())
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        target=out/manifest["release_id"]
        try:
            if not target.exists():
                stage.rename(target)
        except OSError as err:
            if err.errno not in (errno.ENOTEMPTY,errno.EEXIST):
                raise
        verify(target)
        if update_current:
            atomic(out / "CURRENT", (target.name + "\n").encode("ascii"))
    return target
