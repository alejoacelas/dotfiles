import contextlib
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_loader, module_from_spec
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from public_web import check_url

spec = spec_from_loader("web", SourceFileLoader("web", str(Path(__file__).with_name("web-research"))))
web = module_from_spec(spec)
spec.loader.exec_module(web)


class WebResearch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        web.STATE = Path(tmp.name)
        web.LOG = web.STATE / "receipts.jsonl"

    def invoke(self, *args):
        with patch("sys.argv", ["web-research", *args]), contextlib.redirect_stdout(io.StringIO()) as out:
            status = web.main()
        return status, [json.loads(line) for line in out.getvalue().splitlines()]

    def test_private_inputs(self):
        for url in ["https://localhost/a", "https://x.internal/", "http://127.0.0.1",
                    "http://[::1]", "https://user@example.org", "https://a.b.ts.net/",
                    "https://example.org/?X-Amz-Signature=x", "https://example.org/#access_token=y",
                    "https://example.org/?api%5Fkey=x", "http://10.1", "http://2130706433"]:
            with self.assertRaises(ValueError, msg=url):
                check_url(url)
        check_url("https://example.org/path?q=public")
        with patch.object(web.parallel_web, "client") as client:
            self.assertEqual(self.invoke("read", "https://example.org", "http://127.0.0.1")[0], 2)
            client.assert_not_called()

    def test_empty_is_not_outage_and_receipts_exclude_queries(self):
        with patch.object(web.parallel_web, "client", return_value=None), patch.object(
                web.parallel_web, "call", side_effect=[{"results": []}, {"results": [{"url": "ok"}]}]) as call:
            status, rows = self.invoke("search", "--provider", "parallel", "query1", "query2", "--json")
        self.assertEqual((status, call.call_count), (1, 2))
        self.assertEqual([r["status"] for r in rows], ["empty", "ok"])
        self.assertNotIn("query", web.LOG.read_text())
        self.assertEqual(web.usage()["estimated_usd"], .002)

    def test_stop_on_rate_limit(self):
        err = urllib.error.HTTPError("https://example.com", 429, "", {"Retry-After": "60"}, None)
        with patch.object(web.exa_web, "run", side_effect=err) as call:
            status, rows = self.invoke("--json", "search", "one", "two")
        self.assertEqual((status, call.call_count), (1, 1))
        self.assertEqual(rows[0]["retry_after"], "60")
        self.assertEqual(rows[0]["unattempted"], 1)
        self.assertEqual(web.usage()["unknown_charges"], 1)

    def test_no_content_is_not_success(self):
        data = {"results": [{"text": ""}], "costDollars": {"total": 0.001}}
        with patch.object(web.exa_web, "run", return_value=("test", data)):
            status, rows = self.invoke("read", "--provider", "exa", "https://example.org/")
        self.assertEqual((status, rows[0]["status"]), (1, "empty"))
        self.assertEqual(web.usage()["reported_usd"], 0.001)

    def test_no_duplicate_spend(self):
        with patch.object(web.exa_web, "run") as run:
            status, _ = self.invoke("search", "same", "same")
        self.assertEqual(status, 2)
        run.assert_not_called()

    def test_estimate(self):
        _, rows = self.invoke("estimate", "--searches", "600", "--reads", "300", "--provider", "parallel")
        self.assertEqual(rows[0]["estimated_usd"], 0.9)
        self.assertFalse(web.LOG.exists())


if __name__ == "__main__":
    unittest.main()
