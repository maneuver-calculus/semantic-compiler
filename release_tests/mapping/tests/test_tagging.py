"""A tiny local bundle exercises a new parent and child without remote requests."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from mc_atlas import inventory, tagging, checks
from mc_atlas.acquire import digest
from mc_atlas.release import verify
from mc_atlas.tagging import save,load

T="T9999"
URL="https://publisher.example/observation"
WHEN="2026-12-10T00:00:00Z"


class TagTest(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)
        self.folder=base/T
        self.args=SimpleNamespace(root=base,bundle=base/"catalog.json",cache=base/"cache",
                                  technique=T,from_atlas=None,stage=None,offline=True,pdftotext=None)
        objects=[]
        for i,code in enumerate([T,T+".001"]):
            objects.append(dict(id=f"attack-pattern--{i}",modified=WHEN,type="attack-pattern",
                                name="Example "+code,external_references=[dict(source_name="mitre-attack",external_id=code)]))
        for i in range(3):
            objects.append(dict(id=f"tool--{i}",modified=WHEN,type="tool",name="Example "+str(i),
                                external_references=[dict(source_name="mitre-attack",external_id=f"S000{i}")]))
            objects.append(dict(id=f"relationship--{i}",modified=WHEN,type="relationship",relationship_type="uses",
                                source_ref=f"tool--{i}",target_ref=f"attack-pattern--{int(i==2)}",
                                description="Example description.",external_references=[] if i else
                                [dict(source_name="Source",url=URL,description="Example Author. (2026). Example observation.")]))
        objects.append(dict(id=inventory.catalog.COLLECTION,type="x-mitre-collection",
                            x_mitre_contents=[dict(object_ref=o["id"],object_modified=WHEN) for o in objects]))
        save(self.args.bundle,{"objects":objects})
        pin=patch.object(inventory.catalog,"BUNDLE_SHA256",digest(self.args.bundle.read_bytes()))
        pin.start()
        self.addCleanup(pin.stop)
        raw=b"<html><title>Example observation</title><p>Example 0 received a published observation about a setting in this case.</p></html>"
        ed=digest(raw)
        tagging.atomic(self.args.cache/"objects"/ed,raw)
        save(self.args.cache/"receipts"/(digest(URL.encode())+".json"),
             dict(url=URL,final_url=URL,request_url=URL,http=200,edition=ed,format="html",media="text/html",
                  status="retrieved",redirects=[],fetched_at=WHEN,reason=""))
        self.stage("init")
        self.rows=load(self.folder/"catalog.json")
        self.review=load(self.folder/"review.json")
        self.review["screen_terms"]=["observation"]
        self.review["maneuvers"]=[dict(id=T+"-"+s,name=s,P="Context",m="Mechanism",Q="Result",
                                      boundary="Include only the scoped observation.",unknowns=["Timing"]) for s in ["read","report"]]
        self.first,self.second=self.review["procedures"]
        self.first.update(status="placed",tags=[dict(id=T+"-read",rationale="Catalog indicates access.",variant="Setting")])
        self.second.update(status="unresolved",open="Authority remains unspecified.")

    def stage(self,name):
        self.args.stage=name
        with redirect_stdout(StringIO()):
            tagging.execute(self.args)

    def save(self):
        save(self.folder/"review.json",self.review)

    def test_scoped_census_and_non_destructive_init(self):
        self.assertEqual(len(self.rows),2)
        self.assertEqual([p["id"] for p in inventory.build(self.args.bundle,[T+".001"])],["relationship--2"])
        with self.assertRaisesRegex(ValueError,"unknown"):
            inventory.build(self.args.bundle,["T9998"])
        with self.assertRaisesRegex(ValueError,"already exists"):
            self.stage("init")
        with self.assertRaisesRegex(ValueError,"pending"):
            self.stage("publish")
        self.assertFalse((self.folder/"releases/CURRENT").exists())

    def test_invalid_decisions(self):
        for field,value in [("tags",self.first["tags"]*2),("tags",[dict(id="T9988-other")]),
                            ("tags",[dict(self.first["tags"][0],catalog=False)]),
                            ("tags",[dict(self.first["tags"][0],warrants=["stolen"])]),
                            ("status","pending"),("id","relationship--absent"),("revision","stale")]:
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                changed=deepcopy(self.review)
                changed["procedures"][0][field]=value
                tagging.validate(changed,self.rows)
        self.second["open"]=" "
        with self.assertRaisesRegex(ValueError,"explain unresolved"):
            tagging.validate(self.review,self.rows)

    def test_fresh_technique_and_replay(self):
        self.review["maneuvers"].pop()
        self.save()
        self.stage("screen")
        with self.assertRaisesRegex(ValueError,"candidate review incomplete"):
            self.stage("publish")
        edge,=load(self.folder/"review-queue.json")
        self.first["notes"]=[dict(kind="note",citation_id=edge["citation_id"],reason="No explicit result.")]
        self.save()
        self.stage("publish")
        previous=(self.folder/"releases/CURRENT").read_text()
        self.first["notes"]=[]
        self.review["maneuvers"].append(dict(self.review["maneuvers"][0],id=T+"-report",name="Report"))
        w=edge["candidates"][0]["w"]
        self.first["claims"]=[dict(w=w,claim="An observation was received.",limit="Scope unknown.",support="partial",elements=["Q"])]
        self.first["tags"].append(dict(id=T+"-report",variant="Published",rationale="An observation is reported.",
                                       catalog=False,warrants=[w]))
        self.save()
        self.stage("preview")
        self.assertEqual((self.folder/"preview.html").read_text().count('class="edge '),1)
        self.stage("publish")
        current=(self.folder/"releases/CURRENT").read_text()
        self.assertNotEqual(previous,current)
        target=self.folder/"releases"/current.strip()
        verify(target,self.args.bundle)
        verify(target.parent/previous.strip(),self.args.bundle)
        data=load(target/"atlas.json")
        g,=data["techniques"]
        self.assertEqual(g["counts"]["memberships"],2)
        self.assertEqual(g["counts"]["unplaced"],1)
        a,b=g["procedures"][0]["memberships"]
        self.assertEqual((a["basis"],b["basis"]),("catalog","report"))
        self.assertEqual(b["rationale"],self.first["tags"][1]["rationale"])
        with ZipFile(self.folder/(T+"-map.zip")) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read(current.strip()+"/map.html"),(target/"map.html").read_bytes())
        self.stage("publish")
        self.assertEqual((self.folder/"releases/CURRENT").read_text(),current)
        b["warrants"]=[]
        with self.assertRaisesRegex(ValueError,"missing tag warrant"):
            checks.check(data)
        self.review["screen_terms"]=["different"]
        self.save()
        with self.assertRaisesRegex(ValueError,"current terms"):
            self.stage("publish")
        self.assertEqual((self.folder/"releases/CURRENT").read_text(),current)
