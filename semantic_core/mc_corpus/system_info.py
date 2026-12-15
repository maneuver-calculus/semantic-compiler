"""Resolve a machine-name input and its identifier antecedent in one paragraph."""
import re

from . import fragment


IDENTIFIER = re.compile(
    r"In the main task, (?P<subject>[\w-]+) first generates a (?P<identifier>victim identifier), "
    r"<victimID>, to be used in (?:C&C communications|reports)\. "
    r"(?P<input>The ID is computed (?:from|as an? [A-Z0-9-]+ hash of) )"
    r"(?P<quote><(?P<object>machine name)>)(?:<username>)?"
    r"(?:, formatted as a hexadecimal string)?\.", re.I)


def extract(citation, block):
    if citation["technique"] != "T1082" or not citation["procedure_id"] or block["kind"] not in {"paragraph", "p"}:
        return None
    matched = IDENTIFIER.fullmatch(block["text"])
    if not matched or matched["subject"].casefold() != citation["subject"].casefold():
        return None
    subject = matched["subject"]
    if not block["headings"] or block["headings"][-1].casefold() not in {
        subject.casefold(), subject.casefold() + " backdoor"
    }:
        return None
    anchor = {"block_id": block["id"], "locator": block["locator"], "edition": block["edition"]}

    def span(group):
        return {**anchor, "source": "text", "start": matched.start(group), "end": matched.end(group)}

    heading = {**anchor, "source": "headings", "heading_index": len(block["headings"]) - 1}
    obj = matched["object"].lower()
    identifier = matched["identifier"].lower()
    return {
        "subject": subject, "statement": f"The researchers report that {subject} uses the {obj} as an input to a {identifier}.",
        "predicate": "uses as an identifier input", "object": obj, "modality": "reported_behavior",
        "polarity": "affirmative", "scope": f"Reported {subject} identifier construction",
        "affected_role": identifier, "quote": matched["quote"],
        "start": matched.start("quote"), "end": matched.end("quote"),
        "field_evidence": {"subject": span("subject"), "predicate": span("input"), "object": span("object"),
                           "affected_role": span("identifier"), "scope": heading, "modality": span("input"),
                           "polarity": span("input"), "attribution": {"source": "citation", "citation_id": citation["id"]}}
    }


def analyze(citation, blocks, profile):
    return fragment.analyze(citation, blocks, profile, extract)
