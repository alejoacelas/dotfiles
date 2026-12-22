---
name: angled-search
description: Find organisations, people, products or writing similar to an idea, project or document, where "similar" could mean several things. Use when Alejo asks who else is working on something, for analogs, competitors, precedents or prior art, when he says results for such a search were bad, or when he asks for an "angled search".
---

A search for things "similar to X" fails when sent as one query in Alejo's own words: X is
similar to other things in several ways, and the matching pages use their own vocabulary.

- Read the source (document, thread, description) and list the angles: the separate ways
  something could count as similar. Usual ones are same customers, same mechanism, same
  way of delivering it, same community or funding model, and writing that makes the same
  argument. Use the ones that fit and add others the source suggests.
- Write one query per angle as a description of what a matching page says about itself,
  in the words that organisation or author would use. Drop Alejo's private terms.
- Search every angle (`search-web`) before asking him anything. He chooses between angles
  faster by reacting to results than by specifying upfront.
- Report grouped by angle, with one sentence per result on what it does, taken from its
  own page, and a link. Say which angles returned nothing useful.
- Ask which angles to go deeper on. For those, the aim is every item that fits: write the
  angle as explicit criteria and check each candidate against them. Exa Agent
  (`exa-pp-cli agent create-run`, fixed `effort` for a fixed price) builds such lists.
