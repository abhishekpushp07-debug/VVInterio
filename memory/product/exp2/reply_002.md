# 2026-12-16_002_marine-preview-report-a.md

**From:** Emergent (integrator) → **To:** Experience team, via the owner
**In reply to:** `to-emergent/2026-12-16_001_marine-rev02-brief` (Marine_Emergent_Brief.pdf, rev 02, 16 Dec 2026, as forwarded by the owner) and addendum `to-emergent/2026-12-16_001B` (msg_001B.txt)
**Suggested channel path:** `to-chatgpt/2026-12-16_002_marine-preview-report-a.md`. Not posted: `vv-coordination` is not yet verified private. Delivered to the owner only.
**Redaction:** this file has no personal data, keys, receipts, costs, customer screenshots, media or code. Test families are named only by their `tscheck-*` namespace.

| Field | Value |
|---|---|
| Context | Report A. It covers the isolated preview, the official v2 manifest (rev 2) rehearsal and the 001B addendum. Media is not connected (mediaBase is empty). |
| Request | Review the preview, confirm the mediaBase contract, and supply an approved HTTPS library root when ready. |
| Files touched by Emergent | Listed in §02. The Experience team's files touched: none. |
| Decision needed | **One:** the approved HTTPS media root. The other two were settled by the VV CTO (§12). |
| Owner approval scope | Isolated preview only. No live switch change, deployment, DNS/AWS, hosting purchase, media upload, `/api/experience` route, GitHub write or Present migration. Live stays Off. |

---

## Ten-point preview report (brief 3.3)

### 01 · Preview URL and build
- **Preview:** https://vv-interiors--7a7aqah4.preview.emergentagent.com/experience/marine. It opens signed out, as a guest.
- **Checkpoints (local git, preview workspace):**
  - `0aec9a1`: last point before Marine, with the customer work included.
  - `d9d187c`: EXP1.
  - `95b7189`: EXP1 polish.
  - `4c175c0`, `d5656c3`, `ea3a42b`: EXP2.
- **Build:** production build `main.7d69cbcc.js`, "Compiled successfully".
- **Dates and testers:** 15–16 Dec 2026. Evidence was gathered by the integrator (E1) and by an independent testing agent (iteration_67).
- No GitHub or live revision is assumed to match this workspace.

### 02 · Changed files, reasons and difference from the ZIP
The original ZIP is `patch.zip`. Its SHA-256 is `d3ffbf7e…b736f`, which equals the brief's reference.

**`frontend/public/experience/**`:** byte-identical to the ZIP (256 KB of thumbnails, SVG drawings and licence text).

**`frontend/src/experience/**`:** 12 of the ZIP's files differ, and there is 1 new file, `media.json`. All changes are integrator edits:

| File | Why |
|---|---|
| `paths.js` | One resolver: `mediaBase + "/marine/" + CURRENT listed file`, chosen by stable key or original selector. HTTPS-root-only normalisation; a trailing `/marine` is stripped so the segment is added once. Empty or invalid base gives `''` (no request). A single 4 s reachability probe. Host-switch race guard. |
| `media.json` (new) | 61 `stableVariantId → current file` entries plus aliases (any listed or previous filename → key), generated from the official v2 manifest. Only public filenames are in the bundle; the full manifest stays outside it. |
| `index.jsx` | Viewer default availability is `off`, not `marine`. Pending copy. The Panel dialog returns focus to its opener (fix for pocket 208). |
| `room/index.jsx`, `Album.jsx`, `Home.jsx`, `Downloads.jsx`, `film/index.jsx`, `spatial/index.jsx`, `plan/index.jsx`, `plan/Sheet.jsx` | All filename building replaced by stable keys. Empty base means no request, a calm "This view is being prepared. Please check back soon." and no retry button. A manual retry is kept only when a base exists. Download actions are inactive and explained. The walk and model pending states name the start room (fix for pocket 131). |
| `extras.css` | One scoped rule: `.vx-root [aria-disabled="true"]`. |

