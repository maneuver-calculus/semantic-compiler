"""Frozen census regressions plus integrity, evidence lineage and view checks."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from mc_atlas import checks
from mc_atlas.inspect_sources import identity
from mc_atlas.release import verify
from mc_atlas.inventory import TECHNIQUES, title_of
from mc_atlas.render_md import render as markdown
from mc_atlas.render_html import render as html

ROOT = Path(__file__).resolve().parents[1]


class IdentityTests(unittest.TestCase):
    def test_title_and_landing_page_are_checked_separately(self):
        rec = {"final_url": "https://example.org/report"}
        self.assertEqual(identity("An Example Report", ["An Example Report | Blog"], rec)[0], "matched")
        self.assertEqual(identity("An Example Report", ["Company News"], rec)[0], "identity_open")
        self.assertEqual(identity("An Example Report", ["An Example Report"], {"final_url":"https://example.org/"})[0],
                         "wrong_document")
        self.assertEqual(title_of("Researcher. (2021, May). An Example Report. Retrieved June 4, 2021."),
                         "An Example Report")


class ReleasedAtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        current=ROOT/"atlas"/"CURRENT"
        if not current.is_file():
            raise unittest.SkipTest("publish the all-technique atlas before running snapshot regressions")
        cls.path=current.parent/current.read_text().strip()
        cls.data=json.loads((cls.path/"atlas.json").read_bytes())
        cls.groups={g["id"]:g for g in cls.data["techniques"]}

    def test_583_distinct_procedures_and_bidirectional_memberships(self):
        self.assertEqual({t:len(g["procedures"]) for t,g in self.groups.items()},TECHNIQUES)
        self.assertEqual(checks.check(self.data),583)
        for g in self.groups.values():
            self.assertEqual(g["counts"]["memberships"],sum(len(c["procedures"]) for c in g["cores"]))

    def test_reader_rejects_false_reverse_membership(self):
        changed=copy.deepcopy(self.data)
        changed["techniques"][0]["cores"][0]["procedures"].pop()
        with self.assertRaisesRegex(ValueError,"reverse membership"):
            checks.check(changed)

    def test_reader_rejects_a_borrowed_warrant(self):
        changed=copy.deepcopy(self.data)
        m=next(m for p in changed["techniques"][0]["procedures"] for m in p["memberships"] if m["warrants"])
        m["warrants"][0]="unknown witness"
        with self.assertRaisesRegex(ValueError,"membership warrant"):
            checks.check(changed)

    def test_citation_edges_and_duplicate_editions_have_distinct_counts(self):
        edges=[e for g in self.groups.values() for p in g["procedures"] for e in p["citations"]]
        self.assertEqual(len(edges),784)
        self.assertEqual(len({e["id"] for e in edges}),len(edges))
        self.assertEqual(len({e["url"] for e in edges if e["url"]}),598)
        self.assertLess(len({e["edition"] for e in edges if e["edition"]}),len(edges))

    def test_time_intent_remains_distinct_from_a_specific_clock_authority(self):
        rows={p["subject"]:p for p in self.groups["T1124"]["procedures"]}
        for name in ("FIN7","Operation CuckooBees"):
            self.assertFalse(rows[name]["memberships"])
            self.assertTrue(rows[name]["catalog_open"])
        self.assertTrue(rows["TAINTEDSCRIBE"]["memberships"])
        self.assertEqual(rows["TAINTEDSCRIBE"]["evidence"],"catalog only")
        for name in ("FIN7","Operation CuckooBees"):
            self.assertTrue(any(e["alternates"] for e in rows[name]["citations"]))
        self.assertTrue(any(e["warrants"] for e in rows["Net"]["citations"]))

    def test_source_specific_addition_preserves_original_catalog_review(self):
        row=next(p for p in self.groups["T1614.001"]["procedures"] if p["subject"]=="LockBit 3.0")
        self.assertEqual(row["catalog_cores"],[])
        self.assertTrue({"LANG-TEST","LANG-DECISION"}<={m["core"] for m in row["memberships"]})
        self.assertTrue(all(m["warrants"] for m in row["memberships"]))

    def test_every_candidate_bearing_edge_has_a_specific_review(self):
        for group in self.groups.values():
            for procedure in group["procedures"]:
                for edge in procedure["citations"]:
                    if edge["candidate_count"]:
                        self.assertTrue(edge["warrants"] or edge["challenges"] or edge["review_note"],
                                        msg=edge["id"])

    def test_saved_views_reproduce_the_snapshot(self):
        from mc_atlas.presentation import HTML_NOTICE, MD_NOTICE
        old = (self.path/"atlas.html").read_text()
        self.assertEqual(html(self.data), old.replace("</footer>", HTML_NOTICE + "</footer>"))
        self.assertEqual(markdown(self.data), (self.path/"atlas.md").read_text() + MD_NOTICE)
        verify(self.path)
