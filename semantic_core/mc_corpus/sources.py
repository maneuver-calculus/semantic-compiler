"""Acquire allowlisted public reports, check identity, and segment one HTML edition."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener


PARSER = "mc-html/2"
MAX_BYTES = 16 * 1024 * 1024
# Each set is an explicitly permitted publisher family for the selected bibliography.
PUBLISHERS = (
    frozenset(("welivesecurity.com", "www.welivesecurity.com", "eset.com", "www.eset.com")),
    frozenset(("digitrustgroup.com", "www.digitrustgroup.com")),
    frozenset(("splunk.com", "www.splunk.com")),
)
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
SKIP = set("aside footer nav script style noscript svg template form".split())
KINDS = {"p":"paragraph", "li":"list_item", "tr":"table_row",
         "caption":"caption", "figcaption":"caption"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def _check_url(url, original):
    parts = urlsplit(url)
    family = next((hosts for hosts in PUBLISHERS if urlsplit(original).hostname in hosts), ())
    if (parts.scheme != "https" or parts.hostname not in family or parts.port not in (443, None)
            or parts.username is not None or parts.password is not None):
        raise ValueError("URL outside permitted HTTPS publisher scope")


class _Redirects(HTTPRedirectHandler):
    def __init__(self, original, history):
        self.original = original
        self.history = history

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urljoin(req.full_url, newurl)
        self.history.append({"from": req.full_url, "to": target, "status": code})
        _check_url(target, self.original)
        return super().redirect_request(req, fp, code, msg, headers, target)


def _request(url, receipt):
    context = ssl.create_default_context()
    # Some python.org macOS builds have no configured CA bundle.
    if not context.get_ca_certs() and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations("/etc/ssl/cert.pem")
    opener = build_opener(HTTPSHandler(context=context), _Redirects(url, receipt["redirects"]))
    request = Request(url, headers={"User-Agent": "MC-Evidence-Corpus/1 public research",
                                     "Accept": "text/html, application/xhtml+xml"})
    try:
        response = opener.open(request, timeout=30)
    except HTTPError as error:
        receipt.update(http_status=error.code, final_url=error.geturl(),
                       content_type=error.headers.get("Content-Type"))
        error.close()
        raise
    with response:
        receipt.update(final_url=response.geturl(), http_status=response.status,
                       content_type=response.headers.get("Content-Type", ""))
        _check_url(receipt["final_url"], url)
        body = response.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("edition exceeds configured byte limit")
        return body


def _curl_get(url):
    # Fetch one response. Python checks every redirect before the next GET.
    with TemporaryDirectory() as tmp:
        body = Path(tmp) / "response"
        cmd = ["curl", "-q", "--silent", "--show-error", "--proto", "=https",
               "--max-time", "30", "--max-filesize", str(MAX_BYTES), "--output", str(body),
               "--write-out", "%{http_code}\n%{content_type}\n%{redirect_url}", "--", url]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
        if result.returncode:
            raise OSError(f"curl exit {result.returncode}: {result.stderr.strip()}")
        status, media, target = result.stdout.split("\n", 2)
        if body.stat().st_size > MAX_BYTES:
            raise ValueError("edition exceeds configured byte limit")
        return int(status), {"content-type": media, "location": target}, body.read_bytes()


def _curl_request(original, receipt):
    url = original
    for _ in range(8):
        _check_url(url, original)
        status, headers, body = _curl_get(url)
        receipt.update(http_status=status, final_url=url, content_type=headers.get("content-type"))
        if status in (301, 302, 303, 307, 308) and headers.get("location"):
            target = urljoin(url, headers["location"])
            receipt["redirects"].append({"from": url, "to": target, "status": status})
            url = target
            continue
        if status != 200:
            raise ValueError(f"HTTP {status}")
        return body
    raise ValueError("redirect limit reached")


def _normalize(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


def _matches(expected, observed):
    # Brand suffixes following an explicit delimiter are common in <title>.
    variants = [observed, *re.split(r"\s+[|–—-]\s+|\s*\|\s*", observed)]
    return bool(_normalize(expected)) and any(_normalize(v) == _normalize(expected) for v in variants)


class _Frame:
    def __init__(self, tag, path, skip=False):
        self.tag, self.path, self.skip = tag, path, skip
        self.children = Counter()
        self.parts = None
        self.category = None
        self.div_table = False
        self.cell_count = 0


class _ReportParser(HTMLParser):
    """Retain semantic blocks and their edition-local structural addresses in one pass."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = [_Frame("", "")]
        self.rows = []
        self.titles = []
        self.image_count = 0

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1]
        parent.children[tag] += 1
        path = f"{parent.path}/{tag}[{parent.children[tag]}]"
        attrs = dict(attrs)
        skipped = parent.skip or tag in SKIP or "hidden" in attrs or attrs.get("aria-hidden") == "true"
        frame = _Frame(tag, path, skipped)
        if not skipped:
            frame.div_table = tag == "div" and "table" in (attrs.get("class") or "").split()
            div_row = tag == "div" and parent.div_table
            div_cell = tag == "div" and parent.tag == "div" and parent.category == "table_row"
            if tag == "img":
                self.image_count += 1
            if tag in {"td", "th"} or div_cell:
                for ancestor in reversed(self.stack):
                    if ancestor.category == "table_row":
                        if ancestor.cell_count:
                            ancestor.parts.append(" | ")
                        ancestor.cell_count += 1
                        break
            if tag == "br":
                self.handle_data(" ")
            if tag == "meta" and attrs.get("property") == "og:title" and attrs.get("content"):
                self.titles.append(attrs["content"])
            category = "heading" if tag in HEADINGS else KINDS.get(tag)
            if div_row:
                category = "table_row"
            if tag == "title":
                category = "title"
            # A paragraph inside a cell or list item contributes to the enclosing block.
            if category and not any(a.parts is not None for a in self.stack):
                frame.parts, frame.category = [], category
        if tag not in VOID:
            self.stack.append(frame)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if not self.stack[-1].skip:
            for frame in reversed(self.stack):
                if frame.parts is not None:
                    frame.parts.append(data)
                    break

    def handle_endtag(self, tag):
        depth = next((i for i in range(len(self.stack)-1, 0, -1)
                      if self.stack[i].tag == tag), None)
        if depth is None:
            return
        while len(self.stack) > depth:
            frame = self.stack.pop()
            if frame.parts is None:
                continue
            text = " ".join("".join(frame.parts).split())
            if text and frame.category == "title":
                self.titles.append(text)
            elif text:
                self.rows.append((frame, text))

    def finish(self, expected, edition):
        self.close()
        if len(self.stack) > 1:
            self.handle_endtag(self.stack[1].tag)
        # Prefer the identified article (multiple related stories can share a page).
        title_paths = [f.path for f, t in self.rows if f.tag == "h1" and _matches(expected, t)]
        prefixes = []
        for path in title_paths:
            for tag in ("article", "main"):
                match = re.match(rf"(.*?/{tag}\[\d+\])/", path)
                if match:
                    prefixes.append(match[1])
                    break
        region = prefixes[0] + "/" if prefixes else ""
        rows = [(f, t) for f, t in self.rows if f.path.startswith(region)]
        if not region:
            main = [(f, t) for f, t in rows if "/main[" in f.path]
            rows = main or rows
        observed = ([t for f, t in rows if f.tag == "h1"] + self.titles)
        matched = next((t for t in observed if _matches(expected, t)), None)
        heading_tree, blocks = {}, []
        for frame, text in rows:
            if frame.category == "heading":
                level = int(frame.tag[1:])
                heading_tree = {k: v for k, v in heading_tree.items() if k < level}
                heading_tree[level] = text
            identity = f"{PARSER}\n{edition}\n{frame.path}".encode()
            blocks.append({"id":"blk-" + sha256(identity).hexdigest(),
                           "locator":frame.path, "kind":frame.category, "edition":edition,
                           "text":text, "text_sha256":sha256(text.encode()).hexdigest(),
                           "headings":list(heading_tree.values()), "parser":PARSER})
        return matched, observed[0] if observed else "", blocks


