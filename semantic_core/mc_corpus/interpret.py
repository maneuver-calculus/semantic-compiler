"""Deterministic, example-scoped timestamp evidence policy. No external services."""
from .mapping import map_fragment, stable_id
import re


EXTRACTION_POLICY = "reported-timestamp-in-passive-upload/1"
EXCERPT_LIMIT = 25

# Limit extraction to a declarative first sentence. An arbitrary suffix could
# introduce a condition, a new agent, or a retraction, so accept only the
# simple destination adjunct seen in this reporting construction.
REPORT = re.compile(
    r"^\s*(?P<clause>(?:the )?collected data (?:along with|together with) "
    r"(?:(?:the )?(?:computer |host )?hostname and )?(?:the |a )?"
    r"(?P<object>current timestamp) (?P<verb>is uploaded))"
    r"(?: to (?:the |a )?(?:/[\w/-]+ (?:API )?endpoint on (?:the |a )?)?"
    r"(?:[\w&-]+ ){0,2}server)?\.(?=\s|$)", re.I)
QUALIFIER = re.compile(
    r"\b(?:not|never|no|without|if|unless|except|only|instead|however|"
    r"possibly|hypothetical|hypothetically|allegedly|reportedly|supposedly|false|"
    r"incorrect|misleading|might|could|would|may|speculat\w*|uncertain\w*)\b", re.I)


def _match(citation, block):
    if citation["technique"] != "T1124" or not citation["procedure_id"]:
        return None
    if block["kind"] not in {"p", "paragraph"} or not block["headings"]:
        return None
    if not citation["subject"] or block["headings"][-1].casefold() != citation["subject"].casefold():
        return None
    if QUALIFIER.search(block["text"]):
        return None
    return REPORT.match(block["text"])


def _claim(citation, block, match):
    subject = block["headings"][-1]
    obj = match.group("object").lower()
    start, end = match.span("clause")
    anchor = {"block_id": block["id"], "edition": block["edition"], "locator": block["locator"]}

    def span(group):
        left, right = match.span(group)
        return {**anchor, "source": "text", "start": left, "end": right}

    heading = {**anchor, "source": "headings", "heading_index": len(block["headings"]) - 1}
    field_evidence = {
        "subject": heading, "predicate": span("verb"), "object": span("object"),
        "affected_role": span("clause"), "scope": heading, "modality": span("clause"),
        "polarity": span("clause"), "attribution": {"source": "citation", "citation_id": citation["id"]}
    }
    return {
        "id": stable_id("claim", EXTRACTION_POLICY, citation["id"], anchor, subject, start, end, match.group("clause")),
        **anchor, "citation_id": citation["id"], "procedure_id": citation["procedure_id"],
        "statement": f"The report describes {subject} uploading data accompanied by a {obj}.",
        "subject": subject, "predicate": "accompanies uploaded data", "object": obj,
        "affected_role": "data included in the described upload", "scope": f"{subject} section of this report",
        "modality": "reported_behavior", "polarity": "affirmative",
        "attribution": {"kind": "source_report", "url": citation["url"], "citation_id": citation["id"]},
        "quote": block["text"][start:end], "start": start, "end": end, "field_evidence": field_evidence,
        "disposition": "machine_supported_under_policy", "policy": EXTRACTION_POLICY,
    }


def validate_claim(claim, citation, block):
    """Verify exact offsets and rebind every scoped field to this edition and heading."""
    start, end = claim["start"], claim["end"]
    if not 0 <= start < end <= len(block["text"]) or block["text"][start:end] != claim["quote"]:
        raise ValueError("claim excerpt does not resolve at the recorded offsets")
    match = _match(citation, block)
    if match is None or claim != _claim(citation, block, match):
        raise ValueError("claim or field evidence does not bind to the cited source under this policy")


def _disposition(citation, block, status, reason, claim=None):
    block_id = block["id"] if block else None
    return {"id": stable_id("disposition", EXTRACTION_POLICY, citation["id"], block_id, status),
            "citation_id": citation["id"], "block_id": block_id, "status": status,
            "reason": reason, "claim_ids": [claim["id"]] if claim else [], "policy": EXTRACTION_POLICY}


def analyze(citation, blocks, profile):
    """Analyze identity-accepted blocks, or preserve an unresolved citation with no blocks."""
    if profile["mapping_policy"] != "reported-timestamp-to-output/1":
        raise ValueError("unsupported maneuver interpretation policy")
    claims, dispositions = [], []
    words_used = 0
    for block in blocks:
        claim = None
        match = _match(citation, block)
        if match:
            word_count = len(match.group("clause").split())
            if words_used + word_count <= EXCERPT_LIMIT:
                claim = _claim(citation, block, match)
                validate_claim(claim, citation, block)
                claims.append(claim)
                words_used += word_count
                status, reason = "processed_with_claim", "Matched the subject heading and affirmative timestamp construction."
            else:
                status, reason = "excerpt_limit", "Additional candidate withheld under the source excerpt limit."
        elif re.search(r"\b(?:timestamp|time zone)\b", block["text"], re.I):
            status, reason = "discrepancy_open", "Time-related wording falls outside the validated construction or subject scope."
        else:
            status, reason = "processed_none", "No candidate under the selective timestamp policy."
        dispositions.append(_disposition(citation, block, status, reason, claim))
    if not dispositions:
        dispositions.append(_disposition(citation, None, "unresolved_citation", "No accepted source passages were available."))
    mappings = [map_fragment(citation, profile, claim) for claim in claims or [None]]
    return {"claims": claims, "mappings": mappings, "dispositions": dispositions}