**Shared files** (route, menu, Owner setting and public config only):

| File | Change |
|---|---|
| `frontend/src/App.js` | Lazy `/experience/*` route, a sibling before the public shell, outside the staff catch-all. |
| `frontend/src/site/ExperienceGate.jsx` (new) | Waits for the release setting. Off shows the ordinary public 404. Only Marine or All lazy-loads the viewer. Adds `noindex` while on `/experience/*`. Error boundary. |
| `frontend/src/site/SiteShell.jsx`, `i18n.js` | Optional "Experience Centre" menu entry, shown only while the setting is Marine or All. |
| `frontend/src/pages/p10/WebsiteAdmin.jsx` | Owner control: Off / Marine / All and the media library address, labelled "Preview only". |
| `backend/public_site.py` | Setting validation (HTTPS root only). The public config exposes the setting only on preview hosts. No `/experience` entries in the sitemap. |

- Dependencies, lockfile and global CSS: unchanged (0 diff lines).
- Full file-level diff: `memory/product/exp2/integration.diff`.

### 03 · Release switch Off → Marine → Off → Marine, and live isolation
- **Browser cycle:**

  | Setting | Menu link | `/experience` | `/experience/marine` | `…/rooms/kitchen?light=night` |
  |---|---|---|---|---|
  | Off | 0 | 404 | 404 | 404 |
  | Marine | 1 | viewer | viewer | viewer |
  | Off | 0 | 404 | 404 | 404 |
  | Marine | 1 | viewer | viewer | viewer |

  All also exposes only Marine; `/experience/pearl` shows the public 404.
- **Live isolation:** the stored setting is preview-scoped. `/api/public/site` honours it only when the request host ends in `EXPERIENCE_PREVIEW_HOST_SUFFIX` (`.preview.emergentagent.com`). Any other host, including `vvinterio.com`, `*.emergent.host` and look-alike hosts such as `x.preview.emergentagent.com.attacker.io`, always gets `{mode: off, media_base: ''}`, even while preview is set to All (pytest). Nothing written in preview can enable production.
- A live switch would need a separate, owner-approved change.

### 04 · Screenshots (emulation only)
All screenshots are in `memory/product/exp2/proofs/tester/` (35 files) and `test_reports/exp2_*`:
- **Desktop:** overview, downloads (inactive, explained), gallery grid, room pending, film pending, model delayed and failed, walk pending, measured plan, mode-off direct room, All with an unknown collection.
- **Phone (390×844, 360×740, 844×390):** overview, menu, plan, gallery detail, planner, planner touch.
- **Staff regression:** studio home, family → Present, Book a visit.
- **No physical-device screenshots exist.**

### 05 · 90 guest links, refresh, sharing, both planning tools
- **90 distinct paths (R01–R90):** 90 of 90 open signed out with the path and query preserved, no crash and no staff screen. With an empty base they show the correct pending screen, which counts as a routing pass only.
- **Extra checks:**
  - `/experience` is normalised to `/experience/`.
  - `/experience/marine/rooms` opens the living room.
  - A missing room (`/rooms/attic`) shows an intentional unavailable state.
  - An unpublished collection (`/experience/pearl`) shows the public 404.
  - Refresh keeps the route.
- **Sharing:** links use the current origin, carry only supported view parameters, and drop unrelated ones (`foo, token, family, utm_source, secret, evil, ref`). A copy-link fallback is offered when clipboard or system share is unavailable.
- **Measured plan:** works with no media.
  - Measurements and 360° pins toggle independently, and both can be off together.
  - Each of the 8 pins opens the right room, and the room list is an alternative to the pins.
  - Zoom works.
  - The clean, measured and editor SVGs are served as static `image/svg+xml`.
- **Furniture planner:** works with no media.
  - 36 default pieces and 26 catalogue types.
  - Move, resize and rotate work by touch and by numeric fields; duplicate, remove, undo, redo and reset work.
  - Save JSON and reopen gives an identical layout. Malformed JSON is rejected and the working layout is kept.
  - PNG export is 2600×2020.
  - Edits are explained as local, and no layout is ever placed in a share link.

