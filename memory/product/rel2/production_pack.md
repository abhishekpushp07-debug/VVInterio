# Production pack — REL2 update (phases 13–24)

Read with `rel1/production_pack.md` (Phase 12a). Nothing here is published: **you publish when you are ready.** Every one-time step below has *what / why / when / check / undo*.

## 1. What is new since REL1
- **Present:** InDesign (classic), Inspiration galleries (INSP5), **Heart** hub for every family (HRT1), **Summary + book for every family** with "Preview book" / staff "Download draft PDF" and Book options (BOOK2), **Home Jewels** chapter + Room complete moment (HJ3, shows only once jewels are approved).
- **Studio:** Home Jewels library (HJ1/HJ2: categories, review queue, Check tags, coverage, near-duplicates, CSV), model Gallery import (GAL1).
- **Phone app** APP4a/APP4b (same endpoints; built separately).
- **Fixes:** one open meeting per family (switching flats ends the previous one; double taps safe), CAT1 lists rebuilt without an empty moment, faster Fit rooms view.

## 2. Environment — do NOT copy from preview to production
Production keeps its own values for: `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`, `JWT_SECRET`, `SEED_STAFF_PASSWORD`, `PUBLIC_BASE_URL`, `EXPERIENCE_PREVIEW_HOST_SUFFIX`, `TIGRIS_ENDPOINT`, `TIGRIS_ACCESS_KEY_ID`, `TIGRIS_SECRET_ACCESS_KEY`, `TIGRIS_BUCKET`, `VV_SOURCE_DIR`, and every managed key (Emergent LLM key, storage, Supabase). **`GAL1_ALLOW_LOOPBACK` must not exist in production** (preview-only: lets gallery tests read local fake sites). Frontend: `REACT_APP_BACKEND_URL` is set by the platform.

## 3. One-time steps

| # | What | Why | When | Check | Undo |
|---|---|---|---|---|---|
| 1 | **New indexes** created on server start, incl. `present_sessions.open_key` (partial unique: only rows that have `open_key`) | faster reads; at most one open meeting per family | automatic, first start | `db.present_sessions.getIndexes()` lists `open_key_1`; opening a meeting twice returns the same meeting | `db.present_sessions.dropIndex("open_key_1")` (meetings keep working; double-tap protection is lost) |
| 2 | **open_key on existing data** | none needed — old open meetings have no `open_key`, so the partial index ignores them; the next meeting opened gets one | nothing to run | `db.present_sessions.countDocuments({open_key:{$exists:true}, ended_at:{$ne:null}}) == 0` | — |
| 3 | **Home Jewels bundle** — one-time move of the curated library | the library was curated in preview | once, after HJ2 approval, by the Owner — see **§5** | §5 step 3 | §5 step 4 |
| 4 | **Supabase storage trial** (SUPA2) | new uploads land on Supabase during a 7-day trial | preview trial started 18 Dec 23:03 IST, ends 25 Dec 23:03 IST; production only if the Owner taps "Start 7-day trial" there | Studio → Asset sync → Storage shows "Trial on · ends …"; `GET /api/storage/supabase/trial` | "Stop trial" (new uploads go back to Emergent storage; files already on Supabase keep working through the adapter) |
| 5 | **Gallery import per real model** (GAL1) | Your home shows imported room photos instead of the external embed | per real model, by Owner/Designer: model page → Gallery → "Import from link" (preview shows added/changed/removed first) | the model's Gallery shows rooms with thumbnails; "Not mapped" rooms listed in Map rooms | Gallery → **Undo** (back exactly as before); with no imported photos the old embed stays |
| 6 | **Owner settings** Home Jewels chapter / Room complete moment | default **on**; the chapter only shows when ≥ 1 approved jewel exists | nothing to run | Studio → Home Jewels toggles | toggle off (hearts are never deleted) |
| 7 | **Paid AI** | every batch switch is off; `hj` is turned off by the run itself | nothing to run | Settings → Paid AI shows all batch features off | — |
| 8 | **Owner identity** (`migrations.owner_identity_v1`) | the real Owner signs in as himself | automatic, first start with `OWNER_LOGIN_PASSWORD` set (production: the seed Owner is renamed **in place** to Manishankar / mani@vvinterio.com — same id, so ideas, settings and history stay; preview: Manishankar is added and owner@vvinterio.test keeps working) | sign in as mani@vvinterio.com; greeting "Manishankar"; Team lists him as Owner; owner@vvinterio.test is refused; restarts never re-create it | change name / email / password in the app (Team → Owner); the marker means start-up never overwrites them. Missing `OWNER_LOGIN_PASSWORD` → the step is skipped with a warning (no secret logged) |
| 9 | **Fresh start** (FRESH1) | production starts from zero for the data the Owner enters | only when the Owner chooses: Studio setup → Fresh start (Owner only; never at start-up, on a schedule or in tests) | the preview screen lists every group and society with counts, plus a locked **Kept** list; after the run: Customers 0, Veena Vatika flats unchanged, library counts unchanged | type RESTORE on the last run (30 days); puts the old entries back without overwriting anything newer. Proof: `rel2/fresh_start_proof.md` |
| 10 | **OCR memory** | scanned PDF pages are read by the built-in OCR (RapidOCR); one page peaks ~650–780 MB | nothing to run | Grow tier (4 GB): OCR runs. PDF work runs in its own worker process (marked first to stop if memory ever runs out — never the API); Re-read page also runs there; OCR starts only with ≥ 700 MB free (`PDF_OCR_NEED_MB`), otherwise the page is read without OCR and the worker log says so | nothing needed on 4 GB. On a smaller tier OCR simply skips itself; to keep it off entirely set `PDF_OCR_NEED_MB` very high (e.g. 100000) |

