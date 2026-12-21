#!/usr/bin/env python3
"""One live Exa search or public page read. Never switch transports after a failure."""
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


def run(args):
    search = args.action == "search"
    headers = {"Content-Type": "application/json"}
    if platform.system() == "Darwin":
        local = Path.home() / ".local/bin"
        exe = local / "exa-pp-cli"
        cli = str(exe) if exe.is_file() else shutil.which("exa-pp-cli")
        if cli:
            command = (["websearch", "--query", args.query, "--type", args.type,
                        "--num-results", "5", "--contents", '{"highlights":true}']
                       if search else ["contents", "--urls", args.url, "--text", "true"])
            response = subprocess.check_output(
                [cli, *command, "--json", "--data-source", "live", "--no-learn"],
                stderr=subprocess.PIPE, timeout=70)
            data = json.loads(response)
            if data["meta"]["source"] != "live":
                sys.exit("Exa CLI did not return a live API response.")
            return "exa-pp-cli", data["results"]
        key = subprocess.check_output([
            str(local / "op-agent"), "item", "get", "5ddc3jcbqlhok53vy2buyzhxdy",
            "--vault", "mac-agents", "--fields", "credential", "--reveal"
        ], text=True, stderr=subprocess.PIPE, timeout=25).strip()
        if not key:
            sys.exit("Empty Exa credential.")
        headers["x-api-key"] = key
        route, base = "mac-vault", "https://api.exa.ai"
    elif platform.system() == "Linux":
        route, base = "server-broker", "http://127.0.0.1:8790/exa"
    else:
        sys.exit("Exa requires a configured Mac or the agent server.")

    body = ({"query": args.query, "type": args.type, "numResults": 5,
             "contents": {"highlights": True}} if search else {"urls": [args.url], "text": True})
    request = urllib.request.Request(base + "/" + args.action, json.dumps(body).encode(), headers)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=60) as response:
        return route, json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    search = actions.add_parser("search")
    search.add_argument("query")
    search.add_argument("--type", choices=("auto", "lite", "deep"), default="auto")
    actions.add_parser("contents").add_argument("url")
    args = parser.parse_args()
    if args.action == "contents":
        url = urllib.parse.urlsplit(args.url)
        if url.scheme not in ("http", "https") or not url.hostname or url.username is not None:
            parser.error("Expected a public HTTP(S) URL without credentials.")
    try:
        route, data = run(args)
        print(json.dumps({"transport": route, **data}, ensure_ascii=False))
        if not data.get("results") or any(s.get("status") != "success" for s in data.get("statuses", [])):
            sys.exit("Exa returned no results or a failed item. Check the response before retrying.")
        if args.action == "contents" and not data["results"][0].get("text", "").strip():
            sys.exit("Exa returned an empty page.")
        if data.get("costDollars", {}).get("total") is None:
            sys.exit("Exa did not report a cost. Check usage before scaling.")
    except urllib.error.HTTPError as e:
        sys.exit(f"Exa HTTP {e.code}. Retry-After: {e.headers.get('Retry-After', 'unspecified')}")
    except subprocess.CalledProcessError as e:
        sys.exit(f"{Path(e.cmd[0]).name} failed with exit code {e.returncode}. Check authentication.")
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError) as e:
        sys.exit(f"Exa failed ({type(e).__name__}).")


if __name__ == "__main__":
    main()
