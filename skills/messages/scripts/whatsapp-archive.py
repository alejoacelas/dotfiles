#!/usr/bin/env python3
"""Print messages from the WhatsApp archive the agent server writes (copied to the Mac).

  whatsapp-archive.py -n 20                    # the 20 newest messages, all chats
  whatsapp-archive.py --chat "Book club"       # one chat: a person's or group's name, a number or a jid
  whatsapp-archive.py --since 2026-12-01 --json
  whatsapp-archive.py --chat "Book club" --gaps # also mark messages the server couldn't decrypt

Names come from the archive (group subjects, senders' own display names) and, on the
Mac, from the WhatsApp app's database, which holds the names Alejo sees in the app.
"""
import argparse, datetime, glob, json, os, sqlite3

from archive_status import check

ARCHIVE = os.path.expanduser("~/.local/share/whatsapp-archive")
APP_DIR = os.path.expanduser("~/Library/Group Containers/group.net.whatsapp.WhatsApp.shared")
NOISE = {"messageContextInfo", "senderKeyDistributionMessage"}


def records():
    for path in sorted(glob.glob(f"{ARCHIVE}/messages-*.jsonl")):
        with open(path) as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


def app_names():
    """jid -> the name the Mac app shows: address-book name first, then the chat's name,
    then the person's own display name. Empty off the Mac."""
    queries = (  # lowest priority first; later ones overwrite
        ("ChatStorage.sqlite", "SELECT ZJID, ZPUSHNAME FROM ZWAPROFILEPUSHNAME"),
        ("ChatStorage.sqlite", "SELECT ZCONTACTJID, ZPARTNERNAME FROM ZWACHATSESSION"),
        ("ContactsV2.sqlite", "SELECT ZWHATSAPPID, ZFULLNAME FROM ZWAADDRESSBOOKCONTACT"),
        ("ContactsV2.sqlite", "SELECT ZLID, ZFULLNAME FROM ZWAADDRESSBOOKCONTACT"),
    )
    names = {}
    for db, sql in queries:
        path = os.path.join(APP_DIR, db)
        if not os.path.exists(path):
            continue
        try:
            rows = sqlite3.connect(f"file:{path}?mode=ro", uri=True).execute(sql).fetchall()
        except sqlite3.Error:
            continue
        names.update({j: n for j, n in rows if j and n})
    return names


def text_of(m):
    """A readable line for one message's content, or None for protocol traffic."""
    if m.get("conversation"):
        return m["conversation"]
    if (m.get("extendedTextMessage") or {}).get("text"):
        return m["extendedTextMessage"]["text"]
    for kind, label in (("imageMessage", "image"), ("videoMessage", "video"),
                        ("documentMessage", "document"), ("audioMessage", "voice note"),
                        ("stickerMessage", "sticker"), ("contactMessage", "contact card"),
                        ("locationMessage", "location")):
        if kind in m:
            body = m[kind] or {}
            extra = body.get("caption") or body.get("fileName") or body.get("displayName") or ""
            return f"[{label}] {extra}".strip()
    for wrap in ("ephemeralMessage", "viewOnceMessage", "viewOnceMessageV2", "documentWithCaptionMessage"):
        inner = ((m.get(wrap) or {}).get("message"))
        if inner:
            return text_of(inner)
    if "reactionMessage" in m:
        emoji = (m["reactionMessage"] or {}).get("text")
        return f"[reacted {emoji}]" if emoji else None  # an empty reaction removes one
    for poll in ("pollCreationMessage", "pollCreationMessageV2", "pollCreationMessageV3"):
        if poll in m:
            return f"[poll] {(m[poll] or {}).get('name', '')}"
    edited = ((m.get("protocolMessage") or {}).get("editedMessage"))
    if edited:
        t = text_of(edited)
        return f"[edited] {t}" if t else None
    return None


def ts_of(r):
    ts = r.get("messageTimestamp")
    return ts.get("low", 0) if isinstance(ts, dict) else int(ts or 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("doctor", nargs="?", choices=["doctor"], help="Check availability without reading messages")
    p.add_argument("--chat", help="part of a chat's name, a number or a jid")
    p.add_argument("--since", help="YYYY-MM-DD, local time")
    p.add_argument("-n", type=int, help="only the newest N messages")
    p.add_argument("--gaps", action="store_true",
                   help="show messages from others that the server couldn't decrypt")
    p.add_argument("--status", action="store_true", help="include status updates")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    check(ARCHIVE, a)
    since = datetime.datetime.fromisoformat(a.since).timestamp() if a.since else 0

    names, push, msgs, failed = {}, {}, {}, {}
    for r in records():
        kind = r.get("kind")
        if kind in ("chat", "contact"):
            n = r.get("name") or r.get("notify") or r.get("verifiedName")
            if n and r.get("id"):
                names[r["id"]] = n
            continue
        if kind not in ("message", "history"):
            continue
        key = r.get("key") or {}
        mid = key.get("id")
        if not mid:
            continue
        if r.get("pushName") and not key.get("fromMe"):
            for j in (key.get("participant"), r.get("participant"), key.get("participantAlt"), key.get("remoteJidAlt"),
                      None if key.get("remoteJid", "").endswith("@g.us") else key.get("remoteJid")):
                if j:
                    push[j] = r["pushName"]
        content = {k: v for k, v in (r.get("message") or {}).items() if k not in NOISE}
        if content:
            msgs[mid] = r  # a later copy (a retry that decrypted, or an edit) wins
        elif r.get("messageStubType") == 2 and not key.get("fromMe"):
            failed.setdefault(mid, r)
    names.update(app_names())

    def chat_name(jid):
        return names.get(jid) or push.get(jid) or jid

    rows = []
    for mid, r in list(msgs.items()) + [(i, r) for i, r in failed.items() if i not in msgs]:
        key = r["key"]
        jid = key.get("remoteJid", "")
        if jid == "status@broadcast" and not a.status:
            continue
        decrypted = mid in msgs
        if not decrypted and not a.gaps:
            continue
        text = text_of(r.get("message") or {}) if decrypted else "[couldn't decrypt]"
        if not text:
            continue
        ts = ts_of(r)
        if ts < since:
            continue
        chat = chat_name(jid)
        if a.chat and a.chat.lower() not in f"{chat} {jid} {key.get('remoteJidAlt', '')}".lower():
            continue
        if key.get("fromMe"):
            sender = "Alejo"
        elif jid.endswith("@g.us"):
            who = key.get("participant") or r.get("participant") or ""
            sender = r.get("pushName") or names.get(who) or names.get(key.get("participantAlt")) or who
        else:
            sender = r.get("pushName") or chat
        rows.append({"time": datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M"),
                     "ts": ts, "chat": chat, "jid": jid, "from": sender, "text": text})
    rows.sort(key=lambda r: r["ts"])
    if a.n:
        rows = rows[-a.n:]
    for r in rows:
        r.pop("ts")
        print(json.dumps(r, ensure_ascii=False) if a.json
              else f"{r['time']} | {r['chat']} | {r['from']}: {' '.join(r['text'].split())}")


main()
