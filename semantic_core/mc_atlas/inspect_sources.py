"""Parse each distinct edition once and screen scoped citation edges for review."""
from .checks import passage_id
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import gzip
from importlib.resources import files
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit

from mc_corpus.sources import _ReportParser, _normalize
from .acquire import atomic,digest


TOPICS = {t:re.compile(expr,re.I) for t,expr in {
    "T1124":r"\b(?:time\s?zone|system time|current (?:date|time)|time of day|time stamp|timestamp|system clock|local time|uptime|up time|elapsed time|boot time|clock skew|time difference|time server|tick count|day of (?:the )?week|GetLocalTime|GetSystemTime|GetTickCount|system date|date and time|sleep time|operating hours|execution time)\b",
    "T1082":r"\b(?:host\s?name|computer\s?name|machine name|system (?:information|info|details|version|architecture|configuration)|operating system|OS version|CPU|processor|memory size|hardware (?:ID|information)|systeminfo|architecture|volume serial|device (?:model|name|identifier)|kernel version|system profile|serial number|disk space|hardware profile|host information)\b",
    "T1614.001":r"\b(?:system language|language|languages|locale|locales|keyboard layout|language settings|localization|language identifier|languageid|culture settings|GetSystemDefaultLangID|GetUserDefaultUILanguage)\b"
}.items()}
PARSER = "atlas-html-blocks/1"
PDF_PARSER = "atlas-pdf-native/1"


def parse_edition(rec, work, pdftotext):
    edition=rec["edition"]
    path=work/"parsed"/(edition+".json.gz")
    if path.exists():
        return
    blob=work/"objects"/edition
    raw=blob.read_bytes()
    if digest(raw)!=edition:
        raise ValueError("source digest failure")
    blocks=[]; titles=[]; reason=""; parser=PARSER
    try:
        if rec["format"]=="html":
            reader=_ReportParser()
            reader.feed(raw.decode("utf-8",errors="replace"))
            _,_,rows=reader.finish("",edition)
            titles=list(dict.fromkeys(reader.titles+[t for f,t in reader.rows if f.tag=="h1"]))
            blocks=[{"l":r["locator"],"h":r["headings"],"t":r["text"],"k":r["kind"]} for r in rows]
        else:
            parser=PDF_PARSER
            if not pdftotext:
                raise ValueError("native PDF extractor unavailable")
            out=subprocess.run([pdftotext,"-layout","-enc","UTF-8",str(blob),"-"],capture_output=True,timeout=25)
            if out.returncode:
                raise ValueError("native PDF extraction failed")
            pages=out.stdout.decode("utf-8","replace").split("\f")
            if pages and not pages[-1].strip():
                pages.pop()
            titles=[" ".join(pages[0].split())[:1500]] if pages else []
            for page_no,page in enumerate(pages,1):
                for part,p in enumerate(re.split(r"\n\s*\n",page),1):
                    text=" ".join(p.split())
                    if text:
                        blocks.append({"l":f"page {page_no}, paragraph {part}","h":[],"t":text,"k":"pdf-paragraph"})
        if not blocks:
            reason="no native text blocks"
    except (OSError,ValueError,RecursionError,subprocess.TimeoutExpired,AssertionError) as exc:
        reason=str(exc); blocks=[]
    result={"parser":parser,"titles":titles,"blocks":blocks,"reason":reason}
    atomic(path,gzip.compress(json.dumps(result,ensure_ascii=False).encode()))


def identity(title, observed, rec):
    if not title:
        return "identity_open","bibliography title could not be parsed"
    if urlsplit(rec["final_url"]).path.strip("/") in ("","en","en-us","us"):
        return "wrong_document","publisher landing page"
    tgt=_normalize(title)
    for candidate in observed:
        value=_normalize(candidate)
        if tgt and (tgt==value or len(tgt)>=14 and (" "+tgt+" ") in (" "+value+" ")):
            return "matched","bibliography title in document title or PDF opening"
        if len(tgt.split())>=5 and SequenceMatcher(None,tgt,value[:len(tgt)+12]).ratio()>=.90:
            return "matched","close title transcription"
    return "identity_open","observed title differs from bibliography"


