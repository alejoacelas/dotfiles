---
name: create-skill
description: Alejo's conventions for writing a skill. Use when creating, renaming, splitting or editing a skill for Claude Code or Codex, or when moving instructions out of an AGENTS.md into one.
---

- Skills live in `~/best/systems/dotfiles/skills/`, shared by Claude Code and Codex, or in the private `private-skills/` checkout. Run dotfiles' `bin/install.sh` after adding one. Dotfiles' `AGENTS.md` covers client-specific exceptions.
- The name starts with a verb: `use-slack`, `sign-mac-app`.
- The description says when to use the skill, in the words of the tasks that should load it, including the moments in the middle of other work.
- Keep it minimal. A skill holds conventions (how we do it here), checks worth doing on top of what the agent planned, tricks offered as options, and scripts where one faithfully implements a fixed procedure.
- State the outcome and the constraint, and leave the route to the agent. Prescribe a route only when it is known to be needed, and say why.
- Test it in a clean session: it loads on a realistic prompt that doesn't name it, and the agent does the task better with it.
