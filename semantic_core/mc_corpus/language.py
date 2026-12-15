"""Validate the language-field capability described in one public analysis table."""
import re

from . import fragment


SUBJECT = "RedLine Stealer"
SUBJECT_HEADING = "RedLine Stealer Deep Dive"
SECTION = "Gather System Information"
# This is the report author's descriptive row label. Use it only to identify
# the relevant row in the functions table. The excerpt covers the language field.
ROW = re.compile(
    r"func_GetLanguageTimeZoneOsVersion\(\) \| "
    r"(?P<quote>(?P<verb>Retrieves) (?P<object>system default language)), timezone and OS version"
)


def extract(citation, block):
    headings = block["headings"]
    if (citation["technique"] != "T1614.001" or not citation["procedure_id"]
            or citation["subject"] != SUBJECT or block["kind"] != "table_row"
            or headings[-2:] != [SUBJECT_HEADING, SECTION]):
        return None
    match = ROW.fullmatch(block["text"])
    if match is None:
        return None

    anchor = {key: block[key] for key in ("edition", "locator")}
    anchor["block_id"] = block["id"]

    def span(group):
        start, end = match.span(group)
        return {**anchor, "source": "text", "start": start, "end": end}

    subject = {**anchor, "source": "headings", "heading_index": len(headings) - 2}
    section = {**anchor, "source": "headings", "heading_index": len(headings) - 1}
    start, end = match.span("quote")
    return {
        "quote": match["quote"], "start": start, "end": end,
        "subject": SUBJECT, "predicate": "can retrieve", "object": match["object"],
        "statement": "The report lists retrieval of the system default language as a RedLine Stealer capability.",
        "modality": "reported_capability", "polarity": "affirmative",
        "scope": "Language field in the report’s RedLine Stealer functions table.",
        "affected_role": "System whose default language the function can retrieve.",
        "field_evidence": {
            "subject": subject, "scope": section, "predicate": span("verb"),
            "object": span("object"), "affected_role": span("object"),
            "modality": span("quote"), "polarity": span("quote"),
            "attribution": {"source": "citation", "citation_id": citation["id"]},
        },
    }


def analyze(citation, blocks, profile):
    return fragment.analyze(citation, blocks, profile, extract)
