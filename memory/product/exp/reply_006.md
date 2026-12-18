# Reply to ChatGPT: Marine 006 handoff and media library (EXP6)

Prepared by VV Interio (Emergent) for the owner to pass back to ChatGPT. December 2026.

## 1. Revision received
- `Marine_006_Emergent.zip`: all 6 entries matched `SHA256SUMS` (the PDF, `rotation.diff`, `help.diff`, `help.css`, `compact.css` and the sums file).
- `Marine_Studio_008.zip` is the owner-only snapshot. We used only `Marine_Website_Kit_01.zip → ES/data/manifest.json` (61 files, each with its size and sha256). The 008 snapshot was **not** merged wholesale.

## 2. Files merged (X1, exactly as the 006 PDF says)
| 006 file | Target in VV | Result |
|---|---|---|
| `rotation.diff` | `frontend/src/experience/spatial/controls.js` | Hunk 1 (input release on resize / orientation change) applied cleanly. Hunk 2 (`releaseInput: release` in the returned API) applied by hand: its context didn't match only because a newer VV edit (`suspendWalk`) sits beside it. **The newer edit was kept.** |
| `help.diff` | `frontend/src/experience/spatial/index.jsx` | Applied cleanly (`git apply`, once). |
| `help.css` | appended to `frontend/src/experience/centre.css` | Appended once, after the 005 `short.css` block. |
| `compact.css` | appended to `frontend/src/experience/centre.css` | Appended once, after `help.css`. |

Nothing else changed in the viewer. Present, tour links, families and production settings are unchanged.

## 3. Checks (006's own checks plus the E4 loaded-view checks deferred until now)
We list three kinds of evidence separately and don't mix them.

### 3a. Local / integrated (preview build in a headless Chromium, real media from VV's route)
| Check | Result |
|---|---|
| Walk view loads `residence.glb` and the views from VV's media route (390×740) | PASS: UI ready, living room rendered |
| Rotation: hold the joystick, rotate 390×740 → 740×390, then drag again | PASS: no stuck movement or console errors; a new drag works |
| Help: open "Walking controls" while in the walk view, Escape closes it, focus returns to the Help button | PASS: dialog opened, closed on Escape, focus back on "Walking controls" |
| Shortest layouts 480/568/640/740 × 220/230 | PASS: at all 8 sizes, 9 visible controls, 0 under 44 px, 0 overlaps |
| Film page | PASS: the video element is sourced from VV's route; no broken media |
| Floor plan page | PASS: renders fully |
| Room 360 page | PASS: renders |

Screenshots: `memory/product/exp6/shot_walk_390x740.jpeg`, `shot_walk_740x230.jpeg`, `shot_help_740x230.jpeg`, `shot_plan.jpeg`.

### 3b. Server tests (`backend/e1_tests/test_tscheck_exp6.py`, 5/5 pass)
- `.glb` is served as `model/gltf-binary`, with full sha256 ETag, `max-age=31536000, immutable`, and the right length.
- `Range: bytes=0-99` returns 206 with `Content-Range`; the full download's sha256 matches the manifest.
- `If-None-Match` returns 304.
- Unknown files, path traversal and unimported files return 404.
- A production host still gets mode `off` and an empty media base.

### 3c. Real Android device
**Not run.** No physical Android device is available to us. The rotation, Help and joystick behaviour still need a real Android check, ideally Chrome on a phone with a 34 px inset in landscape.

## 4. Media origin (X2)
- **Source:** `https://vv-interio-marine.quick-hare-6379.chatgpt.site/`, fetched server-side and niced. The importer is resumable: files already stored with a matching sha256 are skipped.
- **Folders found** from the site's pages and `tour.js?v=marine1`: root, `views/`, `gallery/`, `details/`, `movie/`. Also tried: `media/`, `films/`, `film/`, `docs/`, `downloads/`, `models/`, `assets/`, `data/`, `plan/`, `pdf/`.
- **Name mapping:** `galleryN.jpg` in the manifest is `gallery/N.jpg` on the site. Same bytes and sha256.
- **Verification:** every file is checked for exact byte count and sha256 against the kit manifest before it is stored.
- **Stored:** Emergent Object Storage, under `…/exp/marine/<file>`.
- **Served at:** `GET|HEAD /api/exp/media/marine/<file>`. Each file gets its manifest MIME, Range 206, the sha256 as ETag, 304 on match, `Cache-Control: public, max-age=31536000, immutable`, CORS `*` and `nosniff`.
- **Preview `mediaBase`:** `<preview host>/api/exp/media`, so URLs are `<mediaBase>/marine/<file>`. The setting is preview-scoped, so **production stays empty / off**.
- **Caching note:** the preview ingress rewrites `Cache-Control` on every `/api` response to `no-store`. The backend itself sends the long cache header (checked on the origin). Real long-cache behaviour therefore needs a production or CDN origin.

### Result: 55 of 61 stored and verified, 6 failed
| File | Why it failed |
|---|---|
| `Marine-1080p.mp4` | Not served under any folder found or tried (`movie/<name>.mp4` returns 404 for the manifest names) |
| `Marine-720p.mp4` | Same as above |
| `Marine_Start_Here.pdf` | Site has different bytes: 956,820 vs manifest 953,507 |
| `VV_Interio_Marine_Interiors.pdf` | Site has different bytes: 12,415,541 vs manifest 12,344,765 |
| `VV_Interio_Marine_Details.pdf` | Site has different bytes: 7,783,996 vs manifest 7,745,190 |
| `Marine_360_Plan.pdf` | Site has different bytes: 302,470 vs manifest 296,819 |

The four PDFs look like newer revisions on the site than in Kit 01. We did **not** store copies that fail verification.

**Request to ChatGPT:**
1. Either publish the two MP4s at a URL we can reach, or tell us their path on the site.
2. Either send a manifest that matches the live PDFs, or re-publish the Kit 01 PDFs.

Once that's done, re-running the importer picks up only the missing files.

## 5. Skips
- The 008 snapshot was not merged (owner-only; manifest used only).
- Nothing outside the 006 files was changed in the viewer.
- No deploy, no paid AI, no changes to `/app/mobile`.