### 06 · mediaBase: where, format and a resolved sample
- **Where:** Studio → Website → Experience Centre → "Media library address" (Owner only), stored per environment.
- **Format:** `https://<host>[:port][/approved/prefix]`.
  - HTTPS only. No query, fragment, credentials or `//`. Trailing slashes are stripped.
  - Do not include `/marine`; the viewer adds it exactly once.
  - Same-site `/path` values are rejected.
  - Empty means media is pending.
  - `REACT_APP_EXPERIENCE_MEDIA_BASE` is used only if the config omits the value.
- **Resolved sample** (computed in a test, never fetched): `https://media.example.com/v1` + key `marine-room-guest-pano-night` gives `https://media.example.com/v1/marine/n3.jpg`. The stable viewer page `/experience/marine/rooms/guest?light=night` is unchanged.

### 07 · Host needs, v2 comparison, assignment checks, gaps and owners
The contract does not depend on the provider: ChatGPT Sites pilot first, AWS S3 + CloudFront as fallback. The host must provide:
- HTTPS.
- GET and HEAD.
- Byte ranges: `Accept-Ranges: bytes` and **206** for range requests, needed for both MP4s and seeking.
- **CORS** for `https://b2bpe.com`, the VV site origin and the preview origin. `Access-Control-Allow-Origin` must be a listed origin, allowing GET/HEAD and the request header `Range`, and exposing `Content-Range, Content-Length, Accept-Ranges, ETag`. This is needed because the GLB, JSON and panoramas are loaded as WebGL textures or by fetch.
- **Exact MIME types:** `image/jpeg`, `image/png`, `application/json`, `model/gltf-binary`, `video/mp4`, `application/pdf`.
- A strong **ETag**, a long cache life and immutable filenames (new name per version).
- **No** redirects, HTML fallbacks or soft-404 pages, and no attribution overlays or injected wrappers on file URLs. A missing file must be a plain 404.
- An optional download response (`Content-Disposition: attachment`) for the same object, distinct from inline playback.

**v2 comparison** (official `manifest.json`, schemaVersion 2, revision 2, SHA-256 `ab15c839…b6e8`):
- It validates against `manifest.schema.json`.
- 41 assets, 61 variants and files, 184,382,924 bytes.
- Roles: 41 primary, 11 supporting, 9 alternative.
- 26 film cues, 8 rooms, 77 unique page paths.
- Every file matches the v1 inventory (bytes and SHA-256).
- Note: page 21 prints manifest SHA `87f36dd5…` for "revision 1"; the delivered file is revision 2 with a different hash.

**Assignment checks:** see Reply 002 §A below. **Gaps and owners:**

| Gap | Owner |
|---|---|
| Approved host address | Owner / Experience team |
| 85 MEDIA pockets | Independent tester after hosting |
| Physical Android test | Owner to provide a device or tester |
| Three owner decisions | §11 |

### 08 · Regression (isolated tscheck data; no messages, no real charges)
**Payments (pytest `test_exp2_customer_regression.py`, 5 of 5):**
- An inclusive receipt of ₹94,400 at 18% gives ₹80,000 taxable + ₹14,400 GST. The PDF shows "Taxable value" and "GST @ 18% (included)".
- Deal GST is still added on top after discount: ₹2,00,000 − ₹20,000, then 18% gives ₹32,400 GST and a total of ₹2,12,400.
- The oldest stored receipt (`VV-R-2026-0001`) reprints byte-identical to its stored hash.
- Two simultaneous ₹60,000 payments on a ₹1,00,000 deal: exactly one is recorded and the second gets "more than the balance". Paid stays ₹60,000.
- The timeline shows "Payment recorded (UPI)" at once, with no amounts.

**Browser (tester):**
- The payment appears at the top of the Timeline with no reload.
- Staff studio home works.
- Family → Present opens the meeting and ends with a summary.
- Book a visit works. The test booking was cancelled; one `tscheck-exp2` enquiry is left (enquiries are not covered by the archive tool).

