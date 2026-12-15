"""Select citation-bearing procedures from a pinned Enterprise ATT&CK v20.1 bundle."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

RELEASE = "20.1"
COMMIT = "f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7"
BUNDLE_SHA256 = "539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5"
BUNDLE_URL = (
    f"https://raw.githubusercontent.com/mitre-attack/attack-stix-data/{COMMIT}/"
    f"enterprise-attack/enterprise-attack-{RELEASE}.json"
)
COLLECTION = "x-mitre-collection--1f5f1533-f617-4ca8-9ab4-6a02367fa019"
PROCEDURE_TYPES = {"intrusion-set", "campaign", "malware", "tool"}
MARKER = re.compile(r"\(Citation:\s*([^)]*?)\s*\)")
SAMPLE = Path(__file__).resolve().parent / "sample" / "catalog.json"
SELECTION = SAMPLE.with_name("selection.json")
SAMPLE_SHA256 = "b4df1ed712f3e65a8ff36ca77a89ca0a5ed88d6b406ec453fdb0e43b0b76ad31"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def indexed(objects):
    index = {obj["id"]: obj for obj in objects}
    require(len(index) == len(objects), "Duplicate STIX ID")
    return index


def active(obj):
    return not obj.get("revoked") and not obj.get("x_mitre_deprecated")


def technique_references(technique):
    keys = set(MARKER.findall(technique["description"]))
    return [ref for ref in technique["external_references"] if ref["source_name"] in keys]


def read_selection(selection):
    data = selection if isinstance(selection, dict) else json.loads(Path(selection).read_bytes())
    for field, expected in (("release", RELEASE), ("domain", "enterprise-attack"),
                            ("commit", COMMIT), ("bundle_sha256", BUNDLE_SHA256)):
        require(data.get(field) == expected, f"Selection pin mismatch for {field}")
    require(isinstance(data.get("technique"), str) and re.fullmatch(r"T[0-9]{4}(?:\.[0-9]{3})?", data["technique"]),
            "Selection requires an ATT&CK technique ID")
    ids = data.get("relationship_ids")
    require(isinstance(ids, list) and all(isinstance(i, str) and i.startswith("relationship--") for i in ids),
            "Selection requires a list of relationship IDs")
    require(len(set(ids)) == len(ids), "Duplicate selected relationship")
    require(isinstance(data.get("selection_basis"), str) and data["selection_basis"].strip(),
            "Selection requires a stated basis")
    titles = data.get("bibliography_titles", {})
    require(isinstance(titles, dict) and all(isinstance(v, str) and v.strip() for v in titles.values()),
            "Expected a bibliography key to title map")
    return data


def derive(bundle, selection=SELECTION):
    """Select exact collection members after verifying the pinned upstream bytes."""
    raw = Path(bundle).read_bytes()
    require(sha256(raw).hexdigest() == BUNDLE_SHA256, "Enterprise bundle digest mismatch")
    selection = read_selection(selection)
    bundle_data = json.loads(raw)
    objects = indexed(bundle_data["objects"])
    collection = objects[COLLECTION]
    require(collection["x_mitre_version"] == RELEASE, "Collection release mismatch")
    members = collection["x_mitre_contents"]
    revisions = {row["object_ref"]: row["object_modified"] for row in members}
    require(len(revisions) == len(members), "Duplicate manifest entry")
    for obj_id, modified in revisions.items():
        require(objects[obj_id]["modified"] == modified, "Manifest revision mismatch")

    techniques = [objects[key] for key in revisions
                  if objects[key]["type"] == "attack-pattern" and active(objects[key])
                  and any(ref.get("source_name") == "mitre-attack"
                          and ref.get("external_id") == selection["technique"]
                          for ref in objects[key].get("external_references", []))]
    require(len(techniques) == 1, "Expected one active technique in this collection")
    technique = techniques[0]
    target = technique["id"]
    procedures = []
    for obj_id in revisions:
        obj = objects[obj_id]
        if obj.get("relationship_type") != "uses" or obj.get("target_ref") != target:
            continue
        source = objects[obj["source_ref"]]
        if (active(obj) and source["id"] in revisions and active(source)
                and source["type"] in PROCEDURE_TYPES):
            procedures.append(obj)

    refs = [ref for proc in procedures for ref in proc.get("external_references", [])]
    technique_refs = technique_references(technique)
    procedure_urls = {ref["url"] for ref in refs if ref.get("url")}
    technique_urls = {ref["url"] for ref in technique_refs if ref.get("url")}
    relationship_ids = set(selection["relationship_ids"])
    selected = [obj for obj in procedures if obj["id"] in relationship_ids]
    require(len(selected) == len(relationship_ids), "Selection missing from active procedures")
    selected_ids = {target, *relationship_ids, *(obj["source_ref"] for obj in selected)}
    marking_ids = {mid for key in selected_ids for mid in objects[key].get("object_marking_refs", [])}
    selected_refs = [ref for obj in selected for ref in obj.get("external_references", [])]
    return {
        "format": "mc-attack-selection/2",
        "bibliography_titles": selection.get("bibliography_titles", {}),
        "release": RELEASE, "domain": "enterprise-attack", "commit": COMMIT,
        "source_url": BUNDLE_URL, "bundle_sha256": BUNDLE_SHA256,
        "upstream_bundle_id": bundle_data["id"], "collection_id": COLLECTION,
        "collection_revision": collection["modified"],
        "collection_manifest_members": len(revisions),
        "coverage": {
            "technique": selection["technique"],
            "selection_basis": selection["selection_basis"],
            "procedure_eligibility": "Active direct uses from an active group, campaign, malware, or tool in the pinned Enterprise collection.",
            "eligible_procedures": len(procedures),
            "selected_procedures": len(selected),
            "unselected_procedures": len(procedures) - len(selected),
            "procedure_bibliography_entries": len(refs),
            "selected_procedure_bibliography_entries": len(selected_refs),
            "distinct_procedure_urls": len(procedure_urls),
            "technique_description_cited_bibliography_entries": len(technique_refs),
            "distinct_technique_description_urls": len(technique_urls),
            "distinct_technique_and_procedure_urls": len(technique_urls | procedure_urls),
            "selected_distinct_urls": len({r["url"] for r in selected_refs if r.get("url")}),
            "unselected_status": "Outside pilot scope; no retrieval or semantic review attempted.",
        },
        "markings": [objects[key] for key in sorted(marking_ids)],
        "objects": [objects[key] for key in sorted(selected_ids)],
    }


def encode(data):
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def project(data, digest):
    objects = indexed(data["objects"])
    subjects = []
    citations = []
    diagnostics = []
    scope = {**data["coverage"], **{field: data[field] for field in (
        "release", "domain", "commit", "source_url", "bundle_sha256",
        "upstream_bundle_id", "collection_id", "collection_revision", "collection_manifest_members"
    )}, "selection_sha256": digest,
        "rights": [marking["definition"]["statement"] for marking in data["markings"]]}
    for obj in objects.values():
        obj_id = obj["id"]
        refs = obj.get("external_references", [])
        row = {
            "id": obj_id, "revision": obj["modified"], "type": obj["type"],
            "name": obj.get("name"), "domain": scope["domain"], "release": scope["release"],
            "external_id": next((r.get("external_id") for r in refs if r["source_name"] == "mitre-attack"), None),
        }
        subjects.append(row)
        if obj["type"] == "attack-pattern":
            row["tactic_memberships"] = obj.get("kill_chain_phases", [])
        if obj["type"] != "relationship":
            continue
        source = objects[obj["source_ref"]]
        target = objects[obj["target_ref"]]
        row.update(source_ref=source["id"], target_ref=target["id"], name="uses",
                   source_revision=source["modified"], target_revision=target["modified"],
                   catalog_attribution=obj.get("description"))
        markers = Counter(MARKER.findall(obj.get("description", "")))
        reference_counts = Counter(ref["source_name"] for ref in refs)
        for key in sorted(markers.keys() - reference_counts.keys()):
            diagnostics.append({"procedure_id": obj_id, "citation_key": key, "status": "marker_without_reference"})
        for index, ref in enumerate(refs):
            key = ref["source_name"]
            title = data["bibliography_titles"].get(key)
            if title:
                require(title in ref.get("description", ""), "Expected title differs from bibliography")
            position = f"/external_references/{index}"
            citation_id = sha256(f'{obj_id}|{obj["modified"]}|{position}'.encode()).hexdigest()
            citations.append({
                "id": f"citation-{citation_id[:24]}", "url": ref.get("url"), "title": title,
                "subject": source["name"], "subject_id": source["id"],
                "subject_revision": source["modified"], "technique": scope["technique"],
                "technique_id": target["id"], "technique_revision": target["modified"],
                "procedure_id": obj_id, "procedure_revision": obj["modified"],
                "catalog_attribution": obj.get("description"), "citation_key": key,
                "bibliography": ref.get("description"), "source_field": position,
                "description_marker_count": markers[key],
                "title_basis": "Transcribed from the pinned ATT&CK bibliography." if title else None,
                "release": scope["release"], "domain": scope["domain"],
            })
            flags = []
            if not title:
                flags.append("missing_title")
            if not ref.get("url"):
                flags.append("missing_url")
            if not markers[key]:
                flags.append("unattached_reference")
            if reference_counts[key] > 1:
                flags.append("ambiguous_marker")
            for flag in flags:
                diagnostics.append({"procedure_id": obj_id, "citation_id": citations[-1]["id"], "status": flag})
    scope["selected_citation_diagnostics"] = diagnostics
    return {"subjects": subjects, "citations": citations, "scope": scope}


def from_selection(bundle_path, selection_path):
    """Verify the pinned full bundle and project a caller-supplied JSON selection."""
    subset = derive(bundle_path, selection_path)
    return project(subset, sha256(encode(subset)).hexdigest())


def load(path=SAMPLE):
    """Read the verified offline selection and resolve its procedure citation edges."""
    raw = Path(path).read_bytes()
    digest = sha256(raw).hexdigest()
    require(digest == SAMPLE_SHA256, "ATT&CK slice digest mismatch; rebuild from the pinned release")
    return project(json.loads(raw), digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", help="Local copy of the pinned enterprise-attack-20.1.json")
    parser.add_argument("--selection", type=Path, default=SELECTION, help="Selection manifest JSON")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = encode(derive(args.bundle, args.selection))
    args.output.write_bytes(payload)
    print(f"{sha256(payload).hexdigest()}  {args.output}")


if __name__ == "__main__":
    main()
