---
name: find-tools
description: Find a connector, CLI, skill or feature for a task, check which tools work on this machine, or diagnose a missing command, unavailable service or failed tool. Use before saying a capability is unavailable or installing a replacement.
---

Run `agent-tools "task or service"` (or `python3 find.py` beside this file). It searches the local dotfiles checkout, including skills this client hasn't loaded. Read the matching instructions. Use the CLI's own `--help` and subcommand help for features beyond the examples. Also check the current client's connected tools.

- For a missing command, run `agent-tools --doctor "service"`. Distinguish a missing link, dependency or account from an upstream error. A broker credential marked readable hasn't passed a live check. Verify the requested operation with a small, permitted read.
- Fix a reproducible local defect within the task’s scope, test the failing operation again and report the change. Preserve partial results. Don't retry writes with unknown outcomes, change account permissions or spend beyond the task budget. Respect host restrictions even if a script exists here.
