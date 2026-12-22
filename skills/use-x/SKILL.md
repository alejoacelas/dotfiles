---
name: use-x
description: Search X (Twitter), read a tweet, article, thread or timeline, check followers or post engagement, rank posts, or access Alejo’s bookmarks, likes and lists. Use for X links during research.
---

Use `xread --help`. Run `xread doctor` before a public batch. Use the operations that pass. Public reads send IDs or handles to FxTwitter. Prefer these over Grok.

Rank only recovered posts. State coverage and treat missing views as unknown. Verify quotations against the original.

For private data or missing threads, check `xread usage` and use the guarded Grok commands on alejo-m4. A Grok run uses about the same share of the week's flat-rate allowance whatever it returns (a search about 1.85%, a thread 0.35%; `xread usage` shows the current figures), so cover several handles or topics in one search with `OR` instead of one run each. Stop on a pause or timeout. The standalone Grok CLI bypasses the tracker.
