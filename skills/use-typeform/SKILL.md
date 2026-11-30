---
name: use-typeform
description: Read and manage Alejo's Typeform account with the `typeform` command-line tool, which wraps Typeform's REST API. Use when he asks to create, change or inspect a Typeform form, read or export its responses, or work with Typeform workspaces, themes, images or webhooks.
---

# Typeform

`typeform` is on `PATH` on the Mac (`bin/typeform` in dotfiles). It fetches its token
through `op-agent`, or uses `TYPEFORM_TOKEN` when set. `--help` works on every command;
`--json` prints the raw API response.

```bash
typeform forms list
typeform forms get jMXZ2JpV                       # fields with their ids and refs
typeform forms quick --title "Check-in" -q "long_text:What went well?" \
  -q "multiple_choice:How was it?|Good|Okay|Bad" --required
typeform forms create form.json                   # full definition; '-' reads stdin
echo '[{"op":"replace","path":"/title","value":"New"}]' | typeform forms patch <id>
typeform responses list <form> --since 2026-11-01 --all
typeform responses export <form> --format csv -o responses.csv
typeform api GET /forms/<id>/messages             # any endpoint the commands don't wrap
```

`forms update` replaces the whole definition (PUT): start from `typeform --json forms get`.
Deletes need `--yes`. Several forms are in real use, such as `jMXZ2JpV` (anonymous
coaching feedback): ask Alejo before changing or deleting a form you did not create.

The current token cannot delete responses, write workspaces, themes or images, or use
webhooks at all; those commands return HTTP 403 until a token with more scopes replaces it.
