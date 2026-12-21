"""Offline regression checks. Run python3 -m unittest from this directory."""
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import xread


def response(**fields):
    return io.BytesIO(json.dumps(dict(code=200, **fields)).encode())


USER = dict(id="15", screen_name="owner")
POST = dict(id="316", text="hello", author=USER, retweets=4, views=None)


class TestRead(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        patches = [patch.object(xread, "CACHE", Path(temp.name)),
                   patch.object(xread.time, "sleep"), patch.object(xread, "urlopen")]
        for p in patches:
            self.addCleanup(p.stop)
            self.fetch = p.start()
        self.src = xread.Source()

    def test_cache_and_id_discovery(self):
        self.fetch.side_effect = [response(tweet=POST), response(user=USER)]
        item = self.src.post("316")
        self.assertIsNone(item["views"])
        self.assertEqual(item["reposts"], 4)
        xread.Source().profile("@owner")
        self.assertTrue(self.fetch.call_args.args[0].full_url.endswith("/id:15"))
        with self.assertRaisesRegex(xread.Unavailable, "different handle"):
            self.src.post("https://x.com/other/status/316")
        self.assertEqual(self.fetch.call_count, 2)

    def test_throttle_and_recovery(self):
        self.fetch.side_effect = [HTTPError("url", 429, "", {"Retry-After": "180"}, None),
                                  response(tweet=POST)]
        with patch.object(xread.time, "time", return_value=20000):
            with self.assertRaisesRegex(xread.Unavailable, "429"):
                self.src.post("316")
        with patch.object(xread.time, "time", return_value=20100):
            with self.assertRaisesRegex(xread.Unavailable, "Shared pause"):
                xread.Source(refresh=True).post("316")
        with patch.object(xread.time, "time", return_value=20181):
            self.assertEqual(self.src.post("316")["id"], "316")
        self.assertEqual(self.fetch.call_count, 2)

    def test_timeline_identity(self):
        other = dict(id="23", screen_name="another")
        item = dict(POST, author=other, type="status")
        self.fetch.side_effect = [response(results=[item], cursor={}),
                                  response(results=[dict(item, reposted_by=USER)], cursor={})]
        with self.assertRaisesRegex(xread.Unavailable, "owner"):
            self.src.timeline(USER, 1)
        post = self.src.timeline(USER, 1)["posts"][0]
        self.assertEqual(post["reposted_by"]["id"], USER["id"])
        self.assertEqual(post["author"]["id"], other["id"])

    def test_handle_outage(self):
        self.fetch.side_effect = [HTTPError("url", 404, "", {}, None), response(user=USER)]
        with self.assertRaisesRegex(xread.Unavailable, "inconclusive"):
            self.src.profile("@owner")
        self.assertEqual(self.src.profile("id:15")["screen_name"], "owner")
        self.assertEqual(self.src.profile("@owner")["id"], "15")
        self.assertEqual(self.fetch.call_count, 2)

    def test_degraded_timeline_does_not_hide_working_profiles(self):
        owner = dict(id="28824296", screen_name="lkeshre", followers=500)
        self.fetch.side_effect = [
            response(tweet=dict(POST, id="1359532143915933696", author=owner)),
            response(user=owner), response(user=owner), HTTPError("url", 500, "", {}, None)]
        report = xread.check(self.src)
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["by_handle"], "ok")
        self.assertEqual(report["by_id"], "ok")
        self.assertEqual(report["post"], "ok")
        self.assertIn("500", report["errors"]["timeline"])

    def test_article_without_post_text(self):
        article = {"title": "Forecasts", "content": {"blocks": [{"text": "A"}, {"text": "B"}]}}
        item = xread.compact(dict(POST, text="", article=article))
        self.assertEqual(item["article"]["body"], "A\n\nB")
        with self.assertRaises(xread.Unavailable):
            xread.compact(dict(POST, text="", article={"preview_text": "Preview"}))

    def test_quote_and_parent_keep_their_own_identity(self):
        quote = dict(POST, id="111", author=dict(id="27", screen_name="quoted"), text="Original")
        item = xread.compact(dict(POST, quote=quote, replying_to="prior", replying_to_status="112"))
        self.assertEqual(item["text"], "hello")
        self.assertEqual(item["quote"]["author"]["id"], "27")
        self.assertEqual(item["quote"]["text"], "Original")
        timeline = xread.compact(dict(POST, replying_to=dict(screen_name="prior", status="112")))
        self.assertEqual(item["reply_to"], timeline["reply_to"])
        self.assertEqual(item["reply_to"]["url"], "https://x.com/prior/status/112")
        self.assertIn("quote_error", xread.compact(dict(POST, quote={"id": "111"})))

    def test_shared_media_links_verify_the_owner(self):
        self.fetch.return_value = response(tweet=POST)
        self.assertEqual(self.src.post("https://mobile.twitter.com/owner/status/316/photo/1?s=20")["id"], "316")
        self.assertEqual(self.src.post("https://x.com/i/web/status/316")["id"], "316")
        with self.assertRaisesRegex(xread.Unavailable, "different handle"):
            self.src.post("https://x.com/another/status/316/video/1")
        self.assertEqual(self.fetch.call_count, 1)

    def test_outage_on_page_two_preserves_page_one_and_live_post_lookups(self):
        self.fetch.side_effect = [
            response(results=[dict(POST, type="status")], cursor={"bottom": "page2"}),
            HTTPError("url", 500, "", {}, None),
            response(tweet=POST)]
        partial = self.src.timeline(USER, 3)
        self.assertEqual(partial["status"], "partial")
        self.assertEqual(partial["failed_page"], 2)
        self.assertEqual([p["id"] for p in partial["posts"]], ["316"])
        self.assertEqual(xread.Source().post("316")["text"], "hello")
        with self.assertRaisesRegex(xread.Unavailable, "timeline pause"):
            xread.Source(refresh=True).timeline(USER, 1)
        self.assertEqual(self.fetch.call_count, 3)

    @patch("xread.sys.platform", "darwin")
    @patch("xread.shutil.which", return_value="/mock/grok")
    @patch("xread.subprocess.run")
    @patch("xread.tracker")
    def test_grok_gate(self, tracker, run, which):
        usage = dict(down=False, paused_until=0, week_end=456, weekly_dollars=100, spent_week=75,
                     cost={"timeline": .59, "xsearch": .85}, today={}, allow_today={},
                     public_today=0, public_out_until=0, message=None)
        tracker.return_value = usage
        with self.assertRaisesRegex(xread.Unavailable, "Weekly"):
            xread.grok("likes", None, False)
        usage.update(spent_week=0, public_today=651)
        with self.assertRaisesRegex(xread.Unavailable, "Public read"):
            xread.grok("search", "example", False)
        usage.update(down=True, message="paused")
        with self.assertRaisesRegex(xread.Unavailable, "paused"):
            xread.grok("bookmarks", None, True)
        run.assert_not_called()
        usage.update(down=False)
        run.return_value.returncode = 0
        run.return_value.stdout = '[{"text":"private"}]'
        result = xread.grok("likes", None, True)
        self.assertEqual(result["posts"][0]["text"], "private")
        self.assertNotIn("private", str(tracker.call_args_list))
        self.assertEqual(tracker.call_args_list[-2].args, ("/take",))
        self.assertEqual(tracker.call_args_list[-1].args, ("/answered",))
        run.return_value.returncode = 1
        run.return_value.stderr = "private"
        result = xread.grok("likes", None, True)
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("private", str(result))
        self.assertEqual(tracker.call_args_list[-1].args, ("/take",))
