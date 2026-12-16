"""Whole-technique, analyst-authored maneuver tags over the pinned evidence pipeline."""
from .catalog_scope import identity as catalog_identity
from .presentation import LICENSE
from collections import Counter
from datetime import date
import json
from importlib.resources import files
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from . import inventory
from .acquire import acquire, atomic, digest
from .assemble import require, unique
from .inspect_sources import inspect, TOPICS

DATA = files("mc_atlas") / "data"
BUNDLE = Path(".atlas-catalog/enterprise-attack-20.1.json")
CACHE = Path(".atlas-work")


def configure(sub):
    p = sub.add_parser("tag", help="review a complete technique with independent maneuver tags")
    p.add_argument("stage", choices=["init", "screen", "preview", "status", "publish"])
    p.add_argument("technique", help="exact active ATT&CK ID, including a subtechnique suffix if applicable")
    p.add_argument("--root", type=Path, default=Path("mappings"), help="parent of per-technique projects")
    p.add_argument("--bundle", type=Path, default=None)
    p.add_argument("--from-atlas", type=Path, help="init from a verified release directory or CURRENT root")
    p.add_argument("--offline", action="store_true", help="screen only captured editions")
    p.add_argument("--cache", type=Path, default=CACHE)
    p.add_argument("--pdftotext")


def save(path, obj):
    atomic(path,(json.dumps(obj, ensure_ascii=False, indent=2)+"\n").encode())


def load(path):
    return json.loads(path.read_bytes())


def new_review(rows):
    first=rows[0]
    return dict(schema="mc-tag-review/1", technique=first["technique"], name=first["technique_name"],
                catalog_sha256=catalog_identity().BUNDLE_SHA256,
                screen_terms=[] if first["technique"] in TOPICS else [first["technique_name"]],
                maneuvers=[], procedures=[
                    dict(id=r["id"], revision=r["revision"], subject=r["subject"], status="pending",
                         tags=[], open="", alternatives=[], claims=[], notes=[]) for r in rows])


def import_group(review, group):
    """Carry forward adjudicated decisions without inferring missing element assignments."""
    review["maneuvers"]=[{k:v for k,v in c.items() if k!="procedures"} for c in group["cores"]]
    prior=unique(group["procedures"],"id")
    for p in review["procedures"]:
        r=prior[p["id"]]
        p.update(status="placed" if r["memberships"] else "unresolved",
                 open=r["catalog_open"] or "", alternatives=r["alternatives"])
        for m in r["memberships"]:
            p["tags"].append(dict(id=m["core"], variant=m["variant"], rationale=m["rationale"],
                                  catalog=m["core"] in r["catalog_cores"], warrants=m["warrants"]))
        for edge in r["citations"]:
            for w in edge["warrants"]:
                p["claims"].append({k:w[k] for k in ("w","claim","support","elements","limit")})
            for message in edge["challenges"]:
                p["notes"].append(dict(citation_id=edge["id"],kind="challenge",reason=message))
            if edge.get("review_note"):
                p["notes"].append(dict(citation_id=edge["id"],kind="note",reason=edge["review_note"]))
            for key in ("alternates","alternate_attempts"):
                if edge.get(key):
                    review.setdefault(key,[]).extend({k:v for k,v in a.items() if k!="fetch"} for a in edge[key])


def text(value):
    return isinstance(value,str) and bool(value.strip())


