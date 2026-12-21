#!/usr/bin/env python3
"""Find shared instructions and installed CLI entry points without running them."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import urllib.request

HOME = Path.home()
ROOT = Path(__file__).resolve().parents[1]
REGISTRIES = (".claude/skills", ".agents/skills", ".codex/skills", ".gemini/config/skills")
# Aliases bridge vocabulary gaps where the skill and executable names differ.
TOOLS = {
    "search-web": "exa-pp-cli brave-search render-page",
    "use-x": "xread grok brave-search",
    "use-youtube": "yt-collect youtube-pp-cli yt-dlp uv",
    "use-slack": "slk", "use-browser": "agent-chrome agent-browser",
    "use-services": "linkedin typeform airbnb-pp-cli substack-reader-pp-cli marginalrevolution-pp-cli",
    "summarize-call": "granola gog", "use-google-docs": "gog gog-suggest",
    "messages": "msgs tg", "organize-folders": "proj", "check-usage": "model-usage",
    "use-other-machines": "mac-run", "load-credentials": "op-agent",
    "stripe-projects": "stripe", "draft-as-me": "codex",
}
ALIASES = {"gog": "gmail mail drive sheets docs calendar google",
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
        print("Broker (readable = credential only):", ", ".join(
            f"{name}={info['state']}" for name, info in sorted(routes.items())))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        print("Broker check failed:", type(err).__name__)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="*", help="Keywords, service or command. Omit to list.")
    p.add_argument("--doctor", action="store_true", help="Check skill links, PATH and server broker status")
    args = p.parse_args()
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
        rank = score(" ".join([name, desc, *commands])) * 4 + score(body)
        if terms and not rank:
            continue
        row = [f"{name}  {path}", desc]
        if commands and not args.doctor:
            available = ", ".join(c for c in commands if shutil.which(c))
            row.append("Inspect --help: " + available if available else "No matching CLI on PATH. Check --doctor.")
        if name in NOTES:
            row.append(NOTES[name])
        for script in sorted(path.parent.rglob("*.py")):
            if not script.name.startswith("test_"):
                row.append(str(script.relative_to(path.parent)))
        if args.doctor:
            linked = [d for d in REGISTRIES if (HOME / d / name / "SKILL.md").is_file()
                      and (HOME / d / name / "SKILL.md").samefile(path)]
            row.append("Linked here: " + (", ".join(linked) or "none"))
            row.extend(f"{c}: {shutil.which(c) or 'missing on PATH'}" for c in commands)
        rows.append((-rank, name, row))
    if args.doctor:
        broker()
    matches = [n for n in sorted(names) if not terms or score(n + " " + ALIASES.get(n, ""))]
    for n in matches:
        found = shutil.which(n)
        print(f"{n}: {found or 'missing on PATH'}" + ("  (inspect --help)" if found else ""))
    for _, _, row in sorted(rows):
        print("\n  ".join(row))
    if not rows and not matches:
        p.exit(1, "No local match. Check client connectors or try a shorter keyword.\n")


if __name__ == "__main__":
    main()
