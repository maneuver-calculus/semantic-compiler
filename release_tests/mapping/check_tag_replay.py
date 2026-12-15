"""Check the three independent tagged releases against the historical reviewed atlas."""
from pathlib import Path
import json
from zipfile import ZipFile
from importlib.resources import files
ROOT = Path(__file__).resolve().parent
from mc_atlas.release import verify


def current(root):
    return root/(root/"CURRENT").read_text().strip()


def normalize(group):
    for row in group["procedures"]:
        assert row.pop("technique_name",group["name"])==group["name"]
        status="placed" if row["memberships"] else "unresolved"
        assert row.pop("status",status)==status
        for edge in row["citations"]:
            for warrant in edge["warrants"]:
                # A reference set is unordered. Preserve every other field verbatim.
                warrant["cores"].sort()
    return group


def main():
    original=current(ROOT/"atlas")
    verify(original)
    old=json.loads((original/"atlas.json").read_bytes())
    for group in old["techniques"]:
        t=group["id"]
        folder=files("mc_atlas")/"data"/"examples"/t
        result=current(folder/"releases")
        verify(result)
        data=json.loads((result/"atlas.json").read_bytes())
        fresh,=data["techniques"]
        assert normalize(fresh)==normalize(group), t
        assert all(old["fetches"][key]==receipt for key,receipt in data["fetches"].items())
        with ZipFile(ROOT/"packets"/(t+"-map.zip")) as z:
            assert z.testzip() is None
            assert z.read("review.json")== (folder/"review.json").read_bytes()
            for name in ("map.html","atlas.html","atlas.json","atlas.md","manifest.json"):
                assert z.read(result.name+"/"+name)==(result/name).read_bytes()
        c=group["counts"]
        print(t,result.name,c["procedures"],"procedures",c["memberships"],"tags",c["citation_edges"],"citation edges matched")


if __name__=="__main__":
    main()
