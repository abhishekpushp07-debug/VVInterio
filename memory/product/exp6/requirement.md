# EXP6 — Marine handoff 006 + walkthrough media inside VV

Version: exp6 (20 Dec 2026). Side track of [../plan_present2.md](../plan_present2.md) (CTO decision "Walkthroughs move inside VV", Phase 6 prep). Builds on E4 (Experience viewer in `frontend/src/experience`, mediaBase empty; plan_master E4.1–E4.8, T1.x) and TOUR1.

## Inputs (owner uploads, 20 Dec) — in `/app/memory/product/exp/incoming/`
- `Marine_006_Emergent.zip` (+ PDF): ChatGPT's small handoff — `rotation.diff` → `spatial/controls.js`, `help.diff` → `spatial/index.jsx`, `help.css` + `compact.css` appended once to `centre.css` after the 005 short.css rules. SHA256SUMS inside verified OK.
- `Marine_Studio_008.zip`: ChatGPT's owner-only studio snapshot (do NOT merge wholesale). It contains `Marine_Website_Kit_01.zip` with `ES/data/manifest.json` (schema v2, 41 assets, 61 files, 184,382,924 bytes, sha256 per file: 8 panos day/night, gallery, plan, residence.glb, walk.glb, route.json, films, PDFs).

## Owner's words
- "Alag se website bana kar kya fayda" (20 Dec) → root decision: walkthrough media lives in VV.
- "De do ChatGPT ko" (20 Dec, with the uploads): pass the handoff through; reply goes back via the owner.

## Decisions (root, as CTO)
- X1 merges 006 exactly as its PDF says, in isolation (only `frontend/src/experience/spatial/*` and `centre.css`), preserving newer edits; checks per its section 02/03; rollback = revert only 006.
- X2 makes VV the approved media origin for Marine (this unblocks "Report B", "Furnished retest" and loaded-control tests that waited for a host): a backend importer reads the kit manifest, fetches each of the 61 files server-side from the existing host (`https://vv-interio-marine.quick-hare-6379.chatgpt.site/`, trying root, `views/`, and other folders found in its pages), verifies size + sha256, stores them in Object Storage, and VV serves them at a backend route with correct MIME (`model/gltf-binary` for .glb), HTTP Range (206), ETag/long cache and same-origin access. Files that can't be fetched or fail sha256 are listed, never guessed.
- mediaBase: set to VV's route in preview only. Production stays empty until the owner deploys and signs off (Experience switch unchanged in production).
- No change to Present, hosting assignments or shared app code beyond the media route and the preview mediaBase setting.
- X3 writes `/app/memory/product/exp/reply_006.md` for the owner to pass to ChatGPT: revision, files merged, checks run, skips, failures; local vs integrated vs real-Android separated; media now served by VV (route, counts, sha256 results).

## Functional requirements
- REQ-1700 [always] The 006 changes shall be merged into the Experience viewer only, with all newer preview edits preserved.
- REQ-1701 [event] When the joystick is held and the screen rotates, movement shall stop and a new drag shall work.
- REQ-1702 [event] When Help opens while moving, the guide shall pause, the joystick centre, and Escape shall close Help returning focus to its button.
- REQ-1703 [always] At 480/568/640/740 × 220/230 px with a 34 px inset, room picker, buttons and joystick shall not overlap and stay ≥ 44 × 44 px.
- REQ-1704 [event] When the Marine import runs, the system shall store every manifest file whose size and sha256 match, and list every file it could not fetch or verify.
- REQ-1705 [always] VV shall serve imported Marine files with correct MIME, Range support (206), ETag and cache headers.
- REQ-1706 [state] While in preview, the Experience viewer shall load Marine media from VV's route; production shall keep mediaBase empty.
- REQ-1707 [always] Present, tour links, families and production settings shall stay unchanged.

## Quality
```
Q-1700 Tag: Media.Integrity
       Scale: imported files whose sha256 differs from the manifest
       Meter: importer report
       Must: 0
       Plan: 0
Q-1701 Tag: Media.Range
       Scale: % of Range requests on .glb/.mp4 answered 206 with correct bytes
       Meter: curl checks
       Must: 100
       Plan: 100
Q-1702 Tag: Viewer.FirstView
       Scale: seconds from opening /experience/marine (preview) to the first 360 view visible
       Meter: browser timing, 3 trials
       Must: 6
       Plan: 3 (estimate)
```
