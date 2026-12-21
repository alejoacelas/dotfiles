#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["imageio-ffmpeg==0.8.2", "yt-dlp[default]==2026.12.12"]
# ///
"""Collect public YouTube evidence with yt-dlp and youtube-pp-cli.

./collect.py --search 'NASA Goddard how moon works explained NASA Science' --limit 8 \
  --channel 'NASA Goddard' --min-views 100000 --out /tmp/moon
./collect.py --video lNi5UFpales --media --at 00:17 01:09 --out /tmp/moon
./collect.py --feed https://www.youtube.com/@PostHog/videos --limit 30 --list-only --out /tmp/channel

Limit applies before filters. Use a dedicated output directory. Successful captions
and media there are reused by ID. Supply --frames 0 --at 1:02.500 for a precise
follow-up. frame_captions lists each visible cue at the requested times.
The latest batch replaces index.json. A partial
batch exits 1, an empty selection exits 2. Only save media you may download.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from imageio_ffmpeg import get_ffmpeg_exe

YTDLP = ["yt-dlp", "--ignore-config", "--no-cache-dir", "--no-update",
         "--no-progress", "--retries", "2", "--fragment-retries", "2",
         "--abort-on-unavailable-fragments"]
FIELDS = ("id", "title", "channel", "channel_id", "duration", "view_count", "upload_date")
VIDEO_ID = re.compile(r"[a-zA-Z0-9_-]{11}")


def youtube_url(value):
    u = urlparse(value)
    if u.scheme != "https" or u.hostname not in {"youtube.com", "www.youtube.com",
                                                  "m.youtube.com", "youtu.be"}:
        raise argparse.ArgumentTypeError("Expected an https YouTube URL")
    return value


def video_id(value):
    if VIDEO_ID.fullmatch(value):
        return value
    u = urlparse(youtube_url(value))
    vid = parse_qs(u.query).get("v", [""])[0] if u.path == "/watch" else u.path.split("/")[-1]
    if not VIDEO_ID.fullmatch(vid):
        raise argparse.ArgumentTypeError("Expected a video ID or watch URL")
    return vid


def seconds(value):
    if not re.fullmatch(r"(?:[0-9]+:){0,2}[0-9]+(?:\.[0-9]{1,3})?", value):
        raise argparse.ArgumentTypeError("Use seconds, MM:SS or HH:MM:SS, optionally with milliseconds")
    clock, _, fraction = value.partition(".")
    parts = [int(part) for part in clock.split(":")]
    if any(part >= 60 for part in parts[1:]):
        raise argparse.ArgumentTypeError("Minute and second fields after a colon must be below 60")
    total = sum(n * 60**i for i, n in enumerate(reversed(parts)))
    return total + int(fraction.ljust(3, "0")) / 1000 if fraction else total


def stamp(t):
    return f"{t:.3f}".rstrip("0").rstrip(".")


def run(cmd, timeout=90):
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        err = result.stderr.strip() or result.stdout.strip()
        raise ValueError(re.sub(r"https?://\S+", "[URL]", err)[-600:] or "command failed")
    return result.stdout


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def discover(args):
    if args.video:
        return [{"id": v} for v in args.video]
    query = args.feed or f"ytsearch{args.limit}:{args.search}"
    data = json.loads(run(YTDLP + ["--flat-playlist", "-J", "--playlist-end", str(args.limit), query]))
    rows = data.get("entries", [data])
    if not rows or any(not r or not VIDEO_ID.fullmatch(r.get("id", "")) for r in rows):
        raise ValueError("Search or feed returned empty or invalid results")
    # A playlist can contain other channels' uploads. Inherit author metadata
    # only on a channel's own videos tab.
    if args.feed and re.fullmatch(r"/(?:@[^/]+|channel/[^/]+|c/[^/]+)/videos/?", urlparse(args.feed).path):
        for row in rows:
            for key in ("channel", "channel_id"):
                row[key] = row.get(key) or data.get(key)
    return [{k: r.get(k) for k in FIELDS} for r in rows]


def transcript(folder, vid, lang):
    path = folder / f"captions-{lang}.json"
    cached = path.exists()
    if not cached:
        data = json.loads(run(["youtube-pp-cli", "youtube", "videos-transcript", f"https://www.youtube.com/watch?v={vid}",
                               "--no-learn", "--no-cache", "--format", "json", "--lang", lang]))
    else:
        data = json.loads(path.read_text())
    if not isinstance(data, dict) or data.get("videoId") != vid:
        raise ValueError("Transcript belongs to a different video or has no video ID")
    language = data.get("language")
    if not isinstance(language, str) or language.casefold() != lang.casefold():
        raise ValueError(f"Expected captions in {lang}, received {language}")
    if not isinstance(data.get("segments"), list) or not data["segments"]:
        raise ValueError("No captions for this video")
    segments = data["segments"]
    end = 0
    gaps = []
    lines = []
    previous = 0
    for seg in segments:
        if not isinstance(seg, dict) or not isinstance(seg.get("text"), str):
            raise ValueError("Invalid caption text")
        start = seg.get("start_ms")
        if (type(start) is not int or start < previous or type(seg.get("duration_ms")) is not int
                or seg["duration_ms"] < 0):
            raise ValueError("Invalid or out-of-order caption timestamps")
        previous = start
        if start - end > 30000:
            gaps.append([end / 1000, start / 1000])
        end = max(end, start + seg["duration_ms"])
        lines.append(f"[{start / 1000:.3f}] {seg['text']}")
    if not any(s["text"].strip() for s in segments):
        raise ValueError("Empty captions")
    if not path.exists():
        save(path, data)
    path.with_suffix(".txt").write_text("\n".join(lines) + "\n")
    spoken = any(re.search(r"\w", re.sub(r"\[[^]]*\]|\([^)]*\)", "", s["text"]))
                 for s in segments)
    return {"cached": cached, "has_text_outside_cues": spoken, "language": data["language"], "kind": data.get("kind"), "segments": len(lines),
            "last_end_s": end / 1000, "gaps_over_30s": gaps, "path": path.name}


def media(folder, item, args, ffmpeg):
    video = folder / "video.mp4"
    audio = folder / "audio.m4a"
    meta = folder / "media.json"
    item["video_cached"] = video.exists() and meta.exists()
    if not item["video_cached"]:
        info = json.loads(run(YTDLP + ["--ffmpeg-location", str(ffmpeg.parent), "--no-playlist",
            "--match-filter", "!is_live", "-f", "bv*[height<=720]+ba/b[height<=720]",
            "--merge-output-format", "mp4", "--remux-video", "mp4",
            "--print", "after_move:%(.{" + ",".join(FIELDS) + "})j",
            "-o", str(folder / "video.%(ext)s"), item["url"]], timeout=1200))
        if info["id"] != item["id"] or not video.is_file():
            raise ValueError("Download did not produce the requested video")
        save(meta, info)
    info = json.loads(meta.read_text())
    if info.get("id") != item["id"]:
        raise ValueError("Wrong cached video")
    item.update(info)
    ff = [str(ffmpeg), "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror", "-y"]
    if not video.stat().st_size:
        raise ValueError("Empty cached video")
    if not audio.exists() or not audio.stat().st_size:
        tmp = folder / "render.m4a"
        run(ff + ["-i", str(video), "-map", "0:a:0", "-c:a", "aac", "-b:a", "128k", str(tmp)], 1200)
        tmp.replace(audio)
    duration = item["duration"]
    times = {int((n + 0.5) * duration / args.frames) for n in range(args.frames)}
    times.update(args.at)
    item["frames"] = {}
    cues = []
    if item.get("captions"):
        cues = json.loads((folder / item["captions"]["path"]).read_text())["segments"]
        item["frame_captions"] = {}
    for t in sorted(times):
        if t >= duration:
            raise ValueError(f"Requested {t}s outside duration {duration}s")
        key = stamp(t)
        suffix = f"{int(t):06d}" + key[len(str(int(t))):]
        path = folder / f"frame-{suffix}.jpg"
        if not path.exists() or not path.stat().st_size:
            with tempfile.TemporaryDirectory(dir=folder) as scratch:
                tmp = Path(scratch) / "frame.jpg"
                run(ff + ["-ss", key, "-i", str(video), "-frames:v", "1", "-q:v", "2", str(tmp)])
                if not tmp.is_file() or not tmp.stat().st_size:
                    raise ValueError(f"No frame at {t}s")
                tmp.replace(path)
        item["frames"][key] = path.name
        if cues:
            ms = round(t * 1000)
            item["frame_captions"][key] = [seg["text"] for seg in cues
                                            if seg["start_ms"] <= ms < seg["start_ms"] + seg["duration_ms"]]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--search")
    source.add_argument("--feed", type=youtube_url, help="channel videos tab or playlist URL")
    source.add_argument("--video", nargs="+", type=video_id)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--channel", help="exact channel name, case insensitive")
    p.add_argument("--min-views", type=int)
    p.add_argument("--min-seconds", type=int)
    p.add_argument("--max-seconds", type=int)
    p.add_argument("--lang", default="en")
    p.add_argument("--list-only", action="store_true", help="just discover and filter")
    p.add_argument("--media", action="store_true", help="also save MP4, M4A and JPEGs")
    p.add_argument("--frames", type=int, default=8, help="evenly spaced samples with --media")
    p.add_argument("--at", nargs="+", type=seconds, default=[], help="extra frame times, e.g. 73 2:30")
    # argparse would consume IDs such as -8RTBTBHmEg as short flags.
    argv = sys.argv[1:]
    if "--video" in argv:
        for n in range(argv.index("--video") + 1, len(argv)):
            if argv[n].startswith("--"):
                break
            if argv[n].startswith("-") and VIDEO_ID.fullmatch(argv[n]):
                argv[n] = "https://youtu.be/" + argv[n]
    a = p.parse_args(argv)
    if a.limit < 1 or a.frames < 0 or not re.fullmatch(r"[a-zA-Z0-9-]+", a.lang):
        p.error("Invalid limit, frame count or language")
    if (a.list_only and a.media) or (a.at and not a.media):
        p.error("--at requires --media, which cannot be used with --list-only")
    if a.video and any(x is not None for x in (a.channel, a.min_views, a.min_seconds, a.max_seconds)):
        p.error("Filters apply to --search and --feed")
    a.out.mkdir(parents=True, exist_ok=True)
    index = {"started_at": dt.datetime.now(dt.UTC).isoformat(), "items": [], "excluded": [],
             "query": a.search or a.feed or a.video, "complete": False}
    errors = (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired)
    try:
        rows = discover(a)
    except errors as e:
        index["error"] = str(e)
        save(a.out / "index.json", index)
        print(e, file=sys.stderr)
        return 1
    failed = False
    with tempfile.TemporaryDirectory() as tmp:
        ffmpeg = Path(tmp) / "ffmpeg"
        if a.media:
            ffmpeg.symlink_to(get_ffmpeg_exe())
        for vid, r in {r["id"]: r for r in rows}.items():
            if ((a.channel and (r.get("channel") or "").casefold() != a.channel.casefold())
                    or (a.min_views is not None and (r.get("view_count") or 0) < a.min_views)
                    or (a.min_seconds is not None and (r.get("duration") or 0) < a.min_seconds)
                    or (a.max_seconds is not None and (not r.get("duration") or r["duration"] > a.max_seconds))):
                index["excluded"].append(r)
                continue
            r.update(url=f"https://www.youtube.com/watch?v={vid}", errors={})
            folder = a.out / vid
            folder.mkdir(exist_ok=True)
            if a.video and not a.media:
                try:
                    raw = json.loads(run(YTDLP + ["--no-playlist", "-J", r["url"]]))
                    if raw.get("id") != vid:
                        raise ValueError("Wrong video metadata")
                    r.update({k: raw.get(k) for k in FIELDS})
                except errors as e:
                    r["errors"]["metadata"] = str(e)
            if not a.list_only:
                try:
                    r["captions"] = transcript(folder, vid, a.lang)
                except errors as e:
                    r["errors"]["captions"] = str(e)
            if a.media:
                try:
                    media(folder, r, a, ffmpeg)
                except errors as e:
                    r["errors"]["media"] = str(e)
            if r.get("captions") and r.get("duration"):
                r["captions"]["uncaptioned_tail_s"] = round(max(0, r["duration"] - r["captions"]["last_end_s"]), 3)
            failed |= bool(r["errors"])
            index["items"].append(r)
            save(a.out / "index.json", index)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    if not index["items"]:
        save(a.out / "index.json", index)
        print("No matching videos", file=sys.stderr)
        return 2
    index["complete"] = not failed
    save(a.out / "index.json", index)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
