"""One orchestrator for live acquisition and byte-verified local replay."""
from collections import Counter
from pathlib import Path
import json

from . import publish

PACKAGE = Path(__file__).resolve().parent
SAMPLE = PACKAGE / "sample"


def index(rows, key):
    rows = list(rows)
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate {key} in table")
    return result


def require(value, explanation):
    if not value:
        raise ValueError(explanation)


def validate(tables, full):
    """Fail before publication if edition, citation, passage or inference links disagree."""
    catalog = index(tables["catalog"], "id")
    cites = index(tables["citations"], "id")
    receipts = index(tables["retrievals"], "citation_id")
    passages = index(tables["passages"], "id")
    claims = index(tables["claims"], "id")
    index(tables["mappings"], "id")
    index(tables["dispositions"], "id")
    require(receipts.keys() == cites.keys(), "every citation needs a retrieval decision")
    require(passages.keys() == full.keys(), "passage inventory differs from parser output")
    for c in cites.values():
        for field in ("subject_id", "technique_id", "procedure_id"):
            require(c[field] in catalog, f"missing catalog revision for {field}")
    expected = set()
    for cid, receipt in receipts.items():
        if receipt["status"] == "accepted":
            expected.update((cid, b["id"]) for b in passages.values()
                            if b["edition"] == receipt["edition"])
        if not any(c == cid for c, _ in expected):
            expected.add((cid, None))
    actual = [(d["citation_id"], d["block_id"]) for d in tables["dispositions"]]
    require(set(actual) == expected and len(actual) == len(expected), "disposition coverage mismatch")
    for claim in claims.values():
        cid, bid = claim["citation_id"], claim["block_id"]
        require((cid, bid) in expected and bid in full, "claim points outside accepted citation")
        require(claim["edition"] == passages[bid]["edition"], "claim edition mismatch")
        start, end = claim["start"], claim["end"]
        text = full[bid]["text"]
        require(0 <= start < end <= len(text) and text[start:end] == claim["quote"],
                "claim quote differs from passage span")
    bound = []
    for d in tables["dispositions"]:
        for claim_id in d["claim_ids"]:
            require(claim_id in claims and claims[claim_id]["block_id"] == d["block_id"]
                    and claims[claim_id]["citation_id"] == d["citation_id"], "misbound disposition")
            bound.append(claim_id)
    require(sorted(bound) == sorted(claims), "claim coverage mismatch")
    require({m["citation_id"] for m in tables["mappings"]} == cites.keys(),
            "missing mapping disposition")
    for mapping in tables["mappings"]:
        cid, claim_id = mapping["citation_id"], mapping["claim_id"]
        require(cid in cites and (claim_id is None or
                (claim_id in claims and claims[claim_id]["citation_id"] == cid)), "misbound mapping")
        for element in mapping["elements"].values():
            require(element["claim_id"] in (None, claim_id), "misbound maneuver element")


def run(store, releases, replay=False, replay_from=None, bundle=None, selection=None, technique="T1124", transport="urllib"):
    from . import catalog, interpret, language, report, sources, system_info

    cases = json.loads((SAMPLE / "study.json").read_text(encoding="utf-8"))
    if bundle is not None:
        data = catalog.from_selection(bundle, selection)
        technique = data["scope"]["technique"]
    else:
        case = cases[technique]
        raw = (SAMPLE / case["catalog"]).read_bytes()
        require(publish.digest(raw) == case["catalog_sha256"], "packaged catalog slice digest mismatch")
        data = catalog.project(json.loads(raw), case["catalog_sha256"])
    if technique not in cases:
        raise ValueError(f"no extraction and mapping profile for {technique}")
    analyzer = {"T1124": interpret, "T1082": system_info, "T1614.001": language}[technique]
    recorded = {}
    previous = None
    if replay_from is not None:
        prior = publish.resolve(replay_from)
        previous = publish.verify(prior)
        require(previous["scope"]["selection_sha256"] == data["scope"]["selection_sha256"],
                "replay selection differs from the recorded release")
        recorded = index((json.loads(line) for line in
                          (prior / "retrievals.jsonl").read_text(encoding="utf-8").splitlines()), "citation_id")
        require(set(recorded) == {c["id"] for c in data["citations"]}, "replay citation set differs")
        replay = True
    profile = json.loads((SAMPLE / cases[technique]["profile"]).read_bytes())
    tables = {"catalog": data["subjects"], "citations": data["citations"], "retrievals": [],
              "claims": [], "mappings": [], "dispositions": []}
    full = {}
    fetched = {}
    for citation in data["citations"]:
        frozen = recorded.get(citation["id"])
        prior_receipt = frozen or fetched.get(citation["url"])
        use_cache = replay or prior_receipt is not None
        receipt, blocks = sources.recover(citation, Path(store), use_cache, recorded=prior_receipt, transport=transport)
        if frozen:
            require(all(receipt.get(k) == frozen.get(k) for k in ("edition", "status", "reason")),
                    f"could not replay the recorded edition for {citation['id']}: {receipt['reason']}")
        if citation["title"] and citation["url"]:
            fetched[citation["url"]] = receipt
        tables["retrievals"].append({**receipt, "citation_id": citation["id"]})
        require(receipt["status"] == "accepted" or not blocks, "unverified document entered extraction")
        for block in blocks:
            require(block["edition"] == receipt["edition"], "parser edition differs from receipt")
            if full.setdefault(block["id"], block) != block:
                raise ValueError("block identity collision")
        analysis = analyzer.analyze(citation, blocks, profile)
        for name in ("claims", "mappings", "dispositions"):
            tables[name].extend(analysis[name])

    # Share locators and hashes for the entire parsed inventory. Distribute only
    # selected warrants. Raw HTML and full normalized text stay in the local store.
    used = {c["block_id"] for c in tables["claims"]}
    tables["passages"] = [
        {"id": b["id"], "edition": b["edition"], "locator": b["locator"], "kind": b["kind"],
         "text_sha256": publish.digest(b["text"].encode()), "characters": len(b["text"]),
         "headings": b["headings"] if b["id"] in used else []} for b in full.values()]
    validate(tables, full)
    metadata = {"scope": data["scope"], "acquisition_mode": "replay" if replay else "live",
                "profile_sha256": publish.digest(publish.canonical(profile)),
                "catalog_input_sha256": data["scope"]["selection_sha256"],
                "implementation_sha256": {p.name: publish.digest(p.read_bytes())
                                          for p in sorted(PACKAGE.glob("*.py"))},
                "coverage": dict(Counter(d["status"] for d in tables["dispositions"])),
                "replay_of": previous["release_id"] if previous else None,
                "model_calls": 0, "provider_cost_usd": 0,
                "distribution": "Local source bytes excluded. Short warrants and passage digests included."}
    md, html = report.render(tables, metadata, profile)
    documents = {"packet.md": md, "packet.html": html,
                 "profile.json": json.dumps(profile, ensure_ascii=False, indent=2) + "\n"}
    return publish.save(releases, tables, metadata, documents)
