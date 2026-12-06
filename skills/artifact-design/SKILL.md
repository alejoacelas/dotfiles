---
name: artifact-design
description: Design rules for any web page built for Alejo, such as a local HTML page, a tool, a mockup or a site. Load before writing one.
---

# Page design

Follow, in this order: the user's words; the look of whatever the page shows or belongs to (a
product it mocks or prototypes, a screenshot, the project's own styles); then your own choices.
When the page mocks or prototypes an existing product, match that product's look across the whole
page and add no design of your own: no new fonts, no light/dark switching, no decorative layout.

Otherwise make the page simple and carefully made, with generous spacing, a clear
hierarchy and nothing crowded:

- System fonts unless asked otherwise; one accent color.
- Lay out with flex or grid and `gap`. The page never scrolls sideways and works about 400px wide.
- What the reader needs first is visible when the page loads; detail may open in place.
- Keyboard focus is visible; motion respects `prefers-reduced-motion`.
- Copy is plain and names things as the reader knows them.
- Numbering, labels and dividers only where they say something true about the content.

When publishing a claude.ai Artifact, also follow the Artifact tool's own rules; state
that must persist or be shared needs the `artifact-capabilities` skill.
