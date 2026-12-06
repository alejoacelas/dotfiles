---
name: messages
description: Read Alejo's Signal, WhatsApp and Telegram messages, and act on Telegram with his approval. Use for any question about what someone said, asked or sent him on a messaging app (he often names the wrong app), to find or summarise a chat, to check before saying a message wasn't sent or answered, or to send, mark read or archive in Telegram.
---

# Messages

Start with one search across all three apps, whichever app Alejo named:

```bash
msgs Lydia --since 2026-12-01
```

A name matches the person's or group's whole chat in both directions, as well as message
text. `msgs` reads the Signal archive (from 2 Nov 2026), the WhatsApp archive (from
5 Nov 2026) and Telegram live. It is on `PATH` on the Mac and for `agent` on the server.
The archives live on the server and the Mac copies them every 15 minutes. Read a chat in
full or go further back with the sources below. Set `SKILL_DIR` to this file's directory.

## Signal

`scripts/signal-archive.py --chat NAME` reads the archive. Before 2 Nov 2026, query the
Signal Desktop database on the Mac. It needs `sqlcipher` and has only what the app
synced while open:

```bash
python3 "$SKILL_DIR/scripts/signal-desktop.py" "SELECT id, name, profileFullName FROM conversations WHERE name LIKE '%Lydia%'"
python3 "$SKILL_DIR/scripts/signal-desktop.py" "SELECT datetime(sent_at/1000,'unixepoch','localtime'), type, body FROM messages WHERE conversationId='<id>' AND body IS NOT NULL ORDER BY sent_at DESC LIMIT 30"
```

## WhatsApp

`scripts/whatsapp-archive.py --chat NAME` reads the archive. Check its gaps before saying
something wasn't said:

- About 1 in 10 messages from 2 to 5 Dec 2026 couldn't be decrypted. `--gaps` shows them
  as `[couldn't decrypt]` with sender and time.
- It missed 6–9 Nov and 1–4 Dec 2026.
- Channel posts and statuses are patchy; `--status` includes statuses.

Before 5 Nov 2026, query the Mac app's database. It holds history since 2016, up to the
last time the app was open; `open -g -a WhatsApp` syncs it.

```bash
APP="$HOME/Library/Group Containers/group.net.whatsapp.WhatsApp.shared"
sqlite3 -readonly "file:$APP/ChatStorage.sqlite?mode=ro" "SELECT Z_PK, ZPARTNERNAME FROM ZWACHATSESSION WHERE ZPARTNERNAME LIKE '%name%'"
sqlite3 -readonly "file:$APP/ChatStorage.sqlite?mode=ro" "SELECT datetime(m.ZMESSAGEDATE+978307200,'unixepoch','localtime'), m.ZISFROMME, m.ZTEXT, i.ZMEDIALOCALPATH FROM ZWAMESSAGE m LEFT JOIN ZWAMEDIAITEM i ON i.ZMESSAGE=m.Z_PK WHERE m.ZCHATSESSION=<Z_PK> ORDER BY m.ZMESSAGEDATE DESC LIMIT 30"
```

Images and attachments are files under `$APP/Message/`, at the `ZMEDIALOCALPATH` shown
(`Media/<jid>/...`). In a group, `ZGROUPMEMBER` joins `ZWAGROUPMEMBER.Z_PK` for the sender.

## Telegram

`tg` reads Alejo's account without marking anything read; `tg --help` lists commands.
Commands that change anything need `--write` and run only on the Mac. Before `send`,
show Alejo the exact recipient and text and wait for his confirmation.

## Sending

Nothing can send Signal or WhatsApp messages. Setup and relinking:
[clerk's capabilities](/Users/alejo/best/systems/clerk/docs/capabilities.md#signal-and-whatsapp-linked-devices).
