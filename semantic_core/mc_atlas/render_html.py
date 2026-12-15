"""Self-contained, progressively disclosed review of compiled technique atlases."""
from .presentation import HTML_NOTICE, partial_scope
from collections import defaultdict
from html import escape
from urllib.parse import urlsplit


def e(value):
    return escape(str(value if value is not None else "Unknown"), quote=True)


def url_link(url, label):
    if url and urlsplit(url).scheme in {"http", "https"}:
        return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
    return e(label)


def terms(items):
    return '<dl>' + ''.join(f'<dt>{e(k)}</dt><dd>{e(v)}</dd>' for k, v in items) + '</dl>'


def bullets(items):
    return '<ul>' + ''.join(f'<li>{e(item)}</li>' for item in items) + '</ul>'


def refs(cid, name, attr):
    return f'<a href="#{e(cid)}" data-jump="{attr}">{e(name)}</a>'


def core_panel(core, procedures):
    cid = core["id"]
    variants = defaultdict(list)
    for rid in core["procedures"]:
        p = procedures[rid]
        for m in p["memberships"]:
            if m["core"] == cid:
                variants[m["variant"]].append(p)
    variant_list = []
    for label, rows in sorted(variants.items(), key=lambda v: (-len(v[1]), v[0])):
        links = ', '.join(refs(p["id"], p["subject"], "procedure") for p in rows)
        variant_list.append(f'<li><strong>{e(label)}</strong> · {len(rows)}<div>{links}</div></li>')
    n = len(core["procedures"])
    axis = ''.join(f'<div><b>{symbol} <span>{label}</span></b><p>{e(core[symbol])}</p></div>'
                   for symbol, label in (("P","Required context"),("m","Mechanism"),("Q","Yielded state")))
    return (f'<details class="core" id="{e(cid)}"><summary><strong>{e(core["name"])}</strong>'
            f'<small>{n} procedure{"s" if n != 1 else ""}</small></summary>'
            f'<div class="inner"><code>{e(cid)}</code><div class="axis">{axis}</div>'
            f'<p><b>Boundary</b> · {e(core["boundary"])}</p><b>Unknown conditions</b>{bullets(core["unknowns"])}'
            f'<details><summary>Implementation variants and linked procedures · {len(variants)}</summary>'
            f'<ul class="variants">{"".join(variant_list)}</ul></details>'
            f'<button type="button" class="filter-core" value="{e(cid)}">Show linked procedures</button></div></details>')


def alternate(record, fetches):
    url = record.get("recovery_url") or record.get("url") or record.get("final_url")
    rec=fetches.get(record.get("fetch"),{})
    known = (("Capture time",record.get("capture_at")),("Retrieved at",rec.get("fetched_at")),("HTTP status",rec.get("http")),("Edition URL",url),("Recovery type",record.get("type") or record.get("kind")),
             ("Edition SHA-256",record.get("edition") or record.get("sha256")),
             ("Passage locator",record.get("locator")),
             ("Character offsets",f'{record["start"]}–{record["end"]} (end exclusive)' if "start" in record else None),("Document identity",record.get("identity")),
             ("Identity basis",record.get("identity_basis") or record.get("reason")),
             ("Reported finding",record.get("claim")),("Limit",record.get("limit")))
    return ('<section class="warrant"><h5>Alternate edition</h5>'
            '<p>Independent publisher recovery. Corroboration of a reported purpose does not assign a maneuver core.</p>'
            + terms([(key,value) for key,value in known if value])
            + (url_link(url,"Open alternate source") if url else "") + '</section>')


