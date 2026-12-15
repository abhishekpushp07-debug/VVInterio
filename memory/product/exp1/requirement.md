# EXP1 — Marine Experience Centre integration (preview only)

Version: exp1 (Dec 16 2026). Source: second developer's add-only patch `Marine_01_Emergent_Patch.zip`, staged at `/tmp/marine/x/` (CHANGES.md, manifest.json, frontend/src/experience/, frontend/public/experience/). Coordination: [../coordination_experience.md](../coordination_experience.md). Journeys: [journeys.md](journeys.md).

Owner-approved instruction (Dec 16):
- Integrate code only.
- No heavy media in Emergent storage and no `/api/experience/media` endpoint yet.
- Use a configurable `mediaBase`, with no hard-coded media endpoint.
- Release switch off / marine / all, OFF by default, Marine on in preview only.
- Graceful states while media is unavailable.
- Existing Present links stay as they are.
- No production deploy.

## Goal
`/experience/marine/*` runs inside the VV app as a lazy, isolated public section. It is controlled by an Owner switch and reads every media file from one configurable `mediaBase`. Nothing existing changes.

## Functional requirements
- REQ-1053 [always] The system shall copy only `frontend/src/experience/**` and `frontend/public/experience/**` from the patch, add-only.
- REQ-1054 [always] The system shall load the experience through one lazy route `/experience/*` outside SiteShell and the staff catch-all.
- REQ-1055 [always] The system shall give the Owner a setting "Experience Centre" with values Off / Marine / All, default Off.
- REQ-1056 [state] While the switch is Off, the system shall show the normal public 404 on every `/experience` path and hide the public menu link.
- REQ-1057 [state] While the switch is Marine or All, the system shall serve `/experience` and `/experience/marine/*` with deep-link refresh working.
- REQ-1058 [always] The system shall build every media URL as `<mediaBase>/<file>` from one Owner setting `mediaBase` (plus an optional env default). The hard-coded `/api/experience/media/marine/` mount in `paths.js` is replaced by it.
- REQ-1059 [unwanted] If `mediaBase` is empty or a file fails to load, then the system shall show a calm branded "This view is being prepared — please check back soon" state, never a broken player, a blank page or an app HTML fallback.
- REQ-1060 [always] The system shall show the public menu link "Experience Centre" only when the switch is on, and add sitemap entries only for enabled pages.
- REQ-1061 [always] The system shall upload no Marine media to Emergent storage and build no `/api/experience/*` backend route in this phase.
- REQ-1062 [always] The system shall keep the experience free of staff sessions, private APIs, family data and redirects to the old hosted tour.
- REQ-1063 [always] The system shall leave Present, existing tour/film links, flat assignments, Families, payments, bookings and auth unchanged, with no new dependencies and no global CSS changes.
- REQ-1064 [always] The system shall keep the experience CSS scoped so it does not change any other page, and keep other pages' CSS from breaking the experience. (interpreted)

## Quality
```
Q-993  Tag: Isolation     Scale: visual diffs on 10 existing public/staff pages with the switch on vs before   Meter: screenshots   Must: 0   Plan: 0
Q-994  Tag: Bundle        Scale: KB added to the main (non-experience) JS/CSS bundles   Meter: build stats   Must: ≤5   Plan: ≤2
Q-995  Tag: Switch        Scale: /experience paths reachable while Off (incl. direct visits and refresh)   Meter: e2e   Must: 0   Plan: 0
Q-996  Tag: Graceful      Scale: broken / blank / error screens across all experience routes with mediaBase empty   Meter: e2e   Must: 0   Plan: 0
Q-997  Tag: Device        Scale: layout breaks at 390 px Android (signed-out) and 1440 px private window   Meter: screenshots   Must: 0   Plan: 0
```
