---
name: use-services
description: Use Airbnb to find stays, LinkedIn to look up people, Typeform to manage forms or review responses, Substack for public articles, or Marginal Revolution for recent posts. Use when any comes up during another task.
---

- Airbnb — `airbnb-pp-cli airbnb-listing search "Bucaramanga, Colombia" --city Bucaramanga --amenities 47 --checkin YYYY-MM-DD --checkout YYYY-MM-DD --adults 1 --all --json`. Drop filters you don't need. Exact city excludes nearby suggestions and cards missing a city. 47 means dedicated workspace. Check `airbnb-pp-cli airbnb-listing get ID --json` for amenities and inspect `photos_by_room` for daylight and desk placement. Compare `price_total` in the same currency for the same dates. The Mac has [a local patch](https://github.com/mvanhorn/printing-press-library/pull/2684). Check for `--city` before relying on pagination or nightly prices on another installation.
- LinkedIn — `linkedin search "NAME" --company "EMPLOYER" --json` finds candidates. Check the URL against the person's own site or employer. Namesakes are common. `linkedin profile URL --json` reads both Exa and HarvestAPI. Use `--source exa` or `--source harvest` for one. Both draw on the shared task budget. Use one when it suffices. Only Harvest returns recommendations given, and an empty section can mean extraction failed.
- Typeform — `typeform forms list --search "TITLE" --json` finds the form ID. Read questions with `typeform forms get ID --json` and submissions with `typeform responses list ID --completed --all --json`. Match answers by field ID. Ask before changing or deleting a form you didn’t create.
- Substack — `substack-reader-pp-cli read PUBLICATION/SLUG --no-store --json`. Check `access` and `full` before quoting `body_markdown`.
- Marginal Revolution — `marginalrevolution-pp-cli latest --limit 3 --json`.

For other services, look for an existing local CLI or try the [Printing Press library](https://github.com/mvanhorn/printing-press-library) with `npx -y @mvanhorn/printing-press-library install NAME --cli-only`. Add a service to the description only after comparing a real query with the source site. A passing doctor check can hide a blocked search.

Fix reproducible bugs in our tools, Printing Press CLIs and quiet projects promptly. Check recent contributions before changing an active project. For clear upstream bugs, prepare a small regression test and patch. Get approval before submitting a PR.
