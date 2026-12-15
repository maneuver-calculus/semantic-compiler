"""Bind a validated scoped proposition to a separately versioned P/m/Q interpretation."""
import hashlib
import json


def stable_id(kind, *parts):
    data = json.dumps(parts, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return kind + "-" + hashlib.sha256(data.encode()).hexdigest()[:32]


def map_fragment(citation, profile, claim):
    # Mapping consumes a validated proposition. It never reads catalog prose
    # or the original paragraph to add extra details to a maneuver.
    claim_id = claim["id"] if claim else None
    profile_revision = stable_id("profile", profile)
    maneuver_id = None
    if claim:
        if not all(claim[field] == value for field, value in profile["activation"].items()):
            raise ValueError("source proposition is outside the maneuver profile")
        maneuver_id = stable_id("maneuver", profile_revision, claim["id"])
    elements = {}
    for key in ("P", "m", "Q"):
        if claim:
            rule = profile["interpretation"][key]
            element = {"support": rule["support"], "uncertainties": list(rule["uncertainties"]),
                       "statement": rule["statement_template"].format(subject=claim["subject"], object=claim["object"])}
        else:
            element = {"support": "unknown", "statement": "No validated source proposition.",
                       "uncertainties": ["A warrant from the cited report is missing."]}
        element["claim_id"] = claim_id if element["support"] != "unknown" else None
        elements[key] = element
    return {
        "id": stable_id("assertion", profile_revision, citation["id"], maneuver_id),
        "citation_id": citation["id"], "claim_id": claim_id, "maneuver_id": maneuver_id,
        "procedure_id": citation["procedure_id"], "technique": citation["technique"],
        "scope": "procedure_example_only", "profile_id": profile["id"], "profile_revision": profile_revision,
        "support": "partial" if claim else "unresolved", "elements": elements,
        "uncertainties": list(dict.fromkeys(u for e in elements.values() for u in e["uncertainties"])),
    }
