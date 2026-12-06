---
name: use-slack
description: Read and act in Alejo's Slack workspaces (AI Uplift for EA by default) with the `slk` command-line tool, which uses his browser session and can do anything the Slack app can: history, threads, search, unreads and catch-up, posting, scheduling, files, canvases, lists, reminders, workflows, profile and status, admin, Slack AI, and huddles with audio and video. Use for any Slack lookup or action.
---

# Slack with slk

`slk` (source: `~/best/systems/slk`) calls the same internal methods the Slack web app
does, with Alejo's browser session. `slk --help` lists every command; each command's
`--help` has examples. `--json` gives raw output and goes before the command
(`slk --json call …`). `slk` runs on the Mac; the agent server doesn't have it.

- **Workspace:** AI Uplift by default. Others: `slk -w <subdomain> …`; `slk auth workspaces`
  lists them. Alejo left Impact Ops: read its history only when he asks, never send there.
  Its account (`-w impactopsworkspace`) is also the second test user for slk tests.
- **Auth:** `slk auth` shows who you are. Every error prints Slack's error code and a
  `hint` with the next step. Exit code 3 means the saved session stopped working: run
  `slk auth refresh` on the Mac (it reads fresh tokens from the agent Chrome), then retry.
- **Read-only:** set `SLK_READONLY=1` to make slk refuse anything that changes Slack.
- **Anything without a command:** `slk call <method> key=value …`. The method list with
  parameters and which token types work is `~/best/systems/slk/catalog/methods.json`.

Conversations take `#name`, `@person`, an ID or a permalink. Output shows names, and the
organisation for Slack Connect people.

```bash
slk catchup                         # unreads, mentions, threads with new replies, saved items due
slk history '#channel' -n 50 --threads
slk thread <permalink>
slk search 'from:@pablo in:#too-much-ai budget' --limit 300
slk --json search 'from:me after:2026-11-01 before:2026-12-01' --limit 1000   # everything Alejo posted
slk post '#channel' 'text' [--thread TS]   # also: schedule, edit, delete, react, upload
slk huddle join '#channel' && slk huddle record out.wav --seconds 60 && slk huddle leave
```

## Sending

Posting, reacting, editing, inviting and anything else other people can see is an
external side effect. When Alejo's request already says where to post and what, do it.
Otherwise show him the exact destination and final text and get his confirmation
immediately before running it.
