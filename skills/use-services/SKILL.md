---
name: use-services
description: Use X (Twitter) through Grok Bot to read my timeline, bookmarks, likes, lists and threads or search posts, Airbnb to find stays, LinkedIn to look up people, GitHub to inspect repositories, YouTube for transcripts, Substack for public articles, or Marginal Revolution for recent posts. Use whenever one comes up during another task, unless a dedicated skill covers it.
---

- X — On alejo-m4 use `grok timeline --limit 10`, `grok bookmarks`, `grok likes`, `grok list ID`, `grok user HANDLE`, `grok search "from:HANDLE"` or `grok thread POST_URL` for JSON. `grok ask "QUESTION"` handles open-ended X research. For slow jobs add `--no-wait`, then `grok reply ID` (add `--json` for posts). Replies come from a model with write tools instructed to read only. Grok can truncate long posts and mix up reposts. Before quoting, check the original or use `grok post PUBLIC_URL` to look up the full text via FxTwitter, which receives the post ID. Keep IDs as strings.
- Airbnb — `airbnb-pp-cli airbnb-listing search "Bucaramanga, Colombia" --city Bucaramanga --amenities 47 --checkin YYYY-MM-DD --checkout YYYY-MM-DD --adults 1 --all --json`. Drop filters you don't need. Exact city excludes nearby suggestions and cards missing a city. 47 means dedicated workspace. Check `airbnb-pp-cli airbnb-listing get ID --json` for amenities and inspect `photos_by_room` for daylight and desk placement. Compare `price_total` in the same currency for the same dates. The Mac has [a local patch](https://github.com/mvanhorn/printing-press-library/pull/2684). Check for `--city` before relying on pagination or nightly prices on another installation.
- LinkedIn — `linkedin search "NAME" --company "EMPLOYER" --json` finds candidates. Check the URL against the person's own site or employer. Namesakes are common. `linkedin profile URL --json` reads both Exa and HarvestAPI. Use `--source exa` or `--source harvest` for one. Both cost money. Only Harvest returns recommendations given, and an empty section can mean extraction failed.
- GitHub — `gh repo view OWNER/REPO --json name,url,description`.
- YouTube — `youtube-pp-cli youtube videos-transcript VIDEO_ID --no-cache --format json` returns timed captions.
- Substack — `substack-reader-pp-cli read PUBLICATION/SLUG --no-store --json`. Check `access` and `full` before quoting `body_markdown`.
- Marginal Revolution — `marginalrevolution-pp-cli latest --limit 3 --json`.

For other services, look for an existing local CLI or try the [Printing Press library](https://github.com/mvanhorn/printing-press-library) with `npx -y @mvanhorn/printing-press-library install NAME --cli-only`. Add a service to the description only after comparing a real query with the source site. A passing doctor check can hide a blocked search.

Fix reproducible bugs in our tools, Printing Press CLIs and quiet projects promptly. Check recent contributions before changing an active project. For clear upstream bugs, prepare a small regression test and patch. Get approval before submitting a PR.
