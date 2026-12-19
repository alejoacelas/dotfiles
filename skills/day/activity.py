#!/usr/bin/env python3
"""activity.py: what Alejo did on one day, as a markdown timeline. Read-only.

Usage: activity.py [YYYY-MM-DD | -N] [--json]   (default today; -1 is yesterday)
Focus time in BB, then per project (top folder and child under ~/best): agent sessions (BB threads, and
Claude Code or Codex run outside BB) with their focus time and how they ended, other focus, commits. Then the plans app's day and
Chrome history by source device. Prints markdown (or --json) to stdout and saves nothing.
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys
from collections import defaultdict
from urllib.parse import urlparse

import focus as focuslog
from bbthreads import all_threads, conversation, provider_session, thread_log
from sources import ChromeHistoryError, best_project, chrome_visits, git_repos, is_noise

HOME = os.path.expanduser("~")
BEST = os.path.join(HOME, "best")
PLANS_HOST = "agent-server"
PLANS_DIR = "~/.local/share/daily-plans"


def parse_day(arg):
    today = dt.date.today()
    if not arg:
        return today
    if arg.startswith("-") and arg[1:].isdigit():
        return today - dt.timedelta(days=int(arg[1:]))
    return dt.date.fromisoformat(arg)


DAY = parse_day(next((a for a in sys.argv[1:] if a != "--json"), ""))
START = dt.datetime.combine(DAY, dt.time()).astimezone()
END = START + dt.timedelta(days=1)


def local(ts):
    """ISO timestamp (UTC 'Z') to local datetime."""
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()


def in_day(t):
    return START <= t < END


def short(text, n=240):
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def touched_today(path):
    return os.path.getmtime(path) >= START.timestamp()


def where(cwd):
    return cwd.replace(BEST + "/", "").replace(HOME, "~") if cwd else "?"


def bb_threads():
    """BB threads Alejo wrote in that day, as agent sessions: his messages, and the agent's last answer as its
    summary. Also the agent session ids behind every BB thread active that day, which the Claude and Codex
    readers skip, the number of threads active that day without a message from him (started by agents or
    automations), and an error message if BB couldn't be read."""
    lo, hi = START.timestamp() * 1000, END.timestamp() * 1000
    out, provider_ids, unprompted = [], set(), 0
    try:
        threads = all_threads()
    except (OSError, RuntimeError, ValueError) as e:
        return out, provider_ids, unprompted, str(e)
    for t in threads:
        if t["createdAt"] >= hi or max(t.get(k) or 0 for k in ("updatedAt", "statusChangedAt", "latestAttentionAt")) < lo:
            continue
        try:
            events = thread_log(t["id"])
        except (OSError, RuntimeError, ValueError) as e:
            return out, provider_ids, unprompted, str(e)
        provider_ids.add(provider_session(events))
        rows = [r for r in conversation(events, bool(t.get("parentThreadId"))) if lo <= r[0] < hi]
        prompts = [(ms, text) for ms, who, text in rows if who.startswith("Alejo") and not is_noise(text)]
        if not prompts:
            unprompted += bool(rows)
            continue
        answers = [text for _, who, text in rows if who == "Agent" and text.strip()]
        tool = {"claude-code": "Claude", "codex": "Codex"}.get(t.get("providerId"), t.get("providerId") or "?")
        out.append({"tool": tool + " in BB", "id": "bb:" + t["id"], "title": t.get("title") or "",
                    "cwd": t.get("environmentPath") or "", "prompts": [text for _, text in prompts],
                    "first": local_ms(prompts[0][0]), "last": local_ms(prompts[-1][0]),
                    "summary": answers[-1] if answers else None})
    return out, provider_ids, unprompted, None


def local_ms(ms):
    return dt.datetime.fromtimestamp(ms / 1000).astimezone()


