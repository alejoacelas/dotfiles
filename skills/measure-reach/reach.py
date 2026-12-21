#!/usr/bin/env python3
"""Read public domain traffic estimates and popularity ranks as JSON lines."""

import argparse
import datetime as dt
import fcntl
import html
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request


def domain_of(value):
    parsed = urllib.parse.urlsplit(value if "://" in value else "//" + value)
    if parsed.username is not None or parsed.scheme not in ("", "http", "https"):
        raise ValueError("Expected a public domain or HTTP(S) URL without credentials")
    domain = (parsed.hostname or "").rstrip(".").encode("idna").decode().lower()
    if domain.startswith("www."):
        domain = domain[4:]
    labels = domain.split(".")
    if (len(domain) > 253 or len(labels) < 2 or labels[-1].isdigit()
            or labels[-1] in {"local", "localhost", "internal", "invalid", "test", "example", "onion", "arpa"}
            or domain.endswith(".ts.net")
            or not all(re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels)):
        raise ValueError("Expected a public domain")
    return domain


def semrush(body, domain):
    # Semrush's public overview embeds the charts in Astro's typed [tag, value] pairs.
    for props in re.findall(r' props="([^"]*)"', body):
        if "trafficByDevice" in props and "visitorEngagement" in props:
            data = json.loads(html.unescape(props))["page"][1]["data"][1]
            break
    else:
        raise ValueError("Missing traffic charts")
    if data["summary"][1]["domain"][1] != domain:
        raise ValueError("Wrong domain returned")
    devices = data["trafficByDevice"][1]
    if not devices["visible"][1]:
        return {"status": "no_data"}
    months = {}
    for _, row in devices["history"][1]:
        visits = row["visits"][1]
        if type(visits) is not int or visits <= 0:
            continue
        month = dt.date.fromisoformat(row["displayDate"][1]).strftime("%Y-%m")
        months[month] = visits
    if not months:
        return {"status": "no_data"}
    latest = max(months)
    today = dt.date.today()
    year, month = map(int, latest.split("-"))
    age = 12 * (today.year - year) + today.month - month
    if age < 0:
        raise ValueError("Future traffic date")
    result = {"status": "ok", "estimated_monthly_visits": months,
              "latest_month": latest, "months_ago": age}
    engagement = data["visitorEngagement"][1]
    if engagement["visible"][1] and engagement["displayDate"][1][:7] == latest:
        pages = engagement["pagesPerVisit"][1]["value"][1]
        if isinstance(pages, (int, float)) and pages >= 1:
            result["pages_per_visit"] = pages
            result["approx_domain_pageviews"] = round(months[latest] * pages)
    countries = data.get("trafficByCountry", [0, None])[1]
    if countries and countries["visible"][1] and countries["displayDate"][1][:7] == latest:
        result["top_country_shares"] = {
            item["country"][1]: item["trafficShare"][1] for _, item in countries["series"][1][:5]
        }
    return result


def tranco(body, domain):
    data = json.loads(body)
    if data["domain"] != domain:
        raise ValueError("Wrong domain returned")
    if not data["ranks"]:
        return {"status": "unranked"}
    latest = max(data["ranks"], key=lambda row: row["date"])
    date = dt.date.fromisoformat(latest["date"])
    if type(latest["rank"]) is not int or latest["rank"] <= 0 or date > dt.date.today():
        raise ValueError("Invalid rank or date")
    return {"status": "ok", "date": date.isoformat(), "rank": latest["rank"]}


def read(url, parse, domain):
    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            result = parse(response.read(3_000_000).decode(), domain)
    except urllib.error.HTTPError as e:
        result = {"status": "no_data" if e.code == 404 and parse is semrush else "error",
                  "http": e.code}
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
        result = {"status": "error", "error": str(e)[:150]}
    return {"url": url, **result}


