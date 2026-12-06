---
name: use-browser
description: Drive Alejo's signed-in Chrome with `agent-chrome`. Use for any task that needs a real browser: reading or acting on a site behind a login, clicking through a page, taking a screenshot, or testing a page or app you built.
---

- `agent-chrome <session> <agent-browser command>` drives a Chrome on `mac-air-2` that stays signed in to the sites of Alejo's everyday Chrome. `agent-chrome x skills get core` prints the command guide.
- Other agents use this Chrome at the same time. Work only in tabs you opened, under a session name unique to your task, and leave none of your tabs open when you finish. Never run `close`.
- If a site isn't signed in there, try the other connected browsers (Claude in Chrome) and carry on without asking. Ask Alejo to sign in only if none is signed in.
- A step that needs Alejo himself (signing in, 2FA, a confirmation) happens in the browser on the Mac he is working on.
