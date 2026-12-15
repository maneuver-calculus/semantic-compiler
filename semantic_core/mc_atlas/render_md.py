"""Render the complete reviewable snapshot with bidirectional procedure/core links."""
from .presentation import MD_NOTICE, partial_scope
from collections import Counter,defaultdict
from html import escape
from itertools import groupby


def label(value):
    return escape(str(value or "—"),quote=False).replace("|","\\|").replace("\n"," ")


def anchor(key):
    return '<a id="'+key+'"></a>'


def link(text,key):
    return f"[{label(text)}](#{key})"


def render(data):
    out=["# Procedure-to-maneuver evidence atlas",
         f"Enterprise ATT&CK {data['catalog']['release']} · {data['date']} · Frozen local snapshot.",
         partial_scope(data["techniques"]) or data["method"]["scope"],data["method"]["evidence"],data["method"]["classification"],
         "| Technique | Procedures reviewed | Placed | Multi-core | Memberships | Unplaced | With report warrants | Matched citation edges |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for g in data["techniques"]:
        c=g["counts"]
        out.append(f"| {link(g['id']+' '+g['name'],g['id'])} | {c['procedures']} | {c['placed']} | {c['multi']} | {c['memberships']} | {c['unplaced']} | {c['report_procedures']} | {c['matched_edges']} / {c['citation_edges']} |")
    # Preserve compact tables in the rest of the Markdown while keeping text paragraphs separate.
    out=[v+"\n" if not v.startswith("|") else v for v in out]
    for g in data["techniques"]:
        t=g["id"]; counts=g["counts"]; idx={p["id"]:p for p in g["procedures"]}
        out.extend(["",anchor(t),f"## {t} · {g['name']}","",
                    f"{counts['catalog_placed']} procedures have a catalog-derived placement. With independently assessed report passages, {counts['placed']} have a placement. {counts['warrant_edges']} of {counts['citation_edges']} citation edges have at least one retained warrant. There are {counts['warrants']} distinct passage warrants.","",
                    "Citation dispositions · "+", ".join(f"{v} {k}" for k,v in sorted(counts["edge_statuses"].items()))+".",""])
        for c in g["cores"]:
            out.extend([anchor(c["id"]),f"### {label(c['name'])}","",f"Core `{c['id']}` · {len(c['procedures'])} distinct procedures.","",
                        f"- **P · Required context** {label(c['P'])}",f"- **m · Abstract mechanism** {label(c['m'])}",
                        f"- **Q · Resulting state** {label(c['Q'])}","",f"Grouping boundary · {label(c['boundary'])}",
                        "",f"Unknowns · {label(', '.join(c['unknowns']))}.","","**Implementation variants and member procedures**",""])
            variants=defaultdict(list)
            for rid in c["procedures"]:
                p=idx[rid];m=next(m for m in p["memberships"] if m["core"]==c["id"])
                variants[m["variant"]].append(link(p["subject"],rid))
            for v,members in sorted(variants.items()):
                out.append(f"- {label(v)} · "+", ".join(members))
            out.append("")
        out.extend(["### Procedures and evidence",""])
        for p in g["procedures"]:
            out.extend([anchor(p["id"]),f"#### {label(p['subject'])} · {p['subject_external_id']}","",
                        f"`{p['id']}` @ {p['revision']} · {p['evidence']}.","",
                        f"Subject revision · `{p['subject_id']}` @ {p['subject_revision']}. Technique revision · `{p['technique_id']}` @ {p['technique_revision']}.",""])
            for m in p["memberships"]:
                out.append(f"- {link(m['core'],m['core'])} · **{label(m['variant'])}** ({m['basis']}). {label(m['rationale'])}")
            if p["catalog_open"]:
                out.extend(["",f"Catalog qualification · {label(p['catalog_open'])}"])
            if p["alternatives"]:
                out.extend(["","Alternatives · "+label(" / ".join(p["alternatives"]))])
            if p["missing_markers"]:
                out.extend(["","Unresolved bibliography markers · "+label(", ".join(p["missing_markers"]))])
            if not p["citations"]:
                out.extend(["","The pinned relationship carries no external bibliography entry."])
            for e in p["citations"]:
                ref=data["fetches"].get(e["fetch"],{})
                out.extend(["",f"**{label(e['key'])}** · {e['status']}. {label(e['bibliography'])}",
                            "",f"Citation `{e['id']}` · {e['marker_count']} description marker(s).",
                            "",f"Identity · {label(e['reason'])}. Observed title · {label(e['observed_title'])}.",
                            "",f"{e['total_blocks']} parsed blocks · {e['topical_blocks']} topical · {e['candidate_count']} selected for contextual review."])
                if e["url"]:
                    out.append(f"[Cited source](<{e['url']}>) · [Returned location](<{ref['final_url']}>) · HTTP {ref['http'] or 'unavailable'} · {ref['fetched_at']}.")
                if e["edition"]:
                    out.append(f"Edition SHA-256 · `{e['edition']}`.")
                if e.get("review_note"):
                    out.extend(["",f"**Candidate review** · {label(e['review_note'])}"])
                for a in e.get("alternate_attempts",[]):
                    out.extend(["",f"**Additional recovery attempt** · [Requested edition](<{a['url']}>) · [Redirect destination](<{a['final_url']}>). {label(a['reason'])}"])
                for a in e.get("alternates",[]):
                    rec=data["fetches"][a["fetch"]]
                    capture=f" Archive capture {a['capture_at']}." if a.get("capture_at") else ""
                    out.extend(["",f"**Alternate edition · {label(a['type'])}** · {label(a['reason'])}{capture} Retrieved {rec['fetched_at']} (HTTP {rec['http']}).",
                                f"[Publisher location](<{a['url']}>) · edition `{a['edition']}` · {label(a['locator'])}, [{a['start']}, {a['end']}).",
                                f"Source reports · {label(a['claim'])} {label(a['limit'])}"])
                for message in e["challenges"]:
                    out.extend(["",f"**Scope challenge** · {label(message)}"])
                for w in e["warrants"]:
                    out.extend(["",f"**Source reports** · {label(w['claim'])}",
                        f"MC warrant · {w['support']} · "+(", ".join(link(cid,cid) for cid in w["cores"]) or "no core warranted")+
                        f" · elements {', '.join(w['elements']) or 'unassigned'}. {label(w['limit'])}",
                        f"Passage · {label(w['locator'])} · normalized characters [{w['start']}, {w['end']}) · `{w['w']}` · parser {w['parser']} · block SHA-256 `{w['block_sha256']}`."])
            out.append("")
    out.extend(["## Method and limitations","",data["method"]["recovery"],"",data["method"]["screening"],"",
                data["method"]["limits"],"",data["method"]["profile"],"",
                f"[Pinned Enterprise STIX source]({data['catalog']['url']}). Bundle SHA-256 `{data['catalog']['sha256']}`."])
    return "\n".join(out)+"\n"+MD_NOTICE
