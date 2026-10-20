"""Source-bound, versioned extraction; quote checks do not prove entailment."""
from __future__ import annotations

from copy import deepcopy
from mc_mvp.history import canonical, interval

SCHEMA_VERSION = "mc-extraction/1"
EXTRACTION_CONTRACT = {
    "schema_version": SCHEMA_VERSION,
    "output": {
        "schema_version": SCHEMA_VERSION, "source_id": "exact input source id",
        "claims": [{"id": "source-local unique string", "subject": "canonical entity id",
                    "predicate": "generic property", "value": "JSON value", "scope": "explicit scope",
                    "valid_time": "[integer start, integer end or null]; half-open",
                    "revision": "integer in the source's ordering stream", "quote": "exact nonempty source substring",
                    "correction_of": "optional {source_id,claim_id}; same source stream/entity/property/scope only"}],
        "aliases": [{"id": "source-local unique string", "alias": "alternate name", "entity": "canonical entity id",
                     "scope": "explicit scope", "valid_time": "[integer start, integer end or null]",
                     "revision": "integer in the source's ordering stream", "quote": "exact nonempty source substring"}],
    },
    "instructions": [
        "Extract only claims supported by the source content, with exact supporting quotes.",
        "Operational semantics, validity, revisions and identity must come from content, not source id or case labels.",
        "Do not invent validity times or treat unspecified time as timeless. Omit unsupported claims and explain in omissions.",
        "An open end is permitted only when the source warrants continuing validity until superseded.",
        "Keep independent source streams independent. Corrections may not rewrite another entity or source stream.",
        "Aliases are explicit one-hop name-to-entity assertions; do not invent a canonical identity or infer transitive aliases.",
        "Claims use canonical subjects only when supported; unresolved identity stays a literal subject and is not silently merged.",
        "Prior admissions are a naming and representation registry, not independent evidence that an old claim is currently true. Read the current source first; use its exact quote, revision and warranted validity interval for every new claim.",
        "When the current source explicitly renews, recertifies, replaces, withdraws, copies or retransmits the same operational property for the same entity and scope, reuse the prior claim's exact subject, predicate and scope. Do not create a new selector merely because this document has a new title, certificate ID, date, phrasing or source-local claim ID. An explicitly unchanged copy retains the original revision and validity; later delivery does not renew it.",
        "Document and certificate identifiers normally belong in provenance, not logical scope. Treat an identifier as scope only when the source makes that particular document, inspection session, transaction or certificate the actual subject of the assertion; do not merge different targets, resources, methods, accounts, vantages, operations or issuer streams.",
        "For an explicitly unchanged operational value, reuse the admitted JSON shape, scalar paths, scalar types and scalar spelling when the current source supports that same meaning. A new paraphrase is not a changed entitlement. Add newly supported independent details separately when possible instead of renaming an inherited field or replacing the whole representation.",
        "For a real change, keep the stable property selector and value paths but change the supported value and source-derived revision/validity. Include correction_of when the current source identifies a replaced prior claim in the same issuer stream and entity/property/scope; do not invent a correction target or ordering relationship.",
        "Never copy an old truth, omitted qualifier, field or validity interval solely to maintain continuity. If the current source does not support an old field, omit it; if it contradicts an old value, represent the change. If identity or scope equivalence is uncertain, keep claims separate and explain the uncertainty in omissions rather than forcing a merge.",
        "Return JSON only. Optional omissions is a list of strings, provider_metadata an object.",
    ],
    "limits": ["Exact quote presence is necessary, not a semantic entailment check.",
               "Every extracted assertion is a provisional proposal, never measured evidence.",
               "Unknown validity, unexpressed revisions, transitive alias inference, and entity merges are unsupported."],
}


def text_field(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " must be a nonempty string")
    return value


def validate_source(source, evaluation_time):
    if not isinstance(source, dict) or set(source) - {"id", "content", "available_at", "media_type", "source_system"}:
        raise ValueError("raw source has unsupported envelope fields")
    for key in ("id", "content"):
        text_field(source.get(key), "source." + key)
    if type(source.get("available_at")) is not int or source["available_at"] > evaluation_time:
        raise ValueError("source availability must be an integer no later than evaluation_time")
    for key in ("media_type", "source_system"):
        if key in source:
            text_field(source[key], "source." + key)
    canonical(source)
    return deepcopy(source)


def validate_extraction(result, source):
    if not isinstance(result, dict) or result.get("schema_version") != SCHEMA_VERSION or result.get("source_id") != source["id"]:
        raise ValueError("extraction schema or source binding mismatch")
    if set(result) - {"schema_version", "source_id", "claims", "aliases", "omissions", "provider_metadata"}:
        raise ValueError("unknown extraction fields")
    if "omissions" in result and (not isinstance(result["omissions"], list) or any(not isinstance(x, str) for x in result["omissions"])):
        raise ValueError("omissions must be a list of strings")
    if "provider_metadata" in result and not isinstance(result["provider_metadata"], dict):
        raise ValueError("provider_metadata must be an object")
    seen = set()
    for group in ("claims", "aliases"):
        if not isinstance(result.get(group), list):
            raise ValueError("extraction requires claims and aliases arrays")
        for item in result[group]:
            fields = {"id", "scope", "valid_time", "revision", "quote"}
            fields |= {"subject", "predicate", "value"} if group == "claims" else {"alias", "entity"}
            if not isinstance(item, dict) or not fields <= set(item) or set(item) - fields - ({"correction_of"} if group == "claims" else set()):
                raise ValueError("malformed extracted " + group)
            for key in fields - {"valid_time", "revision", "value"}:
                text_field(item[key], group + "." + key)
            if item["id"] in seen:
                raise ValueError("extraction IDs must be unique within a source")
            seen.add(item["id"])
            interval(item["valid_time"])
            if type(item["revision"]) is not int:
                raise ValueError("revision must be an explicit integer")
            if item["quote"] not in source["content"]:
                raise ValueError("extraction quote does not occur in source")
            if "correction_of" in item:
                correction = item["correction_of"]
                if not isinstance(correction, dict) or set(correction) != {"source_id", "claim_id"}:
                    raise ValueError("correction_of requires source_id and claim_id")
                for key in correction:
                    text_field(correction[key], "correction_of." + key)
    canonical(result)
    return deepcopy(result)


class ScriptedExtractor:
    """Explicit engineering test double. Its outputs are never scored model work."""
    provider_info = {"kind": "scripted_test_double", "name": "ScriptedExtractor", "version": "1"}

    def __init__(self, responses):
        self.responses = deepcopy(responses)

    def extract(self, source, *, contract):
        return deepcopy(self.responses[source["id"]])
