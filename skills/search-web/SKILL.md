---
name: search-web
description: Search the web, research public sources, find a primary source, read a URL or PDF, or recover a blocked, incomplete or stale page. Use for web lookups during other work too.
---

Start with `exa-pp-cli websearch --query "QUERY" --type auto --num-results 5 --contents '{"highlights":true}' --json`. Results are in `.results.results`. Count `.results.costDollars.total` against the shared task budget, including page reads.

- Right document, missing detail? Read it with `exa-pp-cli contents --urls URL --text true --json`. Check each URL’s status and the specific table, names or passage you needed. Even a successful response can be a directory or a challenge page.
- Wrong premise, name or title? Correct or relax the query. If a clear question still has weak sources, retry with `--type deep`. It takes several seconds. For high-volume discovery, test `--type lite` on a sample before scaling.
- Need a different index or an X post? Use `brave-search 'QUERY'` on the Mac. One billed request per call. Check [current rates](https://api-dashboard.search.brave.com/app/plans) before a batch. Use the use-x skill for posts.
- Missing content on a public page? Try `curl -fsSL "https://r.jina.ai/$url"` with the complete URL including scheme. Check upstream warnings. For links inspect the original HTML or sitemap. For current facts check the live page, final URL and date. Exa can return cached content even with `--max-age-hours 0`.

Keep private URLs and login details out of public readers. Use the service’s own CLI or use-browser for authenticated pages.
