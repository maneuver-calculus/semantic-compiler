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


def audit(scope, root, lock):
    """Reattach the reviewed decisions to exact roster rows, without running campaign code."""
    from mc_atlas import tagging, inventory
    from collections import Counter, defaultdict
    catalog = root / '.atlas-catalog/enterprise-attack-20.1.json'
    order = list(scope['atlases'])
    rosters = defaultdict(list)
    for row in inventory.build(catalog, order):
        rosters[row['technique']].append(row)
    totals = Counter()
    earlier = set(lock['preserved'])
    need(len(earlier) == 49 and earlier <= set(order), 'Preserved map census drift')
    for tid, atlas in scope['atlases'].items():
        folder = root / 'mappings' / tid
        rows, metadata = rosters[tid], scope['records'][tid]
        need(json.loads((folder / 'catalog.json').read_bytes()) == rows, 'Catalog roster drift')
        raw = (folder / 'review.json').read_bytes()
        need(digest(raw) == metadata['review_sha256'], 'Review input drift')
        review = json.loads(raw)
        tagging.validate(review, rows, final=True)
        check(atlas, rows)
        group, = atlas['techniques']
        byid = {p['id']:p for p in group['procedures']}
        for p in review['procedures']:
            row = byid[p['id']]
            need(all(row[k] == p[k] for k in ('subject', 'revision', 'status', 'alternatives')),
                 'Stale decision')
            need({m['core'] for m in row['memberships']} == {m['id'] for m in p['tags']},
                 'Membership drift')
            if p['open']:
                need(row['catalog_open'] == p['open'], 'Qualification drift')
        key = 'preserved' if tid in earlier else 'later'
        totals[key] += 1
        totals[key + '_relationships'] += len(rows)
        totals['citations'] += sum(len(row['citations']) for row in rows)
    need(totals == dict(preserved=49, later=570, preserved_relationships=3426,
                        later_relationships=14210, citations=24145), 'Campaign aggregate drift')
    print(json.dumps(dict(status='PASS', empty=len(scope['records']) - len(order), **totals), sort_keys=True))


def package(source, output, campaign=None):
    lock = json.loads(Path(__file__).with_name('campaign-lock.json').read_bytes())
    need(not source.is_symlink() and digest(source.read_bytes()) == lock['packet'], 'Unapproved packet')
    need(not output.exists() and not output.is_symlink(), 'Choose a new directory')
    with ZipFile(source) as packet:
        scope, release = restore(packet)
    need(release['release'] == lock['release'], 'Wrong campaign revision')
    if campaign:
        audit(scope, campaign, lock)
    maps = scope.pop("atlases")
    output.mkdir(parents=True, exist_ok=False)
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
    need(manifest['archive'] == lock['archive'], 'Corpus archive drift')
    print(manifest["release"], manifest["archive"])


if __name__ == "__main__":
    import argparse
    from tempfile import TemporaryDirectory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--campaign', type=Path, help='Audit exact approved source decisions')
    a = parser.parse_args()
    need(not a.output.exists() and not a.output.is_symlink(), 'Choose a new output')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage = Path(tmp) / 'result'
        package(a.packet, stage, a.campaign)
        stage.rename(a.output)