def validate(review, rows, final=False):
    t=rows[0]["technique"]
    require(review["schema"]=="mc-tag-review/1" and review["catalog_sha256"]==catalog_identity().BUNDLE_SHA256
            and review["technique"]==t and review["name"]==rows[0]["technique_name"], "wrong technique or catalog pin")
    terms=review["screen_terms"]
    require(isinstance(terms,list) and all(text(s) for s in terms) and (terms or t in TOPICS),
            "supply a list of relevant literal screening terms")
    citations = {edge["id"] for row in rows for edge in row["citations"]}
    rereads = review.get("rereads", [])
    require(isinstance(rereads, list), "rereads must be a list")
    for item in rereads:
        require(item["citation_id"] in citations and text(item["locator"]) and text(item["reason"])
                and re.fullmatch("[a-f0-9]{64}", item["edition"]), "invalid targeted reread")
    require(len({(r["citation_id"], r["edition"], r["locator"], r.get("start"), r.get("end"))
                 for r in rereads}) == len(rereads), "duplicate citation reread")
    cores=unique(review["maneuvers"],"id")
    for cid,c in cores.items():
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]*",cid) and "-" in cid and
                not cid.startswith(("relationship--","w-","tech-")), "invalid maneuver ID "+cid)
        require(all(text(c.get(k)) for k in ("name","P","m","Q","boundary")) and
                isinstance(c.get("unknowns"),list) and all(text(x) for x in c["unknowns"]),
                "incomplete maneuver definition "+cid)
    decisions=unique(review["procedures"],"id")
    require(set(decisions)=={r["id"] for r in rows},"missing or foreign procedure")
    counts=Counter()
    used=set()
    for r in rows:
        p=decisions[r["id"]]
        label=p["subject"]+" · "+p["id"]
        require((p["subject"],p["revision"])==(r["subject"],r["revision"]),"stale decision "+label)
        require(isinstance(p["open"],str) and isinstance(p["alternatives"],list) and all(text(x) for x in p["alternatives"]),
                "invalid alternatives "+label)
        tags=unique(p["tags"],"id")
        status=p["status"]
        require(status in ("pending","placed","unresolved"),"unknown review status "+label)
        require((status=="placed")==bool(tags),"placed requires tags, pending and unresolved require none · "+label)
        require(status!="unresolved" or text(p["open"]),"explain unresolved procedure "+label)
        counts[status]+=1
        counts["tags"]+=len(tags)
        counts["shared"]+=len(tags)>1
        claims=unique(p["claims"],"w")
        for claim in claims.values():
            require(text(claim["claim"]) and text(claim["limit"]) and claim["support"] in ("partial","supported")
                    and isinstance(claim["elements"],list) and set(claim["elements"])<={"P","m","Q"},
                    "invalid passage interpretation "+label)
        for cid,m in tags.items():
            require(cid in cores,"foreign or undefined tag "+cid)
            require(text(m["variant"]) and text(m["rationale"]), "missing tag explanation "+label)
            refs=m.get("warrants",[])
            require(isinstance(refs,list) and len(refs)==len(set(refs)) and set(refs)<=claims.keys(),
                    "duplicate or unbound tag warrant "+label)
            require(type(m.get("catalog",True)) is bool and (m.get("catalog",True) or refs),
                    "report-only tag needs a warrant "+label)
            used.add(cid)
        for n in p["notes"]:
            require(n["kind"] in ("challenge","note") and text(n["reason"]) and
                    n["citation_id"] in {e["id"] for e in r["citations"]},"misbound review note "+label)
    if final:
        require(not counts["pending"],f'{counts["pending"]} pending procedures remain')
        require(used==cores.keys(),"unused maneuver definitions "+str(sorted(cores.keys()-used)))
    return {k:counts[k] for k in ("pending","placed","unresolved","tags","shared")}


def compile_inputs(review, folder):
    """Translate reviewed tags to the existing locator-checked assembler, never infer tags from words."""
    t=review["technique"]
    decisions=[]; warrants=[]; notes=[]; challenges=[]
    for p in review["procedures"]:
        catalog=[dict(core=m["id"],variant=m["variant"],rationale=m["rationale"])
                 for m in p["tags"] if m.get("catalog",True)]
        decisions.append(dict(id=p["id"],memberships=catalog,alternatives=p["alternatives"],
                              open=p["open"] or ("Catalog alone did not establish a placement." if not catalog else None)))
        for claim in p["claims"]:
            targets=[m["id"] for m in p["tags"] if claim["w"] in m.get("warrants",[])]
            warrants.append(dict(w=claim["w"], claim=claim["claim"], support=claim["support"],
                                 limit=claim["limit"], elements=claim["elements"], cores=targets))
        for n in p["notes"]:
            output=challenges if n["kind"]=="challenge" else notes
            output.append(dict(id=p["id"],citation_id=n["citation_id"],reason=n["reason"]))
    save(folder/(t+".json"),dict(technique=t,cores=review["maneuvers"],procedures=decisions))
    for kind,items in [("warrants",warrants),("challenges",challenges),("screen-notes",notes),
                       ("alternates",review.get("alternates",[])),("recovery-attempts",review.get("alternate_attempts",[])),
                       ("review",review)]:
        save(folder/(t+"."+kind+".json"),items)
    save(folder/"targeted-passages.json",review.get("rereads",[]))


