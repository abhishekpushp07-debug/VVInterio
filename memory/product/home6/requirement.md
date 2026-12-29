# HOME · Phase H6 — Live readiness and rollout

Phase version: home6-v1 · Programme: [../plan_home.md](../plan_home.md) (H6 pockets 1–25) · Delivered: H1–H4 web (it184, it185, it100, it186) and H5 phone app (it187 9/0; real-device checks pending).

## Goal
Make Home safe and easy for the Owner to run on production:
- a site self-check
- tolerant message handling
- the security review
- a plain "How Home works" guide
- the Pearl/other model rollout
- production notes and the presentation package refresh
- a final focused regression

## Requirements
- REQ-3146 [event] When an Owner or Designer taps "Test my site" on a model/tower Home link box, the system shall run each VV Connect check live and show ✓ or ✗ with a plain fix line for each ✗:
  - loads in a frame
  - ready
  - spaces
  - features
  - state on change
  - capture reply valid
  - picture size
  - swatches
  - open link
  - open space
  - theme applied (site echoes `themed:true` in its next state, if it supports it; otherwise "can't tell")
- REQ-3147 [always] The system shall accept small variations in VV Connect messages: colours as [name, hex] pairs, hex without #, `space` as a string, missing story, and finishes without swatches. It never crashes and never saves bad data. (interpreted)
- REQ-3148 [unwanted] If a saved Home link points to this app's own domain, or to localhost/private addresses, then the system shall refuse it in production. Only the test T-site is allowed, in preview test mode. (security: same-origin frames could reach the app)
- REQ-3149 [always] The system shall serve the TEST-ONLY T-site, deny and hang pages only in preview test mode, and return 404 on production. (interpreted)
- REQ-3150 [always] The system shall frame Home sites with the narrowest sandbox that still works (scripts, the site's own origin, forms, popups only if the site needs them) and with no top navigation.
- REQ-3151 [always] The system shall rate-limit capture saves and screenshot uploads per meeting (e.g. 30 per minute) and refuse the excess with a plain message and a Ref.
- REQ-3152 [always] The system shall keep Zoom TV pictures in memory only (15 min) and never write them to disk or storage.
- REQ-3153 [always] The system shall keep removed (un-hearted) Home design pictures 30 days for Undo/History, then let the existing cleanup remove them unless a confirmed version holds them.
- REQ-3154 [always] The system shall show the Owner a Studio page "How Home works" with:
  - paste a link on a tower/model
  - Copy instruction / Copy update into ChatGPT
  - Test my site
  - matching spaces
  - what ♥, Zoom and Notes do
  - how designs reach the PDF
  - what to do when something shows a Ref
- REQ-3155 [always] The system shall list every VV tower and model with its Home status in that page: no link / not connected / connected / update available. This is the rollout board for Pearl, Aqua, Marine, Aries and Orion.
- REQ-3156 [always] The system shall add a Home section to Book health / Live setup: total Home links, connected count, last capture time, and errors in the last 7 days.
- REQ-3157 [always] The system shall include Home in the production pack notes: no new keys or environment values, fonts.css CORS, and the frame origins.
- REQ-3158 [always] The system shall refresh the presentation-module package (PKG1) with the Home code and a docs chapter on Home and VV Connect, then push it to the private GitHub repo `abhishekpushp07-debug/vv-presentation-module` as a new commit, with 0 leaks (same scan as PKG1).
- REQ-3159 [always] The system shall pass a focused release regression by area: Present chapters, Heart, Summary, Confirm, PDF (3 books + health), TV, Copy, EDIT1, IND4 kept (switch ON), Home H1–H4 suites, the phone app checks.

## Quality
- Q-3043 Tag: Home.Safety.SameOrigin · Scale: Home links accepted on production that resolve to our own or private origins · Must: 0
- Q-3044 Tag: Pkg.Leaks · Scale: secrets/real names/phones/emails/assets in the refreshed package · Must: 0
