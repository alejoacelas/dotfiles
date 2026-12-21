#!/usr/bin/env python3
"""Read public domain traffic estimates and popularity ranks as JSON lines."""

import argparse
import datetime as dt
import fcntl
import html
import json
import os
import re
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domains", nargs="+", help="Public domains or URLs. Only the hostname is sent.")
    args = parser.parse_args()
    seen = set()
    failed = False
    for i, raw in enumerate(args.domains):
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
        print(json.dumps({"domain": domain, "checked": dt.date.today().isoformat(),
                          "semrush": traffic, "tranco": rank}), flush=True)
        if any(source["status"] == "error" for source in (traffic, rank)):
            failed = True
        if any(source.get("http") == 429 for source in (traffic, rank)):
            break
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
