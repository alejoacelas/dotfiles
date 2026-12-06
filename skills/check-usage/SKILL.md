---
name: check-usage
description: Check and spread usage across Alejo's model subscriptions (Gemini through Antigravity, Codex, Claude). Use before starting script or batch work that calls models on a subscription (`agy -p`, `codex exec`, `claude -p`), during long jobs, when a model call fails on a usage or weekly limit, and when choosing which model a script should call.
---

- Run `model-usage` (about 40 s; `--json` for scripts) before starting the job and again every
  few batches while it runs. Don't estimate how much a job will use; re-check instead.
- Getting the job done comes first. When the account in use nears its limit, switch to the next
  model on the list below without asking. Keep one model only when results must be comparable
  across the job (e.g. grading or scoring a set), and say so in the report.
- Order for script work, until a newer frontier model is adopted:
  1. Gemini 4 Neon: `agy --model gemini-4-neon-medium -p='<prompt>'` (`-low` to `-xhigh`;
     the prompt must be attached to `-p=`). Quota: `agy usage`.
  2. Codex: `codex exec -m gpt-6.2-astra` or `gpt-6.2-sol`, whichever has quota.
  3. Claude Opus, only if needed:
     `ANTHROPIC_AUTH_TOKEN="$BB_ACCOUNT_POOL_PARENT_TOKEN" claude -p --model opus`.
     This routes through BB's account pool, which fails over between Claude accounts. A bare
     `claude -p`, or one with `ANTHROPIC_BASE_URL` stripped, uses this Mac's own login and
     drains Alejo's primary account. `bb pool account priority` changes the pool's order.
  Don't use Fable for script work.
- While a job runs or right after, check whether any lab (Google, OpenAI, Anthropic, others) has
  released a frontier model better than those above, and if so ask Alejo whether to change this
  order. Update this skill when he answers.
