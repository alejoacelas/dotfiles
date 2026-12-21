---
name: measure-reach
description: Estimate website traffic, monthly visits, pageviews and how big a site is on the internet. Compare the reach of domains or check first-party counts for our own site.
---

Use scripts beside this file. For sites we run, prefer first-party analytics. For `myea.blog`, run `python3 owned.py myea.blog` for recorded pageviews and post-link clicks. Keep the tracking period and metric clear.

On Vercel, check whether Web Analytics shows demo data. Observability counts CDN requests including crawlers, errors and assets. Report requests separately.

For public domains, run `python3 reach.py ycombinator.com exa.ai`. This sends the hosts to Semrush and Tranco. Use one serial batch. Read each JSON line even on exit 1. A 429 stops the batch.

- Quote rounded [Semrush estimates](https://www.semrush.com/kb/1512-traffic-and-market-market-overview) for a named month. Compare the same month. Visits can include repeat visitors. Approximate domain pageviews multiply visits by pages per visit in the latest month. Country shares are fractions.
- [Tranco](https://tranco-list.eu/methodology) ranks domain popularity. Lower numbers rank higher. Missing coverage means unknown. Never infer visits from rank or assign sitewide traffic to a post, a page, or a subdomain.
- For a specific video or social post, use use-youtube or use-x to get its own metrics.
