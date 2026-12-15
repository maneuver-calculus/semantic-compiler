"""Compare procedure evidence from published releases without reacquiring sources."""

from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from .publish import verify
from .report import STYLE, THEME


def _rows(path, name):
    return [json.loads(line) for line in (path / f"{name}.jsonl").read_bytes().splitlines()]


def _words(values):
    return ", ".join(sorted({value.replace("_", " ") for value in values}))


def _attribution(text):
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", text or "")
    return re.sub(r"\(Citation:[^)]*\)", "", text).strip()


def _read(path, prefix):
    manifest = verify(path)
    scope = manifest["scope"]
    profile = json.loads((path / "profile.json").read_bytes())
    tables = {name: _rows(path, name) for name in (
        "catalog", "citations", "claims", "mappings", "retrievals", "passages")}
    technique = next(row for row in tables["catalog"] if row["type"] == "attack-pattern")
    receipts = {row["citation_id"]: row for row in tables["retrievals"]}
    passages = {row["id"]: row for row in tables["passages"]}
    base = f"{prefix.rstrip('/')}/{manifest['release_id']}"
    citations = sorted(tables["citations"],
                       key=lambda c: (receipts[c["id"]]["status"] != "accepted", c["subject"]))
    cases = []
    findings = []
    for index, citation in enumerate(citations, start=1):
        cid = citation["id"]
        receipt = receipts[cid]
        claims = [row for row in tables["claims"] if row["citation_id"] == cid]
        maps = [row for row in tables["mappings"] if row["citation_id"] == cid]
        statements = [("ATT&CK attribution", _attribution(citation.get("catalog_attribution"))),
                      ("Cited report", citation.get("title") or "Title unresolved"),
                      ("Document identity", f"{receipt['status'].capitalize()} · {receipt['reason']}")]
        if receipt.get("observed_title") and receipt["status"] != "accepted":
            statements.append(("Returned document", receipt["observed_title"]))
        trail = [("ATT&CK procedure", f"{citation['procedure_id']} @ {citation['procedure_revision']}"),
                 ("Citation", f"{cid} · {citation['citation_key']}")]
        for claim in claims:
            modality = claim["modality"].replace("_", " ")
            statements.append((f"Source claim · {modality}", claim["statement"]))
            passage = passages[claim["block_id"]]
            trail.extend([
                ("Source excerpt", "“" + claim["quote"] + "”"),
                ("Passage", " › ".join(passage["headings"]) or "Document body"),
                ("Locator", f"{passage['locator']} · normalized characters [{claim['start']}, {claim['end']})"),
                ("Evidence", f"{claim['id']} · edition SHA-256 {claim['edition']}"),
            ])
        if not claims:
            statements.append(("Source claim", "No primary-source proposition passed the evidence policy."))
        for mapping in maps:
            statements.append(("MC interpretation", f"{mapping['support'].capitalize()} · {mapping['scope'].replace('_', ' ')}"))
            for key, name in (("P", "Required context"), ("m", "Mechanism"), ("Q", "Expected effect")):
                element = mapping["elements"][key]
                statements.append((f"{key} · {name} ({element['support']})", element["statement"]))
                if element.get("claim_id"):
                    trail.append((f"{key} warrant", element["claim_id"]))
            if mapping.get("uncertainties"):
                statements.append(("Unknowns", ", ".join(s.rstrip(".") for s in mapping["uncertainties"]) + "."))
            trail.append(("Mapping assertion", mapping["id"]))
        if not maps:
            statements.append(("MC interpretation", "No mapping assertion was published for this citation."))
        links = [("Evidence packet", f"{base}/packet.html#s{index}")]
        for label, url in (("Cited URL", citation.get("url")), ("Returned URL", receipt.get("final_url"))):
            if url and urlsplit(url).scheme in {"https", "http"} and url not in {u for _, u in links}:
                links.append((label, url))
        cases.append((citation["subject"], statements, trail, links))
        finding = " ".join(claim["statement"] for claim in claims)
        if not finding:
            finding = ("No validated source claim." if receipt["status"] == "accepted"
                       else f"Unresolved source · {receipt['reason']}.")
        effects = [f"{m['elements']['Q']['support'].capitalize()} · {m['elements']['Q']['statement']}"
                   for m in maps]
        unknowns = [u for mapping in maps for u in
                    (mapping["elements"]["Q"].get("uncertainties") or mapping.get("uncertainties", []))]
        findings.append((citation["subject"], finding,
                         " ".join(dict.fromkeys(effects)) or "No published MC consequence.",
                         unknowns[0] if unknowns else "No open condition recorded.",
                         links[0][1]))


    cited_procedures = {c["procedure_id"] for c in citations}
    catalog = {row["id"]: row for row in tables["catalog"]}
    for row in catalog.values():
        if row["type"] == "relationship" and row["id"] not in cited_procedures:
            subject = catalog[row["source_ref"]]["name"]
            findings.append((subject, "No citation attached.", "No published MC consequence.",
                             "Publisher evidence unavailable.", f"{base}/packet.html"))
            cases.append((subject,
                          [("Source claim", "This selected procedure has no attached citation."),
                           ("MC interpretation", "No publisher evidence was available.")],
                          [("ATT&CK procedure", f"{row['id']} @ {row['revision']}")],
                          [("Evidence packet", f"{base}/packet.html")]))

    accepted = sum(r["status"] == "accepted" for r in receipts.values())
    claims = tables["claims"]
    metrics = [
        ("Selected procedures", f"{scope['selected_procedures']} of {scope['eligible_procedures']}"),
        ("Citations resolved", f"{accepted} of {len(citations)}"),
        ("Source claims", f"{len(claims)} · {_words(c['modality'] for c in claims) or 'none validated'}"),
        ("MC support", _words(m["support"] for m in tables["mappings"]) or "No mapping"),
    ]
    dates = sorted({r["retrieved_at"][:10] for r in receipts.values() if r.get("retrieved_at")})
    notes = [
        ("Selection", scope["selection_basis"]),
        ("Catalog", f"Enterprise ATT&CK {scope['release']} · {scope['selected_distinct_urls']} selected URLs "
                    f"of {scope['distinct_technique_and_procedure_urls']} starting URLs for this technique."),
        ("Acquisition", f"{manifest['acquisition_mode'].capitalize()} · {', '.join(dates) or 'No capture date'}"),
        ("Profile", profile["id"]),
        ("Policy scope", profile["scope"]),
    ]
    return {"technique": scope["technique"], "name": technique["name"], "cases": cases,
            "metrics": metrics, "findings": findings, "notes": notes, "count": len(claims),
            "procedures": scope["selected_procedures"], "accepted": accepted, "citations": len(citations),
            "modalities": {row["modality"] for row in claims},
            "links": [("Release manifest", f"{base}/manifest.json"), ("Mapping profile", f"{base}/profile.json")]}


