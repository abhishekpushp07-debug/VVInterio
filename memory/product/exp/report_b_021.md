# Report B: Marine 021 import of the six missing originals (EXP6b)

Prepared by VV Interio (Emergent) for the owner to pass to ChatGPT. 18 December 2026. **Preview only.**

## 1. What was imported
- **Name check:** before importing, the six names were checked against reply_006's failed list. They matched exactly: `Marine-1080p.mp4`, `Marine-720p.mp4`, `Marine_360_Plan.pdf`, `Marine_Start_Here.pdf`, `VV_Interio_Marine_Details.pdf`, `VV_Interio_Marine_Interiors.pdf`.
- **Descriptor:** `Marine-1080p.source.json` (format `vv-marine-original-media-recovery-v1`, manifest revision 2) was used **only** as a source map. It was not used as a replacement manifest.
  - For all six entries, its bytes, sha256, MIME and `stableVariantId` equal the Kit 01 manifest. The importer would have stopped on any difference.
- **Five direct files:** fetched from the source root and streamed to disk with a running sha256. Bytes and sha256 were verified against both the descriptor and the manifest.
- **1080p:** rebuilt from `film-index.bin` (229,092 bytes) plus 31 `movie/*` segments. Each pinned size and sha256 was checked first.
  - Index header: little-endian uint32 (record count, segment bytes, output bytes), then (offset, length) records, then the literal pool.
  - Header totals were checked against the segment sum and 83,956,951.
  - Every range was checked to stay inside its source. The lengths add up to 83,956,951.
  - The output was streamed to disk with a running sha256 = `ba19581b8992ee5ba2b376d46c18816eb16b5571fc26afe2ecd253e2970c87fa` before storing.
  - It is stored once, as `Marine-1080p.mp4`, under the existing stable variant `marine-film-1080p` (not 31 assets).
  - Temporary segments, index and work folder were deleted afterwards.
- **Importer:** `backend/exp6.py` `run_six()`, run as `nice -n 10 python scripts/exp6_import.py six`.
  - It skips identical files and never stores a mismatch.
  - Uploads are streamed from disk, and each retry rewinds the file.
- **Result:** run 1 stored 6, failed 0. **Rerun: 0 stored, 6 already identical.**

## 2. Inventory
| | Result |
|---|---|
| Files in the library | **61 / 61** |
| Bytes | **184,382,924** (equals the Kit 01 manifest total) |
| HEAD over the preview URL | 61 return 200 with the manifest length and sha256 ETag |
| Caveat | `route.json` was gzipped once by the preview ingress on HEAD; localhost and a re-check returned the exact 22,184 bytes and ETag |

## 3. Checks
Media comes from VV's route, `/api/exp/media/marine/<file>`.

### 3a. Server: preview URL, real HTTP
| File | Seek (Range) | Full download (bytes + sha256) |
|---|---|---|
| Marine-1080p.mp4 | 206 mid-file `bytes 41978475-42044010/83956951`; 206 at the end `bytes 83955951-83956950/83956951` | PASS, 83,956,951 |
| Marine-720p.mp4 | 206 mid-file `bytes 11410735-11476270/22821470`; 206 at the end | PASS, 22,821,470 |
| Marine_Start_Here.pdf | n/a | PASS, `application/pdf`, 953,507 |
| VV_Interio_Marine_Interiors.pdf | n/a | PASS, 12,344,765 |
| VV_Interio_Marine_Details.pdf | n/a | PASS, 7,745,190 |
| Marine_360_Plan.pdf | n/a | PASS, 296,819 |

### 3b. Viewer: headless Chromium (emulation, not a real device)
**Important:** the preview's own setting has **mediaBase empty** with a hosted tour link (TOUR1 / T1.4, changed 15:01 by the Owner account). So `/experience/marine` currently embeds the chatgpt.site tour and does not use VV's library.

**I did not change that setting.** For these checks, the test browser alone rewrote `/api/public/site` so mediaBase pointed at VV's route. **0 requests went to chatgpt.site.**

| Check | Result |
|---|---|
| Film 1080p: plays from `Marine-1080p.mp4`, seek to 1:30 | PASS (duration 3:00, readyState 4, no error) |
| Film 720p: plays from `Marine-720p.mp4`, seek to 1:30 | PASS |
| Downloads page links (4 PDFs + measured plan + both MP4s) | PASS: all point at `/api/exp/media/marine/…` and are enabled, with no "being prepared" notice |
| Branded deep links `/experience/marine/downloads?file=<pdf>` for the four PDFs | PASS: each opens with that PDF picked |
| Furnished plan (`plan?style=furnished`) | PASS: furnished image and 9 camera pins with sizes shown; room list 581.36 ft² |
| Room 360 (`rooms/living`) | PASS: canvas, 2 doorway pins, no broken images |
| 3D model (`model`) and Free walk (`walk`) | PASS: canvas plus ready UI, no broken images |

Screenshots of film, downloads, furnished plan and walk were taken during the check (browser tool output; not kept in the repo). Raw server results are in `memory/product/exp6/checks_six.json`.

### 3c. Real Android device
**Not run; this needs a human.** Still to do on a phone:
- rotate during joystick use;
- open Help (the guide pauses) and close it;
- check that movement resumes normally.

## 4. Remaining failures and open points
- No import failures: 61/61.
- The preview `/experience/marine` uses the hosted tour (empty mediaBase), so visitors don't use VV's library yet. Pointing preview mediaBase at `https://<preview>/api/exp/media` is an owner/root decision, because it replaces the hosted embed.
- The preview ingress rewrites `Cache-Control` on `/api` to `no-store`, so long caching only applies on a production or CDN origin (as in reply_006).
- Not changed: production, Present, assignments, private pilot, tour links. No deploy.