def reconcile(data, review):
    """A resolved report may add support only to the exact row and tags the analyst selected."""
    group,=data["techniques"]
    decisions=unique(review["procedures"],"id")
    for r in group["procedures"]:
        p=decisions[r["id"]]
        actual=unique(r["memberships"],"core")
        require(set(actual)=={m["id"] for m in p["tags"]},"tag drift "+p["id"])
        bound={w["w"] for e in r["citations"] for w in e["warrants"]}
        require(bound=={c["w"] for c in p["claims"]},"claim belongs to another procedure "+p["id"])
        r["status"]=p["status"]
        for m in p["tags"]:
            tag=actual[m["id"]]
            require(set(tag["warrants"])==set(m.get("warrants",[])),"tag warrant drift "+p["id"])
            tag.update(variant=m["variant"],rationale=m["rationale"])
    data["schema"]="mc-tag-atlas/1"
    data["date"] = getattr(catalog_identity(), "DATE", date.today().isoformat())
    data["method"]={**data["method"],
        "profile":"Textual maneuver proposals use the P, m and Q roles of MC-SPEC 0.4.20 §§4.1–4.3. Formal admission and availability in a specific world require separate checks.",
        "classification":"Each maneuver has a technique-local ID, required context, mechanism, result and boundary. Each membership represents one independently reviewed tag. Multiple tags imply no sequence. Unresolved procedures have no tags.",
        "screening":"Literal review terms or the saved technique screen rank up to four blocks per matched citation, plus any recorded rereads. Analysts assign tags. Candidate matches never assign a maneuver. Element lists belong to the passage as a whole when it supports several tags."}
    data["screen_terms"]=review["screen_terms"]
    data["rereads"]=review.get("rereads", [])
    data["evidence_as_of"]=max((r["fetched_at"] for r in data["fetches"].values()),default=None)


def screen_key(review,rows,work):
    key=[rows, review["screen_terms"],review.get("rereads",[]),
         digest((Path(__file__).parent/"inspect_sources.py").read_bytes()),
         digest((work/(review["technique"]+".candidates.jsonl")).read_bytes())]
    return digest(json.dumps(key,sort_keys=True).encode())


def technique_id(value):
    require(re.fullmatch(r"T[0-9]{4}(?:\.[0-9]{3})?", value), "invalid technique ID")
    return value


def project_rows(folder, bundle=None):
    """Draft inspection can use the saved roster. Screening and publication always repin."""
    rows = load(folder / "catalog.json")
    require(rows and all(row["technique"] == folder.name for row in rows), "wrong project roster")
    if bundle is not None:
        expected = inventory.build(bundle, [folder.name])
        if (folder / "origin.json").exists():
            for item in expected:
                item.pop("description")
        require(rows == expected, "catalog changed, compare to the pinned bundle")
    return rows


def current_screen(review, rows, work):
    key = work / "screen.sha256"
    candidates = work / (review["technique"] + ".candidates.jsonl")
    if not (key.is_file() and candidates.is_file() and (work / "intake.json").is_file()):
        return False
    return load(work / "intake.json") == rows and key.read_text(encoding="ascii") == screen_key(review, rows, work)


def queue(review, folder):
    work = folder / ".work"
    lines = (work / (review["technique"] + ".candidates.jsonl")).read_bytes().splitlines()
    reviewed = {c["w"] for p in review["procedures"] for c in p["claims"]}
    noted = {n["citation_id"] for p in review["procedures"] for n in p["notes"]}
    pending = [e for e in map(json.loads, lines)
               if e["candidates"] and e["citation_id"] not in noted
               and not any(c["w"] in reviewed for c in e["candidates"])]
    save(folder / "review-queue.json", pending)
    return pending


def initialize(folder, bundle, source=None):
    from .release import read_atlas

    path = folder / "review.json"
    require(not path.exists(), "review already exists, use status or preview to resume")
    t = folder.name
    rows = inventory.build(bundle, [t])
    review = new_review(rows)
    if source:
        atlas = read_atlas(source, bundle)
        groups = unique(atlas["techniques"], "id")
        require(t in groups, "technique missing from atlas")
        import_group(review, groups[t])
        if "screen_terms" in atlas:
            review["screen_terms"] = atlas["screen_terms"]
        if "rereads" in atlas:
            review["rereads"] = atlas["rereads"]
        elif t in inventory.TECHNIQUES:
            ids = {e["id"] for r in rows for e in r["citations"]}
            review["rereads"] = [x for x in load(DATA / "targeted-passages.json") if x["citation_id"] in ids]
    validate(review, rows)
    save(folder / "catalog.json", rows)
    save(path, review)
    return review, rows