def claude_sessions(skip):
    """Interactive sessions, plus a count of scripted `claude -p` runs per folder. Sessions in `skip` (BB's) are left out."""
    out, scripted = [], defaultdict(int)
    for path in glob.glob(os.path.join(HOME, ".claude/projects/*/*.jsonl")):
        if not touched_today(path) or os.path.basename(path)[:-6] in skip:
            continue
        s = {"tool": "Claude", "id": os.path.basename(path)[:-6], "title": "", "cwd": "", "prompts": [],
             "first": None, "last": None}
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if d.get("type") == "ai-title":
                    s["title"] = d.get("aiTitle", "")
                if d.get("type") != "user" or d.get("isSidechain") or d.get("isMeta") or d.get("promptSource") == "system":
                    continue
                if d.get("entrypoint") == "sdk-cli":
                    if in_day(local(d["timestamp"])):
                        cwd = d.get("cwd") or ""
                        if cwd.startswith(("/tmp/", "/private/", "/var/folders/")):
                            cwd = "/".join(cwd.split("/")[:4])  # one count per test harness
                        scripted[where(cwd)] += 1
                    break
                content = d.get("message", {}).get("content")
                if isinstance(content, list):
                    content = " ".join(b.get("text", "") for b in content if b.get("type") == "text")
                if not isinstance(content, str) or is_noise(content):
                    continue
                if "<command-name>" in content:  # a slash command
                    content = content.split("<command-name>")[1].split("</command-name>")[0]
                t = local(d["timestamp"])
                if not in_day(t):
                    continue
                s["cwd"] = s["cwd"] or d.get("cwd", "")  # where the session started
                s["prompts"].append(content)
                s["first"] = s["first"] or t
                s["last"] = t
        if s["prompts"]:
            out.append(s)
    return out, scripted


def codex_sessions(skip):
    names = {}
    index = os.path.join(HOME, ".codex/session_index.jsonl")
    if os.path.exists(index):
        for line in open(index, errors="replace"):
            try:
                d = json.loads(line)
                names[d["id"]] = d.get("thread_name", "")
            except (ValueError, KeyError):
                pass
    paths = glob.glob(os.path.join(HOME, ".codex/sessions/*/*/*/*.jsonl"))
    paths += glob.glob(os.path.join(HOME, ".codex/archived_sessions/*.jsonl"))
    out = []
    for path in paths:
        if not touched_today(path):
            continue
        s = {"tool": "Codex", "id": "", "title": "", "cwd": "", "prompts": [], "first": None, "last": None}
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                p = d.get("payload") or {}
                if d.get("type") == "session_meta":
                    s["cwd"] = p.get("cwd", "")
                    s["id"] = p.get("id", "")
                    s["title"] = names.get(p.get("id"), "")
                    continue
                if d.get("type") != "event_msg":
                    continue
                if p.get("type") == "item_completed" and p.get("item", {}).get("type") == "UserMessage":
                    text = " ".join(c.get("text", "") for c in p["item"].get("content", []) if c.get("type") == "text")
                elif p.get("type") == "user_message":
                    text = p.get("message", "")
                else:
                    continue
                t = local(d["timestamp"])
                if is_noise(text) or not in_day(t):
                    continue
                s["prompts"].append(text)
                s["first"] = s["first"] or t
                s["last"] = t
        if s["prompts"] and s["id"] not in skip:
            out.append(s)
    return out


def commits():
    out = []
    for repo in git_repos(BEST):
        log = subprocess.run(
            ["git", "-C", repo, "log", "--all", "--no-merges", "--date=format-local:%H:%M",
             f"--since={START.isoformat()}", f"--until={END.isoformat()}", "--format=%ad %s"],
            capture_output=True, text=True).stdout.strip()
        if log:
            out.append((repo.replace(BEST + "/", ""), sorted(log.splitlines())))
    return out


