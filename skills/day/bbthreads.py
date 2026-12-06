"""bbthreads.py: read BB threads with the `bb` command, for activity.py and the day timeline's bb_export.py
(~/best/systems/day-timeline). Read-only."""
import json
import os
import subprocess


def bb(*args):
    r = subprocess.run(["bb", *args, "--json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"bb {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return json.loads(r.stdout)


def all_threads():
    """Every thread in every project, archived and hidden included."""
    out, offset = [], 0
    while True:
        page = bb("thread", "list", "--include-archived", "--include-hidden", "--limit", "200", "--offset", str(offset))
        out += page
        if len(page) < 200:
            return out
        offset += 200


def thread_log(thread_id):
    """The thread's raw events, oldest first."""
    return bb("thread", "log", thread_id, "--all")


def provider_session(events):
    """The agent's own session id (Claude Code's session file name, Codex's session id), or None."""
    return next(((e.get("data") or {}).get("providerThreadId") for e in events if e["type"] == "thread/identity"), None)


def conversation(events, child=False):
    """[(ms, who, text)]: messages sent into the thread, and the last agent message of each turn. `who` starts
    with "Alejo" for his own messages and is "Agent" for answers. In a child thread (`child`: it has a parent
    thread) the first message is the parent agent's task, which BB records as sent by the user."""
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
            if child and (d.get("target") or {}).get("kind") == "thread-start":
                who = "parent thread's agent"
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
