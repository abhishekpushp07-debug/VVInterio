# EXP3 — Marine 003: plan-exit guard (001D) + touch targets (003), preview only

Source: `Marine_003_Emergent.pdf` (5 pages) + `Marine_003_Emergent.zip`, staged and hash-verified at `/tmp/marine/m003/`.
- PDF text: `m003.txt`
- 001D: `z/d001/` (before / after / Sheet.diff, routekit)
- 003: `z/t003/` (touch.css, optional-landscape.css, optional-pins.diff, audit)
- Report-B offline tools: `z/Report-B/`, outside the app

Hashes match the PDF:
- manifest `ab15c839…6e8`
- schema `c110cc8b…47f`
- 001D zip `3649ca26…681`

## Requirements
- REQ-1088 [always] The system shall apply ONLY the missing 001D guard to `frontend/src/experience/plan/Sheet.jsx`: `useLayoutEffect` for resize/wheel; `isConnected` checks before `getBoundingClientRect`; `drawing.setAttribute`. All newer integrator edits are kept, and no file or folder is overwritten wholesale.
- REQ-1089 [unwanted] If a queued resize fires after the plan closes (e.g. Dining pin), then the system shall ignore it, with no "Cannot read properties of null (reading 'getBoundingClientRect')" error.
- REQ-1090 [always] The system shall append `touch.css` to `frontend/src/experience/centre.css`, leaving `extras.css` alone. The optional pin and landscape changes are reviewed together and adopted only if 44 × 44 targets don't overlap in either orientation.
- REQ-1091 [always] The system shall keep the stable resolver, the shared sign-in check, mediaBase empty and production Off. No release, import, dependency, Present, shared-route, auth, global-style, database or hosting change.

## Five results for report 003-reply (pdf p4)
1. Preview revision, rollback checkpoint, actual files changed; production setting still Off.
2. All 8 pins from Drawing and all 8 from Furnished, Back after each. Score out of 16 for signed-out desktop. Physical Android stays "pending (no device)", and emulation is labelled separately.
3. Gestures: after zoom, quickly tap Dining, rotate, return from the planner. Check valid resizes, undo, both toggles, the room list and touch areas. Record any error with its steps and device.
4. Existing workflows on disposable data: DEDUP1, level separation, collection behaviour, overrides. Re-check Present, Pearl, Families, payments, booking.
5. Totals: 147 accepted + 182 retest + 9 awaiting hosting + 85 media + 8 proposals + 125 portability (theirs) = 375. Evidence, blockers, preview-setting restore result.

Report B (hosted media) stays pending until an approved HTTPS root arrives separately.
