"""Reconcile the census, authored interpretations, edition receipts and selected warrants."""
from .catalog_scope import identity as catalog_identity
from collections import defaultdict
from .checks import evidence_counts
import gzip
import json
from functools import lru_cache
from pathlib import Path

from mc_corpus import catalog
from .acquire import digest
from .inventory import TECHNIQUES


def require(condition,message):
    if not condition:
        raise ValueError(message)


def unique(rows,key):
    rows=list(rows)
    idx={r[key]:r for r in rows}
    require(len(rows)==len(idx),"duplicate "+key)
    return idx


def authored(sources,tech,kind):
    rows=[]
    for path in sorted(sources.glob(tech+"."+kind+"*.json")):
        rows.extend(json.loads(path.read_bytes()))
    return rows


def assemble(work,sources,techniques,store=None):
    store=Path(store or work)
    work,sources=Path(work),Path(sources)
    intake=json.loads((work/"intake.json").read_bytes())
    groups=[]; fetches={}
    @lru_cache(maxsize=4)
    def block_index(edition):
        require(digest((store/"objects"/edition).read_bytes())==edition,"raw edition hash mismatch")
        data=json.loads(gzip.decompress((store/"parsed"/(edition+".json.gz")).read_bytes()))
        return {b["l"]:b for b in data["blocks"]}
    for t in techniques:
        roster=[r for r in intake if r["technique"]==t]
        atlas=json.loads((sources/(t+".json")).read_bytes())
        decisions=unique(atlas["procedures"],"id")
        require(roster and len(decisions)==len(roster)==TECHNIQUES.get(t,len(roster)) and set(decisions)=={r["id"] for r in roster},
                "procedure ID set differs from pinned census for "+t)
        cores=unique(atlas["cores"],"id")
        for c in cores.values():
            require(all(c.get(k) for k in ("name","P","m","Q","boundary")) and isinstance(c.get("unknowns"),list), "incomplete core "+c["id"])
            c["procedures"]=[]
        screens=unique(map(json.loads,(work/(t+".candidates.jsonl")).read_bytes().splitlines()),"citation_id")
        require(set(screens)=={e["id"] for r in roster for e in r["citations"]},"citation set mismatch")
        warrants=unique(authored(sources,t,"warrants"),"w")
        challenges=defaultdict(list)
        for c in authored(sources,t,"challenges"):
            require(c["citation_id"] in screens and screens[c["citation_id"]]["id"]==c["id"],"misbound challenge")
            challenges[c["citation_id"]].append(c["reason"])
        review_notes=unique(authored(sources,t,"screen-notes"),"citation_id")
        for edge_id,note in review_notes.items():
            require(edge_id in screens and screens[edge_id]["id"]==note["id"] and note["reason"],"misbound candidate review note")
        alternates=defaultdict(list)
        for a in authored(sources,t,"alternates"):
            require(a["citation_id"] in screens and screens[a["citation_id"]]["id"]==a["id"],"misbound alternate citation")
            fid=digest(a["url"].encode())
            receipt=json.loads((store/"receipts"/(fid+".json")).read_bytes())
            require(receipt["edition"]==a["edition"] and receipt["url"]==a["url"],"alternate receipt mismatch")
            b=block_index(a["edition"])[a["locator"]]
            require(digest(b["t"].encode())==a["block_sha256"] and
                    0<=a["start"]<a["end"]<=len(b["t"]), "invalid alternate witness")
            fetches[fid]=receipt
            alternates[a["citation_id"]].append({**a,"fetch":fid})
        attempts=defaultdict(list)
        for a in authored(sources,t,"recovery-attempts"):
            require(a["citation_id"] in screens and screens[a["citation_id"]]["id"]==a["id"],"misbound recovery attempt")
            fid=digest(a["url"].encode())
            receipt=json.loads((store/"receipts"/(fid+".json")).read_bytes())
            require(receipt["url"]==a["url"], "alternate attempt URL mismatch")
            fetches[fid]=receipt
            attempts[a["citation_id"]].append({**a,"fetch":fid})
        used=set(); procedures=[]
        for row in roster:
            rid=row["id"]; d=decisions[rid]
            memberships=unique(d["memberships"],"core")
            require(memberships or d["open"],"unexplained unplaced row")
            for cid,m in memberships.items():
                require(cid in cores and m["rationale"] and m["variant"],"invalid catalog membership")
                m.update(basis="catalog",warrants=[])
            proc={k:v for k,v in row.items() if k not in ("description","citations")}
            proc.update(alternatives=d["alternatives"],catalog_open=d["open"],citations=[],
                        catalog_cores=list(memberships))
            primary=0
            for edge in row["citations"]:
                e=screens[edge["id"]]
                require(e["id"]==rid and e["url"]==edge["url"],"misbound citation screen")
                url=edge["url"]; fetch_id=digest(url.encode()) if url else None
                if url and fetch_id not in fetches:
                    fetches[fetch_id]=json.loads((store/"receipts"/(fetch_id+".json")).read_bytes())
                    require(fetches[fetch_id]["url"]==url and fetches[fetch_id].get("edition")==e.get("edition"),"receipt URL or edition mismatch")
                out={**edge,**{k:e[k] for k in ("identity","reason","total_blocks","topical_blocks")},
                     "fetch":fetch_id,"observed_title":e.get("observed_title"),"edition":e.get("edition"),
                     "candidate_count":len(e["candidates"]),"challenges":challenges[edge["id"]],"warrants":[]}
                out["review_note"]=review_notes.get(edge["id"],{}).get("reason")
                out["alternate_attempts"]=attempts[edge["id"]]
                out["alternates"]=alternates[edge["id"]]
                primary+=len(out["alternates"])
                for cand in e["candidates"]:
                    w=cand["w"]
                    if w not in warrants:
                        continue
                    doc=warrants[w]
                    require(w not in used and e["identity"]=="matched" and cand["edition"]==e["edition"],"misbound edition")
                    block=block_index(cand["edition"])[cand["locator"]]
                    require(block["t"][cand["start"]:cand["end"]]==cand["text"] and
                            digest(block["t"].encode())==cand["block_sha256"],"unresolved source span")
                    require(doc["support"] in ("partial","supported") and doc["claim"] and doc["limit"],"invalid source review")
                    require(set(doc["cores"])<=cores.keys() and set(doc["elements"])<={"m","P","Q"},"unknown maneuver element")
                    out["warrants"].append({**doc,**{k:cand[k] for k in ("locator","start","end","block_sha256")},
                                            "parser":e["parser"],"edition":cand["edition"]})
                    for cid in doc["cores"]:
                        if cid not in memberships:
                            memberships[cid]={"core":cid,"basis":"report","variant":doc.get("variant") or doc["claim"],
                                              "rationale":doc["claim"],"warrants":[]}
                        elif memberships[cid]["basis"]=="catalog":
                            memberships[cid]["basis"]="catalog and report"
                        memberships[cid]["warrants"].append(w)
                    used.add(w); primary+=1
                if out["warrants"]:
                    out["status"]="passage supported"
                elif out["challenges"]:
                    out["status"]="attribution or scope challenged"
                elif e["identity"]=="matched":
                    out["status"]="candidates unconfirmed" if e["candidates"] else "no topic match in parsed blocks"
                else:
                    out["status"]=e["identity"].replace("_"," ")
                if out["candidate_count"]:
                    require(out["warrants"] or out["challenges"] or out["review_note"],
                            "candidate-bearing citation still awaits specific review: "+edge["id"])
                proc["citations"].append(out)
            proc["memberships"]=list(memberships.values())
            proc["evidence"]="report passage" if primary else "catalog only"
            for cid in memberships:
                cores[cid]["procedures"].append(rid)
            procedures.append(proc)
        require(used==warrants.keys(),"selected warrant absent from this edition's review candidates")
        edges=[e for r in procedures for e in r["citations"]]
        counts={"procedures":len(procedures),"placed":sum(bool(p["memberships"]) for p in procedures),
                "unplaced":sum(not p["memberships"] for p in procedures),
                "multi":sum(len(p["memberships"])>1 for p in procedures),
                "memberships":sum(len(p["memberships"]) for p in procedures),
                "report_procedures":sum(p["evidence"]=="report passage" for p in procedures),
                "citation_edges":len(edges), **evidence_counts(procedures)}
        groups.append(dict(id=t,name=roster[0].get("technique_name") or
                         {"T1124":"System Time Discovery","T1082":"System Information Discovery",
                          "T1614.001":"System Language Discovery"}[t],cores=list(cores.values()),
                         procedures=procedures,counts=counts))
    return {"schema":"mc-procedure-atlas/1","date":max((r["fetched_at"] for r in fetches.values()),default=intake[0]["technique_revision"])[:10],
            "catalog":{"release":catalog_identity().RELEASE,"commit":catalog_identity().COMMIT,"sha256":catalog_identity().BUNDLE_SHA256,
            "url":catalog_identity().BUNDLE_URL,"collection":catalog_identity().COLLECTION},"techniques":groups,"fetches":fetches}
