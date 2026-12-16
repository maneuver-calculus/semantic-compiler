"""Read-only checks for the exchange JSON. Optional external pin verifies catalog identity."""
from .catalog_scope import identity as catalog_identity
from collections import Counter
from hashlib import sha256
import json
import re
from mc_corpus import catalog


def need(condition,message):
    if not condition:
        raise ValueError(message)


def alternate_warrant(row, edge, warrant, receipts):
    """Bind one exact passage, including sibling passages sharing the same fetch."""
    fid = warrant["alternate_fetch"]
    matches = [a for a in edge.get("alternates", [])
               if a["fetch"] == fid and a.get("w") == warrant["w"]]
    need(len(matches) == 1, "missing or ambiguous alternate warrant")
    alternate, receipt = matches[0], receipts[fid]
    prefix = f"{row['id']}@{row['revision']}/external_references/"
    need(alternate["id"] == row["id"] and alternate["citation_id"] == edge["id"]
         and edge["id"].startswith(prefix) and edge["id"][len(prefix):].isdigit(),
         "alternate relationship or citation mismatch")
    # Indexed text extracts have their own receipt keys (not URL hashes).
    if warrant["parser"] == "atlas-public-text/1":
        need(receipt["format"] == "extract" and receipt["status"] == "public text extract"
             and re.fullmatch("[0-9a-f]{64}", fid), "invalid alternate extract receipt")
    else:
        need(receipt["status"] == "retrieved" and fid == sha256(alternate["url"].encode()).hexdigest(),
             "invalid alternate retrieval receipt")
    need(receipt["url"] == alternate["url"] == receipt["request_url"]
         and receipt["edition"] == warrant["edition"] and alternate["identity"] == "matched",
         "alternate identity or receipt mismatch")
    fields = ("edition", "parser", "locator", "start", "end", "block_sha256", "claim", "limit")
    need(all(alternate.get(k) == warrant[k] for k in fields), "alternate passage mismatch")


def passage_id(citation, edition, parser, locator, start, end):
    basis = [citation, edition, parser, locator, start, end]
    return sha256(json.dumps(basis).encode()).hexdigest()[:24]


def check_passage(edge, warrant):
    for name in ("edition", "block_sha256"):
        value = warrant.get(name)
        need(isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value), "invalid passage " + name)
    for name in ("parser", "locator"):
        value = warrant.get(name)
        need(isinstance(value, str) and value.strip(), "invalid passage " + name)
    start, end = warrant.get("start"), warrant.get("end")
    need(type(start) is type(end) is int and 0 <= start < end, "invalid passage coordinates")
    expected = passage_id(edge["id"], warrant["edition"], warrant["parser"], warrant["locator"], start, end)
    need(warrant.get("w") == expected, "passage witness mismatch")


def evidence_counts(rows):
    edges = [e for row in rows for e in row["citations"]]
    return dict(
        catalog_placed=sum(bool(r.get("catalog_cores")) for r in rows),
        matched_edges=sum(e["identity"] == "matched" for e in edges),
        warrant_edges=sum(bool(e["warrants"]) for e in edges),
        warrants=sum(len(e["warrants"]) for e in edges),
        # Sibling passages on the same citation can share an edition.
        alternate_editions=sum(len({a["edition"] for a in e.get("alternates", [])}) for e in edges),
        report_core_procedures=sum(any(m["warrants"] for m in r["memberships"]) for r in rows),
        source_urls=len({e["url"] for e in edges if e["url"]}),
        edge_statuses=dict(Counter(e["status"] for e in edges)),
    )


