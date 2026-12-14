# VV Interio — Handoff Guide (written Dec 14 2026, for the forked chat)

Read this first, then: `/app/memory/product/overview.md` (requirements + phase list), `/app/memory/PRD.md` (builder handovers, newest at the bottom), `/app/memory/product/plan_pictures.md`, `/app/memory/product/plan_liquid_glass.md`, `/app/memory/product/design_system.md`, `/app/memory/product/part2_memory.md`, `/app/memory/test_credentials.md` (logins — never paste passwords in chat).

## 1. The product
VV Interio = an interior-design sales studio + ERP for apartment families (VV is an interior company, NOT a property seller). Web-first FARM stack: FastAPI `/app/backend`, React `/app/frontend`, MongoDB. Builder agent = `web_app_dev` (web). Contracts at `/api/openapi.json`.
- Preview: https://decor-suite-1--8mcjvo5o.preview.emergentagent.com (env_slug `decor-suite-1--8mcjvo5o`)
- Production: https://b2bpe.com (custom domain, deployed Dec 14 2026; older host decor-suite-1.emergent.host). We cannot touch production; Owner redeploys after preview changes. If the Owner reports an issue, first ask: preview or production?

## 2. Owner's standing rules (follow always)
- The assistant is CTO with full authority: decide yourself, do not stop to ask, keep building phase after phase until all are done. Owner reviews at the end.
- "Golden / diamond rules": small, isolated, perfect pockets; a change in one pocket must never disturb another; be extremely careful with verified work; do not rush; positive + negative test for each pocket; frozen Selection PDFs stay byte-identical; nothing verified gets broken.
- Picture-first: designs and mood boards are shown as pictures, numbered ("Minimal 06"); text is one line.
- Light-only UI (no dark mode). Palette: sky blue, lightest teal, pearl white, faint baby-pink selected. NO green in the UI. PDF has its own premium maroon/oxblood + champagne-gold look.
- Claude Sonnet 5.5 for AI text features. Free / local models and free picture libraries preferred; "don't build everything with AI".
- PAID AI IS PAUSED by the Owner: growth Wave 1 + its auto-resume/retries, F-61 room visualisation, F-69 pitch coach, F-72 "Make a VV original", any bulk generation. Do not resume or spend Universal Key credit on these without the Owner saying so. Existing user-triggered AI features stay installed.
- Paid test `real_retry` runs only with `VV_ALLOW_PAID_TESTS=1`. DB-changing tests run serially (`-n 0`).
- Secrets: only via secrets_list / secrets_request; never in chat, never edit .env key lines, never commit secret values.

## 3. What is built and verified (summary)
In-app ledger (Mongo `pockets_v4`, 1,226 rows): 650 Verified · 25 Active · 542 Pending · 7 Blocked · 2 Deferred.
- Plan phases V01–V09, V20, V21 fully verified; V07–V18 mostly verified (a few Active/Pending pockets each); V19 and V22–V32 Pending (see §6).
- Foundation: catalogue import (46 families, 1,536 items, 3,605 images), library, studio approvals, 8 staff roles, email+password login with lockout, phone masking.
- Societies → towers → flats → flat types → rooms with sizes; quick flat entry; looks per flat type; Families (selections); Present mode + paired public TV; Films/YouTube (paste-link works; real upload needs Owner Google OAuth).
- InDesign selection, World of Aesthetics, mood assignment, deterministic price engine (paise), AI price explanation with fallback, immutable confirmations, premium Selection PDF v2 (Hindi + English).
- Brand kit, 24 editorial boards; public website (homes, work, process, visit, designs, society/flat lookup, calculator, rights page, enquiry); leads inbox; double-booking-safe visit booking (50 concurrent → exactly 1 succeeds) + front desk.
- Sales boosters (cycle 10.3) partly: non-AI slices done; Why VV / quiz / society proof in Present, finished-work uploads, offers in PDFs still open.
- Navigation (6 groups, ⌘K, + New, Start here, tour), DEMO dataset (load/archive/restore), shared full-screen image viewer everywhere (cycle 10.5) — verified.
- Deployment hardening: instant health, 15 guarded background boot steps, in-repo source data + seed bundle (13,019 docs), bundled fonts.
- Picture-first plan: ID1 picture foundation 26/26 Verified (sourcing Unsplash/Pixabay/Openverse/Wikimedia, local OpenCLIP+SigLIP auto-approval v2, rights ledger, curation, coverage); MB1 poster engine 25/25 Verified (8 poster layouts); ID2 design catalogue 23 Verified + 2 Deferred (72 numbered designs MIN/MOD/LUX-01…24, 1,140 recipes, 4,332 looks).
- ID3 picture-first InDesign: 16 of 25 Verified in the ledger (picture uplift, Present picture cards, viewer, compare, room-first browse, filters, public `/designs/<level>-<nn>` pages with gated private images). Live designs: Minimal 24 · Modern 24 · Luxe 20 (LUX-07, 13, 21, 22 Draft).

