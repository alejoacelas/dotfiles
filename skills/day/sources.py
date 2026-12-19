"""sources.py: readers shared by activity.py and the day timeline (~/best/systems/day-timeline). Read-only."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile

CHROME = os.path.expanduser("~/Library/Application Support/Google/Chrome")
EPOCH = dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc)  # Chrome's clock starts here


class ChromeHistoryError(RuntimeError):
    """Chrome history could not be read."""


def chrome_profiles():
    """(folder, profile name, account) for every Chrome profile with a history file."""
    try:
        with open(os.path.join(CHROME, "Local State")) as state:
            info = json.load(state)["profile"]["info_cache"]
        profiles = []
        for folder, meta in info.items():
            try:
                os.stat(os.path.join(CHROME, folder, "History"))
            except FileNotFoundError:  # Chrome can list profiles that have never browsed
                continue
            profiles.append((folder, meta.get("name", folder), meta.get("user_name") or folder))
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:
        raise ChromeHistoryError(f"Chrome history unavailable: {exc}") from exc
    if not profiles:
        raise ChromeHistoryError("Chrome history unavailable: no profile with a History database")
    return profiles


def chrome_visits(folder, start, end=None):
    """One profile's visits from `start` (and before `end`), oldest first, as
    (local datetime, seconds on page, url, title)."""
    lo = int((start - EPOCH).total_seconds() * 1e6)
    hi = int((end - EPOCH).total_seconds() * 1e6) if end else 2 ** 63 - 1
    try:
        with tempfile.TemporaryDirectory() as tmp:  # Chrome locks the live file
            db = os.path.join(tmp, "History")
            shutil.copy(os.path.join(CHROME, folder, "History"), db)
            rows = sqlite3.connect(db).execute(
                "SELECT v.visit_time, v.visit_duration, u.url, u.title FROM visits v JOIN urls u ON u.id = v.url "
                "WHERE v.visit_time >= ? AND v.visit_time < ? ORDER BY v.visit_time", (lo, hi)).fetchall()
    except (OSError, sqlite3.Error) as exc:
        raise ChromeHistoryError(f"Chrome history unavailable for {folder}: {exc}") from exc
    return [((EPOCH + dt.timedelta(microseconds=when)).astimezone(), dur / 1e6, url, title) for when, dur, url, title in rows]


def best_project(best, path):
    """The project under ~/best that `path` is in, named by its top folder and child: work/calls,
    systems/projects/2026-11-22-claude-rotate, orgs/aim/2026-10-novah-demo, archive/x. Worktrees count
    as their main checkout. None outside ~/best."""
    path = re.split(r"/\.(?:claude/)?worktrees/", path)[0]
    if not path.startswith(best + "/"):
        return None
    parts = path[len(best) + 1:].split("/")
    if parts[0] == "orgs" or (len(parts) > 2 and parts[1] == "projects"):
        return "/".join(parts[:3])
    return "/".join(parts[:2])


def is_noise(text):
    """Agent prompts that are harness output rather than something Alejo typed."""
    return not text.strip() or text.lstrip().startswith(
        ("<local-command", "<system-reminder", "<task-notification", "<bash-", "Caveat:", "# AGENTS.md",
         "<environment_context", "<user_instructions", "This session is being continued", "[Request interrupted"))


def git_repos(best):
    """Every git repository under ~/best, sorted."""
    out = subprocess.run(["find", best, "-maxdepth", "6", "-name", ".git", "-type", "d", "-not", "-path",
                          "*/node_modules/*"], capture_output=True, text=True).stdout.split()
    return [os.path.dirname(g) for g in sorted(out)]

