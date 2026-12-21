---
name: use-x
description: Search X (Twitter), read a tweet, article, thread or timeline, check followers or post engagement, rank posts, or access Alejo’s bookmarks, likes and lists. Use for X links during research.
---

The public reader runs on both Macs and agent-server. Without the `xread` shortcut use `python3 scripts/xread.py` relative to this skill.

- Known public post? `xread post 'URL'` gets the text, article, author and metrics without spending X credits. For full text use `xread post 'URL' | jq -e '.post | {text, article, quote, likes, views}'`. A long article can have empty `.text` and its entire contents in `.article.body`. Keep IDs as strings. Attribute quotes and reposts separately. Missing views are unknown.
- Find public posts with `brave-search 'site:x.com/HANDLE/status TOPIC'` on the Mac. This draws on the shared tool budget. Read the original hits with xread. Search results are a sample.
- For followers use `xread profile @handle`. For recent posts use `xread timeline @handle --pages 2`. Both accept a post URL or `id:NUMERIC_USER_ID`. Prefer those when known. A handle 404 can mean an outage. Rank only the posts actually recovered, with the metric and coverage stated.
- Before a batch run `xread check` once. Use the operations that passed. Inspect JSON even on exit 1. Partial timelines keep earlier pages. Respect shared pauses. The public reader sends IDs or handles to FxTwitter.

For private X data use Grok Bot on alejo-m4. Check `curl -fsS https://agent-server.tail622085.ts.net/feed/x/budget` first. If paused, down or exhausted, report the reset instead of queuing calls. The standalone CLI bypasses the tracker. Keep calls serial and stop on the first timeout. Use `grok timeline --limit 10`, `grok bookmarks`, `grok likes` or `grok list ID`. For a whole thread or a public search gap, check the public read allowance too before `grok thread URL` or `grok search "from:HANDLE TOPIC"`. Verify quotations against the original.
