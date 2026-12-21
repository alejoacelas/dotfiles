"""Run offline with uv run --with imageio-ffmpeg python -m unittest."""
import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collect

VID = "-8RTBTBHmEg"
CUE = {"start_ms": 1000, "duration_ms": 500, "text": "sample"}
TRACK = {"videoId": VID, "language": "en", "segments": [CUE]}


class CollectorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.folder = self.out / VID
        self.folder.mkdir()

    def test_challenge_stops_batch_but_preserves_prior_results(self):
        rows = [{"id": name} for name in ["00000000001", "00000000002", "00000000003"]]
        with patch("sys.argv", ["yt-collect", "--search", "demo", "--out", str(self.out)]), \
                patch("collect.discover", return_value=rows), \
                patch("collect.transcript", side_effect=[{"language": "en"}, ValueError("LOGIN_REQUIRED")]) as get:
            self.assertEqual(collect.main(), 1)
        self.assertEqual(get.call_count, 2)
        index = json.loads((self.out / "index.json").read_text())
        self.assertFalse(index["complete"])
        self.assertEqual(index["items"][0]["captions"]["language"], "en")
        self.assertEqual(index["unattempted"], ["00000000003"])
        self.assertTrue(collect.should_pause({"metadata": "HTTP Error 429: Too Many Requests"}))
        self.assertFalse(collect.should_pause({"captions": "No captions for this video"}))

    def test_timestamp_formats(self):
        self.assertEqual(collect.seconds("1:02:03.045"), 3723.045)
        self.assertEqual(collect.seconds("62:03"), 3723)
        for invalid in ["1:60", "1:60:00", "-1", "45.0152", "NaN"]:
            with self.assertRaises(argparse.ArgumentTypeError):
                collect.seconds(invalid)

    def test_bad_tracks_never_enter_cache(self):
        for changes in ({"videoId": "00000000000"}, {"language": "fr"}, {"segments": []},
                        {"segments": [CUE, dict(CUE, start_ms=42)]},
                        {"segments": [dict(CUE, text="  ")]}):
            with self.subTest(changes=changes), patch("collect.run", return_value=json.dumps(TRACK | changes)):
                with self.assertRaises(ValueError):
                    collect.transcript(self.folder, VID, "en")
                self.assertFalse((self.folder / "captions-en.json").exists())

    def test_cue_only_and_gap(self):
        cue = dict(CUE, text="[Music]", start_ms=32001)
        with patch("collect.run", return_value=json.dumps(TRACK | {"segments": [cue]})):
            track = collect.transcript(self.folder, VID, "en")
        self.assertFalse(track["has_text_outside_cues"])
        self.assertEqual(track["gaps_over_30s"], [[0, 32.001]])

    def test_reuse_and_caption_boundaries(self):
        collect.save(self.folder / "captions-en.json", TRACK)
        collect.save(self.folder / "media.json", {"id": VID, "duration": 2})
        for name in ["video.mp4", "audio.m4a", "frame-000001.jpg", "frame-000001.5.jpg"]:
            (self.folder / name).write_bytes(b"fixture")
        args = ["collect", "--video", VID, VID, "--media", "--out", str(self.out),
                "--frames", "0", "--at", "1", "1.500"]
        with patch("sys.argv", args), patch("collect.run", side_effect=AssertionError("cache miss")), patch("builtins.print"):
            self.assertEqual(collect.main(), 0)
            data = json.loads((self.out / "index.json").read_text())
            self.assertTrue(data["complete"])
            item, = data["items"]
            self.assertTrue(item["video_cached"])
            self.assertTrue(item["captions"]["cached"])
            self.assertEqual(item["frame_captions"], {"1": ["sample"], "1.5": []})
            args.extend(["2"])
            self.assertEqual(collect.main(), 1)
            data = json.loads((self.out / "index.json").read_text())
            self.assertFalse(data["complete"])
            self.assertIn("outside duration", data["items"][0]["errors"]["media"])

    def test_partial_batch_continues(self):
        args = ["collect", "--video", "00000000000", VID, "--out", str(self.out)]
        results = [ValueError("unavailable"), ValueError("no captions"), json.dumps({"id": VID}), json.dumps(TRACK)]
        with patch("sys.argv", args), patch("collect.run", side_effect=results), patch("builtins.print"):
            self.assertEqual(collect.main(), 1)
        data = json.loads((self.out / "index.json").read_text())
        self.assertFalse(data["complete"])
        first, second = data["items"]
        self.assertIn("captions", first["errors"])
        self.assertEqual(second["captions"]["segments"], 1)
