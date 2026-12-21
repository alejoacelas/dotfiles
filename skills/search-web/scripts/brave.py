#!/usr/bin/env python3
"""One billed Brave web search on the Mac. No retries or paid enrichment."""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("query")
parser.add_argument("--count", type=int, choices=range(1, 21), default=5)
args = parser.parse_args()
key = subprocess.check_output([
    "op-agent", "item", "get", "BRAVE_SEARCH_API_KEY — 2026-09-webfetch-prompt-tests",
    "--vault", "mac-agents", "--fields", "credential", "--reveal",
], text=True).strip()
if not key:
    sys.exit("Brave credential unavailable")
params = urllib.parse.urlencode({"q": args.query, "count": args.count})
request = urllib.request.Request(
    "https://api.search.brave.com/res/v1/web/search?" + params,
    headers={"X-Subscription-Token": key, "Accept": "application/json"},
)
try:
    with urllib.request.urlopen(request, timeout=25) as response:
        data = json.load(response)
except urllib.error.HTTPError as exc:
    sys.exit(f"Brave returned HTTP {exc.code}. Retry-After: {exc.headers.get('Retry-After', 'unspecified')}")
except (OSError, ValueError) as exc:
    sys.exit(f"Brave search failed ({type(exc).__name__})")
rows = (data.get("web") or {}).get("results", [])
print(json.dumps({"requests": 1, "results": [
    {k: row.get(k) for k in ("title", "url", "description", "age")}
    for row in rows[:args.count]
]}, ensure_ascii=False))
if not rows:
    sys.exit("No web results")
