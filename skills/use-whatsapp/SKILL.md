---
name: use-whatsapp
description: Read Alejo's WhatsApp messages, from the archive the agent server keeps (5 Nov 2026 onward, on the server and copied to the Mac) and the WhatsApp Mac app's database (older history). Use when he asks what someone said or asked on WhatsApp, wants a WhatsApp chat found or summarised, or a task needs to check WhatsApp before saying a message wasn't sent or answered.
---

# WhatsApp

Read-only: nothing here can send, and agents never send WhatsApp messages. Set
`SKILL_DIR` to the directory containing this file.

## From 5 Nov 2026: the archive

The agent server is a linked device of Alejo's account and appends what it receives
every 15 minutes to `~/.local/share/whatsapp-archive/messages-YYYY-MM.jsonl`. The Mac's
launchd job `com.alejoacelas.clerk.mirror-archives` copies it to the same path on the
Mac every 15 minutes. It includes what Alejo sends from his phone.

```bash
python3 "$SKILL_DIR/scripts/archive.py" -n 30                  # newest 30, all chats
python3 "$SKILL_DIR/scripts/archive.py" --chat "Book club" --since 2026-12-01
python3 "$SKILL_DIR/scripts/archive.py" --chat "+44 7700" --json
```

`--chat` matches a chat's name, a number or a jid. Messages Alejo sent show as from
`Alejo`. On the Mac, names come from the WhatsApp app (his address book first), so they
match what he sees; on the server, from the archive alone, so more show as raw ids.
`msgs QUERY` on the server searches this archive together with Signal and Telegram.

Know its gaps before saying something wasn't said:

- Some messages arrived but couldn't be decrypted, about 1 in 10 from 2 to 5 Dec 2026
  (fixed by relinking), in direct chats as well as groups. `--gaps` shows them
  as `[couldn't decrypt]` with the sender and time, so an answer can say a message
  exists that the archive can't read.
- It missed 6–9 Nov and 1–4 Dec 2026, when the receiver wasn't working.
- Posts in channels (newsletters) and status updates are patchy; `--status` includes
  statuses.

Each raw line is one Baileys event, tagged `kind`: `message` (live), `history` (history
sync), `chat` or `contact` (names).

## Before 5 Nov 2026: the Mac app

The WhatsApp Mac app's database has Alejo's full history since 2016, but only up to the
last time the app was open; `open -g -a WhatsApp` syncs it in the background. Read it
read-only:

```bash
DB="$HOME/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite"
sqlite3 -readonly "file:$DB?mode=ro" "SELECT Z_PK, ZPARTNERNAME, ZCONTACTJID FROM ZWACHATSESSION WHERE ZPARTNERNAME LIKE '%name%'"
sqlite3 -readonly "file:$DB?mode=ro" "SELECT datetime(ZMESSAGEDATE+978307200,'unixepoch','localtime'), ZISFROMME, ZTEXT FROM ZWAMESSAGE WHERE ZCHATSESSION=<Z_PK> AND ZTEXT IS NOT NULL ORDER BY ZMESSAGEDATE DESC LIMIT 30"
```

`ZMESSAGEDATE` counts seconds from 2001. In a group, `ZGROUPMEMBER` joins
`ZWAGROUPMEMBER.Z_PK` for the sender. `ZWAMESSAGE.ZSTANZAID` equals the archive's
`key.id`, which lets the two be compared.

Setup, relinking and the receiver: [clerk's capabilities](/Users/alejo/best/systems/clerk/docs/capabilities.md#signal-and-whatsapp-linked-devices).
