"""Offline revision of mapping decisions against a frozen, checked publication."""
from pathlib import Path
import tempfile

from . import tagging
from .acquire import digest
from .assemble import require, unique
from .checks import check
from .corpus import MappingCorpus, encoded


def _rows(atlas):
    # Frozen catalogs have the original procedure digest, not the source text.
    group, = atlas["techniques"]
    fields = ("id", "revision", "technique", "technique_name", "technique_id", "technique_revision",
              "subject", "subject_id", "subject_revision", "subject_external_id", "description_sha256",
              "missing_markers")
    edges = ("id", "key", "url", "bibliography", "expected_title", "marker_count")
    return [dict({k:row[k] for k in fields},
                 citations=[{k:e[k] for k in edges} for e in row["citations"]])
            for row in group["procedures"]]


def decisions(atlas, rows):
    review = tagging.new_review(rows)
    tagging.import_group(review, atlas["techniques"][0])
    for k in ("screen_terms", "rereads"):
        if k in atlas:
            review[k] = atlas[k]
    return review


def initialize(project, corpus=None):
    corpus = corpus or MappingCorpus()
    tid = project.technique
    atlas = corpus.atlas(tid)
    require(atlas["schema"] == "mc-tag-atlas/1", "Offline editing requires a tagged atlas")
    rows = _rows(atlas)
    review = decisions(atlas, rows)
    tagging.validate(review, rows, final=True)
    if project.folder.exists():
        raise FileExistsError(project.folder)
    project.workspace.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=project.workspace) as tmp:
        stage = Path(tmp) / tid
        stage.mkdir()
        (stage/"base.json").write_bytes(encoded(atlas))
        key = corpus.resolve(tid)
        tagging.save(stage/"origin.json", dict(key=key, sources=corpus.versions[tid][key]["origins"]))
        tagging.save(stage/"catalog.json", rows)
        tagging.save(stage/"review.json", review)
        stage.rename(project.folder)
    return project.folder/"review.json"


def apply(folder, review, rows):
    origin = tagging.load(folder/"origin.json")
    require(digest((folder/"base.json").read_bytes()) == origin["key"], "Frozen publication changed")
    data = tagging.load(folder/"base.json")
    check(data, rows)
    require(rows == _rows(data), "Frozen roster changed")
    prior = decisions(data, rows)
    group, = data["techniques"]
    for key in ("alternates", "alternate_attempts", "screen_terms", "rereads"):
        require(prior.get(key) == review.get(key), "Frozen screening metadata changed")
    before = unique(prior["procedures"], "id")
    choices = unique(review["procedures"], "id")
    cores = {c["id"]:dict(c, procedures=[]) for c in review["maneuvers"]}
    for row in group["procedures"]:
        p = choices[row["id"]]
        require(all(before[row["id"]][k] == p[k] for k in ("claims", "notes")),
                "Frozen evidence changed. Use a source-backed project to edit evidence.")
        row.update(status=p["status"], catalog_open=p["open"] or None, alternatives=p["alternatives"],
                   memberships=[], catalog_cores=[])
        for tag in p["tags"]:
            core = tag["id"]
            refs = tag.get("warrants", [])
            cores[core]["procedures"].append(row["id"])
            if tag.get("catalog", True):
                row["catalog_cores"].append(core)
                basis = "catalog and report" if refs else "catalog"
            else:
                basis = "report"
            row["memberships"].append(dict(core=core, basis=basis, warrants=refs,
                                           variant=tag["variant"], rationale=tag["rationale"]))
        for edge in row["citations"]:
            for w in edge["warrants"]:
                targets = [m["core"] for m in row["memberships"] if w["w"] in m["warrants"]]
                if set(targets) != set(w["cores"]):
                    w["cores"] = targets
    group["cores"] = list(cores.values())
    roster = group["procedures"]
    group["counts"].update(placed=sum(bool(p["memberships"]) for p in roster),
        unplaced=sum(not p["memberships"] for p in roster),
        catalog_placed=sum(bool(p["catalog_cores"]) for p in roster),
        multi=sum(len(p["memberships"])>1 for p in roster),
        memberships=sum(len(p["memberships"]) for p in roster),
        report_core_procedures=sum(any(m["warrants"] for m in p["memberships"]) for p in roster))
    data["derived_from"] = origin
    data["date"] = tagging.date.today().isoformat()
    check(data, rows)
    return data