def read_rank(domain):
    # Concurrent agents on the same host share Tranco's one-request-per-second limit.
    path = os.path.join(tempfile.gettempdir(), f"reach-tranco-{os.getuid()}.lock")
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+") as lock:
        fcntl.flock(fd, fcntl.LOCK_EX)
        last = float(lock.read() or 0)
        elapsed = time.monotonic() - last
        if 0 <= elapsed < 1.1:
            time.sleep(1.1 - elapsed)
        lock.seek(0)
        lock.truncate()
        lock.write(str(time.monotonic()))
        lock.flush()
        return read(f"https://tranco-list.eu/api/ranks/domain/{domain}", tranco, domain)


def public(domains):
    seen = set()
    failed = False
    for i, raw in enumerate(domains):
        try:
            domain = domain_of(raw)
        except ValueError:
            print(json.dumps({"argument": i + 1, "error": "Expected a public domain without credentials"}))
            failed = True
            continue
        if domain in seen:
            continue
        seen.add(domain)
        traffic = read(f"https://www.semrush.com/website/{domain}/overview/", semrush, domain)
        rank = read_rank(domain)
        limited = any(source.get("http") == 429 for source in (traffic, rank))
        row = {"domain": domain, "checked": dt.date.today().isoformat(),
               "semrush": traffic, "tranco": rank}
        if limited:
            row.update(unattempted=len(domains) - i - 1,
                       next_step="Rate limited. Pause this batch. Keep successful results.")
        print(json.dumps(row), flush=True)
        if any(source["status"] == "error" for source in (traffic, rank)):
            failed = True
        if limited:
            break
    return int(failed)


def main():
    p = argparse.ArgumentParser(description=__doc__, epilog=(
        "Examples: measure-reach public ycombinator.com exa.ai  |  measure-reach owned myea.blog. "
        "Output is JSON Lines. Exit 1 may include usable results. A 429 stops the batch."))
    p.add_argument("--json", action="store_true", help="JSON Lines (default)")
    actions = p.add_subparsers(dest="action", required=True)
    for name, text in [
        ("public", "Send only hostnames to Semrush and Tranco. Monthly visits, approximate "
         "pageviews (visits × pages per visit), country shares as fractions, popularity rank "
         "(lower is higher). Missing coverage means unknown."),
        ("owned", "Read cumulative pageviews and post-link clicks from myea.blog."),
        ("doctor", "Probe both public sources with ycombinator.com and check the blog counter."),
        ("usage", "Show metering and rate-limit behavior without making requests.")]:
        sub = actions.add_parser(name, help=text, description=text)
        sub.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
        if name == "public":
            sub.add_argument("domains", nargs="+", help="Public domains or URLs")
        if name == "owned":
            sub.add_argument("domain", choices=["myea.blog"])
    argv = sys.argv[1:]
    # Keep the original reach.py DOMAIN form for existing callers.
    if argv and argv[0] not in actions.choices and not argv[0].startswith("-"):
        argv.insert(0, "public")
    args = p.parse_args(argv)
    if args.action == "usage":
        print(json.dumps({"metered_calls": 0, "quota_remaining": None,
                          "tranco_spacing_seconds_per_host": 1.1, "on_429": "stop"}))
        return 0
    if args.action == "public":
        return public(args.domains)
    from owned import read_blog
    try:
        result = read_blog()
        if args.action == "owned":
            print(json.dumps(result, ensure_ascii=False))
            return 0
        owned = "ok"
    except (OSError, KeyError, ValueError, TypeError) as e:
        owned = type(e).__name__
        if args.action == "owned":
            print(json.dumps({"error": owned, "next_step": "Check myea.blog/api/counts and homepage links."}))
            return 1
    domain = "ycombinator.com"
    traffic = read(f"https://www.semrush.com/website/{domain}/overview/", semrush, domain)
    rank = read_rank(domain)
    print(json.dumps({"myea.blog": owned, "semrush": traffic, "tranco": rank}))
    return int(owned != "ok" or traffic["status"] != "ok" or rank["status"] != "ok")


if __name__ == "__main__":
    raise SystemExit(main())
