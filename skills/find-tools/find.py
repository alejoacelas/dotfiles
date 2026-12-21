#!/usr/bin/env python3
"""Find shared instructions and installed CLI entry points without running them."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import urllib.request

HOME = Path.home()
ROOT = Path(__file__).resolve().parents[1]
REGISTRIES = (".claude/skills", ".agents/skills", ".codex/skills", ".gemini/config/skills")
# Aliases bridge vocabulary gaps where the skill and executable names differ.
TOOLS = {
    "search-web": "web-research exa-pp-cli brave-search render-page",
    "measure-reach": "measure-reach",
    "use-x": "xread grok brave-search",
    "use-youtube": "yt-collect youtube-pp-cli yt-dlp uv",
    "use-slack": "slk", "use-browser": "agent-chrome agent-browser",
    "use-airbnb": "airbnb-pp-cli", "use-linkedin": "linkedin",
    "use-typeform": "typeform", "use-substack": "substack-reader-pp-cli",
    "use-marginal-revolution": "marginalrevolution-pp-cli",
    "summarize-call": "granola gog", "use-google-docs": "gog gog-suggest",
    "messages": "msgs tg", "organize-folders": "proj", "check-usage": "model-usage",
    "use-other-machines": "mac-run", "load-credentials": "op-agent",
    "stripe-projects": "stripe", "draft-as-me": "codex",
}
ALIASES = {"web-research": "parallel exa search read", "measure-reach": "traffic visits",
           "gog": "gmail mail drive sheets docs calendar google",
           "gh": "github repository issues pull requests", "dharma": "asana",
           "msgs": "whatsapp signal telegram", "slk": "slack", "xread": "twitter"}
NOTES = {"use-slack": "Server broker Slack reads are restricted. Do not infer write access.",
         "use-youtube": "Timed captions require youtube-pp-cli. Use --media with --at.",
         "desk-tags": "Regenerate tags only from the complete main Mac checkout.",
         "summarize-call": "A summary request alone does not authorize sharing or email.",
         "draft-as-me": "Default queues and pushes. Use --no-queue for a chat-only draft.",
         "use-google-docs": "Confirm before trashing a document or deleting a tab."}


def broker():
    if platform.system() != "Linux" or HOME != Path("/home/agent"):
        return
    try:
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with client.open("http://127.0.0.1:8790/_status", timeout=3) as r:
            routes = json.load(r)
        return {name: info["state"] for name, info in routes.items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        return {"error": type(err).__name__}


def main():
    p = argparse.ArgumentParser(description=__doc__, epilog=(
        "agent-tools doctor NAME checks installation, never account access. "
        "Use the listed CLI's --help for features. Check provider usage before batches."))
    p.add_argument("query", nargs="*", help="Task, service or command. Omit to list.")
    p.add_argument("--doctor", action="store_true", help="Check links, PATH and broker status")
    p.add_argument("--json", action="store_true", help="Machine-readable discovery report")
    args = p.parse_args()
    if args.query[:1] == ["doctor"]:
        args.doctor = True
        args.query.pop(0)
    terms = set(re.findall(r"[\w-]+", " ".join(args.query).lower())) - {
        "a", "an", "for", "the", "on", "in", "to", "of", "and", "my", "how", "i", "do", "get"}
    def score(text):
        words = set(re.findall(r"[\w-]+", text.lower()))
        words.update(re.findall(r"\w+", text.lower()))
        return len(terms.intersection(words))
    names = set(ALIASES)
    names.update(c for group in TOOLS.values() for c in group.split())
    names.update(f.name for f in (HOME / ".local/bin").glob("*")
                 if f.is_file() and os.access(f, os.X_OK))
    rows = []
    for path in sorted(ROOT.glob("*/SKILL.md")):
        name = path.parent.name
        body = path.read_text()
        desc = body.split("description:", 1)[-1].split("\n---", 1)[0].strip().removeprefix(">-").strip()
        commands = TOOLS.get(name, "").split()
        rank = (8 * score(name) + 4 * score(" ".join([desc, *commands]))
                + score(body) + score(" ".join(ALIASES.get(c, "") for c in commands)))
        if terms and not rank:
            continue
        row = {"skill": name, "path": str(path), "description": desc,
               "commands": {c: shutil.which(c) for c in commands}}
        if name in NOTES:
            row["note"] = NOTES[name]
        if args.doctor:
            row["linked"] = [d for d in REGISTRIES if (HOME / d / name / "SKILL.md").is_file()
                             and (HOME / d / name / "SKILL.md").samefile(path)]
            row["scripts"] = [str(script.relative_to(path.parent))
                              for script in sorted(path.parent.rglob("*.py"))
                              if not script.name.startswith("test_")]
        rows.append((-rank, name, row))
    skills = [row for _, _, row in sorted(rows)]
    matches = {n: shutil.which(n) for n in sorted(names)
               if not terms or score(n + " " + ALIASES.get(n, ""))}
    report = {"skills": skills, "commands": matches}
    if args.doctor:
        report.update(broker=broker(), scope="Installation only. Broker readable means credential only.")
    if not rows and not matches:
        report["error"] = "No local match. Check client connectors or try a shorter keyword."
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        if report.get("broker"):
            print(report["scope"], report["broker"])
        for row in skills:
            print(row["skill"], row["path"])
            print(" ", row["description"])
            if row.get("note"):
                print(" ", row["note"])
            if args.doctor:
                print("  Linked here:", ", ".join(row["linked"]) or "none")
                print("  Scripts:", ", ".join(row["scripts"]) or "none")
            for cmd, path in row["commands"].items():
                if args.doctor or path:
                    print(" ", cmd, "--help" if path else "missing on PATH", path or "")
        for cmd, path in matches.items():
            if not any(cmd in row["commands"] for row in skills):
                print(cmd, path or "missing on PATH")
        if report.get("error"):
            print(report["error"], file=sys.stderr)
    return int("error" in report)


if __name__ == "__main__":
    sys.exit(main())
