"""Repack a checked agent-review partition as independently readable atlas members.

Usage with this checkout's semantic_core on PYTHONPATH: python scripts/build_enterprise.py PACKET OUTPUT
Only release data is read. No packet code is executed or included.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from mc_atlas.checks import check, need
from mc_atlas.navigator.matrix import matrix, roster


def digest(raw):
    return sha256(raw).hexdigest()


def restore(packet):
    def read(name):
        return json.loads(packet.read(name + '.json'))

    listed = {}
    for line in packet.read("SHA256SUMS").decode().splitlines():
        expected, name = line.split("  ", 1)
        need(digest(packet.read(name)) == expected, f"Packet member mismatch: {name}")
        listed[name] = expected
    need(set(listed) | {"SHA256SUMS"} == set(packet.namelist())
         and len(listed)+1 == len(packet.namelist()), "Unexpected packet members")
    scope, layout, sources, receipts = map(read, ("enterprise", "layout", "sources", "fetches"))
    catalog = matrix()
    need(scope["schema"] == "mc-scope/1" and scope["scope"] == "enterprise"
         and scope["pin"] == catalog["digest"] and scope["records"].keys() == catalog["rows"].keys(),
         "Enterprise catalog mismatch")
    need(set(layout["order"]) == {t for t,r in scope["records"].items() if r["procedures"]},
         "Incomplete mapping partition")

    def fields(kind, value):
        return {k: value[k] for k in layout[kind+"_keys"] if k in value}

    maps = scope["atlases"] = {}
    for tid in layout["order"]:
        group = read("maps/" + tid)
        record = scope["records"][tid]
        meta = group.pop("metadata")
        need(group["id"] == tid and group["name"] == record["name"], "Wrong technique")
        for i, row in enumerate(group["procedures"]):
            row.update(technique=tid, technique_name=record["name"], technique_id=record["stix"],
                       technique_revision=record["revision"])
            for j, edge in enumerate(row["citations"]):
                edge.update(sources[edge.pop("source")])
                row["citations"][j] = fields("citation", edge)
            group["procedures"][i] = fields("row", row)
        atlas = dict(layout["common"], techniques=[fields("group", group)],
                     fetches={k:receipts[k] for k in meta.pop("fetch_ids")},
                     method=layout["methods"][meta.pop("method_id")], **meta)
        maps[tid] = fields("map", atlas)
    release = read("release")
    need(digest(json.dumps(release["files"], sort_keys=True).encode()) == release["release"],
         "Enterprise release identity mismatch")
    original = (json.dumps(scope, indent=2, ensure_ascii=False) + "\n").encode()
    need(digest(original) == release["files"]["atlas.json"], "Published scope digest mismatch")
    print("Reconstructed", len(maps), "maps", digest(original), flush=True)
    return scope, release


def package(source, output):
    with ZipFile(source) as packet:
        scope, release = restore(packet)
    maps = scope.pop("atlases")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "enterprise.zip"
    manifest = dict(schema="mc-atlas-corpus/1", release=release["release"], catalog=scope["pin"],
                    published_files=release["files"],
                    version=scope["version"], published=release["files"]["atlas.json"],
                    packet=digest(source.read_bytes()), entries={})
    with ZipFile(archive, "w") as z:
        def add(name, obj):
            raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()
            z.writestr(ZipInfo(name), raw, ZIP_DEFLATED, compresslevel=9)
            return digest(raw)

        manifest["scope"] = add("scope.json", scope)
        for tid, atlas in maps.items():
            check(atlas)
            g, = atlas["techniques"]
            record = scope["records"][tid]
            manifest["entries"][tid] = dict(
                key=add(tid+".json", atlas), release=record["release"], review=record["review_sha256"],
                cores=[c["id"] for c in g["cores"]], counts=g["counts"], date=atlas["date"],
                roster=roster(p["id"] for p in g["procedures"]),
                variants=sum(bool(m["variant"]) for p in g["procedures"] for m in p["memberships"]))
    manifest["archive"] = digest(archive.read_bytes())
    (output / "enterprise-manifest.json").write_bytes((json.dumps(manifest, indent=1)+"\n").encode())
    print(manifest["release"], manifest["archive"])


if __name__ == "__main__":
    package(Path(sys.argv[1]), Path(sys.argv[2]))
