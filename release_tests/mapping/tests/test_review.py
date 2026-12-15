"""Compare published cases without depending on the workspace's live releases."""

from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest

from mc_corpus.publish import save
from mc_corpus.review import render_review


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.links = []

    def handle_data(self, data):
        self.text.append(data)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs)["href"])


def fixture(root, technique):
    rows = [{"type": "attack-pattern", "name": "Test technique", "id": "tech"}]
    cites, receipts, maps = [], [], []
    # Same subject, separate citation edges, stored in an order different from packet order.
    for cid, receipt_status in (("missing", "unresolved"), ("found", "accepted")):
        pid = f"{technique}-{cid}"
        rows.append({"type": "relationship", "id": pid})
        cites.append({"id": cid, "procedure_id": pid, "subject": "Test subject", "url": None,
                      "procedure_revision": "2026-12-01", "title": None, "citation_key": cid,
                      "catalog_attribution": "ATT&CK attributes this example."})
        receipts.append({"citation_id": cid, "status": receipt_status, "reason": f"{cid} report",
                         "retrieved_at": "2026-12-02T00:00:00Z"})
        if cid == "found":
            maps.append({"citation_id": cid, "scope": "procedure_example_only", "support": "partial",
                         "id": "assertion-example", "uncertainties": ["Conditions unknown."],
                         "elements": {key: {"support": "partial", "statement": f"Published {key} judgment.",
                                            "claim_id": "supported-claim"} for key in ("P", "m", "Q")}})
    source = {"citation_id": "found", "statement": "A validated proposition.", "quote": "source words",
              "modality": "reported_capability", "id": "supported-claim", "block_id": "block-example",
              "start": 1, "end": 13, "edition": "abcd"}
    # A selected procedure has no citation edge at all.
    rows.extend([{"type": "malware", "id": "software", "name": "Uncited software"},
                 {"type": "relationship", "id": "without-bibliography", "source_ref": "software", "revision": "r"}])
    tables = {"catalog": rows, "citations": cites, "retrievals": receipts, "claims": [source], "mappings": maps,
              "passages": [{"id": "block-example", "headings": ["Relevant section"], "locator": "/body/p[7]"}]}
    scope = {"technique": technique, "selection_basis": "Synthetic verification data", "selected_procedures": 3,
             "eligible_procedures": 5, "selected_distinct_urls": 1, "distinct_technique_and_procedure_urls": 4,
             "release": "20.1"}
    docs = {"profile.json": json.dumps({"id": "test-profile", "scope": "Selected examples only."}),
            "packet.html": '<section id="s1">found</section><section id="s2">missing</section>'}
    return save(root, tables, {"scope": scope, "acquisition_mode": "replay"}, docs)


class ReviewTests(unittest.TestCase):
    def test_each_procedure_links_to_its_own_packet_section(self):
        with tempfile.TemporaryDirectory() as temp:
            first = fixture(Path(temp), "T1124")
            second = fixture(Path(temp), "T1082")
            md, page = render_review([first, second], releases_prefix="../../releases")
            parsed = Visible()
            parsed.feed(page)
            for path, technique in ((first, "T1124"), (second, "T1082")):
                for n, cid in ((1, "found"), (2, "missing")):
                    href = f"../../releases/{path.name}/packet.html#s{n}"
                    start = md.index(f"{technique}-{cid} @")
                    self.assertIn(href, md[start:md.index("\n###", start)])
                    self.assertIn(href, parsed.links)
                    fragment = page.split(f"{technique}-{cid} @", 1)[1].split("</article>", 1)[0]
                    self.assertIn(href, fragment)

    def test_overview_compares_findings_effects_and_open_conditions(self):
        with tempfile.TemporaryDirectory() as temp:
            md, page = render_review([fixture(Path(temp), "T1124")])
            overview_md = md.split("## T1124", 1)[0]
            self.assertIn("| Technique and example | Source finding | MC consequence (Q) | One unknown |", overview_md)
            overview_html = Visible()
            overview_html.feed(page.split('<section id="T1124">', 1)[0])
            for artifact in (overview_md, " ".join(overview_html.text)):
                for value in ("A validated proposition.", "Published Q judgment.", "Conditions unknown.",
                              "Unresolved source · missing report.", "Uncited software", "No citation attached."):
                    self.assertIn(value, artifact)

    def test_modalities_missing_evidence_and_warrants_survive_both_exports(self):
        with tempfile.TemporaryDirectory() as temp:
            md, page = render_review([fixture(Path(temp), "T1124")])
            parsed = Visible()
            parsed.feed(page)
            for artifact in (md, " ".join(parsed.text)):
                for needle in ("reported capability", "Title unresolved", "Unresolved · missing report",
                               "No primary-source proposition", "No mapping assertion",
                               "Uncited software", "no attached citation", "Conditions unknown.",
                               "A validated proposition.", "/body/p[7]", "normalized characters [1, 13)",
                               "supported-claim", "abcd", "Selected examples only.", "2026-12-02"):
                    self.assertIn(needle, artifact)
                for key in ("P", "m", "Q"):
                    self.assertIn(f"Published {key} judgment.", artifact)


if __name__ == "__main__":
    unittest.main()
