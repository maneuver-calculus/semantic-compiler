"""Render the same evidence packet to portable Markdown and standalone HTML."""
from collections import Counter
from html import escape
import re


def sections(t, meta, profile):
    cites = t["citations"]
    receipts = {r["citation_id"]: r for r in t["retrievals"]}
    accepted = sum(r["status"] == "accepted" for r in receipts.values())
    claims = t["claims"]
    scope = meta["scope"]
    dates = sorted({r["retrieved_at"][:10] for r in receipts.values() if r.get("retrieved_at")})
    technique = next(row for row in t["catalog"] if row["type"] == "attack-pattern")
    overview = [
        f"Enterprise ATT&CK {scope['release']} · {technique['external_id']} {technique['name']} · "
        f"{', '.join(dates) or 'No capture date'} · {meta['acquisition_mode']} acquisition.",
        f"Selected procedure examples • {scope['selected_procedures']} of {scope['eligible_procedures']}. "
        f"Primary citations resolved • {accepted} of {len(cites)}. "
        f"Scoped claims supported • {len(claims)}.",
        f"The sample covers {scope['selected_distinct_urls']} of {scope['distinct_technique_and_procedure_urls']} "
        f"starting URLs for this technique. {scope['selection_basis']} This selection cannot estimate recall."]
    result = [("Study scope", overview, [])]
    for c in sorted(cites, key=lambda c: (receipts[c["id"]]["status"] != "accepted", c["subject"])):
        r = receipts[c["id"]]
        attribution = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", c["catalog_attribution"])
        attribution = re.sub(r"\(Citation:[^)]*\)", "", attribution).strip()
        lines = [f"Cited report • {c['title'] or 'Title unresolved'}.",
                 f"Document identity • {r['status']}. {r['reason']}.",
                 f"Retrieval • HTTP {r.get('http_status') or 'unavailable'}. "
                 f"Observed title • {r.get('observed_title') or 'unavailable'}.",
                 f"ATT&CK attribution • {attribution}",
                 f"Procedure revision • {c['procedure_id']} @ {c['procedure_revision']}."]
        found = [p for p in claims if p["citation_id"] == c["id"]]
        if not found:
            lines.append("Source claim • No primary-source proposition passed the evidence policy.")
        for p in found:
            b = next(b for b in t["passages"] if b["id"] == p["block_id"])
            lines.extend([f"Source claim • {p['statement']}",
                          f"Publisher excerpt • “{p['quote']}”",
                          f"Passage • {' › '.join(b['headings'])}. {b['locator']}, "
                          f"normalized characters [{p['start']}, {p['end']}).",
                          f"Claim • {p['id']}. Edition SHA-256 • {p['edition']}."])
        for m in t["mappings"]:
            if m["citation_id"] != c["id"]:
                continue
            lines.append(f"MC interpretation • {m['support']} · example scope.")
            for key, label in [("P", "Required context"), ("m", "Mechanism"), ("Q", "Expected effect")]:
                e = m["elements"][key]
                lines.append(f"{key} · {label} [{e['support']}] • {e['statement']}")
            if m.get("uncertainties"):
                lines.append("Unknowns • " + ", ".join(u.rstrip(".") for u in m["uncertainties"]) + ".")
            lines.append(f"Mapping • {m['id']}.")
        links = [("Cited URL", c["url"])] if c["url"] else []
        if r["final_url"] and r["final_url"] != c["url"]:
            links.append(("Returned destination", r["final_url"]))
        result.append((c["subject"], lines, links))
    counts = Counter(d["status"] for d in t["dispositions"])
    result.extend([
        ("Coverage and limits", [
            f"{len(t['passages'])} distinct normalized HTML blocks in accepted editions. "
            "Each has a disposition for its citation. An unresolved citation has one disposition without a block.",
            *[f"{k.replace('_', ' ')} • {v}" for k, v in sorted(counts.items())],
            f"Extraction scope • {profile['scope']} A block with no match can still contain relevant evidence.",
            "The parser covers semantic HTML text blocks. Images, document layout, OCR, PDFs and free-form semantic extraction "
            "were outside this run. Model calls and paid provider spend were both zero."], []),
        ("Profile and provenance", [
            f"Local mapping profile • {profile['id']}. The profile records the P/m/Q interpretation rules and their design basis.",
            "Supported elements link to claim IDs. Unknown elements carry no warrant. No human adjudication or approved core-record alignment was performed.",
            f"Catalog commit • {scope['commit']}. Enterprise bundle SHA-256 • {scope['bundle_sha256']}.",
            "The release manifest pins the implementation, catalog subset, profile and output files by digest. "
            "The JSON Lines tables preserve revisions, retrievals, evidence spans, dispositions and mapping links. "
            "Original response bodies stay in the local acquisition store."],
         [("Pinned Enterprise catalog", scope["source_url"]), ("ATT&CK technique", "https://attack.mitre.org/techniques/" + technique["external_id"].replace(".", "/") + "/")])])
    return result