## 4. No migrations
No family, selection, version, book, share or picture is rewritten on publish. Stored version PDFs and older families' default books are byte-identical (REL2 SHA snapshot: 0 diff).

## 5. Home Jewels — one-time import (Owner, after approval)
Studio → Home Jewels → **Library bundle** panel (Owner only). Uitest jewels are never exported.
1. **Export (preview).** After approving on preview, press **Export bundle**. It writes `backend/seed_data/hj2_bundle/` (manifest + one file per picture, by sha256; approved and ready jewels, tags, credits, licences, categories). Check: the panel says "Shipped with this release: N jewels (A approved) · P pictures". Ask the agent to commit it, then save to GitHub.
2. **Publish.** Deploy as usual; the bundle travels with the code. Nothing is imported automatically.
3. **Import + verify (production).** Studio → Home Jewels → **Import bundle**. It inserts only jewels and pictures that are not there yet (by id) and stores each picture in production storage (sha256 checked). Check: the job line shows `{batch, items, assets}`; the header count matches the bundle; "N already here" equals the bundle size; open three jewels (picture, title, credit + licence); `/api/hj3/settings` shows the chapter once approved jewels exist; present a uitest-free customer → Home Jewels chapter appears. Running Import again inserts 0.
4. **Undo.** **Undo import** on the same panel removes exactly the jewels and picture records that import inserted (anything that was already there is untouched; stored files stay). Hearts on removed jewels simply stop showing. CLI equivalent on any environment: `python hj2_bundle.py export|import|revert <batch>`.

## 6. Deploy health notes (the static checker's remaining findings, and why they stay)
| Finding | Decision | Why |
|---|---|---|
| `.gitignore` ignores `.env` / `*.env` | keep | OPS1: environment files never go to git; the platform injects production values. |
| ML packages (onnxruntime, rapidocr, opencv) in requirements | keep | built-in OCR for scanned PDFs when there is no Tesseract binary; imported only inside the OCR / picture functions (a plain `import server` loads none of them, 141 MB). |
| Start-up deletes expired PDF candidates | keep | PDF1 design: unreviewed candidates of finished jobs expire; it runs as a background start-up step, never touches added patterns / products, stored files or PDFs. |
| Demo seeds (Aranya Heights, Green Meadows) | keep | add-only and skipped once those sites exist or after a Fresh start (marker). |
| Possible slow queries (`cus1.py`, `pool1.py`) | keep | measured in `rel2/speed.md` within budget at 528 flats. |
| Health / memory | ok | cold start → first `/api/health` 200 in 1.5 s; health keeps answering (slowest 61 ms) while the 30 background start-up steps run; idle API RSS 199–204 MB; clean `pip install -r requirements.txt` resolves (all 149 pins, `pip check` clean). Probe: `e1_tests/rel2_boot_probe.py`. |
