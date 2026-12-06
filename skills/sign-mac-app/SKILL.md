---
name: sign-mac-app
description: Sign a macOS app so its privacy permissions survive rebuilds. Use when building or rebuilding a macOS app that needs Accessibility, Screen Recording, microphone, camera or similar grants, or when an app loses a permission after a rebuild.
---

Sign macOS apps requiring Accessibility, Screen Recording, microphone, camera or similar grants with a stable local identity. Ad-hoc signatures change identity on each build, leaving enabled privacy toggles that the rebuilt app cannot use. Fail the build when its expected signing identity is missing; never silently fall back to ad-hoc signing.