def candidates(row,edge,doc,edition,regex=None):
    regex=regex or TOPICS[row["technique"]]
    name=row["subject"].casefold()
    options=[]
    all_hits=0
    for i,b in enumerate(doc["blocks"]):
        if b["k"]=="heading":
            continue
        ms=list(regex.finditer(b["t"]))
        if not ms:
            continue
        all_hits+=1
        text=b["t"].casefold()
        bound=name in text or name in " ".join(b["h"]).casefold()
        score=5*bound+min(3,len(ms))+int(name in " ".join(doc["titles"]).casefold())
        at=ms[0].start()
        left=max(0,at-210); right=min(len(text),at+420)
        witness=passage_id(edge["id"], edition, doc["parser"], b["l"], left, right)
        options.append((score,-i,{"w":witness,"edition":edition,"locator":b["l"],"h":b["h"],
                 "start":left,"end":right,"block_sha256":digest(b["t"].encode()),
                 "text":b["t"][left:right],"subject_in_block_or_heading":bound}))
    options.sort(key=lambda item:(-item[0],-item[1]))
    return all_hits,[x[2] for x in options[:4]]


def inspect(work, technique=None, pdftotext=None, terms=None, reread_path=None, store=None, *, progress=print):
    work=Path(work)
    rows=json.loads((work/"intake.json").read_bytes())
    rows=[r for r in rows if not technique or r["technique"]==technique]
    store=Path(store or work)
    cache={}
    for row in rows:
        for edge in row["citations"]:
            url=edge["url"]
            if url and url not in cache:
                file=store/"receipts"/(digest(url.encode())+".json")
                if file.exists():
                    cache[url]=json.loads(file.read_bytes())
    editions={r["edition"]:r for r in cache.values() if r["edition"]}
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda r:parse_edition(r,store,pdftotext or shutil.which("pdftotext")),editions.values()))
    reread_path=reread_path or files("mc_atlas")/"data"/"targeted-passages.json"
    rereads = {}
    if reread_path.is_file():
        for r in json.loads(reread_path.read_bytes()):
            rereads.setdefault(r["citation_id"], []).append(r)
    by_tech={row["technique"]:[] for row in rows}
    if not by_tech:
        raise ValueError("no intake for requested technique")
    if terms:
        regex=re.compile("|".join(re.escape(x) for x in terms),re.I)
    else:
        regex=None
        if not by_tech.keys() <= TOPICS.keys():
            raise ValueError("supply screening terms for this technique")
    for row in rows:
        for edge in row["citations"]:
            rec=cache.get(edge["url"])
            entry={"id":row["id"],"subject":row["subject"],"citation_id":edge["id"],"url":edge["url"],
                   "expected_title":edge["expected_title"],"identity":"unavailable","reason":"",
                   "total_blocks":0,"topical_blocks":0,"candidates":[]}
            if not rec or not rec["edition"]:
                entry["reason"]=rec["reason"] if rec else "no URL or acquisition pending"
            else:
                doc=json.loads(gzip.decompress((store/"parsed"/(rec["edition"]+".json.gz")).read_bytes()))
                state,reason=identity(edge["expected_title"],doc["titles"],rec)
                entry.update(identity=state,reason=reason,observed_title=(doc["titles"] or [""])[0][:180],
                             total_blocks=len(doc["blocks"]),edition=rec["edition"],parser=doc["parser"])
                if state=="matched" and doc["blocks"]:
                    count,opts=candidates(row,edge,doc,rec["edition"],regex)
                    for rr in rereads.get(edge["id"], []):
                        if rr["edition"] != rec["edition"] or any(
                            c["locator"] == rr["locator"] and all(c[k] == rr.get(k,c[k]) for k in ("start","end"))
                            for c in opts):
                            continue
                        block=next((b for b in doc["blocks"] if b["l"]==rr["locator"]),None)
                        if block is None:
                            raise ValueError("Unknown reread locator on " + edge["id"])
                        start,end=rr.get("start",0),rr.get("end",min(650,len(block["t"])))
                        if not 0 <= start < end <= len(block["t"]):
                            raise ValueError("Invalid reread offsets on " + edge["id"])
                        witness=passage_id(edge["id"], rr["edition"], doc["parser"], block["l"], start, end)
                        opts.append({"w":witness,"edition":rr["edition"],"locator":block["l"],"h":block["h"],
                                     "start":start,"end":end,"block_sha256":digest(block["t"].encode()),
                                     "text":block["t"][start:end],"review_basis":rr["reason"]})
                    entry.update(topical_blocks=count,candidates=opts)
                elif doc["reason"]:
                    entry.update(reason=doc["reason"],identity="unreadable")
            by_tech[row["technique"]].append(entry)
    for t,entries in by_tech.items():
        atomic(work/(t+".candidates.jsonl"),b"".join((json.dumps(e,ensure_ascii=False)+"\n").encode() for e in entries))
        progress(t,len(entries),dict(Counter(e["identity"] for e in entries)),sum(bool(e["candidates"]) for e in entries))
