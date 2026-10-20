"""Predeclared transfer scope, independent of runtime support or performance.

The evaluator records requirements using the vocabulary below. This code does
not infer them from a case, author cases, or determine independent custody.
"""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Mapping
import hashlib
import json
from pathlib import Path


REQUIREMENTS_SCHEMA_VERSION = "mc-world.transfer-requirements.v1"
CLASSIFICATION_SCHEMA_VERSION = "mc-world.transfer-classification.v1"
_REQUIREMENT_KEYS = {"capabilities", "input_formats", "domain", "offline", "finite", "source_cited",
                     "acyclic_support", "decision_operators"}
_BOOL_KEYS = {"offline", "finite", "source_cited", "acyclic_support"}


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class FrozenEnvelope:
    """Exact immutable bytes plus caller-pinned digest, held by the evaluator."""
    raw: bytes
    sha256: str

    def document(self):
        if hashlib.sha256(self.raw).hexdigest() != self.sha256:
            raise ValueError("frozen envelope integrity failure")
        document = json.loads(self.raw)
        _validate_envelope(document)
        return document


@dataclass(frozen=True)
class ScopeClassification(Mapping):
    """Immutable canonical receipt; nested reads return detached JSON values."""
    canonical_json: str

    def as_dict(self):
        return json.loads(self.canonical_json)

    def __getitem__(self, key):
        return self.as_dict()[key]

    def __iter__(self):
        return iter(self.as_dict())

    def __len__(self):
        return len(self.as_dict())


def freeze_envelope(path, *, expected_sha256):
    """Load the pinned pre-authoring document; refuse late or changed freezes."""
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_sha256:
        raise ValueError("capability envelope differs from frozen digest")
    envelope = FrozenEnvelope(raw, digest)
    envelope.document()
    return envelope


def _validate_envelope(document):
    if document.get("schema_version") != "mc-world.capability-envelope.v1":
        raise ValueError("unsupported abstract envelope schema")
    if document.get("declared_before_transfer_author") is not True or document.get("transfer_author_started") is not False:
        raise ValueError("envelope must be frozen before transfer author starts")
    for key in ("claimed_capabilities", "excluded_capabilities", "input_formats"):
        if not isinstance(document.get(key), list) or not all(isinstance(value, str) and value for value in document[key]):
            raise ValueError("invalid envelope vocabulary")
    if set(document["claimed_capabilities"]) & set(document["excluded_capabilities"]):
        raise ValueError("conflicting envelope vocabulary")


def classify_scope(requirements, envelope):
    """Compare only abstract case requirements to the previously frozen envelope.

    Runtime supported/unsupported flags are intentionally not accepted here.
    New entity names, predicates, and combinations within these abstractions do
    not alter classification and do not belong in this requirement vocabulary.
    """
    if not isinstance(requirements, dict) or set(requirements) != _REQUIREMENT_KEYS:
        raise ValueError("requirements must contain exactly the explicit abstract vocabulary")
    normalized = dict(requirements)
    for key in ("capabilities", "input_formats", "decision_operators"):
        value = requirements[key]
        if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
            raise ValueError("requirement vocabularies must be lists of nonempty strings")
        normalized[key] = sorted(set(value))
    if not normalized["input_formats"] or not normalized["capabilities"]:
        raise ValueError("case capability and format requirements must be explicit")
    if not isinstance(requirements["domain"], str) or not requirements["domain"]:
        raise ValueError("case domain must be explicit")
    if any(type(requirements[key]) is not bool for key in _BOOL_KEYS):
        raise ValueError("boundedness requirements must be explicit booleans")
    if not isinstance(envelope, FrozenEnvelope):
        raise ValueError("a frozen envelope is required")
    document = envelope.document()
    outside = ["capability:" + value for value in normalized["capabilities"] if value not in document["claimed_capabilities"]]
    outside += ["input_format:" + value for value in normalized["input_formats"] if value not in document["input_formats"]]
    outside += ["decision_operator:" + value for value in normalized["decision_operators"] if value not in {"all", "any", "explicit_negative"}]
    outside += [key + ":false" for key in _BOOL_KEYS if not requirements[key]]
    if requirements["domain"] != "cybersecurity":
        outside.append("domain:" + requirements["domain"])
    receipt = {"schema_version": CLASSIFICATION_SCHEMA_VERSION, "scope_status": "OUT_OF_SCOPE" if outside else "IN_SCOPE",
            "envelope_id": document["envelope_id"], "envelope_sha256": envelope.sha256,
            "requirements_schema_version": REQUIREMENTS_SCHEMA_VERSION,
            "requirements_sha256": hashlib.sha256(_canonical(normalized).encode("utf-8")).hexdigest(),
            "requirements": normalized, "outside_requirements": sorted(outside)}
    return ScopeClassification(_canonical(receipt))


def evaluate_transfer(classification, *, envelope, supported, succeeded):
    """Apply observed outcome after scope is fixed; never select or replace cases."""
    if type(supported) is not bool or type(succeeded) is not bool:
        raise ValueError("outcomes must be explicit booleans")
    if not isinstance(classification, ScopeClassification):
        raise ValueError("a prior scope classification is required")
    try:
        expected = classify_scope(classification["requirements"], envelope)
        if expected.canonical_json != classification.canonical_json:
            raise ValueError("scope classification differs from frozen requirements/envelope")
    except (KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError("malformed scope classification receipt") from error
    scope_status = classification.get("scope_status")
    if scope_status == "OUT_OF_SCOPE":
        result = "TRANSFER_NOT_EVALUATED"
    elif scope_status == "IN_SCOPE":
        result = "TRANSFER_SUCCESS" if supported and succeeded else "TRANSFER_FAILURE"
    else:
        raise ValueError("invalid scope classification")
    return {**classification.as_dict(), "transfer_status": result,
            "implementation_supported": supported, "observed_success": succeeded}