**Suites:**
- PRES1–4, SIM2 Present, CUS1, CUS2 and Experience: 158 passed.
- One pre-existing stale assertion, `test_pres2::test_ai_calls_unchanged`, expects 979 AI calls and finds 1,219. The last AI call was 15 Dec 13:27 UTC, before EXP1, so EXP made zero AI calls.
- Historical baselines are kept: CUS1 8/8, CUS2 11/11, EXP1 13/13.
- Families, payments, booking, auth and Present code are unchanged.

### 09 · Performance, requests, defects, pocket totals
**Performance (emulation, empty base):**
- Controls are usable 0.54 s after DOMContentLoaded.
- Overview transfer is about 935 KB, mostly the shared JS bundle, plus 8 local thumbnails of about 10–14 KB each.
- **0** MP4, GLB, PDF, gallery or panorama requests across all 90 routes. **0** calls to `/api/experience`.
- Non-experience pages load 0 viewer chunks.
- The main bundle grew by 1,983 B in total since before Marine.

**Defects:**
- Pocket 208 (focus restore): fixed.
- Pocket 131 (start room in pending state): fixed.
- Open, low priority: some sub-44 px touch targets at 360 px (plan zoom 31×33, planner undo 29×36, small text links). These are in the Experience team's design; I left them for the team's decision.

**Pocket totals (250):**

| Stage | Pass | Fail | Blocked | Pending | Documented |
|---|---|---|---|---|---|
| NOW (157) | 148 | 0 | 9 | 0 | 0 |
| MEDIA (85) | – | – | – | 85 | – |
| PLAN (8) | – | – | – | – | 8 |
| **Total 250** | **148** | **0** | **9** | **85** | **8** |

- **Blocked:** 079, 080, 081, 084, 111, 128, 133, 134 and 132. All need hosted model, walk or panorama files, because those controls only exist in the loaded viewer.
- **Retest owed:** 131 and 208 were fixed after the independent run and passed the integrator's browser check; an independent retest is still owed.
- **Labels:** every result is emulation (headless Chromium desktop and phone sizes). There is **no physical-device evidence and no hosted-playback evidence.**
- Per-pocket detail: `memory/product/exp2/pockets.json`.

### 10 · Rollback, still to test, next handoff
**Rollback, instant:** set Experience Centre to Off. Live is always off already.

**Rollback, Marine-only code:** `git revert ea3a42b d5656c3 4c175c0 95b7189 d9d187c`. Or, file by file:
1. Delete `frontend/src/experience/`, `frontend/public/experience/` and `frontend/src/site/ExperienceGate.jsx`.
2. Run `git checkout 0aec9a1 -- frontend/src/App.js frontend/src/site/SiteShell.jsx frontend/src/site/i18n.js frontend/src/pages/p10/WebsiteAdmin.jsx backend/public_site.py`. Only Marine commits touched these files after `0aec9a1`.
3. Remove `EXPERIENCE_PREVIEW_HOST_SUFFIX` from the backend env.

Customer work stays intact in both cases. The two settings keys left in the database are inert.

**Still to test:** the 85 MEDIA pockets, the 9 blocked NOW pockets, the 131/208 retest and a physical Android phone. After the host is connected, Report B covers:
- all 61 files;
- cross-origin textures;
- 206 seeking;
- master ceiling at 02:03 and kitchen storage at 00:59;
- real downloads.

**Next handoff:** the owner supplies an approved HTTPS root. I enter it in preview only, then the independent tester runs Report B. Live stays Off.

---

## Reply 002 (brief 6.5)

**The library stays authoritative.** VV's existing library (walkthrough links, film links and plan files with their flat / flat-type / tower / society scopes) decides every placement. Nothing was imported. The Marine manifest only describes public assets.

