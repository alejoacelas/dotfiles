# Archive coverage and older messages

Use the scripts relative to the messages skill directory. Set `SKILL_DIR` to that directory. The Mac copies the server archives every 15 minutes. Check the server for recent messages.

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

For setup and relinking see [clerk's capabilities](/Users/alejo/best/systems/clerk/docs/capabilities.md#signal-and-whatsapp-linked-devices).
