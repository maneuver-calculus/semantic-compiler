"""Freeze complete direct procedure sets from exact active Enterprise collection members."""
from .catalog_scope import identity as catalog_identity
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from mc_corpus import catalog

TECHNIQUES = {"T1124":104, "T1082":437, "T1614.001":42}


def title_of(bibliography):
    # Title transcription from the author–date bibliography, before the retrieval date.
    tail = re.split(r"\)\s*[.]\s*", bibliography, maxsplit=1)
    return re.split(r"\s+Retrieved\b", tail[-1], flags=re.I)[0].strip().rstrip(".") if len(tail) == 2 else ""


def active_collection(bundle):
    """Read active members of the digest-pinned Enterprise collection."""
    if not Path(bundle).is_file():
        raise ValueError(f"Missing Enterprise {catalog_identity().RELEASE} catalog at {bundle}. Supply --bundle PATH. "
                         f"Download {catalog_identity().BUNDLE_URL} (SHA-256 {catalog_identity().BUNDLE_SHA256}).")
    raw = Path(bundle).read_bytes()
    if sha256(raw).hexdigest() != catalog_identity().BUNDLE_SHA256:
        raise ValueError("upstream bundle digest mismatch")
    objects = catalog.indexed(json.loads(raw)["objects"])
    collection = objects[catalog_identity().COLLECTION]
    active = {}
    for ref in collection["x_mitre_contents"]:
        obj = objects[ref["object_ref"]]
        if obj["modified"] != ref["object_modified"]:
            raise ValueError("collection revision mismatch")
        if catalog.active(obj):
            active[obj["id"]] = obj
    return active


def build(bundle, selected=None):
    """Default to the published regression set, or select exact technique IDs."""
    scope = list(TECHNIQUES if selected is None else selected)
    if not scope or len(scope) != len(set(scope)):
        raise ValueError("select distinct technique IDs")
    active = active_collection(bundle)
    techniques = {}
    for obj in active.values():
        if obj["type"] != "attack-pattern":
            continue
        ext = next((r.get("external_id") for r in obj["external_references"] if r["source_name"]=="mitre-attack"), None)
        if ext in scope:
            techniques[obj["id"]] = (ext, obj)
    if Counter(t for t, _ in techniques.values()) != Counter(scope):
        raise ValueError("unknown, inactive or ambiguous technique in pinned collection")
    rows = []
    for obj in active.values():
        if obj.get("relationship_type") != "uses" or obj["target_ref"] not in techniques:
            continue
        subject = active.get(obj["source_ref"])
        if not subject or subject["type"] not in catalog.PROCEDURE_TYPES:
            continue
        tid, technique = techniques[obj["target_ref"]]
        text = obj.get("description","")
        refs = []
        markers = catalog.MARKER.findall(text)
        for i, ref in enumerate(obj.get("external_references",[])):
            bib = ref.get("description","")
            refs.append({"id": f"{obj['id']}@{obj['modified']}/external_references/{i}",
                         "key": ref["source_name"], "url":ref.get("url"), "bibliography":bib,
                         "expected_title":title_of(bib), "marker_count":markers.count(ref["source_name"])})
        rows.append({"id":obj["id"], "revision":obj["modified"], "technique":tid,
                     "technique_name":technique["name"], "technique_id":technique["id"], "technique_revision":technique["modified"],
                     "subject":subject["name"], "subject_id":subject["id"], "subject_revision":subject["modified"],
                     "subject_external_id":next((r.get("external_id") for r in subject["external_references"] if r["source_name"]=="mitre-attack"),None),
                     "description":text, "description_sha256":sha256(text.encode()).hexdigest(),
                     "citations":refs, "missing_markers":sorted(set(markers)-{r["key"] for r in refs})})
    counts=Counter(r["technique"] for r in rows)
    if any(not counts[t] or (t in TECHNIQUES and counts[t]!=TECHNIQUES[t]) for t in scope) or len({r["id"] for r in rows})!=len(rows):
        raise ValueError(f"procedure census mismatch: {counts}")
    return sorted(rows,key=lambda r:(scope.index(r["technique"]),r["subject"].casefold(),r["id"]))
