#!/usr/bin/env python3
"""Read X as JSON. Public post, profile and timeline use FxTwitter without X credits.
Only grok-* actions use the connected Grok Bot account on alejo-m4.

  xread doctor                    Live public probes (alias: check). Partial = exit 1.
  xread post https://x.com/lkeshre/status/1359532143915933696
  xread profile id:28824296       Or @handle or public post URL
  xread timeline @lkeshre --pages 2
  xread usage                     Tracker status and estimated costs, no Bot request
  xread grok-bookmarks            Also grok-likes, grok-timeline and grok-list ID
  xread grok-thread URL           Also grok-search 'from:HANDLE TOPIC'

Discover public posts with web search for site:x.com/HANDLE/status TOPIC first.
Profiles accept a known post URL or user ID when handle resolution fails.
Article text can be in .post.article.body. Quotes and reposts have separate authors.
Public requests share a local cache (1 hour), 1 request/s and cooldowns.
A failed timeline page preserves earlier results. Check status even on exit 1.

Grok requests up to 10 posts per call. Each reserves estimated usage before sending.
Background work leaves 25% weekly and at least 25% daily public capacity.
The tracker can impose stricter limits. Never retry an uncertain send.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://api.fxtwitter.com"
HANDLE = r"[a-zA-Z0-9_]{1,15}"
POST = (rf"https://(?:(?:www|mobile)\.)?(?:twitter|x)\.com/({HANDLE}|i/web)/status/"
        r"([0-9]+)(?:/(?:photo|video)/[1-9][0-9]*)?/?(?:[?#].*)?")
CACHE = Path(os.environ.get("XREAD_CACHE", Path.home() / ".cache/xread"))
TTL = 3600


class Unavailable(Exception):
    pass


def load(path):
    return json.loads(path.read_text()) if path.exists() else {}


def save(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False))
    temp.replace(path)


class Source:
    def __init__(self, refresh=False):
        CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.refresh = refresh
        self.requests = []

    def lock(self):
        fp = (CACHE / "lock").open("a")
        fcntl.flock(fp, fcntl.LOCK_EX)
        return fp

    def fetch(self, path, validate):
        url = BASE + path
        dest = CACHE / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        gate = CACHE / "gate.json"
        operation = ("post" if path.startswith("/status/") else
                     "timeline" if "/statuses?" in path else
                     "by_id" if "/id:" in path else "by_handle")
        with self.lock():
            entry = load(dest)
            ttl = 60 if "error" in entry else TTL
            cached = not self.refresh and time.time() - entry.get("at", 0) < ttl
            meta = {"url": url, "cache_hit": cached}
            self.requests.append(meta)
            if not cached:
                now = time.time()
                state = load(gate)
                if state.get("pause_until", 0) > now:
                    raise Unavailable(f"Shared pause until Unix time {state['pause_until']}")
                pauses = state.get("pauses", {})
                if pauses.get(operation, 0) > now:
                    raise Unavailable(f"Shared {operation} pause until Unix time {pauses[operation]}")
                time.sleep(max(0, min(1, state.get("last", 0) + 1 - now)))
                stamp = int(time.time())
                state.update(last=time.time(), pauses=pauses)
                save(gate, state)
                meta["fetched_at_unix"] = stamp
                try:
                    with urlopen(Request(url, headers={"User-Agent": "xread/1.0"}), timeout=12) as resp:
                        raw = json.load(resp)
                except HTTPError as e:
                    meta["http"] = e.code
                    if e.code == 429 or e.code >= 500:
                        delay = e.headers.get("Retry-After", "")
                        seconds = int(delay) if delay.isdecimal() else 60
                        until = int(time.time()) + max(60, seconds)
                        if e.code == 429:
                            state["pause_until"] = until
                        else:
                            pauses[operation] = until
                        save(gate, state)
                    if e.code == 404:
                        save(dest, {"at": stamp, "error": "HTTP 404"})
                    raise Unavailable(f"HTTP {e.code} from FxTwitter") from e
                except (OSError, ValueError) as e:
                    pauses[operation] = int(time.time()) + 60
                    save(gate, state)
                    raise Unavailable(str(e)) from e
                entry = {"at": stamp, "raw": raw, "url": url}
            meta["fetched_at_unix"] = entry["at"]
            if "error" in entry:
                raise Unavailable(entry["error"] + " from FxTwitter (cached)")
            raw = entry["raw"]
            if raw.get("code") != 200:
                raise Unavailable("FxTwitter returned an unsuccessful response")
            record = validate(raw)
            if not cached:
                save(dest, entry)
            return record

    def remember(self, users):
        with self.lock():
            path = CACHE / "handles.json"
            aliases = load(path)
            for user in users:
                name, uid = user.get("screen_name", ""), user.get("id", "")
                if re.fullmatch(HANDLE, name) and re.fullmatch("[0-9]+", uid):
                    aliases[name.lower()] = uid
            save(path, aliases)

    def post(self, target):
        match = re.fullmatch(POST, target)
        if not match and not re.fullmatch("[0-9]+", target):
            raise ValueError("Use a public post URL or post ID")
        pid = match[2] if match else target

        def validate(raw):
            tweet = raw["tweet"]
            if tweet["id"] != pid:
                raise Unavailable("Wrong post ID")
            if match and match[1].lower() not in ("i", "i/web") and match[1].lower() != tweet["author"]["screen_name"].lower():
                raise Unavailable("Post belongs to a different handle")
            return compact(tweet)

        item = self.fetch("/status/" + pid, validate)
        self.remember([item["author"], *item["mentions"]])
        return item

    def profile(self, target, direct=False):
        name = None
        if re.fullmatch(POST, target):
            uid = self.post(target)["author"]["id"]
        elif re.fullmatch("id:[0-9]+", target):
            uid = target[3:]
        else:
            name = target.removeprefix("@").lower()
            if not re.fullmatch(HANDLE, name):
                raise ValueError("Use @handle, id:NUMERIC_USER_ID or a post URL")
            uid = None if direct else load(CACHE / "handles.json").get(name)

        def validate(raw):
            user = person(raw["user"])
            if uid and uid != user["id"] or name and name != user["screen_name"].lower():
                raise Unavailable("Profile identity mismatch. Check for renamed accounts.")
            return user

        path = "/2/profile/" + ("id:" + uid if uid else name)
        try:
            user = self.fetch(path, validate)
        except Unavailable as e:
            if not uid:
                raise Unavailable(f"{e}. Handle lookup inconclusive. Supply a post URL or id:NUMERIC_USER_ID.") from e
            raise
        self.remember([user])
        return user

    def timeline(self, user, pages):
        items, seen, cursors = [], set(), set()
        uid = user["id"]

        def validate(raw):
            rows = []
            for t in raw["results"]:
                if t.get("type") != "status":
                    raise Unavailable("Unexpected timeline entry")
                row = compact(t)
                if (row["reposted_by"] or row["author"])["id"] != uid:
                    raise Unavailable("Wrong timeline owner")
                rows.append(row)
            if not rows:
                raise Unavailable("Empty timeline. Coverage unknown.")
            return rows, raw["cursor"].get("bottom")

        cursor = None
        for index in range(pages):
            params = {"count": 20}
            if cursor:
                params["cursor"] = cursor
            try:
                rows, cursor = self.fetch(f"/2/profile/id:{uid}/statuses?" + urlencode(params), validate)
            except (Unavailable, KeyError, ValueError, TypeError, AttributeError) as e:
                if not items:
                    raise
                return {"profile": user, "posts": items, "coverage": "sample",
                        "status": "partial", "failed_page": index + 1,
                        "has_next_cursor": None, "reason": str(e)}
            self.remember([u for row in rows for u in [row["author"], *row["mentions"]]])
            for row in rows:
                if row["id"] not in seen:
                    items.append(row)
                    seen.add(row["id"])
            if not cursor:
                break
            if cursor in cursors:
                return {"profile": user, "posts": items, "coverage": "sample",
                        "status": "partial", "failed_page": index + 1,
                        "has_next_cursor": None, "reason": "Repeated timeline cursor"}
            cursors.add(cursor)
        return {"profile": user, "posts": items, "has_next_cursor": bool(cursor), "coverage": "sample"}


def person(u):
    if not re.fullmatch("[0-9]+", u["id"]) or not re.fullmatch(HANDLE, u["screen_name"]):
        raise Unavailable("Missing or malformed user identity")
    return {k: u.get(k) for k in ("id", "screen_name", "name", "url", "followers", "following", "description")}


def compact(t):
    article = t.get("article") or {}
    blocks = (article.get("content") or {}).get("blocks") or []
    body = "\n\n".join(b["text"] for b in blocks if b.get("text"))
    if not re.fullmatch("[0-9]+", t["id"]) or not (t.get("text") or t.get("media") or body):
        raise Unavailable("Missing post ID or content")
    row = {k: t.get(k) for k in ("id", "url", "text", "created_at", "likes", "replies", "quotes", "views", "bookmarks")}
    if article:
        row["article"] = {"title": article.get("title"), "body": body or None}
    if t.get("media"):
        row["media"] = t["media"]
    # A quote has its own author, timestamp and metrics. Never merge its text
    # into the quoting author's words, or count it as another timeline item.
    if t.get("quote"):
        try:
            row["quote"] = compact(t["quote"])
        except (Unavailable, KeyError, TypeError, AttributeError) as e:
            row["quote_error"] = f"Quoted post unavailable: {e}"
    # Post and timeline responses encode the same reply edge differently.
    parent = t.get("replying_to")
    if parent:
        name, pid = ((parent.get("screen_name"), parent.get("status"))
                     if isinstance(parent, dict) else (parent, t.get("replying_to_status")))
        if isinstance(name, str) and re.fullmatch(HANDLE, name):
            row["reply_to"] = {"screen_name": name}
            if isinstance(pid, str) and pid.isdecimal():
                row["reply_to"].update(id=pid, url=f"https://x.com/{name}/status/{pid}")
        else:
            row["reply_error"] = "Malformed reply target"
    row["author"] = person(t["author"])
    row["reposted_by"] = person(t["reposted_by"]) if t.get("reposted_by") else None
    row["reposts"] = t.get("reposts", t.get("retweets"))
    row["mentions"] = [{"screen_name": f["original"], "id": f["id"]}
                       for f in (t.get("raw_text") or {}).get("facets", [])
                       if f.get("type") == "mention" and f.get("id") and f.get("original")]
    return row


def check(src):
    """Report which operations worked even if the next request hits a shared pause."""
    uid = "28824296"
    author = {"id": uid}
    probes = {
        "post": lambda: src.post("https://x.com/lkeshre/status/1359532143915933696")["author"],
        "by_id": lambda: src.profile("id:" + uid),
        "by_handle": lambda: src.profile("@lkeshre", direct=True),
        "timeline": lambda: src.timeline(author, 1),
    }
    result = {"errors": {}}
    for name, probe in probes.items():
        try:
            data = probe()
            if name == "timeline":
                result["timeline_entries"] = len(data["posts"])
            elif data["id"] != uid or data["screen_name"].lower() != "lkeshre":
                raise Unavailable("Wrong test identity")
            elif name != "post" and not isinstance(data.get("followers"), int):
                raise Unavailable("Missing follower count")
            result[name] = "ok"
        except (Unavailable, OSError, KeyError, ValueError, TypeError, AttributeError) as e:
            result["errors"][name] = str(e)
            result[name] = "unavailable"
    count = len(result["errors"])
    result["status"] = "ok" if not count else "unavailable" if count == len(probes) else "partial"
    return result


BUDGET = "https://agent-server.tail622085.ts.net/feed/x/budget"
GROK = ("bookmarks", "likes", "timeline", "list", "thread", "search")


def tracker(path="", **fields):
    body = json.dumps(fields).encode() if fields else None
    req = Request(BUDGET + path, body, headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=10) as r:
            data = json.load(r)
    except HTTPError as e:
        if e.code == 429:
            error = json.load(e)
            raise Unavailable(f"Tracker refused: {error.get('reason')}. Retry at Unix time {error.get('retry_at')}") from e
        raise Unavailable(f"Tracker HTTP {e.code}") from e
    if path and data.get("ok") is not True:
        raise Unavailable("Tracker did not acknowledge the request")
    return data


def allowance():
    data = tracker()
    # Include only aggregate usage, never the requested content or private replies.
    fields = ("down", "message", "paused_until", "week_end", "weekly_dollars", "spent_week",
              "public_today", "public_out_until", "cost", "today", "allow_today")
    return {name: data[name] for name in fields}


def grok(operation, target, interactive):
    exe = shutil.which("grok")
    if not exe or sys.platform != "darwin":
        raise Unavailable("Use the configured Grok Bot connector on alejo-m4")
    if operation == "thread" and not re.fullmatch(POST, target):
        raise ValueError("Expected a public X post URL")
    if operation == "list" and not target.isdecimal():
        raise ValueError("Expected a numeric list ID")
    if target and target.startswith("-"):
        raise ValueError("Invalid Grok target")
    # Same categories and read estimates as feed/grokbot.py. The tracker
    # applies its daily shares atomically in /take. Never claim a user tap.
    kind = "reports" if operation == "search" else "timeline"
    reads = {"search": 100, "thread": 30}.get(operation, 0)
    gate = CACHE / "grok.lock"
    with gate.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Unavailable("Another Grok read is running. Wait for it to finish.")
        data = allowance()
        if data["down"]:
            raise Unavailable(data["message"] or "Grok Bot is down")
        estimate = data["cost"]["xsearch" if kind == "reports" else "timeline"]
        if data["spent_week"] + estimate > data["weekly_dollars"] * (1 if interactive else .75):
            raise Unavailable(f"Weekly allowance or reserve reached. Reset at Unix time {data['week_end']}")
        if reads and not interactive and data["public_today"] + reads > 750:
            raise Unavailable("Public read reserve reached. Retry after 00:00 UTC.")
        job = "xread-" + secrets.token_hex(12)
        tracker("/take", kind=kind, reads=reads, id=job)
        cmd = [exe, operation] + ([target] if target else [])
        result = {"source": "Grok Bot", "reservation": job, "estimated_usd": estimate}
        try:
            run = subprocess.run(cmd, capture_output=True, text=True, timeout=420)
            if run.returncode:
                match = re.search(r"Reply ID: ([0-9]{8}-[0-9]{6}-[a-f0-9]{8})", run.stderr)
                if match:
                    result["reply_id"] = match[1]
                raise Unavailable("Grok failed or timed out")
            items = json.loads(run.stdout)
            if not isinstance(items, list):
                raise ValueError("Expected a post list")
            result["posts"] = items
            tracker("/answered", id=job)
        except (Unavailable, OSError, ValueError, subprocess.TimeoutExpired) as e:
            result.update(status="partial" if "posts" in result else "unavailable",
                          reason=f"{type(e).__name__} after reservation. Do not resend. Check the reply and tracker.")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["post", "profile", "timeline", "check", "doctor", "usage",
                                           *["grok-" + op for op in GROK]])
    parser.add_argument("target", nargs="?")
    parser.add_argument("--json", action="store_true", help="JSON is the default")
    parser.add_argument("--interactive", action="store_true", help="Grok only, for a current direct user request")
    parser.add_argument("--pages", type=int, default=1, choices=range(1, 11))
    parser.add_argument("--refresh", action="store_true", help="Bypass cache, respecting shared limits")
    args = parser.parse_args()
    no_target = args.action in ("check", "doctor", "usage", "grok-timeline", "grok-bookmarks", "grok-likes")
    if no_target != (args.target is None) or args.target == "":
        parser.error("Unexpected or missing target. See xread --help")
    paid = args.action.startswith("grok-")
    if args.interactive and not paid:
        parser.error("--interactive only applies to grok-*")
    src = Source(args.refresh or args.action in ("check", "doctor"))
    result = {"source": "Grok Bot" if paid or args.action == "usage" else "FxTwitter",
              "requests": src.requests, "status": "ok"}
    try:
        if args.action == "usage":
            result.update(allowance())
            result["background_reserve_fraction"] = .25
        elif paid:
            result.update(grok(args.action[5:], args.target, args.interactive))
        elif args.action in ("check", "doctor"):
            result.update(check(src))
        elif args.action == "post":
            result["post"] = src.post(args.target)
        elif args.action == "profile":
            result["profile"] = src.profile(args.target)
        else:
            result.update(src.timeline(src.profile(args.target), args.pages))
    except (Unavailable, OSError, KeyError, ValueError, TypeError, AttributeError) as e:
        result.update(status="unavailable", reason=str(e))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