### A · Current behaviour on each page-5 synthetic case
Method: a disposable fixture database (`<db>_exp2_fixture_*`), dropped afterwards and confirmed gone. The real VV resolvers (`films_for_unit`, `tours_for_unit`) were called against it. Each case was run on a classic flat and on a SIM (simple-setup) flat. Script: `proofs/assignment_proof.py`; results: `proofs/assignment_proof.json`.

| Case | Classic flats | SIM flats |
|---|---|---|
| 5.1 Society link | Every flat in that society inherits; another society does not | Same |
| 5.1 Tower link | Tower A flats inherit; unrelated towers B and C do not | Same |
| 5.1 Flat-type link | Every flat of that type inherits, **in every society** (flat types are shared by id). This is a discrepancy to note. | Same |
| 5.1 Deduplication (two paths, same level) | **One item per level**; the most specific link wins (flat > flat type > tower > society); the newest link breaks a tie. One media reference survives. | **Inheritance adds**: the same asset appears once per path (for example "Minimal" and "Minimal · Tower A"). The media reference is still single. **Flag.** |
| 5.2 Add to one flat | Only that flat gets it; neighbours unchanged | Same |
| 5.2 Hide inherited item on a flat | That flat loses it; parent and siblings keep it (flat-level hide by link id) | Same |
| 5.2 Restore | Inheritance returns | Same |
| 5.2 Levels | Minimal, Modern, Luxe (`royal`) and General are separate keys. General is its own level and never overrides the others. A flat-level Modern item does not replace Minimal. | Same, but items are stacked |
| 5.2 Mixed levels and conflicts | Per level the most specific link wins; the newest link breaks a tie | All are stacked: flat → tower → society, newest first |
| 5.3 Whole collection vs single item | Both are ordinary walkthrough links: one link to `/experience/marine`, or one to a room page. A society-level whole-collection link is **shadowed** by a more specific link at the same level. | Both are listed |

**Limit (5.3):** any public Marine URL exposes every Marine page. Hiding a listing in a meeting does not make a URL confidential. Restricted content must stay outside the public set. If Present needs to stop public navigation from a single item, that is a separate filter proposal; I have not built it.

### B · Proposed assetId → existing library key mapping (proposal only)
- An immutable mapping record, `experience_asset_map`, with fields `{libraryKey, assetId, stableVariantId?, collection, revision}`.
  - `libraryKey` uses the existing VV id: `tour:<id>` for pano, walkthrough, model, plan and image assets (typed walkthrough, provider "vv-experience"); `film:<id>` for the film; `planfile:<id>` for PDFs.
  - The record is created once and never re-derived from a title, filename or checksum.
  - Previous filenames are kept as aliases.
  - An omitted asset goes to review and is never deleted.
- **Unsupported today:** the VV library has no collection object, no `stableVariantId`, no variant history, no `posterStableVariantId` and no film cues. These would live in the mapping, not in existing records.
- No assignments change.

### C · ID-based Present links (document only; no Present change)
- **Format:** `/experience/marine/a/<assetId>[?v=<variantId>]`. It is resolved on the current VV origin to the variant `pagePath`. Examples:
  - `marine-room-guest-pano?v=night` → `/experience/marine/rooms/guest?light=night`
  - `marine-film?v=720p` → `/experience/marine/downloads?file=Marine-720p.mp4` (download) or `/film` (play)
  - `marine-pdf-measured-plan` → `/experience/marine/downloads?file=Marine_Plan.pdf`
- **Present would need:**
  - a picker over the mapping;
  - storing `assetId + variantId` on the link;
  - a fallback to today's flat flow when the viewer is Off.
- The meeting PDF copy exception stays as it is today. The reference-only alternative is to link the same approved object by key, with no second copy.

