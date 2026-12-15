"""Synthetic transport only. Exercise the public CLI and actual downstream stages."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mc_corpus import sources
from mc_corpus.__main__ import main


def invoke(*args):
    output = StringIO()
    with patch("sys.argv", ["mc_corpus", *map(str, args)]), redirect_stdout(output):
        main()
    return Path(json.loads(output.getvalue())["release"])


class EndToEndTests(unittest.TestCase):
    def test_replay_frozen_release_after_url_index_changes(self):
        def fixture(url, r):
            r.update(http_status=200, content_type="text/html", final_url=url)
            if "digitrust" in url:
                r["final_url"] = "https://www.digitrustgroup.com/"
                return b"<html><h1>Test homepage</h1></html>"
            return (b"<html><article><h1>DeceptiveDevelopment targets freelance developers</h1>"
                    b"<h2>BeaverTail</h2><p>The collected data along with the current timestamp "
                    b"is uploaded.</p></article></html>")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            store = dest / "store"
            with patch.object(sources, "_request", side_effect=fixture):
                first = invoke("run", "--store", store, "--out", dest / "live")
            self.assertEqual(json.loads((first / "manifest.json").read_bytes())["counts"]["claims"], 1)
            for receipt in (store / "receipts").glob("*.json"):
                receipt.write_text("{}")
            with patch.object(sources, "_request", side_effect=AssertionError("network in replay")):
                replay = invoke("run", "--store", store, "--out", dest / "replay", "--replay-from", first)
            for table in ("claims", "mappings", "passages", "dispositions"):
                self.assertEqual((first / (table + ".jsonl")).read_bytes(),
                                 (replay / (table + ".jsonl")).read_bytes())
