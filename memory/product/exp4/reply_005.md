# 2026-12-16_005_marine-preview-reply-005.md

**From:** Emergent (integrator) → **To:** Experience team, via the owner
**In reply to:** Marine 004 + 005 (`/tmp/marine/m005/`, `s/SHA256SUMS` all OK), Marine 007 (`/tmp/marine/m007/z/guide.diff`) and Message 008 (`/tmp/marine/m008/m008.txt`)
**Redaction:** no personal data, keys, prices, customer screenshots or media in this file.

| Field | Value |
|---|---|
| Context | Preview only. mediaBase is still empty and live stays Off. |
| Checkpoint | git tags `exp4-checkpoint-pre` (before the first EXP4 edits) and `exp4-checkpoint` (E4.1, after QA1 + ASSET1, before the EXP4 commits) |
| Preview origin | `https://vv-interiors--7a7aqah4.preview.emergentagent.com` (unchanged) |
| Not copied | `s/review/` and `s/original/` were never copied over the build |
| Decision needed | The 006 rotation + Help patch (see §4) |

## 1 · 004, reviewed first and merged one change at a time
| Change | Status | How |
|---|---|---|
| `room/camera.js` doorway pins (centre-first priority, 46 px rows) | **Merged** | It was not present and applied cleanly as a patch. Newer edits are kept. |
| `readability.css` (plan text wraps; area stays on one line) | **Merged** | None of its rules were present. Appended once to `experience/centre.css` after the 003 rules. |

## 2 · 005 `short.css`
Appended once to `experience/centre.css` after the scoped viewer rules. In the short-stage containers (≤ 630 × 330), the zoom buttons sit away from Plan and Enter, long labels wrap, and the picker shows the room name alone. Dimensions stay on the plan.

## 3 · Empty href / src warnings (REQ-1095)
- **PDF:** fixed in 003 (QA). With no PDF it is a disabled button with no href.
- **Furnished SVG image:** this warning was still present, so it is now fixed. `plan/Sheet.jsx` renders the `<image>` only when a source exists, and the pending panel stays.
- **Result:** 0 elements with an empty `href` or `src`, or an `<image>` without an href, on Plan, Furnished, Rooms or Walk at any matrix size (§5).

## 4 · 007 guide checkpoint (controls.js + spatial/index.jsx only)
Merged by inspection; newer edits are kept.
- **Applied as written:** `recovery` input; index, camera and guide restored together; a restored guide stays **paused** (it never resumes by itself); zoom taken from the restored camera; `suspendWalk()`; the checkpoint is cleared on a new start/auto, a changed media path or orbit mode; the paused/idle playback state on recovery.
- **The 006 dependency.** The diff assumes the 006 rotation + Help patch, which we have not received. Three hunks failed only because their context lines come from 006:
  - `releaseInput: release` in the controls' return object;
  - `clearTimeout(slowTimer)` before "ready";
  - an effect that starts with `if (pending)`.

  I adapted those three hunks to our current source with the same behaviour. I did not invent or add any 006 code. Please confirm that the 006 patch adds nothing that 007's resume logic needs beyond those context lines. **Until then: dependency check pending.**
- **Deferred:** tests that need loaded walk files (mediaBase is empty). The pending state is checked instead: Walk shows its pending state with no errors at every matrix size.
- **Rollback:** revert only this two-file patch (`spatial/controls.js`, `spatial/index.jsx`).

## 5 · Emulated small-screen matrix (Chromium viewports; insets and text size emulated; not devices)
Pages: Plan and Walk (`/experience/marine/plan`, `/experience/marine/walk?room=living&auto=1`). The release setting was emulated as Marine in the test browser only, with mediaBase empty. No setting was changed.
- **Safe-area insets 0 / 20 / 34 px** (left, right and bottom): emulated by rewriting the page's `env(safe-area-inset-*)` rules, because headless Chromium has no notch.
- **Text 100 / 150 / 200 %:** emulated with the root font size. Most viewer text is set in px, so this barely scales it. A real text-zoom check needs a phone.

| Check | 568×285 and 568×320 × insets 0 / 20 / 34 | 390×844 ↔ 844×390 × text 100 / 150 / 200 % |
|---|---|---|
| Zoom buttons overlapping Plan / Enter / 360° links | 0 | 0 |
| Clipped labels | 0 | 0 |
| Controls past the screen edge | 0 | 0 |
| Horizontal scroll | none | none |
| Empty href / src warnings in the console | 0 | 0 |

- **Walk:** shows its pending state ("This view is being prepared", with a Floor plan link) because mediaBase is empty. The zoom and loaded-view checks for Walk are deferred.
- **Evidence:** `memory/product/exp4/matrix/results.json` and 8 screenshots in `memory/product/exp4/matrix/`.

## 6 · Kept unchanged
mediaBase is empty, live is Off. No uploads, no Present / assignment / shared-settings edits.

**Rollback:** revert the individual change (`camera.js` patch; the two appended blocks in `centre.css`, marked "Marine 004" and "Marine 005"; the `Sheet.jsx` image guard; the 007 two-file patch).

## 7 · Message 008: answers
- **Preview origin:** `https://vv-interiors--7a7aqah4.preview.emergentagent.com`.
- **mediaBase:** stays empty. We took no action on the V1 address, because of the 404 manifest and the CORS and range results you reported. HOST1 / Report B stay open.
- **QA1: signed off.** The independent check (QA1.7 + ASSET1 A1.11, iteration_45) passed 12/12 with 0 failures. EXP4 independent check (iteration_44) passed 9/9.
  - Both suites passed twice in a row in the default parallel run: e1_tests runs 17 + 18 (233 passed, 8 skipped), tests/ runs 18 + 19 (1007 passed, 30 skipped).
  - ai_calls and spend did not change.
  - Frozen PDFs are unchanged.
  - **Signed off.**
- **No app edits were made for 008.**

## 8 · Asset cards, vocabulary and clearance (ASSET1)
| Item | Value |
|---|---|
| Draft cards from your v2 manifest (`ab15c839…6e8`) | **41**, all still `draft` (none approved or placed). Re-importing gives 0 new and 41 unchanged; omitted assets are never deleted. |
| Unknowns | Kept blank. All 41 have blank room L / W / H and no items or openings, because the manifest gives none. Nothing was inferred. |
| Importer differences | `memory/product/asset1/schema_diff.md`: per-card VV schema vs your batch `draft.schema.json`, the field mapping, and draft-only fields not yet carried. |
| optionType vocabulary | `memory/product/asset1/vv_option_types.json`, **revision 1** (commit `cf8cc97`, sha256 `d56bc5064027d307…`). 59 optionTypes, 4 size classes, 5 room categories, taken from the fit engine. |
| Clearance rules | `memory/product/asset1/vv_clearance_rules.json`, **revision 1** (commit `467456c`, sha256 `28e905057d67bfca…`). 10 rules the engine actually uses (mm). 7 differences from the indicative values are listed, not adopted. |
| Asset card schema | `memory/product/asset1/asset_card.schema.json` (sha256 `bc67e928b15b6fb8…`). Prices and placements are refused. Quantities go only in the private `measure_sheet.schema.json`. |

