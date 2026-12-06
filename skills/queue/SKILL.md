---
name: queue
description: Put something from the current session on Alejo's next morning docket, as a queued item in ~/best/systems/desk/requested/ with links to the work and a link that reopens this session in BB. Use when Alejo wants to decide or pick something up later rather than now: "queue this", "add this to my docket", "so I can pick tomorrow", "when I'm back", "remind me about this".
---

# Queue for the docket

The docket is the 08:00 London Slack DM from Clerk, the agent server's pipeline
(`~/best/systems/clerk`; see "Queued items" in its `docs/desk-pipeline.md`).
It lists every `requested/` item whose `queued:` date has arrived until the item has
`closed:`.

## Write the item

Read `~/best/systems/desk/AGENTS.md` for the shared frontmatter and naming rules. Then write
`~/best/systems/desk/requested/YYYY-MM/<today>-<slug>.md`:

```markdown
---
people: [<slugs from ~/best/systems/desk/people/, [] if none>]
projects: [<the project folder, if any: coaching, 2026-11-04-access-form, aim>]
why: Alejo asked on <date> to queue <what>, in one line
next: <the decision to take, verb-first> (do|skip|defer)
queued: <YYYY-MM-DD>
bb: <BB link>
bb_web: <BB web link>
---

Queued by Alejo from a <Claude Code|Codex> session on <machine> on <date>.

- <links: artifacts, docs, PRs, repositories, files>
- Session: [work on this in BB](<BB link>)

<two to five lines: what was done, what's left, what the decision depends on>
```

- `queued:` is today's date unless Alejo names a later one; the next docket shows any
  item whose date has arrived.
- `next:` is a recommendation he can take with one key, like a docket line.
- Session link: in a BB thread (`$BB_THREAD_ID` is set), `bb later link` prints `bb:`,
  which opens the thread in the BB app on the Mac that runs BB, and `bb later link --web`
  prints `bb_web:`, which opens it in a browser on his phone or another Mac; leave
  `bb_web:` out when that command says BB Connect is off. A session outside BB gets no
  session link: leave both lines and the Session bullet out.
- Link to files by their GitHub URL when the repository has a remote; a local path only
  opens on that machine.

## Commit

```bash
cd ~/best/systems/desk && git pull --no-rebase -q && git add requested && git commit -qm "Queue <slug> for the docket" && git push -q
```

Tell Alejo in one line what you queued and for which docket.
