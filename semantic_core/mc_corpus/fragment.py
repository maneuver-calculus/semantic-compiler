"""Apply a declared selection policy and validate its scoped field warrants."""
import re

from .mapping import map_fragment, stable_id


def validate_fields(proposal, citation, block):
    text = block["text"]
    start, end = proposal["start"], proposal["end"]
    if not (0 <= start < end <= len(text)) or text[start:end] != proposal["quote"]:
        raise ValueError("excerpt does not resolve at its stated offsets")
    fields = proposal["field_evidence"]
    if not {"subject", "object", "predicate", "modality", "scope", "polarity", "affected_role"} <= fields.keys():
        raise ValueError("required field warrant missing")
    for warrant in fields.values():
        kind = warrant["source"]
        if kind == "citation" and warrant.get("citation_id") == citation["id"]:
            continue
        if (warrant.get("block_id"), warrant.get("edition"), warrant.get("locator")) != (
                block["id"], block["edition"], block["locator"]):
            raise ValueError("field warrant points outside its source passage")
        if kind == "text" and 0 <= warrant["start"] < warrant["end"] <= len(text):
            continue
        if kind == "headings" and 0 <= warrant["heading_index"] < len(block["headings"]):
            continue
        raise ValueError("field warrant does not resolve")


def analyze(citation, blocks, profile, extract):
    policy = profile["extraction_policy"]
    signal = re.compile(profile["signal_pattern"], re.I)
    claims, dispositions = [], []
    words_used = 0
    for block in blocks:
        proposal = extract(citation, block) if citation["technique"] == profile["technique"] else None
        claim_ids = []
        if proposal is not None:
            validate_fields(proposal, citation, block)
            if proposal != extract(citation, block):
                raise ValueError("extraction fields could not be reproduced on their source revision")
            words = len(proposal["quote"].split())
            if words_used + words <= 25:
                words_used += words
                claim_id = stable_id("claim", policy, citation["id"], block["id"], proposal)
                claim = {**proposal, "id": claim_id, "policy": policy,
                         "citation_id": citation["id"], "procedure_id": citation["procedure_id"],
                         "block_id": block["id"], "edition": block["edition"], "locator": block["locator"],
                         "attribution": {"kind": "source_report", "citation_id": citation["id"], "url": citation["url"]},
                         "disposition": "machine_supported_under_policy"}
                claims.append(claim)
                claim_ids.append(claim_id)
                status, reason = "processed_with_claim", "Scoped fields resolved to their stated warrants."
            else:
                status, reason = "excerpt_limit", "Candidate exceeds the excerpt budget for this citation."
        elif signal.search(block["text"]):
            status, reason = "discrepancy_open", "Topic signal present outside the accepted construction."
        else:
            status, reason = "processed_none", "No candidate under the selected policy."
        dispositions.append({"id": stable_id("disposition", policy, citation["id"], block["id"], status),
                             "citation_id": citation["id"], "block_id": block["id"], "policy": policy,
                             "status": status, "reason": reason, "claim_ids": claim_ids})
    if not blocks:
        dispositions.append({"id": stable_id("disposition", policy, citation["id"], None),
                             "citation_id": citation["id"], "block_id": None, "policy": policy,
                             "status": "unresolved_citation", "reason": "No accepted source passages.",
                             "claim_ids": []})
    return {"claims": claims, "dispositions": dispositions,
            "mappings": [map_fragment(citation, profile, c) for c in claims or [None]]}
