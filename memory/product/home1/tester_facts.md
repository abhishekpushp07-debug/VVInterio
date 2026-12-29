# HOME H1 · tester facts (all TEST-ONLY; fixture `backend/e1_tests/uitest_home1_fixture.py`, IDs in `home1/fixture.json`)

- **Sign in:** owner@vvinterio.test / VVstudio#2026. Other roles are in `/app/memory/test_credentials.md`.
- **Project:** `uitest HOME1` (project 155ca86cbc4c, tower c368b55c1af4).

| Case | Model | Home link | Meeting (open at `/vv/meet/<sid>`, add `?chapter=home` to land on Home) |
|---|---|---|---|
| A (connected) | dd6f41d8d983 · flats 103, 104 | the T-site (below), check saved: Connected · 4 spaces | family A: **f1471d28b087** (flat 103) · second family A2: f7b5eb13f51b (flat 104) |
| B (real OLIVE, not connected) | 68065e2b30f5 · flat 105 | `https://vv-interio-olive-colour-studio.groovyvole65536.chatgpt.site/#living/5` | **f9c5e77306ec** |
| C (no link) | eb099bbda3ea · flat 106 | none | **12f34a28c431** |
| No flat | — | — | classic family, open at `/present/3d3827392605` |

## T-site
`https://vv-interiors--7a7aqah4.preview.emergentagent.com/api/home1/tsite#living/1`

- **What it is:** a TEST-ONLY sample site that follows VV Connect v1 exactly: `ready`, `state`, `capture` → `design`, and `open`. Its pictures are drawn on a canvas; none of the Owner's pictures are used.
- **Spaces:** Living & Dining, Master Bedroom, Kitchen, Puja Corner (Puja Corner matches no model space). There are 5 looks per space, 4 parts (Wall, Floor, Accent panel, Furniture) and 12 colours.
- **Address format:** `#<space>/<look>[/c<a>-<b>-<c>-<d>]`.
- **Inside a frame** it hides its own `#save`, `#openSaved` and `#copy` buttons.
- **Selectors:** `button[data-s="<space>"]`, `button[data-l="<1-5>"]`, `button[data-p="<part>"]`, `button[data-c="<colour>"]`.
- **Test switches for H2 (query string):**
  - `?noready=1` sends no `ready`.
  - `?noreply=1` never answers `capture`.
  - `?badpic=1` replies with a non-image picture.
- **Never-loading link:** `/api/home1/tsite/hang` answers after 40 s, so Home shows the 15 s timeout.
  - The browser check points Model B at it for a moment and then restores OLIVE.
- **Not linked** from any customer screen and not in openapi.

## Model A space matches
- Living & Dining → Living room
- Master Bedroom → Master bedroom
- Kitchen → Kitchen
- Puja Corner → none ("Pick a space")

## Owner switch "InDesign in meeting"
- Default OFF (`db.settings {id:"home1"}`). API: `GET/PATCH /api/home1/settings`; only the Owner may PATCH, everyone else gets 403.
- UI: Studio profile (next to "PDF in meeting") and Live setup.
  - Test ids: `indesign-in-meeting-setting-toggle` (Studio) and `live-indesign-in-meeting-toggle` (Live setup).
- A meeting already on the InDesign chapter, or opened with `?chapter=indesign`, still renders, so FS1/IND4 checks keep working.

## Test ids
- **Model page box:**
  - Box and link: `vv-model-home-link`, `vv-home-link-input`, `vv-home-link-save`, `vv-home-link-error`.
  - Status: `vv-home-checking`, `vv-home-connected`, `vv-home-not-connected`, `vv-home-check-again`.
  - Actions: `vv-home-copy-instruction`, `vv-home-link-edit`, `vv-home-link-delete` (then `-dialog` / `-confirm`).
  - Spaces: `vv-home-space-<siteSpaceId>-select` and `vv-home-space-<id>-unmatched`.
- **Meeting:** `chapter-home`, `home-stage` (`data-full`), `home-title`, `home-frame`, `home-loading`, `home-slow`, `home-retry`, `home-fullscreen`, `home-fullscreen-close`, `chapter-home-none`.
- **Full screen** uses the browser's own full screen, with a fixed overlay where that isn't available (iPhone).
  - Esc while the site has the keyboard is the browser's own Esc.
  - Headless Playwright can't press that Esc. The check calls `document.exitFullscreen()` instead and also uses the close button.

## Runs
- `python e1_tests/uitest_home1_fixture.py` builds the fixture; add `--drop` to remove it.
- `pytest -n 0 e1_tests/test_tscheck_home1.py`
- `python e1_tests/home1_browser_check.py`
- The History panel on the model page has its own Undo buttons. To reach the toast's Undo, scope the click to `[data-sonner-toast] button`.