def check(data,expected_rows=None):
    need(data.get("schema") in ("mc-tag-atlas/1", "mc-procedure-atlas/1"), "unsupported atlas schema")
    scope = [g["id"] for g in data["techniques"]]
    need(scope and len(scope) == len(set(scope)), "empty or duplicate technique")
    need(data["catalog"]["sha256"] == catalog_identity().BUNDLE_SHA256 and
         data["catalog"]["commit"] == catalog_identity().COMMIT and
         data["catalog"]["collection"] == catalog_identity().COLLECTION and
         data["catalog"]["release"] == catalog_identity().RELEASE, "catalog pin mismatch")
    seen=set(); referenced_fetches=set()
    citations = set()
    witnesses = set()
    for group in data["techniques"]:
        counts=group["counts"]
        rows=group["procedures"]
        ids=[p["id"] for p in rows]
        need(len(ids)==len(set(ids))==counts["procedures"], "procedure count/uniqueness")
        need(not seen.intersection(ids),"relationship reused across techniques")
        seen.update(ids)
        if expected_rows is not None:
            expected={r["id"]:r for r in expected_rows if r["technique"]==group["id"]}
            need(set(ids)==expected.keys(),"published roster differs from pinned collection")
        need(counts["placed"] == sum(bool(row["memberships"]) for row in rows), "placed count mismatch")
        core_ids={c["id"] for c in group["cores"]}
        tagged=data.get("schema")=="mc-tag-atlas/1"
        need(len(core_ids)==len(group["cores"]),"duplicate maneuver ID")
        totals=Counter()
        for row in rows:
            placed=[m["core"] for m in row["memberships"]]
            need(set(placed)<=core_ids and len(placed)==len(set(placed)), "invalid or duplicate membership")
            need(row["catalog_open"] or placed,"missing placement disposition")
            if tagged:
                need(row["status"]==("placed" if placed else "unresolved"),"pending or inconsistent tag status")
                need(set(row["catalog_cores"])<=set(placed),"catalog tag outside placements")
            totals.update(placed)
            if expected_rows is not None:
                original=expected[row["id"]]
                for k in ("revision","subject","subject_id","subject_revision","technique","technique_id","technique_revision","description_sha256"):
                    need(original[k]==row[k],"catalog identity mismatch for "+k)
                need(len(row["citations"])==len(original["citations"]),"citation count mismatch")
                for frozen,published in zip(original["citations"],row["citations"]):
                    need(all(frozen[k]==published.get(k) for k in frozen),"citation revision or bibliography mismatch")
            warrants={}
            for e in row["citations"]:
                need(e["id"] not in citations, "duplicate citation edge")
                citations.add(e["id"])
                need(bool(e["url"]) == bool(e["fetch"]), "missing citation retrieval")
                if e["fetch"]:
                    need(data["fetches"][e["fetch"]].get("edition") == e["edition"], "receipt edition mismatch")
                    need(data["fetches"][e["fetch"]]["url"]==e["url"],"misbound fetch")
                    referenced_fetches.add(e["fetch"])
                for a in e.get("alternate_attempts",[]):
                    referenced_fetches.add(a["fetch"])
                    need(data["fetches"][a["fetch"]]["url"]==a["url"],"misbound recovery attempt")
                for a in e.get("alternates",[]):
                    need(a["fetch"] in data["fetches"], "missing alternate receipt")
                    referenced_fetches.add(a["fetch"])
                    need(a["url"]==data["fetches"][a["fetch"]]["url"] and
                         a["edition"]==data["fetches"][a["fetch"]]["edition"],"misbound alternate edition")
                for w in e["warrants"]:
                    check_passage(e, w)
                    need(w["w"] not in witnesses, "duplicate warrant")
                    witnesses.add(w["w"])
                    if "alternate_fetch" in w:
                        alternate_warrant(row, e, w, data["fetches"])
                    else:
                        need(e["identity"]=="matched" and e["edition"]==w["edition"],"misbound passage edition")
                    need(set(w["cores"])<=set(placed),"misbound warrant")
                    warrants[w["w"]]=w
            has_report=bool(warrants) or any(e.get("alternates") for e in row["citations"])
            need((row["evidence"]=="report passage")==has_report,"unsupported procedure evidence label")
            for m in row["memberships"]:
                need(all(w in warrants and m["core"] in warrants[w]["cores"] for w in m["warrants"]),
                     "invalid membership warrant")
                if tagged:
                    expected_refs={key for key,w in warrants.items() if m["core"] in w["cores"]}
                    need(expected_refs==set(m["warrants"]) and len(expected_refs)==len(m["warrants"]),"missing tag warrant")
                    in_catalog=m["core"] in row["catalog_cores"]
                    need(in_catalog or expected_refs,"tag without evidence")
                    basis=("catalog and report" if expected_refs else "catalog") if in_catalog else "report"
                    need(m["basis"]==basis and m["variant"].strip() and m["rationale"].strip(),"invalid tag basis")
        for core in group["cores"]:
            members={p["id"] for p in rows if any(m["core"]==core["id"] for m in p["memberships"])}
            need(members==set(core["procedures"]) and len(core["procedures"])==len(members),"reverse membership mismatch")
        need(sum(totals.values())==counts["memberships"] and
             sum(len(p["memberships"])>1 for p in rows)==counts["multi"] and
             sum(not p["memberships"] for p in rows)==counts["unplaced"],"membership totals mismatch")
        need(sum(len(p["citations"]) for p in rows)==counts["citation_edges"],"citation count mismatch")
        need(sum(p["evidence"]=="report passage" for p in rows)==counts["report_procedures"],"source coverage mismatch")
        # Compact Navigator inputs can omit report-only statistics.
        for name, value in evidence_counts(rows).items():
            if name in counts or "method" in data:
                need(counts.get(name) == value, name + " count mismatch")
    need(referenced_fetches==set(data["fetches"]),"orphan retrieval receipt")
    return len(seen)