def publish_project(review, rows, folder, bundle, cache):
    from .release import publish, verify

    t = review["technique"]
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        inputs = Path(tmp)
        compile_inputs(review, inputs)
        frozen = (folder / "origin.json").is_file()
        if frozen:
            from .revision import apply
            data = apply(folder, review, rows)
        target = publish(folder / ".work", inputs, folder / "releases", [t],
                         tag_review=review, expected=rows, store=cache, update_current=False,
                         revision=data if frozen else None)
        verify(target, bundle)
        packet = inputs / (t + "-map.zip")
        with ZipFile(packet, "w", ZIP_DEFLATED) as z:
            for name in ("atlas.json", "atlas.html", "atlas.md", "map.html", "manifest.json"):
                z.write(target / name, target.name + "/" + name)
            z.write(inputs / (t + ".review.json"), "review.json")
            z.writestr("ATTACK-LICENSE.txt", LICENSE)
            z.writestr("TAGGING.md", (DATA / "TAGGING.md").read_bytes())
            z.writestr("README.md", f"# {review['name']} · {t}\n\nOpen [{target.name}/map.html]({target.name}/map.html) offline. "
                       "The atlas HTML, Markdown and JSON contain the reviewed placements, source pointers and limits. "
                       "review.json contains the authored decisions. Source rescreening requires the pinned catalog and evidence cache.\n")
        with ZipFile(packet) as z:
            require(z.testzip() is None, "corrupt release ZIP")
        # Advance CURRENT only after the portable packet has been built and checked.
        packet.replace(folder / packet.name)
        atomic(target.parent / "CURRENT", (target.name + "\n").encode("ascii"))
    return target


def run_stage(stage, technique, root, *, bundle=None, cache=CACHE, from_atlas=None,
              offline=False, pdftotext=None, progress=lambda *args: None):
    """Shared orchestration for the legacy tag command and MappingProject."""
    from .tag_map import preview

    t = technique_id(technique)
    folder = root / t
    work = folder / ".work"
    if stage == "init":
        review, rows = initialize(folder, bundle or BUNDLE, from_atlas)
    else:
        frozen = (folder / "origin.json").is_file()
        if frozen and stage == "screen":
            raise ValueError("Use a fresh source-backed project for a new screen")
        if stage in ("screen", "publish") and not frozen:
            bundle = bundle or BUNDLE
        rows = project_rows(folder, bundle)
        review = load(folder / "review.json")
    counts = validate(review, rows, final=stage == "publish")
    if stage == "screen":
        key = work / "screen.sha256"
        key.unlink(missing_ok=True)
        acquire(bundle, work, offline, [t], store=cache, progress=progress)
        save(work / "rereads.json", review.get("rereads", []))
        inspect(work, t, pdftotext or shutil.which("pdftotext"), review["screen_terms"],
                work / "rereads.json", store=cache, progress=progress)
        atomic(key, screen_key(review, rows, work).encode())
    if stage in ("init", "preview", "screen"):
        atomic(folder / "preview.html", preview(review, rows).encode())
    current = current_screen(review, rows, work)
    pending = queue(review, folder) if current else None
    if not current:
        (folder / "review-queue.json").unlink(missing_ok=True)
    result = dict(technique=t, name=review["name"], procedures=len(rows), **counts,
                  screen_current=current, awaiting_review=len(pending) if current else None)
    if stage == "publish":
        require(frozen or current, "run screen with current terms and census first")
        require(not pending, "candidate review incomplete, see review-queue.json")
        result["release"] = publish_project(review, rows, folder, bundle, cache)
    return result


def execute(args):
    result = run_stage(args.stage, args.technique, args.root, bundle=args.bundle, cache=args.cache,
                       from_atlas=args.from_atlas, offline=args.offline, pdftotext=args.pdftotext,
                       progress=print)
    target = result.pop("release", None)
    print(json.dumps(result, ensure_ascii=False))
    if target:
        print(target / "map.html")
