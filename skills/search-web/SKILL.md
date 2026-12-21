---
name: search-web
description: Search the web, research public sources, find a primary source, read a URL or PDF, or recover a blocked, incomplete or stale page. Use for web lookups during other work too.
---

If you already have the URL, read it directly. Otherwise choose one search to start.

- For a quick, easy-to-check lookup, use the agent’s built-in search (Claude WebSearch, Codex web search or equivalent) if available. Stop when you verify the answer. Switch to Exa if you get a namesake, directories or no useful source.
- For sourced research, obscure entities or claims where missing evidence matters, start with Exa Auto. Check the original source for the exact claim.
- For batches of similar searches on established topics, start with Exa Lite. Check a sample before scaling. Lite can omit uncached pages. Use Auto for fresh material and gaps.

Run `exa-pp-cli websearch --query "QUERY" --type auto --num-results 5 --contents '{"highlights":true}' --json`. Substitute `lite` or `deep` as needed. Results are in `.results.results`. Count `.results.costDollars.total` against the shared task budget, including page reads. Estimate the batch from a sample and reuse results across agents.

- Right document, missing detail? Read it with `exa-pp-cli contents --urls URL --text true --json`. Check each URL’s status and the specific table, names or passage you needed. Even a successful response can be a directory or a challenge page.
- Wrong premise, name or title? Correct or relax the query. If Auto still has weak sources for a clear question, try `--type deep`. It takes several seconds.
- Need a different index or an X post? Use `brave-search 'QUERY'` on the Mac. One billed request per call. Check [current rates](https://api-dashboard.search.brave.com/app/plans) before a batch. Use the use-x skill for posts.
- Missing content on a public page? Try `curl -fsSL "https://r.jina.ai/$url"` with the complete URL including scheme. Check upstream warnings. For links inspect the original HTML or sitemap. For current facts check the live page, final URL and date. Exa can return cached content even with `--max-age-hours 0`.

Keep private URLs and login details out of public readers. Use the service’s own CLI or use-browser for authenticated pages.