## 4. In flight / unfinished when this chat ended (do these first)
1. **ID3 second half (built, NOT verified, no builder report).** The builder stopped without a handback. Screenshots from Dec 13 18:04–18:10 show work on: Heart/Maybe/No on pictures (`id3b_viewer_heart`, `id3b_present_hearts`), TV following the viewer (`id3b_tv_follows_viewer`), public flat page galleries (`id3b_flat_gallery`, `id3b_flat_looks`), staff matrix thumbnails (`id3b_matrix_thumbnails`), analytics (`id3b_analytics`), films from real pictures (`id3_film_frames`), posters re-rendered (`id3_posters_*`), all in `/app/test_reports/`. Ledger still shows ID3.09, .12, .13, .14, .16, .18, .19, .21, .22 Pending. → Start a builder session, ask it to inspect what exists, finish ID3.09/.12/.13/.14/.16/.18/.19/.21/.22, refill the 4 Draft Luxe designs (licensed quality pictures), fix the 26 stale posters (never bake Unsplash into stored posters), write its PRD handover, run serial regression, then run e2e_tester with `/app/memory/product/id3/requirement.md` + `/app/memory/product/id3/journeys.md` (JRN-459…JRN-475).
2. **Deployment root cause still present.** An earlier deploy failed: the deployer installs a `pip freeze` of the preview env, which contains `torch==2.15.0+cpu`, `torchvision==0.29.2+cpu`, open_clip_torch, timm, transformers (+ tokenizers downgraded to 0.21.4). "+cpu" wheels are not on PyPI. The Owner's latest deploy to b2bpe.com reported success, but the torch stack is STILL in `/root/.venv` (checked Dec 14), so the next deploy may fail again. Fix sent to the builder but never done: move the local picture-model stack into its own isolated virtualenv (outside git/deploy, recreate-by-script, curation calls it as a separate process); uninstall it from the main env; restore tokenizers; ensure `pip freeze` resolves from PyPI (`pip install --no-deps --dry-run`); backend boots without torch; cold-start rehearsal; one real local classification batch to prove curation still works.
3. **Security:** an earlier builder removed `.env` from `.gitignore`. Check that no secret values are tracked in git; restore ignoring if safe for the platform (ask support_agent about the platform's deploy needs if unsure). Never tell the Owner a private repo makes this safe.

## 5. Next phases in order (after §4)
1. **LG — Liquid Lucidity** (Owner, Dec 13): the thick, refractive, liquid-glass look from 4 toggle screenshots across the WHOLE website + app; satin-silk backgrounds with a different tint per area; liquid morphing controls; photos never blurred; light-only. 25 pockets LG.01–LG.25 in `plan_liquid_glass.md`; references in `/app/memory/product/refs/liquid_glass/`; tokens in `design_system.md` v3. Write `lg/requirement.md` + `lg/journeys.md` before kickoff (load the e4-product-spec skill first). Every later screen uses the LG kit.
2. **MB2** board picture supply → **MB3** board library ×300+ finished poster boards → **MB4** mood-boards section/magazine gallery → **ID4** "6 + 7 inspired" per-room mixing → **MB5** boards in the sales flow → **ID5** fit-to-flat pictures + hotspots → **MB6** public & production → **ID6** scale (36–48 designs/level), QA ≤3%, AI lane behind Owner switch. Pocket lists in `plan_pictures.md`. Each phase: write requirement + journeys right before kickoff from what was actually delivered.
3. Remaining sales boosters (cycle 10.3: Why VV in Present + PDF page, quiz in Present/TV, society proof, finished-work photo uploads with consent, offers in Review/PDF), 10.4 world inspiration engine leftovers (supplier media, own-project shoots, 3D/AR viewer).
4. Plan phases V22–V32 (cycles 11–15): site measurement, quotation + rate book, interior order booking, payments (manual entry, maker/checker, receipts, paise), customer hub + private client room, production/procurement/site execution/aftercare, offices, owner dashboard, messaging, security, go-live. If online payments are ever added, follow the platform's Stripe rules (never ask the Owner for Stripe keys).
5. **PART 2 — PARKED** (`part2_memory.md`): multi-company sign-up, company code like KKFF24, phone + 4-digit PIN logins, staff join by code with owner approval, shared VV database, mobile app; phases P2-01…P2-30. Do NOT plan or build until the Owner discusses it. Part 1 finishes first.

## 6. Integrations and keys (state on Dec 14)
- Set: EMERGENT_LLM_KEY (managed), EMERGENT_STORAGE_KEY (managed), UNSPLASH_ACCESS_KEY, PIXABAY_API_KEY, SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY (saved, unused — MongoDB stays), JWT_SECRET, SEED_STAFF_PASSWORD, PUBLIC_BASE_URL, VV_SOURCE_DIR.
- Not set: PEXELS_API_KEY (importer dormant), SUPABASE_ANON_KEY, Google YouTube OAuth (GOOGLE_YT_CLIENT_ID / SECRET) for real uploads.
- Unsplash: hotlink only + credit + download ping (hourly limit); never store or bake into posters/films. Pixabay: stored copies with credit. Openverse/Wikimedia: CC0/PD/CC BY/CC BY-SA with credit; NC/ND refused. Pinterest/Google/Livspace: private inspiration vault only.
- Messages (WhatsApp/email): test outbox only, nothing really sent. Object storage deletes not allowed (orphans logged in `/app/memory/storage_tidy_log.jsonl`).

## 7. Known limits / accepted deviations
- Picture auto-approval accuracy is sample-based (latest audit 97.5%, 1/40 wrong); unsure pictures stay hidden.
- Growth quality samples were 8% rejected vs ≤5% target — growth paused, not accepted.
- 3 known live-AI tests fail because of the daily spend limit (not bugs).
- Family profile still shows full mobile number to front desk (older acknowledged deviation).
- Desktop shared viewer uses a dark backdrop (to be fixed in LG.13).
- Production content: ID2 looks are not in the content pack; generate looks per flat type in production with "Create looks". Picture sourcing jobs don't auto-resume after restart (`python pictures_job.py run --id sourcing --target N`).
- Why VV / brand / branch content blank on purpose (Owner must supply real content).

## 8. Testing evidence locations
- Independent tester reports: `/app/e1_test_reports/iteration_*.json` (latest independent: iteration_14, cycle 10.2, 10/10 passed). Builder's own testing-agent rounds referenced up to iteration_38.
- Screenshots: `/app/test_reports/`. Backend tests: `/app/backend/tests/`.
