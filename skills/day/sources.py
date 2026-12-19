"""sources.py: readers shared by activity.py and the day timeline (~/best/systems/day-timeline). Read-only."""
import datetime as dt
import json
import os
import re
import subprocess


class ChromeHistoryError(RuntimeError):
    """Chrome history could not be read."""


def chrome_visits(start, end=None):
    """Filtered main Mac visits from the server, in local time. Missing duration counts as zero."""
    now = dt.datetime.now(dt.timezone.utc)
    end = end or now
    times = [t.astimezone(dt.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
             for t in (start, end)]
    # sqlite3 runs read-only over SSH. One SELECT gives visits and freshness from the same snapshot.
    query = f"""
        SELECT json_object('checked', checked_at, 'status', status, 'visits',
            (SELECT json_group_array(json_array(device, time, duration_seconds, url, title))
               FROM (SELECT device, time, duration_seconds, url, title FROM events
                      WHERE source='chrome' AND device='Alejos-MacBook-Air'
                        AND time >= '{times[0]}' AND time < '{times[1]}'
                      ORDER BY time, id)))
          FROM checks WHERE source='chrome';
    """
    try:
        result = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "agent-server",
             "sqlite3 -batch -readonly /home/alejo/.local/share/history/history.sqlite3"],
            input=query, text=True, capture_output=True, timeout=45, check=True)
        if not result.stdout.strip():
            raise ChromeHistoryError("Chrome history unavailable: the server has no successful sync")
        data = json.loads(result.stdout)
        if data["status"] != "ok":
            raise ChromeHistoryError("Chrome history unavailable: sync is disabled")
        checked = dt.datetime.fromisoformat(data["checked"].replace("Z", "+00:00"))
        if checked < min(now, end) - dt.timedelta(days=1):
            raise ChromeHistoryError(f"Chrome history stale: last sync was {checked.isoformat(timespec='minutes')}")
        return [(device, dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(),
                 seconds or 0, url, title) for device, t, seconds, url, title in data["visits"]]
    except subprocess.CalledProcessError as exc:
        raise ChromeHistoryError(f"Chrome history unavailable on agent-server: {exc.stderr.strip()}") from exc
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
        raise ChromeHistoryError(f"Chrome history unavailable on agent-server: {exc}") from exc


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

