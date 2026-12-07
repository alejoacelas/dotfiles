---
name: draft-as-me
description: Draft a message or post in Alejo's own voice by having another model predict what he would write from his desk, then put the draft on his docket. Use when Alejo plans to send something later and wants a draft now ("draft this for me", "what would I post about this", "make it a draft", "put a draft on the docket"), for a Slack post, a DM, an email or similar, including in the middle of other work when he says he'll share the result with someone.
---

# Draft as me

A second model (GPT Astra through Codex) reads `~/best/systems/desk` and predicts the
message Alejo would write. It is the setup from the eval in
`~/best/work/projects/2026-12-07-predict-slack-posts`: same prompt, same read-only run
inside desk, no global instructions and no style rules. In that eval Astra matched his
length and voice best and carried about half of his actual points, so the draft is a
starting point he edits.

```bash
python3 <this skill>/scripts/draft.py \
  --where "a new top-level post in the #too-much-ai channel of the AI Uplift for EA Slack" \
  --about "The eval results page: https://slack-post-eval.vercel.app" \
  --slug eval-results-post
```

- `--where` completes "Alejo is about to write …": the kind of message, the place and the
  recipient. `--about` is what he will share or say: the link, file or fact, in a line or
  two. Give facts only. Leave out tone, length and structure, and don't summarise the
  conversation: the model finds context in desk like any other.
- The script first saves this session (his prompts and your answers, tool calls by
  description) as `session.md` in the item's folder in desk, so the other model can read
  it alongside everything else. It finds a Claude Code session by itself; pass
  `--session <file.jsonl>` for another one, or `--no-session` to skip.
- It then writes the draft into a queued item, `requested/YYYY-MM/<date>-draft-<slug>/`,
  for the next docket (`--queue-date` for a later one, `--no-queue` to only print), and
  commits and pushes desk. Add `--people <slug>` for the recipient's `people/` file.
- Show Alejo the draft as it came back, unedited, and say which docket it is on. Never
  send it.

Change `prompt.md` here and the eval's copy together, so a draft stays comparable with the
eval's numbers.
