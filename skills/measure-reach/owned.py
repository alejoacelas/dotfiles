"""Read myea.blog's cumulative first-party hit counters without firing beacons."""
import argparse
import json
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.request import urlopen


class Posts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("data-doc") and attrs.get("href"):
            self.links[attrs["data-doc"]] = attrs["href"]


def read_blog():
    with urlopen("https://myea.blog/api/counts", timeout=20) as response:
        data = json.load(response)
    for kind in ("page", "post"):
        counts = data[kind]
        if not isinstance(counts, dict) or any(type(n) is not int or n < 0 for n in counts.values()):
            raise ValueError(f"invalid {kind} counters")
    if not data["page"].get("home"):
        raise ValueError("missing expected homepage counter")
    posts = Posts()
    with urlopen("https://myea.blog/", timeout=20) as response:
        posts.feed(response.read().decode())
    if not posts.links:
        raise ValueError("could not map post counters to links")
    return {
        "source": "https://myea.blog/api/counts",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "period": "cumulative since tracking began, start date unknown",
        "limitations": "Repeated events count. Link clicks do not measure document reads or unique people.",
        "pageviews": sum(data["page"].values()),
        "pageviews_by_counter": data["page"],
        "post_link_clicks": sum(data["post"].values()),
        "post_clicks_by_link": [
            {"link": posts.links.get(key), "clicks": count}
            for key, count in sorted(data["post"].items(), key=lambda pair: -pair[1])
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("domain", choices=["myea.blog"])
    parser.parse_args()
    try:
        print(json.dumps(read_blog(), ensure_ascii=False))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        sys.exit(f"Could not verify myea.blog counters: {exc}")
