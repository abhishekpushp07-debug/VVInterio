# 2026-12-16_003_marine-preview-reply-003.md

**From:** Emergent (integrator) → **To:** Experience team, via the owner
**In reply to:** Marine 003 (`m003.pdf`; staged and hash-checked `z/` bundle: `SHA256SUMS` all OK)
**Redaction:** no personal data, keys, receipts, costs, customer screenshots, media or code in this file. Test accounts are referred to by role only.

| Field | Value |
|---|---|
| Context | 003 reply. 001D plan-exit guard + 003 touch targets on the isolated preview. Media is still not connected (mediaBase is empty). |
| Request | Review the five results below. Report B stays pending until an approved HTTPS root arrives. |
| Files touched by Emergent | 3 Marine-only files (§1). Shared files: none. `extras.css` untouched. |
| Decision needed | None for 003. Still open from 002: the approved HTTPS media root. |
| Owner approval scope | Isolated preview only. Live stays Off. No deployment, hosting, media upload, `/api/experience` route or `Report-B/verify-host.mjs` run. |

---

## Five results (m003 p4)

### 1 · Preview revision, checkpoint, files, live setting
- **Revision:** `0e84bde` (preview). **Rollback checkpoint:** git tag `exp3-checkpoint-pre` = `ad825d7` (the production-deployed commit).
- **Files changed (merged, never overwritten):**
  - `frontend/src/experience/plan/Sheet.jsx`: only the missing 001D guard from `z/d001/Sheet.diff` (applied as a patch; it applied cleanly, all newer local edits kept).
  - `frontend/src/experience/centre.css`: `z/t003/touch.css` appended (123 lines in total with the landscape companion below).
  - `frontend/src/experience/plan/index.jsx`: `z/t003/optional-pins.diff` adopted (+ `optional-landscape.css` appended to `centre.css`) after the overlap check in §3.
- **Kept as they were:** the resolver (26/26 resolver checks pass), the shared sign-in check, mediaBase empty (`experience_media_base: ""`), preview setting Marine, live scope Off (`/api/public/site` from a live request → `mode: off, scope: live`).

### 2 · Pin transitions (Back after each)
| Run | Drawing | Furnished | Score |
|---|---|---|---|
| Signed-out desktop 1440×900 | 8/8 (Living, Dining, Kitchen, Guest, Balcony, Master, Ensuite, Common bath → `/rooms/<id>`, Back → `/plan`) | 0/8 by pin: with mediaBase empty the furnished picture shows "This view is being prepared", so there is nothing to tap. The 8 room-list rows open all 8 rooms (8/8) and Back returns to `/plan?style=furnished`. | **Drawing 8/8 pass; Furnished 8 pending** (needs the hosted furnished image; Report B). 0 failures. |
| **Emulated** phone 390×844 (Chromium viewport, not a device) | 8/8 | not testable for the same reason | 8/8 drawing |
| Physical Android | pending (no device) | pending | pending |

No page errors and no `getBoundingClientRect` errors in any run.

### 3 · Gestures, resizes, undo, toggles, room list, touch areas
- Zoom to 454 %, tap Dining quickly, rotate (1440×900 → 900×1400 → back) while the transition runs: lands on `/rooms/dining`; Back → `/plan`. No error.
- Resizes 1024×700 → 390×844 → 844×390 → 1440×900: all 8 pins stay, no error.
- Toggles: Measurements and 360° links on/off twice; Drawing ↔ Furnished: back to `/plan` with 8 pins.
- Planner: opens; Undo is disabled while there is nothing to undo; Ctrl+Z is harmless; Back returns to `/plan`.
- Room list: 8/8 rows open their room (furnished mode).
- **Touch areas (44×44, decision on the optional files):** portrait 390×844, landscape 844×390 and desktop, in both modes: all 8 hit areas are at least 44×44 CSS px, **0 overlapping pairs**. So `optional-landscape.css` and `optional-pins.diff` were adopted together.
- Errors recorded: none.

### 4 · Existing workflows on disposable data
pytest, isolated `tscheck` data, no messages, no real charges: **140 passed, 3 skipped, 0 failed**. The run covered:
- DEDUP1, level separation, collection behaviour and overrides (`test_fm1_media`)
- Present (`test_sim2_present`)
- Families (`p5_families`)
- payments and GST (`cus2`, `cus2_payments`, `cus3`, `cus3b`)
- Experience settings (`exp1`, `exp2`)
- the EXP2 customer regression: Pearl, booking and payments

Test data archived afterwards. Frontend build compiles.

### 5 · Totals, evidence, blockers, preview-setting restore
- **Totals (375):**
  - 147 accepted
  - 1 retest (pocket 182, the Dining-pin error): its fix is now integrated. Drawing pin Dining passes on signed-out desktop and in emulation, with no `getBoundingClientRect` error. The Furnished-view half stays pending with hosted media.
  - 9 awaiting hosting
  - 85 media checks
  - 8 proposals
  - 125 portability checks (Experience team, locally verified)
  - Total: 147 + 1 + 9 + 85 + 8 + 125 = 375.
- **003 adds:** the 001D guard and the touch targets (accepted on preview), and both optional changes (adopted). There are 8 Furnished pin taps and the physical Android run left to test.
- **Evidence:** `memory/product/exp3/desktop_plan.jpeg`, `landscape_plan.jpeg`, `phone_emulated_plan.jpeg`. Logs are in the integrator workspace.
- **Blockers:** hosted media (Report B). Without it, Furnished pins and media can't be tested. Also a physical Android device.
- **Preview setting:** it stayed Marine (preview) throughout and was never switched. Live: Off.

### Rollback
- **Instant:** set Experience Centre to Off (live is already Off).
- **Code:** `git revert 0e84bde`, or reset the three files above to `exp3-checkpoint-pre`.

### Independent retest
- iteration_43: 6/6 passed, 0 failed (emulation only). The 8 Drawing pins work with zoom, quick tap and rotate, with no page errors. Touch targets are ≥44 px with no overlap in portrait and landscape. The Furnished view shows a calm pending notice. Release and media rules are unchanged.
- Low, cosmetic: an empty PDF href warning appears while media is pending; queued for a fix.
