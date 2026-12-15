"""Read the pinned bibliography. Cache public HTML/PDF editions across procedure edges."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
from threading import BoundedSemaphore
from urllib.parse import urljoin, urlsplit, urlunsplit

from .inventory import build

# Additional public hosts used by publishers when migrating their articles.
MIGRATIONS = {"www.eset.com","eset.com","learn.microsoft.com","attack.mitre.org","cloud.google.com",
              "blog.google","www.broadcom.com","symantec-enterprise-blogs.security.com","www.malwarebytes.com",
              "www.withsecure.com","labs.withsecure.com","blog.talosintelligence.com","www.cisa.gov",
              "unit42.paloaltonetworks.com","www.paloaltonetworks.com","www.blackberry.com","www.trendmicro.com",
              "www.splunk.com","www.levelblue.com","cybersecurity.att.com","www.sophos.com","www.trellix.com"}

def digest(b):
    return hashlib.sha256(b).hexdigest()


def atomic(path, payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / "data"
        staged.write_bytes(payload)
        os.replace(staged, path)


def read_one(url, hosts, limits, work):
    key=digest(url.encode())
    receipt_file=work/"receipts"/(key+".json")
    if receipt_file.exists():
        return json.loads(receipt_file.read_bytes())
    parts=urlsplit(url)
    dest=urlunsplit(("https",parts.netloc,parts.path,parts.query,""))
    rec={"url":url,"request_url":dest,"final_url":dest,"redirects":[],"http":None,"edition":None,
         "fetched_at":datetime.now(timezone.utc).isoformat(),"media":"","status":"unavailable","reason":""}
    try:
        for _ in range(8):
            p=urlsplit(dest)
            host=p.hostname
            if p.scheme!="https" or host not in hosts or p.username or p.password or p.port not in (None,443):
                raise ValueError("redirect outside bibliography/publisher HTTPS scope")
            with limits[host], tempfile.TemporaryDirectory(dir=work) as scratch:
                out = Path(scratch) / "response"
                cmd=["curl","-q","--silent","--show-error","--proto","=https","--connect-timeout","6",
                     "--max-time","18","--max-filesize","25165824","--output",str(out),
                     "--write-out","%{http_code}\n%{content_type}\n%{redirect_url}","--",dest]
                result=subprocess.run(cmd,capture_output=True,text=True,timeout=21)
                if result.returncode:
                    raise ValueError("curl "+str(result.returncode)+": "+result.stderr.strip()[:200])
                status,media,location=result.stdout.split("\n",2)
                rec.update(http=int(status),media=media.split(";")[0].lower(),final_url=dest)
                if int(status) in (301,302,303,307,308) and location:
                    target=urljoin(dest,location)
                    rec["redirects"].append({"from":dest,"to":target,"http":int(status)})
                    dest=target
                    continue
                if status!="200":
                    raise ValueError("HTTP "+status)
                body=out.read_bytes()
                if body.lstrip().startswith(b"%PDF-"):
                    rec["format"]="pdf"
                elif rec["media"] in ("text/html","application/xhtml+xml") and not body.startswith(b"MZ"):
                    rec["format"]="html"
                else:
                    raise ValueError("unsupported media "+media)
                edition=digest(body)
                blob=work/"objects"/edition
                if not blob.exists():
                    atomic(blob,body)
                rec.update(edition=edition,bytes=len(body),status="retrieved")
                break
        else:
            raise ValueError("redirect limit")
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        rec["reason"]=str(exc)
    atomic(receipt_file,json.dumps(rec,ensure_ascii=False,sort_keys=True).encode())
    return rec


def acquire(bundle,work,offline=False,selected=None,store=None,*,progress=print):
    work=Path(work)
    rows=build(bundle,selected)
    atomic(work/"intake.json",json.dumps(rows,ensure_ascii=False).encode())
    work=Path(store or work)
    work.mkdir(parents=True,exist_ok=True)
    urls=list(dict.fromkeys(c["url"] for r in rows for c in r["citations"] if c["url"]))
    if offline:
        for url in urls:
            receipt = work/"receipts"/(digest(url.encode())+".json")
            if not receipt.is_file():
                raise ValueError("Offline replay needs cached receipts. Check --cache or run screen online.")
            rec=json.loads(receipt.read_bytes())
            if rec["url"]!=url or rec["edition"] and digest((work/"objects"/rec["edition"]).read_bytes())!=rec["edition"]:
                raise ValueError("incomplete source store for offline replay")
        return
    if any(not (work/"receipts"/(digest(url.encode())+".json")).is_file() for url in urls):
        if not shutil.which("curl"):
            raise ValueError("Install curl for uncached public reports or use a complete offline cache.")
    hosts={urlsplit(u).hostname for u in urls}|MIGRATIONS
    limits={h:BoundedSemaphore(2) for h in hosts}
    with ThreadPoolExecutor(max_workers=16) as pool:
        jobs=[pool.submit(read_one,u,hosts,limits,work) for u in urls]
        for i,f in enumerate(as_completed(jobs),1):
            f.result()
            if i%100==0 or i==len(jobs):
                progress(f"{i}/{len(jobs)} citation targets accounted for")