def citation(edge, fetches, cores):
    receipt = fetches.get(edge["fetch"], {})
    title = edge["expected_title"] or edge["key"]
    lineage = terms([("Citation edge",edge["id"]),("Citation key",edge["key"]),
                     ("Bibliography",edge.get("bibliography") or "Unspecified"),
                     ("Requested URL",edge.get("url")),("Final URL",receipt.get("final_url")),
                     ("Retrieval time",receipt.get("fetched_at")),("HTTP status",receipt.get("http")),
                     ("Retrieval",receipt.get("status")),("Media",receipt.get("media")),
                     ("Retrieval detail",receipt.get("reason") or "No additional detail"),
                     ("Document identity",edge["identity"]),("Identity decision",edge["reason"]),
                     ("Edition SHA-256",edge.get("edition")),("Parsed blocks",edge["total_blocks"]),
                     ("Topical blocks",edge["topical_blocks"]),("Ranked candidates",edge["candidate_count"])])
    redirects = [f'{r.get("http","")} · {r.get("from","")} → {r.get("to","")}' for r in receipt.get("redirects", [])]
    warrants = []
    for w in edge["warrants"]:
        targets = ', '.join(refs(cid, cores[cid]["name"], "core") for cid in w["cores"])
        loc = terms([("Warrant ID",w["w"]),("Edition SHA-256",w["edition"]),("Parser",w["parser"]),
                     ("Passage",w["locator"]),("Character offsets",f'{w["start"]}–{w["end"]} (end exclusive)'),
                     ("Block SHA-256",w["block_sha256"])])
        warrants.append(f'<section class="warrant" id="w-{e(w["w"])}"><strong>Source claim</strong>'
                        f'<p>{e(w["claim"])}</p><p><b>Interpretation</b> · {e(w["support"])} · '
                        f'{e(", ".join(w["elements"]))} · {targets}</p><p><b>Limit</b> · {e(w["limit"])}</p>'
                        f'<details><summary>Passage locator and hashes</summary>{loc}</details></section>')
    alternates_attempted = "".join('<div><h5>Alternate recovery attempt</h5>'+terms([
        ("Attempted URL",a.get("url")),("Final URL",a.get("final_url")),("Outcome",a.get("reason"))
    ])+'</div>' for a in edge.get("alternate_attempts", []))
    review_note = '<p><b>Candidate review</b> · '+e(edge['review_note'])+'</p>' if edge.get('review_note') else ''
    challenge = ('<h5>Attribution or scope challenges</h5>' + bullets(edge["challenges"])) if edge["challenges"] else ''
    return (f'<details class="citation"><summary><strong>{e(title)}</strong><small>{e(edge["status"])}</small></summary>'
            f'<div class="inner"><p>{url_link(edge["url"],"Open cited source")}</p>{challenge}{review_note}'
            f'{"".join(warrants) or "<p>No confirmed passage warrant for this edge.</p>"}'
            f'{"".join(alternate(a,fetches) for a in edge.get("alternates", []))}{alternates_attempted}'
            f'<details><summary>Retrieval and identity receipt</summary>{lineage}'
            f'{("<h5>Redirect chain</h5>"+bullets(redirects)) if redirects else ""}</details></div></details>')