STYLE = """
:root{color-scheme:light dark;--bg:#fafaf8;--ink:#17252b;--muted:#53646a;--accent:#176056;--rule:#c9d1cf}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#161c1e;--ink:#edf1ef;--muted:#b5c3c4;--accent:#90dfc9;--rule:#465352}}
:root[data-theme=dark]{color-scheme:dark;--bg:#161c1e;--ink:#edf1ef;--muted:#b5c3c4;--accent:#90dfc9;--rule:#465352}
:root[data-theme=light]{color-scheme:light}
*{box-sizing:border-box}body{margin:auto;padding:2rem clamp(1rem,5vw,4rem) 5rem;max-width:60rem;background:var(--bg);color:var(--ink);font:1rem/1.6 system-ui,sans-serif;overflow-wrap:anywhere}
header{display:flex;align-items:center;justify-content:space-between;gap:1rem;padding-bottom:1rem;border-bottom:1px solid var(--rule);color:var(--muted)}
button{font:inherit;color:var(--ink);background:transparent;border:1px solid var(--rule);border-radius:.55rem;padding:.3rem .8rem;cursor:pointer}
h1{font-size:clamp(2.2rem,6vw,3.8rem);line-height:1.07;letter-spacing:-.05em;margin:3rem 0 1.4rem}
h2{font-size:1.55rem;line-height:1.2;letter-spacing:-.03em;margin:0 0 1rem}
section{border-top:1px solid var(--rule);padding:1.7rem 0 1.2rem}p{margin:.6rem 0}
b{font-weight:650}a{color:var(--accent);text-underline-offset:3px}a:hover{text-decoration-thickness:2px}
a:focus-visible,button:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
nav,footer{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;margin:1.3rem 0}footer{font-size:.9rem}
"""
THEME = """
const btn=document.querySelector('button'), root=document.documentElement;
let saved;try{saved=localStorage.getItem('mc-corpus-theme')}catch{}
if(['light','dark'].includes(saved))root.dataset.theme=saved;
function current(){return root.dataset.theme||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}
function label(){btn.textContent=current()==='dark'?'Light mode':'Dark mode'}
btn.onclick=()=>{root.dataset.theme=current()==='dark'?'light':'dark';try{localStorage.setItem('mc-corpus-theme',current())}catch{}label()};
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',label);label();
"""


def render(tables, meta, profile):
    title = next(row["name"] for row in tables["catalog"] if row["type"] == "attack-pattern")
    md = ["# " + title]
    html = []
    nav = []
    for i, (heading, paragraphs, links) in enumerate(sections(tables, meta, profile)):
        md.extend(["## " + heading, *paragraphs])
        nav.append(f'<a href="#s{i}">{escape(heading)}</a>')
        html.append(f'<section id="s{i}"><h2>{escape(heading)}</h2>')
        for paragraph in paragraphs:
            label, sep, body = paragraph.partition(" • ")
            html.append("<p>" + (f"<b>{escape(label)}</b> · {escape(body)}" if sep
                                 else escape(paragraph)) + "</p>")
        if links:
            md.append(" · ".join(f"[{k}]({url})" for k, url in links))
            html.append("<footer>" + "".join(f'<a href="{escape(url, quote=True)}">{escape(k)}</a>'
                                               for k, url in links) + "</footer>")
        html.append("</section>")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · MC evidence corpus</title><style>{STYLE}</style>
<header>MC evidence corpus<button type="button">Appearance</button></header><main><h1>{escape(title)}</h1>
<nav aria-label="Packet sections">{''.join(nav)}</nav>{''.join(html)}</main><script>{THEME}</script></html>"""
    return "\n\n".join(md) + "\n", page
