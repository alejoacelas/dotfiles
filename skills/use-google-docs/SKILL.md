---
name: use-google-docs
description: Conventions and known pitfalls for Google Docs in Alejo's Drive. Use when creating a Google Doc, when replacing or rewriting the content of an existing doc or tab, or when suggesting edits or proposing changes to a doc rather than editing it directly.
---

Put each Google Doc you create in my personal Drive (`alejoacelas@gmail.com`) into the top-level folder it belongs to (Work, Calls, Know-how, Thinking, Life, Events, or a subfolder of one), never loose in My Drive's root. Create a subfolder when a group of docs needs one.

To turn markdown into a doc, import it with `gog docs create --file`. Drive's import indents every line of a quote and makes real code blocks, while `gog docs write --markdown` leaves a quote's first line unindented and turns a code block into shaded text. So to rewrite a doc that nobody else has opened or commented on, import a new doc and trash the old one. A doc that others already have keeps its link and comments only if you rewrite it in place, with the tab method below.

To propose an edit as a suggestion that the doc's owners accept or reject, use `gog-suggest` on alejo-m4: a build of gog's open PR #1355, used until gog ships the feature (review by 2027-01-08). Add `--suggest` to `docs edit`, `insert`, `update`, `find-replace`, `delete` or `format`, and list pending suggestions with `docs suggestions list`. Only `edit --suggest` has been tested live.

To replace a whole Google Docs tab, write the new content into a new tab, carry over any edits made to the original since your last write, then delete the original. Writing over a tab can keep its old formatting, such as turning every paragraph into a bullet.