def procedure(p, cores, fetches):
    ms = p["memberships"]
    placements = []
    for m in ms:
        links = ', '.join(f'<a href="#w-{e(w)}" data-jump="warrant">Warrant {i}</a>' for i,w in enumerate(m['warrants'],1))
        placements.append(f'<li>{refs(m["core"],cores[m["core"]]["name"],"core")} · {e(m["basis"])}'
                          f'<p>{e(m["variant"])}. {e(m["rationale"])}</p>{links}</li>')
    note = f'<p><b>Open question</b> · {e(p["catalog_open"])}</p>' if p['catalog_open'] else ''
    alt = '<h5>Alternatives</h5>'+bullets(p['alternatives']) if p['alternatives'] else ''
    ids = terms([("Procedure relationship",p["id"]),("Relationship revision",p["revision"]),
                 ("Catalog subject",p["subject_id"]),("Subject revision",p["subject_revision"]),
                 ("Technique",p["technique_id"]),("Technique revision",p["technique_revision"]),
                 ("Catalog description SHA-256",p["description_sha256"])])
    states = (" multi" if len(ms)>1 else "") + (" unplaced" if not ms else "") + (" open" if p["catalog_open"] else "")
    states += " report" if p["evidence"]=="report passage" else " catalog"
    if any(c["challenges"] for c in p["citations"]):
        states += " challenge"
    keys = [p["subject"],p["id"],p["subject_external_id"]] + [c["key"] for c in p["citations"]]
    keys += [c["expected_title"] or "" for c in p["citations"]] + [cores[m["core"]]["name"] for m in ms]
    return (f'<details id="{e(p["id"])}" class="proc" data-keys="{e(" ".join(keys).lower())}" '
            f'data-cores="{e(" ".join(m["core"] for m in ms))}" data-states="{e(states.strip())}">'
            f'<summary><strong>{e(p["subject"])}</strong><small>{e(p["subject_external_id"])} · {len(ms)} '
            f'placement{"s" if len(ms)!=1 else ""} · {e(p["evidence"])}</small></summary><div class="inner">'
            f'<h4>MC interpretation</h4><ul class="placements">{"".join(placements)}</ul>{note}{alt}'
            f'<h4>Citation evidence · {len(p["citations"])}</h4>'
            f'{"".join(citation(c,fetches,cores) for c in p["citations"]) or "<p>No bibliography edge.</p>"}'
            f'<details><summary>Catalog lineage</summary>{ids}</details></div></details>')


def technique(t, fetches):
    counts=t["counts"]
    cores={c["id"]:c for c in t["cores"]}
    procs={p["id"]:p for p in t["procedures"]}
    stats=[
        ("Catalog procedures",counts["procedures"]),("With a placement",counts["placed"]),
        ("Multiple cores",counts["multi"]),("Unplaced",counts["unplaced"]),
        ("With a source claim",counts["report_procedures"]),("Citation edges",counts["citation_edges"])
    ]
    coverage = terms([("Procedures with a report-backed core",counts.get("report_core_procedures",0)),
                      ("Procedures with any retained source claim",counts["report_procedures"]),
                      ("Alternate editions",counts.get("alternate_editions",0)),
                      ("Catalog placements before source review",f'{counts["catalog_placed"]} procedures placed on catalog evidence before source review'),
                      ("Distinct cited URLs",counts["source_urls"]),("Matched citation documents",counts["matched_edges"]),
                      ("Edges with a warrant",counts["warrant_edges"]),("Warrants",counts["warrants"]),
                      ("Overlapping memberships",counts["memberships"]), *counts["edge_statuses"].items()])
    core_opts=''.join(f'<option value="{e(c["id"])}">{e(c["name"])}</option>' for c in cores.values())
    status_opts=''.join(f'<option value="{code}">{label}</option>' for code,label in
                        (('report','Report passage'),('catalog','Catalog only'),('multi','Multiple placements'),
                         ('unplaced','Unplaced'),('open','Open catalog question'),('challenge','Scope challenge')))
    return (f'<article id="tech-{e(t["id"])}" class="tech"><p class="overline">{e(t["id"])}</p><h2>{e(t["name"])}</h2>'
            f'<div class="stats">{"".join(f"<div><b>{n}</b><span>{e(label)}</span></div>" for label,n in stats)}</div>'
            f'<details><summary>Evidence coverage and citation outcomes</summary>{coverage}</details>'
            f'<section><h3>Proposed maneuver cores</h3><p class="sub">Follow each core from required context through mechanism to yielded state. A procedure can link to several cores.</p>'
            f'<div class="cores">{"".join(core_panel(c,procs) for c in cores.values())}</div></section>'
            f'<section class="roster"><h3 tabindex="-1">Procedure index</h3><div class="controls">'
            f'<label>Search<input type="search" placeholder="Subject, core, source or ID"></label>'
            f'<label>Core<select class="cf"><option value="">All cores</option>{core_opts}</select></label>'
            f'<label>Placement or evidence<select class="sf"><option value="">All procedures</option>{status_opts}</select></label>'
            f'<button type="button" class="clear">Reset filters</button></div>'
            f'<p class="result" aria-live="polite">{len(procs)} of {len(procs)} procedures</p>'
            f'{"".join(procedure(p,cores,fetches) for p in procs.values())}</section></article>')


