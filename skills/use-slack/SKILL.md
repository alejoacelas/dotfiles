---
name: use-slack
description: Look up or act on Slack messages, channels, threads, unreads, files, canvases, huddles and workspace settings, including during other tasks.
---

On the main Mac use `slk --help`. For reads use `SLK_READONLY=1 slk --json COMMAND`. On the agent server only approved read methods are available through `http://127.0.0.1:8790/slack-ai-uplift/METHOD`. Check the response’s `ok` field.

Default to AI Uplift for EA. Use `slk auth workspaces` to check other workspaces. Read Impact Ops only when Alejo asks and never send there.

Drafting leaves Slack untouched. Require explicit approval for anything others can see, including reactions and edits. Unless Alejo already authorized the exact destination and content, show both and wait for confirmation.
