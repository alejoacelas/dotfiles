---
name: organize-folders
description: Conventions for creating, moving and archiving folders under ~/best. Use when starting a new project or org folder, retiring or archiving a folder or tool, moving work between top folders, or making a folder public.
---

- Undated folders are ongoing parts. One-off efforts, and ones no longer actively changed, are `projects/YYYY-MM-DD-name`. Org work is `orgs/<company>/YYYY-MM-name`, and each org is its own repository.
- `proj` creates these folders, and the repository for a new org. `proj --help` shows the forms.
- Retired or finished work goes to `archive/YYYY-MM/`, by the month in the folder's name.
- Before archiving a tool, stop anything that runs it.
- An undated folder whose `AGENTS.md` has a `Purpose:` line defines a desk tag. Use the `desk-tags` skill when creating, moving or archiving one.
- Public project folders are copied to their own public repositories on every push, as listed in each repository's `.github/mirrors.txt`.
