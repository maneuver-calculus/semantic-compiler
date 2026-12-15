"""Revision-aware access to independently versioned Enterprise maps and local publications."""
from copy import deepcopy
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from . import inventory, release, tagging
from .catalog_index import matrix, roster
from .checks import check, need
from .project import MappingProject, _write_new


def encoded(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def _digest(raw):
    return sha256(raw).hexdigest()


def _fingerprint(path):
    files = sorted(path.iterdir()) if path.is_dir() else [path]
    return tuple((p.name, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                 for p in files if (s := p.stat()))


def _single(data, group):
    if len(data["techniques"]) == 1:
        return data
    refs = {r["fetch"] for p in group["procedures"] for e in p["citations"]
            for r in [e, *e.get("alternates", []), *e.get("alternate_attempts", [])] if r.get("fetch")}
    edges = {e["id"] for p in group["procedures"] for e in p["citations"]}
    result = dict(data, techniques=[group], fetches={k:v for k,v in data["fetches"].items() if k in refs})
    if "rereads" in result:
        result["rereads"] = [x for x in data["rereads"] if x["citation_id"] in edges]
    return result


@lru_cache(maxsize=48)
def _snapshot(path, fingerprint, bundle, pin):
    """Cache checked local snapshots, keyed by publication membership and file metadata."""
    data = release.read_atlas(path, bundle)
    result = []
    for group in data["techniques"]:
        rows = group["procedures"]
        need(all(r.get("technique", group["id"]) == group["id"] for r in rows),
             "Mismatched procedure technique")
        raw = encoded(_single(data, group))
        summary = dict(key=_digest(raw), date=data.get("date"), schema=data["schema"],
                       counts=deepcopy(group["counts"]), cores=[c["id"] for c in group["cores"]],
                       variants=sum(bool(m.get("variant")) for p in rows for m in p["memberships"]),
                       roster=roster(r["id"] for r in rows))
        result.append((group["id"], summary, raw))
    return result


def _paths(root, examples, atlases):
    for source, folder in (("Bundled", tagging.DATA / "examples"), ("Workspace", root)):
        if folder is None or source == "Bundled" and not examples:
            continue
        for pointer in sorted(Path(folder).glob("*/releases/CURRENT")):
            tid = pointer.parents[1].name
            yield source, MappingProject(tid, folder).release(), tid
    for item in atlases:
        path = Path(item)
        if (path / "releases/CURRENT").is_file():
            path /= "releases"
        yield path.name, release.resolve(path), None


class MappingCorpus:
    """A fixed selection of published revisions. Reopen after publishing a new CURRENT."""

    def __init__(self, root=None, *, enterprise=True, examples=False, atlases=(), select=None,
                 bundle=None, index=None):
        self.index = index or matrix(bundle)
        self.versions, self.chosen, self.paths = {}, {}, {}
        self._local, self._pinned = {}, None
        self.revision = self.archive = self.manifest = None
        if enterprise:
            folder = tagging.DATA if enterprise is True else Path(enterprise)
            self.archive = folder / "enterprise.zip"
            self.manifest = json.loads((folder / "enterprise-manifest.json").read_bytes())
            m = self.manifest
            need(m["schema"] == "mc-atlas-corpus/1" and m["catalog"] == self.index["digest"]
                 and m["version"] == self.index["release"], "Incompatible corpus catalog")
            need(_digest(json.dumps(m["published_files"], sort_keys=True).encode()) == m["release"]
                 and m["published"] == m["published_files"]["atlas.json"], "Corpus identity mismatch")
            self.revision = m["release"]
            if bundle:
                self._pinned = defaultdict(list)
                for row in inventory.build(bundle, m["entries"]):
                    self._pinned[row["technique"]].append(row)
            for tid, entry in m["entries"].items():
                need(entry["roster"] == self.index["rows"][tid]["roster"], "Corpus roster mismatch")
                self._add(tid, dict(entry, schema="mc-tag-atlas/1"),
                          dict(label="Enterprise", corpus=self.revision, release=entry["release"]))
        pin = _fingerprint(Path(bundle)) if bundle else None
        for label, path, expected in _paths(root, examples, atlases):
            path = path.resolve()
            records = _snapshot(path, _fingerprint(path), bundle, pin)
            need(not expected or [r[0] for r in records] == [expected], "Unexpected publication")
            for tid, entry, raw in records:
                key = entry["key"]
                self._add(tid, entry, dict(label=label, release=path.name if path.is_dir() else None))
                self._local[key] = raw
                if path.is_dir():
                    self.paths[key] = path
        for tid, prefix in (select or {}).items():
            self.chosen[tid] = self.resolve(tid, prefix)

    def _add(self, tid, entry, origin):
        need(tid in self.index["rows"], f"Unknown technique {tid}")
        key = entry["key"]
        v = self.versions.setdefault(tid, {}).setdefault(key, dict(deepcopy(entry), id=tid, origins=[],
            reviewed=entry["roster"] == self.index["rows"][tid]["roster"]))
        if origin not in v["origins"]:
            v["origins"].append(origin)
        self.chosen[tid] = key

    def resolve(self, tid, prefix=None):
        """Resolve exactly one source name, map digest, release or corpus revision."""
        if prefix is None:
            if tid not in self.chosen:
                raise KeyError(f"No published mapping for {tid}")
            return self.chosen[tid]
        if prefix == "Bundled" and self.revision and tid in inventory.TECHNIQUES:
            prefix = (tagging.DATA / "examples" / tid / "releases" / "CURRENT").read_text().strip()
        matches = [k for k, v in self.versions.get(tid, {}).items() if prefix and
                   (k.startswith(prefix) or any(o["label"] == prefix or
                    (o["release"] or "").startswith(prefix) or o.get("corpus","").startswith(prefix)
                    for o in v["origins"]))]
        need(len(matches) == 1, f"Select one revision for {tid} using a unique digest or source")
        return matches[0]

    def techniques(self):
        """Yield each exact catalog entry once, including entries without a direct map."""
        for tid, row in self.index["rows"].items():
            key = self.chosen.get(tid)
            summary = self.versions[tid][key] if key else {}
            if not key:
                state = "empty" if row["roster"] == roster([]) else "missing"
            elif not summary["reviewed"]:
                state = "partial"
            else:
                state = "unresolved" if summary["counts"]["unplaced"] else "complete"
            yield deepcopy(dict(row, id=tid, key=key, state=state, counts=summary.get("counts"),
                                roster_complete=summary.get("reviewed"),
                                definitions=len(summary.get("cores", [])), origins=summary.get("origins", [])))

    def _load(self, tid, key, archive):
        raw = self._local.get(key)
        if raw is None:
            raw = archive.read(tid + ".json")
        need(_digest(raw) == key, f"Atlas hash mismatch for {tid}")
        data = json.loads(raw)
        need([g["id"] for g in data["techniques"]] == [tid], "Wrong atlas identity")
        if key not in self._local:
            check(data, self._pinned[tid] if self._pinned is not None else None)
            g, = data["techniques"]
            entry = self.manifest["entries"][tid]
            need(entry["counts"] == g["counts"] and entry["cores"] == [c["id"] for c in g["cores"]]
                 and entry["roster"] == roster(p["id"] for p in g["procedures"])
                 and all(p["technique"] == tid for p in g["procedures"]), "Atlas index mismatch")
        return data

    def atlas(self, tid, revision=None):
        """Return a fresh exchange object for a selected mapping. Missing maps raise KeyError."""
        key = self.resolve(tid, revision)
        if key in self._local:
            return self._load(tid, key, None)
        with ZipFile(self.archive) as z:
            return self._load(tid, key, z)

    def items(self, *, revisions=False):
        """Stream selected (ID, atlas) pairs, or all (ID, key, atlas) triples."""
        from contextlib import nullcontext
        with ZipFile(self.archive) if self.archive else nullcontext() as z:
            for tid in self.chosen:
                for key in (self.versions[tid] if revisions else [self.chosen[tid]]):
                    data = self._load(tid, key, z)
                    yield (tid, key, data) if revisions else (tid, data)

    def references(self, tid, revision=None):
        """Yield qualified membership references without implying global core identity."""
        key = self.resolve(tid, revision)
        group, = self.atlas(tid, key)["techniques"]
        version = self.versions[tid][key]
        for row in group["procedures"]:
            witnesses = {w["w"]: dict(citation=e["id"], warrant=w["w"],
                         fetch=w.get("alternate_fetch", e["fetch"]), edition=w["edition"],
                         parser=w["parser"], locator=w["locator"], start=w["start"], end=w["end"], block=w["block_sha256"])
                         for e in row["citations"] for w in e["warrants"]}
            for m in row["memberships"]:
                yield dict(technique=tid, key=key, origins=deepcopy(version["origins"]), definition=m["core"],
                           relationship=row["id"], revision=row["revision"], basis=m.get("basis"),
                           evidence=[dict(witnesses[w]) for w in m["warrants"]])

    def search(self, query):
        """Yield matching definitions and procedures with revision-local references."""
        q = query.strip().casefold()
        need(q, "Empty search")
        for tid, atlas in self.items():
            group, = atlas["techniques"]
            for kind in ("cores", "procedures"):
                for row in group[kind]:
                    if q in (tid+" "+group["name"]+" "+json.dumps(row, ensure_ascii=False)).casefold():
                        yield dict(technique=tid, key=self.chosen[tid], kind=kind, id=row["id"],
                                   name=row.get("name") or row.get("subject"))

    def export(self, tid, path, format="json", revision=None):
        """Write one mapping to a fresh file."""
        from . import render_html, render_md, tag_map
        data = self.atlas(tid, revision)
        if format == "json":
            return _write_new(path, encoded(data)+b"\n")
        render = {"map":tag_map.render, "html":render_html.render, "markdown":render_md.render}[format]
        return _write_new(path, render(data).encode())

    def verify(self):
        """Check the entire base resource, independently of workspace selections."""
        need(self.archive and _digest(self.archive.read_bytes()) == self.manifest["archive"],
             "Corpus archive digest mismatch")
        totals, seen = Counter(), set()
        with ZipFile(self.archive) as z:
            raw = z.read("scope.json")
            need(_digest(raw) == self.manifest["scope"], "Scope digest mismatch")
            scope = json.loads(raw)
            need(len(z.namelist()) == len(self.manifest["entries"])+1 and
                 set(z.namelist()) == {"scope.json", *(tid+".json" for tid in self.manifest["entries"])},
                 "Unexpected archive members")
            maps = scope["atlases"] = {}
            need(scope["records"].keys() == self.index["rows"].keys(), "Catalog scope mismatch")
            for tid, entry in self.manifest["entries"].items():
                raw = z.read(tid+".json")
                need(_digest(raw) == entry["key"], "Map digest mismatch")
                data = maps[tid] = json.loads(raw)
                check(data, self._pinned[tid] if self._pinned is not None else None)
                g, = data["techniques"]
                rows = g["procedures"]
                meta = scope["records"][tid]
                need(tid == g["id"] and meta["release"] == entry["release"]
                     and meta["review_sha256"] == entry["review"]
                     and entry["counts"] == g["counts"] and entry["cores"] == [c["id"] for c in g["cores"]]
                     and entry["date"] == data["date"] and entry["variants"] == g["counts"]["memberships"]
                     and entry["roster"] == roster(p["id"] for p in rows)
                     and all(p["technique"] == tid and p["technique_id"] == meta["stix"]
                             and p["technique_revision"] == meta["revision"] for p in rows)
                     and roster(p["id"] for p in rows) == self.index["rows"][tid]["roster"],
                     "Incorrect mapping provenance")
                ids = {p["id"] for p in rows}
                need(not ids.intersection(seen), "Duplicate relationship across maps")
                seen.update(ids)
                totals.update(procedures=len(rows), placed=sum(bool(p["memberships"]) for p in rows),
                              unplaced=sum(not p["memberships"] for p in rows), maneuvers=len(g["cores"]),
                              memberships=sum(len(p["memberships"]) for p in rows),
                              citation_edges=sum(len(p["citations"]) for p in rows),
                              warrants=sum(len(e["warrants"]) for p in rows for e in p["citations"]))
        need(all(scope["totals"][k] == v for k,v in totals.items()), "Scope totals mismatch")
        need(all((t in maps) == (r["roster"] != roster([])) for t,r in self.index["rows"].items()),
             "Incomplete corpus")
        need(_digest((json.dumps(scope, indent=2, ensure_ascii=False)+"\n").encode())
             == self.manifest["published"], "Published scope mismatch")
        return dict(revision=self.revision, entries=len(scope["records"]), populated=len(maps),
                    empty=len(scope["records"])-len(maps), **totals)