def _atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as target:
        partial = Path(target.name)
        try:
            target.write(data)
            target.close()
            os.replace(partial, path)
        finally:
            partial.unlink(missing_ok=True)


def _decode(body, content_type):
    charset = re.search(r"charset\s*=\s*['\"]?([\w.-]+)", content_type, re.I)
    if not charset:
        charset = re.search(r"<meta\b[^>]*?charset\s*=\s*['\"]?([\w.-]+)",
                            body[:4096].decode("ascii", errors="ignore"), re.I)
    return body.decode(charset[1] if charset else "utf-8-sig")


def recover(citation, store: Path, replay: bool, recorded=None, transport="urllib"):
    """Return an acquisition and identity decision, releasing blocks only on acceptance."""
    url, expected = citation["url"], citation["title"]
    time = datetime.now(timezone.utc).isoformat()
    receipt = {"url":url, "final_url":url, "edition":None, "redirects":[],
               "retrieved_at":None if replay else time, "time":None if replay else time,
               "http_status":None, "content_type":None, "observed_title":None,
               "expected_title":expected, "transport":transport, "acquisition_error":None, "status":"unresolved",
               "reason":"", "parser":PARSER, "mode":"replay" if replay else "live",
               "distribution":"local-only raw edition"}
    if not url or not expected:
        receipt["reason"] = "bibliography lacks a URL or expected title"
        return receipt, []
    index = Path(store) / "receipts" / (sha256(url.encode()).hexdigest() + ".json")
    objects = Path(store) / "objects"
    try:
        _check_url(url, url)
        if replay:
            if recorded is None and not index.is_file():
                raise ValueError("no stored acquisition for URL")
            cached = recorded if recorded is not None else json.loads(index.read_text(encoding="utf-8"))
            if cached["url"] != url:
                raise ValueError("cached receipt URL mismatch")
            for key in ("final_url", "edition", "redirects", "retrieved_at", "time",
                        "http_status", "content_type", "acquisition_error"):
                receipt[key] = cached[key]
            receipt["transport"] = cached.get("transport", "urllib")
            if receipt["acquisition_error"]:
                raise ValueError(receipt["acquisition_error"])
            _check_url(receipt["final_url"], url)
            for hop in receipt["redirects"]:
                _check_url(hop["from"], url)
                _check_url(hop["to"], url)
            if not re.fullmatch(r"[0-9a-f]{64}", receipt["edition"] or ""):
                raise ValueError("invalid cached edition digest")
            body = (objects / receipt["edition"]).read_bytes()
            if sha256(body).hexdigest() != receipt["edition"]:
                raise ValueError("cached bytes fail edition digest check")
        else:
            try:
                fetch = {"urllib": _request, "curl": _curl_request}[transport]
                body = fetch(url, receipt)
            except (OSError, HTTPException, ValueError, subprocess.TimeoutExpired) as exc:
                receipt["acquisition_error"] = str(exc)
                raise
            receipt["edition"] = sha256(body).hexdigest()
            _atomic(objects / receipt["edition"], body)
        media = (receipt["content_type"] or "").split(";")[0].strip().lower()
        if media not in ("text/html", "application/xhtml+xml"):
            raise ValueError("unsupported media type: " + str(media))
        parser = _ReportParser()
        parser.feed(_decode(body, receipt["content_type"]))
        matched, first, blocks = parser.finish(expected, receipt["edition"])
        receipt.update(observed_title=matched or first or None, image_count=parser.image_count)
        if urlsplit(receipt["final_url"]).path.rstrip("/") == "":
            raise ValueError("publisher homepage returned")
        if not matched:
            raise ValueError("observed document title does not match bibliography")
        if not any(b["kind"] in ("paragraph", "list_item", "table_row") for b in blocks):
            raise ValueError("document lacks readable report blocks")
        receipt.update(status="accepted", reason="matched bibliography title and article content")
    except (ValueError, OSError, HTTPException, KeyError, TypeError, LookupError, subprocess.TimeoutExpired) as error:
        receipt["reason"], blocks = str(error), []
    if not replay:
        _atomic(index, (json.dumps(receipt, ensure_ascii=False, sort_keys=True) + "\n").encode())
    return receipt, blocks
