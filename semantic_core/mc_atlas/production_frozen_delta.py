"""P4 historical edit operations for the 0.1.2a4 to 0.1.3a4 decision delta.

These are the reviewed semantics and decisions, including verbatim model labels,
not a new inference algorithm. See PRODUCTION_FROZEN.md for the origin locks.
All state (including the bounded edition cache) is local to this invocation.
"""
import functools
import gzip
import json

from . import MappingCorpus, typed_build as b, typed_conditions as tc, typed_evidence as ev
from .typed_conditions import require


def update_model(base, out, compiled):
    """Port of model_update.py. Compile independently before applying the link edits."""

    def load(n):
        return json.loads((base / n).read_bytes())

    def save(n, obj):
        (out / n).write_bytes((json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode())

    a = load("authoring.json")
    v = a["variables"]
    r = a["records"]
    a["revision"] = "r4-20261215-2"
    a["distribution"] = "0.1.3a4"
    a["review_parent"] = {
        "distribution": "0.1.2a4",
        "revision": load("summary.json")["revision"],
        "overlay": load("summary.json")["overlay_sha256"],
        "integrity": b.sha((base / "integrity.json").read_bytes()),
        "placements": b.sha((base / "placements.jsonl").read_bytes()),
    }
    orig = load("origins.json")

    def add(key, text, origin, why):
        require(key not in v, "historical review invariant failed")
        v[key] = text
        a["origin"][key] = origin
        orig.append(
            dict(
                variable=key,
                origin=origin,
                previous_origin=None,
                lifecycle="added",
                reason=why,
                reachable=None,
                scope="Bound object and interval only. Deployment remains unassessed.",
                method="individual",
            )
        )

    for k, record in r.items():
        if record[1] == "write-file" and k != "save-screen":
            record[2] += " destination:file-present"
            record[
                3
            ] += " Completion establishes existence of the destination file at the bound location and time. A later state requires independent evidence."
    for x in orig:
        if x["variable"] == "file-openable":
            x.update(
                lifecycle="retired",
                reason="Replaced by independent user access and handler compatibility conditions.",
            )
    del v["file-openable"]
    a["origin"].pop("file-openable", None)
    add(
        "user-file-access",
        "The specified user has access to this file in the bound context.",
        "neither",
        "Access concerns this particular file. The grant mechanism remains open.",
    )
    add(
        "handler-compatible",
        "The host supports a handler compatible with the specified file format.",
        "platform",
        "Format support is a host capability. It leaves user access unresolved.",
    )
    r["open-file"][0] = "user:user-file-access host:handler-compatible"
    r["open-file"][3] += " User access and format support must both hold for that file."
    r["select-shortcut"][1] = "invoke-shortcut"
    r["select-shortcut"][
        3
    ] = "The user invokes the specified shortcut. Highlighting, displaying or automatically opening an item is insufficient. Whether the target resolves remains open."
    v["shortcut-selectable"] = "The specified user can invoke the bound shortcut in this interface."
    v["shortcut-selected"] = "The specified user has invoked the bound shortcut in this interaction."
    add(
        "recipient-eligible",
        "The specified process instance is eligible to receive the designated component in this context.",
        "neither",
        "Existence, activity or suspension alone cannot establish eligibility.",
    )
    r["load-program-memory"][
        0
    ] = "source:program-present destination:process-present destination:recipient-eligible"
    r["load-program-memory"][
        3
    ] = "A specified component is resident in an identified process instance. Eligibility and existence are separate. The lifecycle label alone is insufficient. No activity, execution or authority follows."
    r["launch-received-program"][2] += " output:process-present"
    r["launch-received-program"][
        3
    ] += " Running establishes that instance’s existence at that instant only."
    for key, (scope, ids, reason) in a["decisions"].items():
        if "load-program-memory" in ids:
            a["decisions"][key][
                2
            ] = "Require evidence of a specific component made resident in an eligible process instance. A location alone leaves the recipient unresolved. Execution is separate."
        if key == "T1204-open":
            a["decisions"][key][2] = reason.replace("user selection", "user invocation")
    for key, text in list(v.items()):
        if "permits" not in text:
            continue
        origin = a["origin"].get(key)
        if origin == "platform":
            v[key] = text.replace("permits", "supports")
        elif origin == "defender" and "applicable policy" not in text:
            content = text.split(" permits ")[1].rstrip(".")
            v[key] = (
                "The applicable policy authorizes the bound subject to "
                + {
                    "file-writable": "write the specified destination file",
                    "directory-creatable": "create the named directory in this parent",
                    "mirror-control": "configure traffic mirroring on the device",
                    "mail-policy-writable": "change the specified mail routing rule",
                    "enrollment-enabled": "register an additional authentication factor on this account",
                }.get(key, content.replace("reading ", "read ").replace("listing ", "list "))
                + "."
            )
        elif key == "software-installable":
            v[
                key
            ] = "The installation context meets the stated conditions for the specified software at this destination."
    v["process-creatable"] = "The runtime supports process creation in this environment."
    v[
        "temporal-field-writable"
    ] = "The destination format supports a time field in the specified artifact."
    a["decisions"]["T1074-record"] = [
        "hold",
        [],
        "The evidence identifies a file of findings but leaves locality unestablished. Reassess on direct evidence of the destination.",
    ]
    save("authoring.json", a)
    save("origins.json", orig)
    groups, _ = b.source_groups(MappingCorpus(), load("selection.json"))
    doc, registry, defs = b.model(a, groups, orig)
    doc2, _, report = tc.select_sources(doc, groups)
    require(doc == doc2 and not report["stale"], "historical review invariant failed")
    compiled.write_bytes(b.pretty(doc))
    boundaries = load("pair-boundaries.json")
    reads = b.library(doc)
    labels = {
        "save-audio": "audio sample",
        "record-collection": "collection",
        "retain-incoming-file": "incoming file copy",
    }
    for p in reads["shared_variable_pairs"]:
        if not p["canUnlock"]:
            continue
        left, right = p["earlier"], p["later"]
        if any(x["earlier"] == left and x["later"] == right for x in boundaries):
            continue
        if left in labels:
            text = next(
                x["restriction"]
                for x in boundaries
                if x["earlier"] == "save-screen" and x["later"] == right
            )
            text = (
                text.replace("An image format", "A stored file format")
                .replace("A still image", "A saved file")
                .replace("The image", "The saved file")
                .replace("an image", "a file")
                .replace("saved image", "saved file")
            )
            text = (
                "Match the destination file for this "
                + labels[left]
                + " at the same location and interval. "
                + text
            )
        elif left == "launch-received-program" or right == "load-program-memory":
            text = "Compare only the same process instance, host and interval. Existence does not imply eligibility, continued activity or authorization. Bind the component separately wherever required."
        else:
            continue
        boundaries.append(dict(earlier=left, later=right, restriction=text))
    save("pair-boundaries.json", boundaries)


def scope_links(base, root, inputs, work, compiled, validate_sources):
    """Port of scope_links.py. Resolve source identity before successor decisions."""

    def rows(f):
        return [json.loads(x) for x in f.read_bytes().splitlines()]

    def read(p):
        return json.loads(p.read_bytes())

    data = rows(base / "placements.jsonl")
    src = rows(base / "memberships.jsonl")
    a = read((inputs / "authoring.json"))
    cat = read((inputs / "catalog.json"))
    doc = read(compiled)
    a["assessment_population"] = {}
    targets = {r["line"]: r for r in rows(work / "all-input.jsonl")}

    def getrefs(source, t):
        refs = [
            ref
            for k in ("fields", "coordinates")
            for f in source.get(k, [])
            if f["record"] == t
            for ref in f["evidence"]
        ]
        if not refs:
            for layer in ("review", "previous_review"):
                refs = source.get(layer, {}).get("evidence", [])
                if refs:
                    break
        if not refs:
            refs = (["catalog"] if source["original"]["basis"] != "report" else []) + [
                w["w"]
                for w in source["warrants"]
                if w["support"] == "supported" and "m" in w["elements"]
            ]
        return list(dict.fromkeys(refs))

    def original_link(source, t):
        return dict(
            evidence=getrefs(source, t),
            claim=source["rationale"],
            claim_kind="type-illustration",
            actions=doc["records"][t]["m"],
            actor=None,
            object=None,
            branch=None,
            origin="inherited",
        )

    def supported_link(row):
        return {t: original_link(row, t) for t in row["types"]}

    def make_control(i, r, t):
        claim, actor, obj, branch = {
            "open-file": (
                "The source describes a user opening a file. Successful opening entails access and a compatible handler for that file. No downstream behavior follows.",
                "user",
                "file in the opening claim",
                "user-mediated opening only",
            ),
            "record-collection": (
                "The collection is written to a file. Only the named destination at write time is covered.",
                None,
                "file containing the collected results",
                "completed local write",
            ),
            "save-audio": (
                "The microphone recording is saved locally. Memory capture by itself is insufficient.",
                None,
                "local audio file",
                "completed local save",
            ),
            "retain-incoming-file": (
                "A separate copy exists at the local destination on completion. Receiving material alone does not establish the copy.",
                None,
                "local destination copy",
                "completed local storage",
            ),
            "load-program-memory": (
                "The described recipient and component are specific to this placement. Its lifecycle label alone does not establish eligibility.",
                None,
                "bound component and recipient",
                "residence only",
            ),
            "launch-received-program": (
                "Starting the received program establishes existence of the new running instance at that instant. No continuing state or byte identity is inferred.",
                None,
                "new runtime instance",
                "reported launch condition",
            ),
        }[t]
        reason = r["rationale"] + " " + claim
        link = dict(evidence=getrefs(r, t), claim=claim, actor=actor, object=obj, branch=branch)
        return dict(line=i, decision="retain", reason=reason, links={t: link})

    @functools.lru_cache(maxsize=16)
    def edition(key):
        require(
            b.sha((root / ".atlas-work/objects" / key).read_bytes()) == key,
            "historical review invariant failed",
        )
        with gzip.open(root / ".atlas-work/parsed" / (key + ".json.gz")) as f:
            return json.load(f)

    def span(w, k, claim):
        docu = edition(w["edition"])
        block = next(
            t
            for t in docu["blocks"]
            if t["l"] == k["locator"] and ev.fingerprint(t["t"]) == k["block_sha256"]
        )
        require(
            0 <= k["start"] < k["end"] <= len(block["t"]) and docu["parser"] == w["parser"],
            "historical review invariant failed",
        )
        return dict(
            warrant=w["w"],
            edition=w["edition"],
            parser=w["parser"],
            locator=k["locator"],
            start=k["start"],
            end=k["end"],
            block_sha256=k["block_sha256"],
            span_sha256=ev.fingerprint(block["t"][k["start"] : k["end"]]),
            claim=claim,
        )

    def conflict():
        w = src[16535]["warrants"][0]
        ed = edition(w["edition"])
        alternatives = []
        for loc, actor in [
            ("page 8, paragraph 3", "software associated with the delivered files"),
            ("page 19, paragraph 3", "software started by a user"),
        ]:
            block = next(t for t in ed["blocks"] if t["l"] == loc and "decoy" in t["t"].lower())
            alternatives.append(
                dict(
                    edition=w["edition"],
                    parser=ed["parser"],
                    locator=loc,
                    block_sha256=ev.fingerprint(block["t"]),
                    attribution=actor,
                )
            )
        return dict(
            resolution="unresolved",
            related_placement=src[16535]["source_sha256"],
            related_line=16536,
            alternatives=alternatives,
            note="The catalog requires the user to open a decoy. The cited report describes software opening it on two branches. Keep the catalog attribution separate. User opening is unresolved on those branches. Neither variant nor document identity is assumed.",
        )

    def read_cases():
        cases = {}
        for name in ("evidence", "service", "remaining"):
            lines = {r["line"] for r in rows(work / (name + "-input.jsonl"))}
            batch = rows(work / (name + "-final.jsonl"))
            require(
                len(batch) == len(lines)
                and lines == {r["line"] for r in batch}
                and not lines & cases.keys(),
                "historical review invariant failed",
            )
            cases.update({x["line"]: x for x in batch})
        require(set(cases) == targets.keys(), "historical review invariant failed")
        for r in [r for path in sorted(work.glob("*-controls.jsonl")) for r in rows(path)]:
            require(r["line"] not in cases, "historical review invariant failed")
            cases[r["line"]] = r
        for i, r in enumerate(src, 1):
            if i in cases:
                continue
            if set(r["types"]) & (ev.WRITES | ev.LIFECYCLE | {"open-file"}):
                (t,) = r["types"]
                cases[i] = make_control(i, r, t)
        validate_sources(src, set(cases) | {16536}, cat)
        c = cases[16323]
        l = c["links"]["open-file"]
        l.update(
            actor="user per catalog",
            object="decoy document",
            branch="catalog account only",
            claim="The catalog describes a required user opening. The publisher describes automatic opening.",
            attribution="disputed",
            disagreement=conflict(),
        )
        c["reason"] = l["disagreement"]["note"]
        cases[16536] = dict(
            line=16536,
            reason="The user starts the program on the cited branch. Software performs the later display. A separate user opening would require independent evidence. See placement 16323.",
            decision="retain",
            links={
                "request-launch": dict(
                    actor="user",
                    object="program",
                    branch="user-initiated launch on page 19",
                    claim="User launch and automated display are distinct.",
                    evidence=["67f7d560bd14a23c76414c01"],
                )
            },
        )
        return cases

    def decorate(cases):
        for paths in sorted(work.glob("*-supplements.jsonl")):
            for k in rows(paths):
                i = k["line"]
                w = next(z for z in src[i - 1]["warrants"] if z["w"] == k["warrant"])
                l = cases[i]["links"][k["record"]]
                l.setdefault("passages", []).append(span(w, k, k["claim"]))
        for line in (16444, 16451, 16458):
            c = cases[line]
            for t, l in c["links"].items():
                for ref in l["evidence"]:
                    if ref == "catalog":
                        continue
                    w = next(w for w in src[line - 1]["warrants"] if w["w"] == ref)
                    l.setdefault("passages", []).append(span(w, w, l["claim"]))
        return cases

    def transform(cases):
        proto = {}
        for row in src:
            for c in row.get("coordinates", []):
                proto[c["record"], c["property"]] = row["object_kind"], c
        for i, (row, source) in enumerate(zip(data, src, strict=True), 1):
            require(b.key(row) == b.key(source), "historical review invariant failed")
            old = row["types"]
            if i not in cases:
                if old:
                    row["support"] = supported_link(source)
                continue
            c = cases[i]
            before = {
                k: row[k]
                for k in (
                    "types",
                    "method",
                    "status",
                    "row_specific",
                    "rationale",
                    "followup",
                    "fields",
                    "coordinates",
                    "object_kind",
                )
                if k in row
            }
            tags = targets[i]["flags"] if i in targets else ["control"]
            if (
                i not in targets
                and not old
                and row["definition"] in ("T1055.001-place", "T1055-host", "T1620-load")
            ):
                tags = ["control", "lifecycle"]
            group = (
                "multi" if "multi" in tags else "flagged" if set(tags) & {"hold", "six"} else "control"
            )
            key = row["source_sha256"]
            a["assessment_population"][key] = group
            links = c["links"]
            types = old if set(old) == set(links) else sorted(links)
            decision = ev.review_decision(old, types)
            require(c["decision"] == decision, "historical review invariant failed")
            require(
                set(types) <= set(a["decisions"][row["definition"]][1]),
                "historical review invariant failed",
            )
            for k, link in links.items():
                link.update(claim_kind="type-illustration", actions=doc["records"][k]["m"])
                link["origin"] = "control" if group == "control" else "individual"
                for role in ["actor", "object", "branch"]:
                    if role not in link or link[role] in ("", "unknown", "unspecified", "?"):
                        link[role] = None
            advisory = []
            desc = cat[row["relationship"]]["description"]
            if "six" in tags:
                advisory = sorted(set(z.upper() for z in ev.CVE.findall(desc)))
            assess = dict(
                line=i,
                source_sha256=key,
                population=group,
                flags=tags,
                decision=decision,
                before=before,
                reason=c["reason"],
                checked=[w["w"] for w in source["warrants"]],
                support_sha256=tc.digest(ev.ordered_support(links)),
                prior_sha256=tc.digest(before),
            )
            if "six" in tags:
                assess["applicability"] = dict(
                    catalog_references=advisory,
                    affected_version="unassessed",
                    exposure="unassessed",
                    remediation="unassessed",
                    ownership="unassessed",
                )
            row.update(
                row_specific=True,
                rationale=c["reason"],
                support=links,
                types=types,
                assessment=assess,
                method="Individual evidence review · Release 4 revision 2",
                followup="Revisit on new evidence for this exact placement. Preserve claim scope and branch identity.",
                status="illustration" if types else "row-hold" if old else row["status"],
            )
            if i == 10437:
                row["fields"] = [
                    dict(
                        record="record-system-property",
                        property="cpu-core-count",
                        scope="host",
                        precision="integer",
                        unit="count",
                        evidence=links["record-system-property"]["evidence"],
                    )
                ]
            if not types:
                for k in ("fields", "coordinates", "object_kind"):
                    row.pop(k, None)
            coordinates = []
            for k in types:
                for clause in doc["records"][k]["Q"]:
                    var = clause["variable"]
                    if (k, var) not in proto:
                        continue
                    kind, template = proto[k, var]
                    match = next(
                        (
                            z
                            for z in source.get("coordinates", [])
                            if z["record"] == k and z["property"] == var
                        ),
                        None,
                    )
                    require(row.get("object_kind", kind) == kind, "historical review invariant failed")
                    row["object_kind"] = kind
                    item = dict(match or template, evidence=links[k]["evidence"])
                    if not match:
                        item["scope"] = links[k]["claim"]
                    if k == "load-program-memory":
                        item[
                            "scope"
                        ] = "Same component, recipient, host and interval. Existence and eligibility are distinct. No execution or authorization claim follows."
                    coordinates.append(item)
            if coordinates:
                row["coordinates"] = coordinates
            if row.get("fields"):
                for fld in row["fields"]:
                    require(
                        fld["record"] in types
                        and set(fld["evidence"]) <= set(links[fld["record"]]["evidence"]),
                        "historical review invariant failed",
                    )

        (inputs / "authoring.json").write_bytes(b.encode(a))
        (inputs / "placements.jsonl").write_bytes(b.lines(data))

    cases = read_cases()
    transform(decorate(cases))
