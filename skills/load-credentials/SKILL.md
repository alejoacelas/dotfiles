---
name: load-credentials
description: Where Alejo's API keys and cloud logins live and how to load them. Use when a task needs an API key, token or secret, sets up a `.env`, stores a new credential, or signs in to gcloud, Fly or Google.
---

- API keys live in 1Password. A project's `.env` is ignored by git and filled from 1Password.
- `op-agent` is the 1Password CLI signed in as this machine's agent account. It reads the `mac-agents` and `server-agents` vaults without prompting Alejo; use it without asking. Other items need `op --account my.1password.com`.
- Record each variable's 1Password location (account, vault, item, field) in the project's `AGENTS.md`.
- Alejo's personal Google identity is `alejoacelas@gmail.com`; `gcloud`, Fly (`FLY_PERSONAL_TOKEN`) and `gog` use it. Pick the identity from the project's context and pass it explicitly on every cloud write.
