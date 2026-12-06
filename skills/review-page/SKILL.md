---
name: review-page
description: Build a web page where Alejo reviews a batch of items (outputs, findings, test results, emails, options) and records picks, grades or comments for the agent to act on. Use when he asks for a review page, review site or review artifact, or when he will pick, grade or comment on many items.
---

# Review page

The page lets Alejo make many judgments quickly and get them back to the agent in a
form it can act on. A good page lets him get through every item fast, without
leaving the page, and keeps every decision he makes.

## Principles

- **Make the first view the home.** Everything on the page is reached from the
  first view and returns to it: it shows what he needs to choose where to look,
  and the rest opens from it in place, in a side panel or over the page, on click
  or hover. Not everything has to be visible on landing. Toggles may change what
  the first view shows.
- **Keep evidence one step away.** Put the source excerpt, example output or detail
  behind that click or hover, on the item it supports. Point links at the exact
  spot in the source.
- **Make it keyboard-first.** Give the arrow keys a role where you can. Assign
  three to six other hotkeys when there are actions he'll repeat, and show the
  keys on the page. When items sit in groups (people, then each person's
  items), ↑ ↓ move between items and ← → between groups.
- **Give items and views persistent links.** Ideally each item and each view has its
  own address, so a link reopens the page on that item in that view.
- **Send his decisions back to the agent.** Save picks and comments where the agent
  can read them, tied to the item they belong to. Items he commented on get handled
  on the next pass. Move to the next item the moment he presses a key and
  save in the background, so fast presses never overwrite each other; mark an item
  whose save failed.
- **Put the most important items first.** Sort by surprise, risk or disagreement so
  stopping early loses the least.
- **Show a realistic mock first when a long run will fill the page.** Show it with a
  few real or faithful items before the run, then show results as they arrive.

## Serving and saving

Use `serve.py` from this skill's folder instead of writing a server. Put `index.html`
and `items.json` (a list of objects with an `id`) in one folder, then:

```bash
python3 "$SKILL_DIR/serve.py" <folder> --port <port> --detach   # prints the address; --stop ends it
```

- `GET /api/state` returns `{items, answers}`; the page loads both, so a reload shows
  what he already answered.
- `POST /api/answer` with `{"id": ..., "grade": ..., "comment": ...}` (any fields) merges
  them into `answers.json` in that folder; `null` removes a field. Read his decisions
  from that file.
- `--detach` keeps the server alive after your turn ends; a server started as a
  background task gets killed. In BB, give him the link from `bb connect expose <port>`.

## Conventions

- Hardcode light mode: the page looks the same whatever the system theme.
