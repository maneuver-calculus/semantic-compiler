"""Data-driven two-sided maneuver rosters. Draw only relationship identities."""
from .presentation import HTML_NOTICE, partial_scope
from collections import defaultdict
from html import escape
from math import ceil
from importlib.resources import files
import textwrap

from .render_html import core_panel, procedure

ASSETS = files("mc_atlas") / "data"


def text(x,y,value,css="label",align="start"):
    return f'<text class="{css}" x="{x}" y="{y}" text-anchor="{align}">{escape(value)}</text>'


def box(x,y,w,h,css):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="{css}"/>'


def graphic(g):
    rows={p["id"]:p for p in g["procedures"]}
    cores=g["cores"]
    codes={c["id"]:str(i+1) for i,c in enumerate(cores)}
    ordered=sorted(rows,key=lambda rid:(rows[rid]["subject"].casefold(),rid))
    ids={rid:[m["core"] for m in p["memberships"]] for rid,p in rows.items()}
    # Only per-maneuver lists and per-procedure links are needed.
    shared=defaultdict(list)
    single=defaultdict(list)
    other=defaultdict(list)
    for rid in ordered:
        keys=ids[rid]
        if not keys:
            other[rows[rid]["status"]].append(rid)
        for k in keys:
            (shared if len(keys)>1 else single)[k].append(rid)
    col=max(208,24+max((len(rows[r]["subject"])*10 for r in rows),default=0))
    cols=max(2,min(5,ceil(max(map(len,single.values()),default=0)/65)+1))
    sides=[[],[]]
    heights=[0,0]
    pos={}
    for c in sorted(cores,key=lambda c:-len(c["procedures"])):
        k=c["id"]
        side=int(heights[0]>heights[1])
        n=(cols if len(single[k])>65 else 2)-int(bool(shared[k]))
        lines=textwrap.wrap(c["name"],(max(500,(n+int(bool(shared[k])))*col+24)-110)//12)
        head=26+24*len(lines)
        h=head+24+26*max(1,len(shared[k]),ceil(len(single[k])/n))
        pos[k]=(side,heights[side],h,head,n,lines)
        sides[side].append(k)
        heights[side]+=h+18
    keys_by_row={r:sorted(keys,key=lambda k:pos[k][:2]) for r,keys in ids.items()}
    # Each repeated name needs k-1 segments. Visit one side down and the other up.
    links=[]
    for rid,keys in keys_by_row.items():
        sequence=[k for k in keys if pos[k][0]==0]+[k for k in reversed(keys) if pos[k][0]==1]
        links.extend((rid,a,b) for a,b in zip(sequence,sequence[1:]))
    lanes=[[],[]]
    for link in links:
        _,a,b=link
        if pos[a][0]==pos[b][0]:
            lanes[pos[a][0]].append(link)
    gap=190+7*sum(map(len,lanes))
    # Keep singleton branches compact and use extra columns only where needed.
    side_width=[max(500,max(((cols if len(single[k])>65 else 2)*col+24 for k in ks),default=500)) for ks in sides]
    width=sum(side_width)+gap+80
    mid=width/2
    top=148
    parts=[]
    ports={}
    def name(rid,key,x,y,w,align="start"):
        p=rows[rid]
        code=codes.get(key,"?" if p["status"]=="unresolved" else "…")
        letters=[codes[k] for k in ids[rid]]
        title=p["subject"]+" · "+(" / ".join(letters) or p["status"])
        style="plain" if len(letters)<2 else "read" if len(letters)==2 else "special"
        label=escape(p["subject"],quote=True)
        search=escape(f'{p["subject"]} {p.get("subject_external_id","")} {rid}',quote=True)
        # The shared filter needs only the degree, even with two-digit maneuver numbers.
        parts.append(f'<a href="#{escape(rid)}" class="entry {style}" data-row="{escape(rid)}" data-code="{code}" data-pattern="{"x"*len(letters)}" data-search="{search}" aria-label="{escape(title)}"><title>{escape(title)}</title>'+
                     box(x,y-12,w,24,"hit")+text(x+10 if align=="start" else x+w-10,y+5,p["subject"],align=align)+'</a>')
        if key:
            ports[rid,key]=(x+w if pos[key][0]==0 else x,y)
    title=textwrap.wrap(g["name"],max(20,(width-180)//19))
    top+=40*(len(title)-1)
    parts.append(text(mid,25,g["id"]+"   ·   "+("DRAFT" if g.get("draft") else "MANEUVER MAP"),"kicker","middle"))
    parts.extend(text(mid,61+40*i,line,"objective","middle") for i,line in enumerate(title))
    total=sum(map(len,ids.values()))
    multi=sum(len(v)>1 for v in ids.values())
    parts.append(text(mid,top-57,f"{len(cores)} maneuvers   ·   {len(rows)} procedures   ·   {total} tags   ·   {multi} shared","title","middle"))
    parts.append(text(mid,top-33,"Solid lines join copies of one procedure. Dots mark endpoints. Crossings add no membership.","caption","middle"))
    if cores:
        parts.append(f'<path class="trunk" d="M{mid} {top-22}V{top-12}H24V{top+heights[0]-54}"/>')
        if sides[1]:
            parts.append(f'<path class="trunk" d="M{mid} {top-12}H{width-24}V{top+heights[1]-54}"/>')
    for k,(side,dy,h,head,n,lines) in pos.items():
        card=side_width[side]
        x=40+side*(side_width[0]+gap)
        y=top+dy
        outer=x if side==0 else x+card
        parts.append(f'<path class="trunk" d="M{outer} {y+head/2}h{16 if side else -16}"/>')
        parts.append(f'<g class="branch read" data-code="{codes[k]}">'+box(x,y,card,h,"surface")+
                     f'<a class="head" href="#{escape(k)}">'+box(x+1,y+1,card-2,head,"shade")+
                     f'<circle class="badge" cx="{x+30}" cy="{y+head/2}" r="18"/>'+
                     text(x+30,y+head/2+5,codes[k],"letter","middle")+
                     ''.join(text(x+60,y+20+24*i+head/2-12*len(lines)-2,line,"title") for i,line in enumerate(lines))+
                     text(x+card-16,y+head/2+8,str(len(single[k])+len(shared[k])),"count","end")+'</a></g>')
        y+=head+24
        # Put shared names against the gutter. Pack the remaining names outside them.
        shared[k].sort(key=lambda r:sum(pos[j][1]+pos[j][2]/2 for j in ids[r] if j!=k)/(len(ids[r])-1))
        for i,rid in enumerate(shared[k]):
            name(rid,k,x+8 if side else x+card-col-8,y+i*26,col,"start" if side else "end")
        span=ceil(len(single[k])/n)
        for i,rid in enumerate(single[k]):
            dx=(i//span+int(side and bool(shared[k])))*col
            name(rid,k,x+10+dx,y+(i%span)*26,col)
    for side,seq in enumerate(lanes):
        seq.sort(key=lambda e:abs(ports[e[0],e[1]][1]-ports[e[0],e[2]][1]))
    for rid,a,b in links:
        x,y=ports[rid,a]
        u,v=ports[rid,b]
        side=pos[a][0]
        if side==pos[b][0]:
            lane=x+(1 if not side else -1)*(40+7*lanes[side].index((rid,a,b)))
            route=f'H{lane}V{v}H{u}'
        else:
            center=(x+u)/2
            route=f'C{center} {y} {center} {v} {u} {v}'
        style="read" if len(ids[rid])==2 else "special"
        path=f'M{x} {y}'+route
        parts.append(f'<g class="edge {style}" data-row="{escape(rid)}" data-from="{codes[a]}" data-to="{codes[b]}">'+
                     f'<path class="halo" d="{path}"/><path class="wire" d="{path}"/>'+
                     f'<circle cx="{x}" cy="{y}" r="3"/><circle cx="{u}" cy="{v}" r="3"/></g>')
    y=top+max(heights)
    for status in ("unresolved","pending"):
        if not other[status]:
            continue
        n=(width-110)//col
        h=64+26*ceil(len(other[status])/n)
        parts.append(box(40,y,width-80,h,"open-box")+text(58,y+30,status.title()+f" · {len(other[status])}","title"))
        for i,rid in enumerate(other[status]):
            name(rid,None,48+(i%n)*col,y+57+26*(i//n),col)
        y+=h+18
    return f'<svg xmlns="http://www.w3.org/2000/svg" class="diagram" viewBox="0 0 {width} {y}" aria-label="{escape(g["name"])}">'+''.join(parts)+'</svg>'


def page(g,details,summary,stamp):
    html=(ASSETS/"roster-shell.html").read_text(encoding="utf-8")
    start=html.index('<details id="switcher">')
    end=html.index('</details>',start)+len('</details>')
    html=html[:start]+html[end:]
    html=html.replace("Enterprise ATT&amp;CK v20.1 · Evidence frozen December 10, 2026 · Map published December 14, 2026",escape(stamp))
    values={"STYLE":(ASSETS/"roster.css").read_text(encoding="utf-8"),"SCRIPT":(ASSETS/"roster.js").read_text(encoding="utf-8"),
            "TITLE":escape(g["name"]),"SUMMARY":escape(summary),"SHARED":str(sum(len(p["memberships"])>1 for p in g["procedures"])),
            "MAP":graphic(g),"DETAILS":details}
    for key,value in values.items():
        html=html.replace("<!--"+key+"-->",value)
    return html.replace("</footer>", HTML_NOTICE + "</footer>", 1)


def render(data):
    g,=data["techniques"]
    cores={c["id"]:c for c in g["cores"]}
    procs={p["id"]:p for p in g["procedures"]}
    details=''.join(core_panel(c,procs) for c in cores.values())
    details+=''.join(procedure(p,cores,data["fetches"]) for p in procs.values())
    summary=(f'{g["counts"]["report_procedures"]} of {len(procs)} procedures have a retained report passage. '
             'Select a name for its evidence or a heading for its maneuver. Tags can have different evidence bases.')
    if scope := partial_scope([g]):
        summary = scope + " " + summary
    return page(g,details,summary,"Enterprise ATT&CK "+data["catalog"]["release"]+" · Published "+data["date"]+" · Latest retrieval "+(data.get("evidence_as_of") or "unknown")[:10]+" · Proposed MC interpretation")


def preview(review,rows):
    source={r["id"]:r for r in rows}
    cores={m["id"]:dict(m,procedures=[]) for m in review["maneuvers"]}
    records={}
    panels=[]
    for p in review["procedures"]:
        rid=p["id"]
        row=source[rid]
        members=[dict(m,core=m["id"]) for m in p["tags"]]
        records[rid]=dict(p,subject_external_id=row["subject_external_id"],memberships=members)
        lines=[]
        for m in members:
            core=cores[m["core"]]
            core["procedures"].append(rid)
            lines.append(f'<li><a href="#{escape(core["id"])}">{escape(core["name"])}</a> · {escape(m["variant"])}<p>{escape(m["rationale"])}</p></li>')
        panels.append(f'<details class="proc" id="{escape(rid)}"><summary>{escape(p["subject"])} · {p["status"]}</summary>'+
                      f'<p>{escape(p["open"] or "")}</p><ul>{"".join(lines)}</ul><p>{escape(rid)}</p></details>')
    g=dict(id=review["technique"],name=review["name"],cores=list(cores.values()),procedures=list(records.values()),draft=True)
    return page(g,''.join(core_panel(c,records) for c in cores.values())+''.join(panels),
                "Draft tags only. Pending rows still require review. Select a name to inspect the draft decision.",
                "Enterprise ATT&CK 20.1 · Unverified working preview")
