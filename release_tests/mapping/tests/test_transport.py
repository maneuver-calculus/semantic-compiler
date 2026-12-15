import unittest
from unittest.mock import patch
from mc_corpus import sources


class CurlTransportTests(unittest.TestCase):
    def test_logs_redirects_checks_scope_before_following(self):
        self.assertTrue(hasattr(sources, "_curl_request"), "curl receipt adapter required")
        source = "https://www.splunk.com/report"
        for dest, allowed in [("https://www.splunk.com/article", True), ("https://other.example/a", False)]:
            outcomes = [(301, {"location":dest}, b""), (200, {"content-type":"text/html"}, b"body")]
            receipt = {"redirects":[]}
            with patch.object(sources, "_curl_get", side_effect=outcomes) as get:
                if allowed:
                    self.assertEqual(sources._curl_request(source, receipt), b"body")
                    self.assertEqual(get.call_count, 2)
                    self.assertEqual(receipt["final_url"], dest)
                    self.assertEqual(receipt["http_status"], 200)
                else:
                    with self.assertRaises(ValueError):
                        sources._curl_request(source, receipt)
                    self.assertEqual(get.call_count, 1)