STYLE = """
:root{color-scheme:light;--bg:#fafaf9;--surface:#fff;--ink:#161b20;--muted:#4b5660;--line:#d7dce0;--tint:#edf3f6;--accent:#14556b;--focus:#a8470b}
:root[data-theme=dark]{color-scheme:dark;--bg:#121619;--surface:#1c2125;--ink:#f0f2f3;--muted:#b6c0c7;--line:#3b444c;--tint:#25353b;--accent:#91d8e4;--focus:#ffae73}
@media(prefers-color-scheme:dark){:root:not([data-theme]){color-scheme:dark;--bg:#121619;--surface:#1c2125;--ink:#f0f2f3;--muted:#b6c0c7;--line:#3b444c;--tint:#25353b;--accent:#91d8e4;--focus:#ffae73}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main,header{max-width:1120px;margin:auto;padding:1.5rem clamp(1rem,4vw,3.2rem)}header{padding-bottom:0}
h1,h2,h3,h4,h5,p{margin:0 0 .65rem}h1{font-size:clamp(2rem,5vw,3.6rem);line-height:1.1;letter-spacing:-.055em}
h2{font-size:clamp(1.65rem,3.3vw,2.6rem);line-height:1.18;letter-spacing:-.035em}h3{font-size:1.45rem;letter-spacing:-.025em}
h4{font-size:1.1rem;margin-top:1.1rem}h5{font-size:1rem;margin-top:1rem}.sub,.overline,small,dt,.result{color:var(--muted)}
.overline{font-size:.82rem;font-weight:650;letter-spacing:.045em}.top,.nav,.controls{display:flex;align-items:center;gap:.65rem;flex-wrap:wrap}
.top{justify-content:space-between;margin-bottom:1rem}.nav{border-bottom:1px solid var(--line);padding:.7rem 0}.nav a{padding:.35rem .65rem;border-radius:.45rem}
.nav a[aria-current=true]{background:var(--tint);text-decoration:underline;font-weight:650}.tech{padding:1.1rem 0 2rem}.tech>section{margin-top:2rem}
a{color:var(--accent);text-underline-offset:3px}button,input,select{font:inherit;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:.5rem;padding:.47rem .7rem;max-width:100%}
button,select,summary{cursor:pointer}button:hover,summary:hover{background:var(--tint)}:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.flow,.stats,.axis{display:grid;gap:1px;background:var(--line);border:1px solid var(--line);border-radius:.65rem;overflow:hidden}
.flow{grid-template-columns:repeat(3,1fr);margin:1.15rem 0}.flow>div,.stats>div,.axis>div{background:var(--surface);padding:.75rem .95rem}
.flow b,.flow span,.stats b,.stats span,.axis b{display:block}.flow span,.stats span,.axis span{color:var(--muted);font-size:.87rem}.flow b{color:var(--accent)}
.stats{grid-template-columns:repeat(6,1fr);margin:1rem 0}.stats b{font-size:1.6rem;line-height:1.2;letter-spacing:-.04em}.axis{grid-template-columns:repeat(3,1fr);margin:.9rem 0}.axis b{font-size:1.2rem;color:var(--accent)}.axis p{font-size:.94rem;margin:.4rem 0}
details{border-top:1px solid var(--line)}summary{padding:.65rem .3rem;border-radius:.2rem}summary small{display:inline-block;margin-left:.65rem}details[open]>summary{color:var(--accent)}
.inner{padding:.45rem .6rem .9rem 1.15rem}.core,.proc,.citation{background:var(--surface)}.core>summary,.proc>summary,.citation>summary{padding:.8rem .75rem}
.cores,.roster>.proc{border-left:1px solid var(--line);border-right:1px solid var(--line)}.cores,.roster>.proc:last-of-type{border-bottom:1px solid var(--line)}
dl{display:grid;grid-template-columns:minmax(110px,175px) 1fr;gap:.35rem 1rem;margin:.7rem 0 1rem}dd{margin:0;min-width:0}code{font: .82rem ui-monospace,monospace;color:var(--muted)}
.placements,.variants{padding-left:1.3rem}.placements li,.variants li{margin-bottom:.7rem}.controls{align-items:flex-end;margin:.8rem 0}.controls label{display:grid;gap:.2rem;color:var(--muted);font-size:.86rem;min-width:0}.controls input,.controls select{font-size:.95rem;min-width:0;width:100%}
.warrant{border-left:3px solid var(--accent);padding:.7rem 1rem;margin:.7rem 0;background:var(--tint)}[hidden]{display:none!important}
footer{border-top:1px solid var(--line);padding:1.25rem 0;color:var(--muted);font-size:.88rem}
@media(max-width:680px){.stats{grid-template-columns:repeat(3,1fr)}.axis,.flow{grid-template-columns:1fr}.flow>div,.axis>div{padding:.5rem .75rem}.flow span{display:inline}
.controls{display:grid;grid-template-columns:1fr 1fr}.controls label:first-child{grid-column:1/-1}.controls label:nth-child(2){grid-column:1/-1}
dl{grid-template-columns:1fr;gap:.1rem}dd{margin-bottom:.5rem}.inner{padding-left:.6rem}summary small{display:block;margin-left:1.1rem}.nav{gap:.3rem}}
"""


