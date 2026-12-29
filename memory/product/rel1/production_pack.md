# Production pack — what publishing changes (REL1, Phase 12a)

Written for the Owner, in plain words. Nothing here has been published: **you publish when you are ready**.

## 1. What is new when you publish

**Present 2.0 (the meeting on the tablet)**
- Welcome → Your home → InDesign → Inspiration → Choose items → Summary, one tap each from the chapter bar.
- Inspiration has four tabs: **Pattern**, **Specific**, **Inspirational** (pool pictures + "From other homes") and **World of Aesthetics**. Every card can be hearted into a room and category.
- **Choose items**: one page per space showing what is chosen, what is the default and what is still missing, with "Options" that jump back to the right row.
- **Confirm** (Owner/Designer only) freezes the choices as version v1, v2 … with its own PDF book. Old versions never change.
- **Summary** shows the latest confirmed book; the family share link shows that same book. The share page never shows prices or the flat code.
- **TV** follows the tablet within about 2 seconds (chapter, tab, space, open picture, Choose items). There are no staff buttons on the TV.

**Veena Vatika Studio (the red module)**
- Projects → towers → flats (type a code or paste a list), models with spaces, patterns and product categories.
- **Copy** content between flats, models, towers, projects and independent homes. Linking is the default; copying reuses the same stored picture, so no file is ever stored twice. You get a preview first, a history with Undo, and a typed confirmation before a real project changes.
- Patterns and products show **Used in** (how many flats see them), with Move to tower / project / Move down.
- **Coverage** (Owner): how many pictures there are, how many are used, how many are shown.
- **Asset sync** and the Supabase storage trial (see section 3).

## 2. One-time data changes on publish

- **New database indexes** are created automatically when the server starts (selections, versions, Veena Vatika items, store files, copy batches, flats, sessions, TV links). They only make reads faster. No record is added, changed or removed.
- **No migration** of families, selections, versions, books or shares. Existing families open exactly as before.
- **Existing picture links keep working.** No file is moved, renamed or deleted.
- The share page for Veena Vatika flats now shows "project · tower" instead of "tower · flat code" (this is a display change only; stored versions and PDFs stay as they are).

## 3. Settings that stay OFF in production until you turn them on

Each setting lives in each environment's own database, so publishing does **not** copy preview's state.

| Setting | Production after publish | Where to turn it on |
|---|---|---|
| Experience mode (Experience Centre) | **Off** (default "off") | Studio → Website → Experience Centre |
| Supabase uploads trial | **Off** — the trial running on preview (ends 25 Dec 2026, 23:03 IST) does not carry over | Studio → Asset sync → Storage → Start trial |
| Mirror to Supabase | **Off** — nothing is mirrored until you press "Mirror" on a collection | Studio → Asset sync → Storage → Mirror |
| Paid AI features | **Off** for every image/growth/board feature; they only run after the Owner switch is turned on and someone presses Run | There is no screen for this yet: the switch is Owner-only and the team sets it when you ask |

One exception to know about: **"AI price explanation"** is ON by default (it was set that way earlier because staff trigger it themselves in the Selection flow). Each use is one small paid call. If you want every paid call to need your switch, ask the team to turn it off after publishing.

Automated tests never make paid calls: the test gate skips any test that could call the AI key. REL1 counted the AI ledger before and after the full test suite (see the REL1 report).

## 4. Veena Vatika is not created yet

Production has **no Veena Vatika project**. After publishing, open Studio → Veena Vatika → **Create Veena Vatika**, then add flats tower by tower (Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48). Until then, Present behaves exactly as it does today for every existing family. The "Focus project" switch (Studio → Focus project) has nothing to focus on until the project exists.

All test projects you may have seen on preview (names starting with "uitest") exist only on preview and were removed at the end of REL1.

## 5. If something goes wrong (rollback)

- Use **Rollback** to the previous deployment in the publish screen. It restores the earlier code in about a minute.
- Data stays safe either way: REL1 changes no family data, and the new indexes are harmless to older code.
- Families' confirmed versions and their PDFs are never rewritten, so a rollback cannot change what a family has already signed off.
- If you started the Supabase trial in production and want to stop it, press **Stop** on the trial card first; files already uploaded stay readable.

## 6. Changes since REL1 (TST1, HJ1, month pack, CORS) — updated 19 Dec 2026

**What changes for people using the app**
- **Studio → Home Jewels** (Owner and Designer only) is a new menu item. In production it opens to 20 empty categories, 4 "Excluded" ones (they clash with existing product categories) and a calm "Nothing here yet" queue. Nothing collects pictures by itself.
- Home Jewels are **not** shown anywhere else yet: Present, TV, the family share page and the PDF book never read them (an automated test checks this).
- The 465 Home Jewels collected so far live in **preview's** database and storage only. Publishing does not copy them; production starts empty. Moving them is a separate, later step (HJ2/HJ3).

**One-time data changes on publish**
- On start the server creates the Home Jewels category list (24 small records) and its indexes. No family, selection, version, book or share is touched.

