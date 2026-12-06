---
name: use-other-machines
description: How to work on Alejo's other machines. Use when a task runs on the agent server or the other Mac: working as the server's `agent` user, giving the server an API key, or starting a Claude session over SSH.
---

- On the server, work as the `agent` user (`sudo -iu agent`).
- Its `gh`, `gog` and git pushes go through a credential broker. To give it an API key, add a broker route ([agent user setup](/Users/alejo/best/systems/server/docs/setup.md#agent-user)).
- Over SSH a Mac can't read the keychain, so Claude started there is not logged in.
- What works: start it inside `tmux` with `op-agent run --no-masking`, injecting `CLAUDE_CODE_OAUTH_TOKEN` from `op://mac-agents/6drosdmzu2qb3jefhsh3d5b7dy/credential`. Masking breaks Claude's terminal display.
