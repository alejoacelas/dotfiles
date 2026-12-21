#!/usr/bin/env python3
"""Parallel Fast. One request per query or public URL, with no automatic retries."""
import argparse
import json
import platform
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def client():
    headers = {"Content-Type": "application/json"}
    if platform.system() == "Darwin":
        op = shutil.which("op-agent") or str(Path.home() / ".local/bin/op-agent")
        key = subprocess.check_output([
            op, "item", "get", "PARALLEL_API_KEY — agent search", "--vault",
            "mac-agents", "--fields", "credential", "--reveal"
        ], text=True).strip()
        if not key:
            raise ValueError("Empty credential")
        headers["x-api-key"] = key
        base = "https://api.parallel.ai"
    else:
        base = "http://127.0.0.1:8790/parallel"
    return base, headers


def call(auth, action, value):
    base, headers = auth
    data = {"mode": "fast"}
    if action == "search":
        data.update(search_queries=[value], advanced_settings={"max_results": 5})
    else:
        url = urllib.parse.urlsplit(value)
        if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
            raise ValueError("Expected a public URL")
        data.update(urls=[value], advanced_settings={"full_content": True})
    req = urllib.request.Request(base + "/v1/" + action, json.dumps(data).encode(), headers)
    with urllib.request.build_opener(NoRedirect).open(req, timeout=50) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["search", "extract"])
    parser.add_argument("values", nargs="+", help="One or more queries or public URLs")
    args = parser.parse_args()
    try:
        auth = client()
        for i, value in enumerate(args.values, 1):
            row = call(auth, args.action, value)
            row["estimated_usd"] = 0.001
            print(json.dumps(row, ensure_ascii=False), flush=True)
            if row.get("errors") or not row.get("results"):
                sys.exit(f"Item {i} failed or returned no results. Batch stopped.")
    except urllib.error.HTTPError as e:
        sys.exit(f"Item {i}: HTTP {e.code}. Retry-After: {e.headers.get('Retry-After', 'unspecified')}. Batch stopped.")
    except (OSError, subprocess.CalledProcessError, ValueError) as e:
        sys.exit(f"Parallel failed ({type(e).__name__}). Batch stopped.")


if __name__ == "__main__":
    main()
