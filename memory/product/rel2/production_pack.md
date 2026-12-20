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
| 3 | **Home Jewels bundle** (`backend/hj2_bundle.py`): copy the curated library (items + files by sha256 + credits) into production | the library was curated in preview | once, after HJ2 approval, by the Owner: preview `python hj2_bundle.py export` → ship `seed_data/hj2_bundle/` → production `python hj2_bundle.py import` | prints `{batch, items, assets}`; Studio → Home Jewels shows the counts; `/api/hj3/settings` → `show_chapter: true` once approved items exist | `python hj2_bundle.py revert <batch>` removes exactly what that import inserted (insert-only by id; nothing existing is touched). **Not run yet.** uitest jewels are never exported |
| 4 | **Supabase storage trial** (SUPA2) | new uploads land on Supabase during a 7-day trial | preview trial started 18 Dec 23:03 IST, ends 25 Dec 23:03 IST; production only if the Owner taps "Start 7-day trial" there | Studio → Asset sync → Storage shows "Trial on · ends …"; `GET /api/storage/supabase/trial` | "Stop trial" (new uploads go back to Emergent storage; files already on Supabase keep working through the adapter) |
| 5 | **Gallery import per real model** (GAL1) | Your home shows imported room photos instead of the external embed | per real model, by Owner/Designer: model page → Gallery → "Import from link" (preview shows added/changed/removed first) | the model's Gallery shows rooms with thumbnails; "Not mapped" rooms listed in Map rooms | Gallery → **Undo** (back exactly as before); with no imported photos the old embed stays |
| 6 | **Owner settings** Home Jewels chapter / Room complete moment | default **on**; the chapter only shows when ≥ 1 approved jewel exists | nothing to run | Studio → Home Jewels toggles | toggle off (hearts are never deleted) |
| 7 | **Paid AI** | every batch switch is off; `hj` is turned off by the run itself | nothing to run | Settings → Paid AI shows all batch features off | — |

## 4. No migrations
No family, selection, version, book, share or picture is rewritten on publish. Stored version PDFs and older families' default books are byte-identical (REL2 SHA snapshot: 0 diff).