**Settings**
- New paid-AI switch **"hj"** (Home Jewels picture checks). It is **Off** by default in production, turns itself off after every run, and has a ₹1,000 cap shared by HJ1 + HJ2. All other switches are unchanged (only "AI price explanation" is on by default, as before).

**Behind the scenes (no visible change)**
- **Monthly accounts pack (ZIP)** is now written to a temporary file with at most 8 PDFs rendered at a time, instead of in memory. Same files, same names; it just no longer risks running the server out of memory on big months.
- **Error responses**: if the server ever hits an unexpected error (500), the reply now carries the normal browser-permission (CORS) headers, so the app can show its friendly error message instead of a blank "network error".
- Test-only cleanup tools (TST1) and the REQ-2020 sweep removed `uitest` / `tscheck` records on **preview only**; the scripts in `backend/scripts/` never run on their own.

**Rollback** is unchanged (section 5): none of these changes alter existing data, so rolling back is safe.

## 7. FIX1 Studio trust + PDF power-up (Phase 13) — 19 Dec 2026
- Models: Mark ready needs only a space + a walkthrough or gallery; everything else is a "Still to add" line with Go. Status words are In progress / Ready; the Owner can go back.
- Patterns / products: Edit · Archive · Delete on every picture; Delete is soft with Undo and 30-day restore; refused when hearted or in a confirmed version.
- 3D plans take GLB / GLTF up to 50 MB. Toasts are solid, high contrast in light and dark.
- Studio → AI (Owner): every paid feature with switch, cap, this month's spend and the last 20 calls. New switch `pdf2` (PDF Improve with AI).
- PDF reader: OCR for scanned pages (Tesseract eng+hin), split of scans and collages, numbered caption lists, codes / sizes / materials, keyword category, confidence + "Needs review", Show page with drag-to-fix boxes and Undo.
- Improve with AI is now page vision: Gemini 3 Flash per page, Claude Opus 5.5 re-reads pages below 60 % confidence; still $0.50 cap per PDF, real spend only. Estimate ≈ $0.23 per 100 pages.
- OCR works in production with no system packages: when the `tesseract` binary is missing the reader uses the built-in pip engine (`rapidocr` 3.10.1, ONNX, models inside the wheel, English). The Studio PDF panel shows "OCR: built-in" or "OCR: Tesseract eng+hin". Hindi OCR needs the optional `tesseract-ocr` + `tesseract-ocr-hin` packages. Built-in engine on the complex fixture: 87.9 % products found, 97.7 % fields right (same recall as Tesseract).
- Capped real check (19 Dec, uitest FIX1 complex PDF, pages 3 + 7, cap $0.10): Gemini 3 Flash + Claude Opus 5.5 both answered through emergentintegrations; products found 6/10 free → 10/10 with AI; ledger $0.0116 (token-based); no errors.

## 8. VVC1 Customers inside Veena Vatika (Phase 14) — 19 Dec 2026
- VV → Customers tab: VV customers are normal families with `project_scope` = the VV site id (same family engine). Main Families hides them with a one-line note; an old family URL of a VV family opens its VV profile.
- New collection `vvc1_adopted` (Owner "Move a family in" — what Undo needs). No data migration; existing families are untouched until the Owner moves one in.
- Attachments go to object storage under `vvc1/<family id>/`.

## 9. HOME H1–H6 — Home sites in the meeting (VV Connect) — 29 Dec 2026
- **No new keys and no new environment values.** Home uses the existing session cookie, object storage and Mongo. Production is detected the way the app already does it (`gal1.production`: `APP_URL` / the request host is not a preview or local host).
- **New collections** (created on first use, no migration): `home_designs` (hearted Home designs; picture + swatches in object storage under the existing `home2` source), plus a `home` block on each version's confirm snapshot. Towers / models gain an optional `home_link` field.
- **Fonts for connected sites:** `GET /api/home4/fonts.css` answers with `Access-Control-Allow-Origin: *` and `Cache-Control: public, max-age=86400`; it only `@import`s Google Fonts (Cormorant Garamond + Manrope). Nothing private is in it.
- **Frame origins:** our app sends no `frame-src` CSP, so any https Home link can load in the frame. The Home **site** must allow being framed by our domain (no `X-Frame-Options: DENY/SAMEORIGIN`, no `frame-ancestors` that leaves us out). Studio shows "This site can't open inside the meeting" when it doesn't; Test my site shows the same as ✗ "Opens in a frame".
- **Messages:** the frame and our page talk with `postMessage` only; we accept messages from the saved link's exact origin and reply only to that origin.
- **Production safety (H6):** links to our own domain, preview hosts, localhost and private / link-local addresses are refused on production (DNS resolved server-side); the T-site, `/deny` and `/hang` test pages answer 404 on production; captures and screenshot uploads are rate-limited to 30 a minute per meeting. Details: `home6/security.md`.
- **Retention:** un-hearted Home designs older than 30 days are dropped by the existing `tidy_orphans.py` run, and then their pictures if no confirmed version or other record holds them. Zoom pictures are memory-only (15 min) and are never stored.
- **The Owner, after publish:** paste the "Copy update" text into ChatGPT for OLIVE (and each later site), republish the site, then press **Test my site** on the Olive tower/model box. All ✓ = ready.