def plans():
    cmd = (f"cd {PLANS_DIR}/days 2>/dev/null || exit 0; "
           f"{{ grep -q '\"{DAY}\"' ../page.json 2>/dev/null && cat ../page.md; }} || cat {DAY}.md 2>/dev/null; for f in {DAY}/*.md; do [ -f \"$f\" ] && "
           f"printf '\\n## Tab: %s\\n' \"$(basename \"$f\" .md)\" && cat \"$f\"; done; true")
    try:
        r = subprocess.run(["ssh", "-o", "ConnectTimeout=5", "-o", "BatchMode=yes", PLANS_HOST, cmd],
                           capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if r.returncode == 0 else f"(unreachable: {short(r.stderr, 120)})"
    except subprocess.TimeoutExpired:
        return "(unreachable: timed out)"


def chrome():
    """Per profile: sites by time on page, each with its distinct page titles."""
    out = []
    devices = defaultdict(list)
    for device, *visit in chrome_visits(START, END):
        devices[device].append(visit)
    for device, rows in devices.items():
        sites = defaultdict(lambda: {"visits": 0, "secs": 0, "first": None, "last": None, "titles": []})
        for t, dur, url, title in rows:
            host = urlparse(url).hostname or url.split(":")[0]
            host = host.removeprefix("www.")
            s = sites[host]
            s["visits"] += 1
            s["secs"] += min(dur, 1800)  # cap tabs left open at 30 min a visit
            s["first"] = s["first"] or t
            s["last"] = t
            title = short(title or url, 90)
            if title not in s["titles"]:
                s["titles"].append(title)
        out.append((device, len(rows), sorted(sites.items(), key=lambda kv: -kv[1]["secs"])))
    return out


def project(path):
    """The project under ~/best holding `path` (see sources.best_project), else its folder."""
    if not path:
        return "other"
    if path.startswith(("/tmp/", "/private/", "/var/folders/")):
        return TEMP
    return best_project(BEST, path) or where(path)


TEMP = "temporary folders"  # scripted tests and scratch runs: shown as a count


def hm(t):
    return f"{t:%H:%M}" if t else None


def build():
    """Everything the script finds for DAY, as one JSON-ready dict."""
    bb_sessions, skip, bb_unprompted, bb_error = bb_threads()
    claude, scripted = claude_sessions(skip)
    sessions = bb_sessions + claude + codex_sessions(skip)
    focus = focuslog.by_session(START, END)
    groups = focus["groups"]
    by_session = defaultdict(list)  # focus keyed by session: "bb:<thread id>" for a BB thread
    for g in groups:
        by_session[g["key"]].append(g)

    projects = defaultdict(lambda: {"focus_seconds": 0, "sessions": [], "focus": [], "commits": []})
    for s in sorted(sessions, key=lambda s: s["first"]):
        gs = sorted(by_session.pop(s["id"], []), key=lambda g: g["last"])
        item = {"tool": s["tool"], "id": s["id"], "title": s["title"] or "(untitled)", "cwd": where(s["cwd"]),
                "first": hm(s["first"]), "last": hm(s["last"]), "prompt_count": len(s["prompts"]),
                "first_prompt": short(s["prompts"][0]), "last_prompt": short(s["prompts"][-1], 160),
                "focus_seconds": sum(g["seconds"] for g in gs),
                "summary": s.get("summary"),
                "apps": []}
        p = projects[project(s["cwd"])]
        p["sessions"].append(item)
        p["focus_seconds"] += item["focus_seconds"]
    for g in groups:  # focus not matched to a session prompted that day
        if g["key"] not in by_session:
            continue
        p = projects[project(g.get("file") or g.get("cwd"))]
        p["focus"].append({"kind": g["kind"],
                           "label": g["label"], "seconds": g["seconds"], "summary": g.get("summary"),
                           "first": hm(local(g["first"])), "last": hm(local(g["last"])),
                           "app": None})
        p["focus_seconds"] += g["seconds"]
    for repo, lines in commits():
        projects[repo]["commits"] = lines
    for p in projects.values():
        p["sessions"].sort(key=lambda s: -s["focus_seconds"])
    ordered = sorted(projects.items(), key=lambda kv: (-kv[1]["focus_seconds"], -len(kv[1]["sessions"]),
                                                          -len(kv[1]["commits"])))

    shape = None
    if focus.get("first"):
        shape = {"total_seconds": focus["total_seconds"], "by_app": {},
                 "first": hm(local(focus["first"])),
                 "last": hm(local(focus["last"])),
                 "breaks": [{"start": hm(local(b["start"])), "end": hm(local(b["end"])), "seconds": b["seconds"]}
                            for b in focus["breaks"]]}

    browsing = []
    chrome_error = None
    try:
        profiles = chrome()
    except ChromeHistoryError as exc:
        chrome_error = str(exc)
        profiles = []
    for label, n, sites in profiles:
        browsing.append({"profile": label, "visits": n, "sites": [
            {"host": host, "visits": v["visits"], "minutes": round(v["secs"] / 60),
             "first": hm(v["first"]), "last": hm(v["last"]), "titles": v["titles"]} for host, v in sites]})

    return {"date": DAY.isoformat(), "weekday": f"{DAY:%a %d %b %Y}", "focus": shape,
            "focus_error": None,
            "projects": [{"name": name, **p} for name, p in ordered],
            "scripted_runs": dict(sorted(scripted.items(), key=lambda kv: -kv[1])),
            "bb_threads_without_alejo": bb_unprompted, "bb_error": bb_error,
            "plans": plans(), "chrome": None if chrome_error else browsing, "chrome_error": chrome_error}


def mins(seconds):
    m = round(seconds / 60)
    return f"{m // 60}h{m % 60:02d}m" if m >= 60 else f"{m} min"


def render(d):
    print(f"# Activity for {d['weekday']}\n")
    f = d["focus"]
    if f:
        line = f"Focus: {mins(f['total_seconds'])}"
        if len(f["by_app"]) > 1:
            line += " (" + ", ".join(f"{app} {mins(s)}" for app, s in f["by_app"].items()) + ")"
        line += f", {f['first']}–{f['last']}"
        if f["breaks"]:
            line += "; breaks " + ", ".join(f"{b['start']}–{b['end']}" for b in f["breaks"])
        print(line + ". Focus counts keyboard focus in BB while Alejo was active in the last 3 "
              "minutes.\n")
        if d["focus_error"]:
            print(f"Focus log error: {d['focus_error']}.\n")
    else:
        print(f"Focus: {d['focus_error'] or 'none recorded'}.\n")

    print("## By project\n")
    for p in d["projects"]:
        if p["name"] == TEMP:
            print(f"Sessions in temporary folders (scripted tests, scratch runs): {len(p['sessions'])}.\n")
            continue
        if not p["sessions"] and not p["commits"] and p["focus_seconds"] < 60:
            continue
        head = f"### `{p['name']}`"
        if p["focus_seconds"] >= 60:
            head += f": {mins(p['focus_seconds'])} focus"
        print(head + "\n")
        for s in p["sessions"]:
            focus = f", {mins(s['focus_seconds'])} focus" if s["focus_seconds"] >= 60 else ""
            focus += "".join(f", {app}" for app in s["apps"])
            n = s["prompt_count"]
            print(f"- {s['first']}–{s['last']} **{s['title']}** ({s['tool']}, `{s['cwd']}`, "
                  f"{n} prompt{'s' * (n != 1)}{focus})")
            print(f"  - {s['first_prompt']}")
            if n > 1:
                print(f"  - last: {s['last_prompt']}")
            if s["summary"]:
                print(f"  - ended with: {short(s['summary'], 200)}")
        for g in p["focus"]:
            if g["seconds"] >= 60:
                app = f" ({g['app']})" if g["app"] else ""
                print(f"- {mins(g['seconds'])} focus on {g['kind']} {g['label']}, {g['first']}–{g['last']}{app}")
        if p["commits"]:
            print(f"- {len(p['commits'])} commit{'s' * (len(p['commits']) != 1)}:")
            for line in p["commits"]:
                print(f"  - {line}")
        print()
    if d["bb_error"]:
        print(f"BB threads couldn't be read: {d['bb_error']}.\n")
    if d["bb_threads_without_alejo"]:
        print(f"BB threads active without a message from Alejo (started by agents or automations): "
              f"{d['bb_threads_without_alejo']}.\n")
    if d["scripted_runs"]:
        runs = ", ".join(f"{n} in `{k}`" for k, n in d["scripted_runs"].items())
        print(f"Scripted `claude -p` runs: {runs}.\n")

    print("## Plans app\n")
    print(d["plans"] or "No day file.")

    print("\n## Chrome history\n")
    if d.get("chrome_error"):
        print(d["chrome_error"])
        return
    if not d["chrome"]:
        print("No Chrome visits recorded for this day.")
        return
    print("Time is Chrome's visit duration, capped at 30 minutes a visit; background tabs inflate it.\n")
    for prof in d["chrome"]:
        print(f"### {prof['profile']}: {prof['visits']} visits\n")
        for s in prof["sites"]:
            titles = "; ".join(s["titles"][:4]) + (f"; +{len(s['titles']) - 4} more" if len(s["titles"]) > 4 else "")
            print(f"- {s['host']}: {s['visits']} visits, ~{s['minutes']} min, {s['first']}–{s['last']}. {titles}")
        print()


if __name__ == "__main__":
    data = build()
    print(json.dumps(data, ensure_ascii=False, indent=1)) if "--json" in sys.argv else render(data)
