---
name: messages
description: Find, read or summarize Signal, WhatsApp and Telegram messages, check whether someone replied, or send, mark read and archive on Telegram.
---

Use `msgs --help` for read-only search across all three apps. Alejo sometimes misremembers the app. If he limits the search to one, use only `scripts/signal-archive.py`, `scripts/whatsapp-archive.py` or `tg` with `--help` as appropriate.

Check [archive coverage](references/archives.md) for older messages, attachments or missing replies. A failed source or gap leaves the answer uncertain.

Signal and WhatsApp are read-only. Telegram reads leave messages unread. Changes require approval and `tg --write` on the main Mac. Before sending, show Alejo the exact recipient and text and wait for confirmation.