SCRIPT = """
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
const panels=$$('.tech'), byId=id=>document.getElementById(id);
const theme=$('#theme'), media=window.matchMedia('(prefers-color-scheme: dark)');
function themeLabel(){const dark=(document.documentElement.dataset.theme||(media.matches?'dark':'light'))==='dark';
 theme.textContent=dark?'Light mode':'Dark mode';theme.setAttribute('aria-label','Switch to '+(dark?'light':'dark')+' mode');}
themeLabel();media.addEventListener?.('change',themeLabel);
theme.onclick=()=>{const next=(document.documentElement.dataset.theme||(media.matches?'dark':'light'))==='dark'?'light':'dark';
 document.documentElement.dataset.theme=next;try{localStorage.setItem('mc-atlas-theme',next);}catch{}themeLabel();};
function showPanel(p){panels.forEach(t=>t.hidden=t!==p);$$('.nav a').forEach(a=>a.setAttribute('aria-current',String(a.hash==='#'+p.id)));}
function filter(p){const q=$('input',p).value.trim().toLowerCase(),c=$('.cf',p).value,s=$('.sf',p).value;
 let shown=0;const list=$$('.proc',p);for(const row of list){ const visible=(!q||row.dataset.keys.includes(q))&&(!c||row.dataset.cores.split(' ').includes(c))&&(!s||row.dataset.states.split(' ').includes(s));row.hidden=!visible;if(visible)shown++;}
 $('.result',p).textContent=shown+' of '+list.length+' procedures'+(shown===0?' · No matching procedures.':'');}
function reset(p){$('input',p).value='';$('.cf',p).value='';$('.sf',p).value='';filter(p);}
const stack=[];
function save(){const p=panels.find(x=>!x.hidden);if(!p)return;stack.push({p,y:window.scrollY,element:document.activeElement,q:$('input',p).value,c:$('.cf',p).value,s:$('.sf',p).value});$('#back').hidden=false;}
$('#back').onclick=()=>{const a=stack.pop();if(!a)return;showPanel(a.p);$('input',a.p).value=a.q;$('.cf',a.p).value=a.c;$('.sf',a.p).value=a.s;filter(a.p);a.element?.focus({preventScroll:true});window.scrollTo(0,a.y);$('#back').hidden=!stack.length;};
function reveal(target){const p=target.closest('.tech');if(!p)return;showPanel(p);
 const proc=target.closest('.proc');if(proc?.hidden)reset(p);
 for(let el=target;el&&el!==p;el=el.parentElement)if(el.tagName==='DETAILS')el.open=true;
 const focusTarget=target.tagName==='DETAILS'?target.querySelector('summary'):target;
 if(!focusTarget.hasAttribute('tabindex')&&focusTarget.tagName!=='SUMMARY')focusTarget.tabIndex=-1;
 focusTarget.focus({preventScroll:true});target.scrollIntoView({block:'start'});}
for(const p of panels){$('.controls',p).addEventListener('input',()=>filter(p));$('.controls',p).addEventListener('change',()=>filter(p));
 $('.clear',p).onclick=()=>{reset(p);$('input',p).focus();};
 for(const b of $$('.filter-core',p))b.onclick=()=>{save();reset(p);$('.cf',p).value=b.value;filter(p);reveal($('.roster h3',p));};}
document.addEventListener('click',ev=>{const a=ev.target.closest('a[data-jump],.nav a');if(!a||ev.ctrlKey||ev.metaKey||ev.shiftKey||ev.altKey)return;
 const target=byId(a.hash.slice(1));if(!target)return;ev.preventDefault();save();reveal(target);});
const initial=byId(location.hash.slice(1));if(initial?.closest('.tech'))reveal(initial);else if(panels.length)showPanel(panels[0]);
"""


