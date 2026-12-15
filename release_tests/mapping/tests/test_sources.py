"""Offline source recovery checks using authored HTML and a simulated HTTP boundary."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

from mc_corpus import sources


URL = "https://www.welivesecurity.com/en/research/report-about-tools/"
DEST = "https://www.eset.com/blog/en/research/report-about-tools/"
CITATION = {"url": URL, "title": "A report about tools.", "id": "C1", "subject": "A"}
HTML = b"""<!doctype html><html><head><title>A report about tools | Research</title></head>
<body><nav><p>Menu</p></nav><main><article><header><h1>A report about tools</h1></header>
<h2>Tool A</h2><p>The tool sends <em>formatted</em> records.</p>
<h3>Context</h3><ul><li><p>One entry</p></li></ul>
<table><caption>Events</caption><tr><th>Type</th><th>Stage</th></tr>
<tr><td>Login</td><td><p>Observed</p></td></tr></table>
<h2>Tool B</h2><p>Different subject.</p></article></main>
<footer><p>Unrelated footer</p></footer></body></html>"""


class SourceRecovery(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Path(self.temp.name)

    def live(self, body=HTML, dest=DEST, content_type="text/html", citation=CITATION):
        def get(url, receipt):
            receipt.update(final_url=dest, redirects=[{"from": url, "to": dest, "status": 301}],
                           http_status=200, content_type=content_type)
            return body
        with patch.object(sources, "_request", side_effect=get):
            return sources.recover(citation, self.store, replay=False)

    def test_edition_article_scope_and_stable_locators(self):
        receipt, blocks = self.live()
        self.assertEqual(receipt["status"], "accepted", receipt)
        expected = hashlib.sha256(HTML).hexdigest()
        self.assertEqual(receipt["edition"], expected)
        self.assertEqual(receipt["final_url"], DEST)
        self.assertEqual((self.store / "objects" / expected).read_bytes(), HTML)
        self.assertEqual([b["text"] for b in blocks], [
            "A report about tools", "Tool A", "The tool sends formatted records.", "Context",
            "One entry", "Events", "Type | Stage", "Login | Observed", "Tool B", "Different subject."])
        self.assertEqual(blocks[2]["headings"], ["A report about tools", "Tool A"])
        self.assertEqual(blocks[7]["headings"], ["A report about tools", "Tool A", "Context"])
        self.assertEqual(blocks[-1]["headings"], ["A report about tools", "Tool B"])
        self.assertEqual(blocks[2]["locator"], "/html[1]/body[1]/main[1]/article[1]/p[1]")
        self.assertEqual(len(set(b["id"] for b in blocks)), len(blocks))
        with patch.object(sources, "_request", side_effect=AssertionError("offline replay attempted a fetch")):
            replay, replay_blocks = sources.recover(CITATION, self.store, replay=True)
        self.assertEqual(replay["retrieved_at"], receipt["retrieved_at"])
        self.assertEqual(replay["edition"], expected)
        self.assertEqual(replay_blocks, blocks)

    def test_citation_with_different_expected_identity_is_checked_on_replay(self):
        self.live()
        receipt, blocks = sources.recover({**CITATION, "title":"Totally different report"},
                                         self.store, replay=True)
        self.assertEqual((receipt["status"], blocks), ("unresolved", []))
        self.assertIn("title", receipt["reason"])

    def test_bad_editions_stay_out_of_claim_input(self):
        for name, body, dest, content_type in [
            ("homepage", HTML, "https://www.eset.com/", "text/html"),
            ("wrong-title", HTML.replace(b"A report about tools", b"A different report"), DEST, "text/html"),
            ("unsupported", b"%PDF report", DEST, "application/pdf"),
            ("content spoof", b"%PDF report", DEST, "text/html"),
        ]:
            with self.subTest(case=name):
                receipt, blocks = self.live(body, dest, content_type)
                self.assertEqual((receipt["status"], blocks), ("unresolved", []))
                self.assertTrue(receipt["reason"])
                self.assertTrue(receipt["edition"])

    def test_broken_cache_never_produces_passages(self):
        missing, _ = sources.recover(CITATION, self.store, replay=True)
        self.assertEqual(missing["status"], "unresolved")
        receipt, _ = self.live()
        (self.store / "objects" / receipt["edition"]).write_bytes(b"corruption")
        rejected, blocks = sources.recover(CITATION, self.store, replay=True)
        self.assertEqual((rejected["status"], blocks), ("unresolved", []))
        self.assertIn("digest", rejected["reason"])

    def test_redirect_policy_checked_before_connection(self):
        handler = sources._Redirects(URL, [])
        allowed = handler.redirect_request(Request(URL), None, 301, "moved", {}, DEST)
        self.assertEqual(allowed.full_url, DEST)
        for target in ["https://other.example/a", "https://www.digitrustgroup.com/a",
                       "https://www.eset.com:123/a", "https://attacker@www.eset.com/a",
                       "http://www.eset.com/a"]:
            with self.subTest(target=target), self.assertRaises(ValueError):
                handler.redirect_request(Request(URL), None, 301, "moved", {}, target)

    def test_external_citation_is_rejected_before_fetch(self):
        with patch.object(sources, "_request", side_effect=AssertionError("network")):
            receipt, blocks = sources.recover({**CITATION, "url":"https://other.example/a"},
                                               self.store, replay=False)
        self.assertEqual((receipt["status"], blocks), ("unresolved", []))

    def test_failed_acquisition_is_replayable(self):
        with patch.object(sources, "_request", side_effect=OSError("test transport down")):
            live, _ = sources.recover(CITATION, self.store, replay=False)
        with patch.object(sources, "_request", side_effect=AssertionError("network")):
            replay, blocks = sources.recover(CITATION, self.store, replay=True)
        self.assertEqual(replay["status"], "unresolved")
        self.assertEqual(live["reason"], replay["reason"])
        self.assertIn("transport down", replay["reason"])
        self.assertEqual(blocks, [])


if __name__ == "__main__":
    unittest.main()