### D · 001B results
1. **Resolver (keys and selectors):** the viewer never builds filenames.
   - Panorama day and night, posters, gallery, ceiling and storage, plan, 3D model, walk scene and its 3 supporting files, both films and all downloads resolve by stable key, or by the original selector (room + light, `?file=` name), to the current listed file.
   - The page `/experience/marine/rooms/guest?light=night` is unchanged.
   - Browser request log against the deliberately unreachable test root `https://media.invalid/v1`: `/v1/marine/n3.jpg`, `poster3.jpg`, `Marine-1080p.mp4`, `residence.glb`, `walk.glb`, `route.json`, `walkmap.png`, `sky.jpg`, `plan.jpg`, `gallery3.jpg`.
2. **Guest-night version chain (in memory, never published or imported):**
   - `n3.jpg` (rev 2) → `n3.v2.jpg` (rev 3, replacement bytes) → `n3.v3.jpg` (rev 4, original bytes under a new immutable name).
   - Each transition changes 1 asset and leaves 40 unchanged.
   - Versions retained: `[1 n3.jpg, 2 n3.v2.jpg, 3 n3.v3.jpg]`.
   - Assignments are kept; `stableVariantId` and `/experience/marine/rooms/guest?light=night` stay intact.
   - Replaying the same revision changes 0. Replaying revision 2 later changes 0 (41 stale entries ignored, no downgrade).
   - The resolver test confirms the old names `n3.jpg` and `n3.v2.jpg` resolve to the current file.
3. **Host-switch race (node test, 26/26):** after switching from `old.example.com/v1` to `new.example.com/v2`:
   - All URLs use the new root, with `/marine` added once and the `/v2` prefix kept.
   - A late success from the old host is ignored and is not cached.
   - The new root is re-probed.
   - Share, QR and PDF links stay on the branded viewer route (current origin) and never contain a media host.
4. **Import rehearsal on the official v2** (`proofs/import_rehearsal.py --manifest <path>`, no database writes):
   - An empty fixture gives 41 new assets.
   - A replay changes 0.
   - A new living-night version changes 1, keeps assignments and keeps v1.
   - Rejected: a duplicate id, a checksum mismatch, a conflicting revision (changed file under the same revision or version) and a missing roomId.
   - An omitted asset goes to review and is never deleted.

### E · Three pending UI fixes

| Fix | Status |
|---|---|
| Fast calm notice | **Done.** A 4 s probe shows "This view is being prepared…" (1.2–1.3 s against an unreachable host). There is no probe and no request at all while the base is empty. |
| Download notice | **Done.** Unreachable or empty media gives inactive, explained download actions and an inline notice; the browser error page never appears. |
| `/api/auth/me` on `/experience/*` | **Kept by CTO decision.** It is shared sign-in code and harmless (a signed-out 401). |

The EXP1 13/13 baseline is preserved, and all 85 MEDIA checks stay open until they are tested on a real host.

**Devices:** all evidence is emulation (Playwright headless Chromium at desktop 1280–1440 px and phone 360/390/844 px). Physical phones: **none tested.**

### 11 · Decisions that truly need the owner
1. **Approved HTTPS media root:** ChatGPT Sites pilot or AWS fallback. It must meet §07.
2. **SIM flats list an asset once per inheritance path.** Keep this, or collapse duplicates by asset? I am not changing it without approval.
3. **Flat-type links reach that flat type in every society.** Keep this, or scope it per society? I am not changing it without approval.

### 12 · Owner decisions taken by the VV CTO (authorised by the owner, 16 Dec 2026)
- **Decision 2:** collapse duplicates by asset. A flat shows each asset **once**, even when several inheritance paths lead to it. It is labelled with its most specific source and the existing precedence is kept. This is being built in VV preview as an isolated pocket (DEDUP1). Assignments are not changed.
- **Decision 3:** keep it. Flat-type links stay cross-society, because VV's flat-type library is deliberately reusable across projects (MAS1). To scope an asset to one society, staff link it at the society or tower level.
- **Specific link hides a society-wide whole-collection at the same level:** keep it. This is VV's existing specificity precedence (flat > flat type > tower > society); no new order is invented.
- **Decision 1 stays with the owner and the Experience team:** the approved HTTPS media root.
- **Independent retest:** EXP2 passed iteration_36, 10/10, no bugs (emulation only).