def render(data):
    groups=data["techniques"]
    c=data["catalog"]
    nav=''.join(f'<a href="#tech-{e(t["id"])}">{e(t["id"])} · {e(t["name"])}</a>' for t in groups)
    catalog_url=url_link(c["url"],"Pinned Enterprise catalog")
    meta=terms([("ATT&CK release",c["release"]),("Catalog commit",c["commit"]),("Collection ID",c["collection"]),("Bundle SHA-256",c["sha256"])])
    panels=''.join(technique(t,data["fetches"]) for t in groups)
    scope = partial_scope(groups)
    metadata = dict(data.get("method", {}))
    if scope:
        metadata["scope"] = scope
    method=''.join('<p><b>'+e(key.capitalize())+'</b> · '+e(value)+'</p>' for key,value in metadata.items())
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MC procedure atlas · ATT&amp;CK {e(c["release"])}</title><style>{STYLE}</style>
<script>try{{const t=localStorage.getItem('mc-atlas-theme');if(['light','dark'].includes(t))document.documentElement.dataset.theme=t;}}catch{{}}</script></head>
<body><header><div class="top"><span class="overline">Enterprise ATT&amp;CK {e(c["release"])} · Snapshot {e(data["date"])}</span>
<div><button id="back" hidden type="button">Return to previous view</button> <button id="theme" type="button">Switch theme</button></div></div>
<h1>Maneuver evidence atlas</h1><p class="sub">{sum(len(g['procedures']) for g in groups)} procedures reviewed · {sum(len(g['cores']) for g in groups)} proposed cores · {sum(g['counts']['report_procedures'] for g in groups)} procedures with a verified source passage.</p>
<div class="flow" aria-label="Catalog, interpretation and evidence"><div><b>Catalog procedure</b><span>Who or what ATT&amp;CK describes</span></div>
<div><b>Proposed P → m → Q</b><span>Required context, mechanism and yielded state</span></div><div><b>Source warrant</b><span>What the cited passage supports</span></div></div>
<nav class="nav" aria-label="Technique selection">{nav}</nav></header><main>{'<p>'+e(scope)+'</p>' if scope else ''}{panels}
<footer><details><summary>Method, limitations and catalog provenance</summary>{method}{meta}<p>{catalog_url}</p><p>Core boundaries are interpretive. Counts overlap when a procedure supports more than one core. Unconfirmed passages and unavailable reports leave evidence open.</p></details>{HTML_NOTICE}</footer></main>
<script>{SCRIPT}</script></body></html>'''
