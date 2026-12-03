#!/usr/bin/env python3
"""bb_export.py: Alejo's BB threads as read-only files for agents on the agent server.

Usage: bb_export.py [--out DIR] [--full]
publish runs it hourly and rsyncs DIR (default ~/.local/share/bb-export/out) to /srv/agent-share/bb/ on
the server, where agents can't hold a BB credential of their own. Writes:
  threads.json      every thread (all projects, archived and hidden included): id, title, project, status,
                    created/last-active times, parent thread, links (app: opens in BB on this Mac only;
                    web: BB Connect, any signed-in device)
  threads/<id>.md   the conversation: Alejo's messages (and system or agent messages sent into the thread)
                    and the agent's final answer of each turn, with times. No tool calls, tool output,
                    thinking or progress messages; attachments by file name only.
  activity.jsonl    the Later plugin's activity log (bb later log-path), last 14 days.
Incremental: a thread's file is rewritten only when its timestamps change or it is running (state in ../state.json).
--full rewrites every thread.

Secret redaction (redact()) is a best-effort guard against obvious API keys and tokens pasted into a
conversation, not a guarantee: it matches known key formats only.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys

SECRET_PATTERNS = [
    r"sk-ant-[A-Za-z0-9_\-]{20,}",
    r"sk-(?:proj-)?[A-Za-z0-9_\-]{20,}",
    r"gh[pousr]_[A-Za-z0-9]{30,}", r"github_pat_[A-Za-z0-9_]{30,}",
    r"xox[abposr]-[A-Za-z0-9\-]{10,}",
    r"AKIA[0-9A-Z]{16}",
    r"AIza[0-9A-Za-z_\-]{35}",
    r"ops_[A-Za-z0-9_\-]{40,}",
    r"glpat-[A-Za-z0-9_\-]{20,}",
    r"(?:sk|rk|pk)_live_[A-Za-z0-9]{20,}",
    r"xai-[A-Za-z0-9]{30,}",
    r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
    r"(?i:api[_-]?key|secret|token|password)\s*[=:]\s*[A-Za-z0-9_\-/+]{24,}",
]
SECRET_RE = re.compile("|".join(f"(?:{p})" for p in SECRET_PATTERNS))


def redact(text):
    return SECRET_RE.sub("[REDACTED]", text)


def bb(*args):
    r = subprocess.run(["bb", *args, "--json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"bb {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000).astimezone().isoformat(timespec="seconds") if ms else None


def all_threads():
    out, offset = [], 0
    while True:
        page = bb("thread", "list", "--include-archived", "--include-hidden", "--limit", "200", "--offset", str(offset))
        out += page
        if len(page) < 200:
            return out
        offset += 200


def link_templates():
    """bb later link prints a fixed address with the thread id in it; get it once and substitute."""
    probe = "thr_probe00000"
    def run(*extra):
        r = subprocess.run(["bb", "later", "link", probe, *extra], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 and probe in r.stdout else None
    return run(), run("--web")


def conversation(thread_id):
    """[(ms, who, text)]: messages sent into the thread, and the last agent message of each turn."""
    events = bb("thread", "log", thread_id, "--all")
    rows, last_answer = [], {}
    for e in events:
        d = e.get("data") or {}
        if e["type"] == "client/turn/requested":
            parts = []
            for i in d.get("input") or []:
                if i.get("type") == "text":
                    parts.append(i.get("text", ""))
                else:
                    name = i.get("name") or os.path.basename(i.get("path") or "") or i.get("type")
                    parts.append(f"[attachment: {name}]")
            who = {"user": "Alejo"}.get(d.get("initiator"), d.get("initiator") or "?")
            kind = d.get("systemMessageKind")
            if kind and kind != "unlabeled":
                who += f" ({kind})"
            if (d.get("target") or {}).get("kind") == "steer":
                who += ", mid-turn"
            rows.append((e["createdAt"], who, "\n\n".join(parts)))
        elif e["type"] == "item/completed" and (d.get("item") or {}).get("type") == "agentMessage":
            turn = (e.get("scope") or {}).get("turnId") or e["id"]
            last_answer[turn] = (e["createdAt"], "Agent", d["item"].get("text", ""))
    rows += last_answer.values()
    return sorted(rows, key=lambda r: r[0])


def thread_markdown(meta, rows):
    head = [f"# {meta['title'] or '(untitled)'}", ""]
    for k in ("id", "project", "status", "created", "lastActive", "archived", "parentThread", "appLink", "webLink"):
        if meta.get(k):
            head.append(f"- {k}: {meta[k]}")
    body = [f"\n## {iso(ms)} {who}\n\n{text.strip()}" for ms, who, text in rows]
    return redact("\n".join(head) + "\n" + "\n".join(body) + "\n")


def write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.chmod(tmp, 0o640)
    os.replace(tmp, path)


def activity_log(days=14):
    path = subprocess.run(["bb", "later", "log-path"], capture_output=True, text=True, check=True).stdout.strip()
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")
    with open(path) as f:
        return "".join(line for line in f if line[6:25] >= cutoff)  # each line starts {"t":"<UTC ISO>"


def main():
    out = os.path.expanduser(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv \
        else os.path.expanduser("~/.local/share/bb-export/out")
    state_path = os.path.join(os.path.dirname(out.rstrip("/")), "state.json")
    os.makedirs(os.path.join(out, "threads"), exist_ok=True)
    state = {} if "--full" in sys.argv or not os.path.exists(state_path) else json.load(open(state_path))

    projects = {p["id"]: p["name"] for p in bb("project", "list")}
    app_t, web_t = link_templates()
    threads = all_threads()
    index, new_state, changed = [], {}, 0
    for t in threads:
        last = max(x or 0 for x in (t.get("updatedAt"), t.get("statusChangedAt"), t.get("latestAttentionAt")))
        meta = {
            "id": t["id"], "title": t.get("title") or t.get("titleFallback"),
            "project": projects.get(t.get("projectId"), t.get("projectId")), "status": t.get("status"),
            "created": iso(t.get("createdAt")), "lastActive": iso(last), "archived": iso(t.get("archivedAt")),
            "parentThread": t.get("parentThreadId"),
            "appLink": app_t.replace("thr_probe00000", t["id"]) if app_t else None,
            "webLink": web_t.replace("thr_probe00000", t["id"]) if web_t else None,
            "file": f"threads/{t['id']}.md",
        }
        index.append(meta)
        key = json.dumps([meta, t.get("updatedAt"), t.get("statusChangedAt"), t.get("latestAttentionAt")])
        path = os.path.join(out, meta["file"])
        if state.get(t["id"]) == key and os.path.exists(path) and t.get("status") == "idle":
            new_state[t["id"]] = key
            continue
        try:
            write(path, thread_markdown(meta, conversation(t["id"])))
            new_state[t["id"]] = key
            changed += 1
        except Exception as e:  # one unreadable thread shouldn't stop the rest; retried next run
            print(f"bb_export: {t['id']}: {e}", file=sys.stderr)
    for name in os.listdir(os.path.join(out, "threads")):  # threads deleted in BB
        if name.endswith(".md") and name[:-3] not in new_state:
            os.remove(os.path.join(out, "threads", name))

    index.sort(key=lambda m: m["lastActive"] or "", reverse=True)
    write(os.path.join(out, "threads.json"), redact(json.dumps(
        {"generated": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "threads": index},
        ensure_ascii=False, indent=1)))
    write(os.path.join(out, "activity.jsonl"), redact(activity_log()))
    write(state_path, json.dumps(new_state))
    print(f"bb_export: {len(threads)} threads, {changed} rewritten")


if __name__ == "__main__":
    main()