def _fields(rows):
    html = "<dl>" + "".join(f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in rows) + "</dl>"
    md = "\n".join(f"- **{label}** · {value}" for label, value in rows)
    return md, html


def _links(rows):
    md = " · ".join(f"[{label}](<{url}>)" for label, url in rows)
    html = "<footer>" + "".join(f'<a href="{escape(url, quote=True)}">{escape(label)}</a>' for label, url in rows) + "</footer>"
    return md, html


def render_review(paths, *, releases_prefix="releases"):
    """Return matching Markdown and HTML. Prefix locates releases from the saved review."""
    studies = [_read(Path(path), releases_prefix) for path in paths]
    if not studies or len({s["technique"] for s in studies}) != len(studies):
        raise ValueError("Supply one published release per distinct technique")
    title = "MC evidence across techniques"
    date = datetime.now(timezone.utc).date().isoformat()
    summary = (f"{len(studies)} techniques · {sum(s['procedures'] for s in studies)} selected procedure examples · "
               f"{sum(s['accepted'] for s in studies)} of {sum(s['citations'] for s in studies)} citations resolved · "
               f"{sum(s['count'] for s in studies)} validated source claims.")
    modalities = _words(m for s in studies for m in s["modalities"])
    limits = ("Each mapping applies to its cited example. Required context (P), mechanism (m), and expected effect (Q) "
              "have separate evidence judgments. The selected procedures and local extraction rules do not establish "
              "corpus-wide coverage or recall.")
    if modalities:
        limits += f" Published claim modalities include {modalities}."
    if any("capability" in value for study in studies for value in study["modalities"]):
        limits += " A reported capability describes what a component can do. It does not establish an occurrence on a particular host."
    md = [f"# {title}", f"Generated {date} UTC", summary, limits, "## Technique comparison"]
    html = [f"<h1>{title}</h1><p class='summary'>{escape(summary)}</p><p>{escape(limits)}</p>",
            "<h2>Technique comparison</h2><div class='comparison'>"]
    def table_row(cells):
        return "| " + " | ".join(cell.replace("|", r"\|").replace("\n", " ") for cell in cells) + " |"

    metrics_table = [table_row(["Technique", *[label for label, _ in studies[0]["metrics"]]]),
                     table_row(["---"] * (1 + len(studies[0]["metrics"])))]
    findings_table = [table_row(["Technique and example", "Source finding", "MC consequence (Q)", "One unknown"]),
                      table_row(["---"] * 4)]
    for study in studies:
        heading = f"{study['technique']} · {study['name']}"
        anchor = study["technique"].replace(".", "-")
        _, fields_html = _fields(study["metrics"])
        metrics_table.append(table_row([heading, *[value for _, value in study["metrics"]]]))
        html.append(f'<article><h3><a href="#{escape(anchor)}">{escape(heading)}</a></h3>{fields_html}')
        for subject, finding, consequence, unknown, href in study["findings"]:
            findings_table.append(table_row([f"[{study['technique']} · {subject}](<{href}>)",
                                             finding, consequence, unknown]))
            _, fields_html = _fields([("Source finding", finding), ("MC consequence (Q)", consequence),
                                      ("One unknown", unknown)])
            html.append(f'<div class="finding"><h4><a href="{escape(href, quote=True)}">{escape(subject)}</a></h4>'
                        f'{fields_html}</div>')
        html.append("</article>")
    md.extend(["\n".join(metrics_table), "### Findings by example", "\n".join(findings_table)])
    html.append("</div>")
    for study in studies:
        heading = f"{study['technique']} · {study['name']}"
        md.append(f"## {heading}")
        anchor = study["technique"].replace(".", "-")
        html.append(f'<section id="{escape(anchor)}"><h2>{escape(heading)}</h2>')
        for subject, statements, trail, links in study["cases"]:
            md.append(f"### {subject}")
            html.append(f"<article class='case'><h3>{escape(subject)}</h3>")
            fields_md, fields_html = _fields(statements)
            trail_md, trail_html = _fields(trail)
            links_md, links_html = _links(links)
            md.extend([fields_md, "#### Evidence trail", trail_md, links_md])
            html.append(fields_html + f"<details><summary>Evidence trail</summary>{trail_html}</details>" + links_html + "</article>")
        notes_md, notes_html = _fields(study["notes"])
        links_md, links_html = _links(study["links"])
        md.extend(["### Scope and policy", notes_md, links_md])
        html.append(f"<details><summary>Scope and policy</summary>{notes_html}{links_html}</details></section>")
    extra_css = """
body{max-width:76rem}.summary{font-size:1.15rem;font-weight:600}main>h2{margin-top:2rem}
.comparison{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:1.5rem;margin:1rem 0 2rem}
.comparison article{border-top:2px solid var(--accent);padding-top:.8rem}.comparison dt{margin-top:.6rem}
.finding{border-top:1px solid var(--rule);padding-top:.6rem;margin-top:1rem}.finding h4{margin:0}.finding dd{margin-bottom:.45rem}
h3{line-height:1.3;margin:.5rem 0 1rem}.case{padding:.6rem 0 1rem}.case+.case{border-top:1px solid var(--rule)}
dl{margin:.8rem 0}dt{font-weight:650}dd{margin:0 0 .7rem}details{border-left:2px solid var(--rule);padding-left:1rem}
summary{cursor:pointer;color:var(--accent);font-weight:600}summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
@media(min-width:52rem){.case dl,section>details dl{display:grid;grid-template-columns:13rem 1fr;gap:.45rem 1rem}dd{margin:0}}
"""
    page = (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width, initial-scale=1"><title>{title}</title><style>{STYLE}{extra_css}</style>'
            f'<header>MC evidence corpus · Generated {date} UTC<button type="button">Appearance</button></header>'
            f'<main>{"".join(html)}</main><script>{THEME}</script></html>')
    return "\n\n".join(md) + "\n", page
