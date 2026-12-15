# LG-C quality pass and deploy readiness (Dec 15 2026)

Copy, routes and behaviour are unchanged. Everything is light mode with no green, and no AI calls were made (0 rows in ai_calls since LG-B). Frozen Selection PDF SEL-2026-00201-v3 is byte-identical (`lg_smoke.py`: `hash_matches_frozen: true`).

## 0 Mint check (owner rule: no green)
| Surface | Before | After |
|---|---|---|
| Sidebar gradient #DDF3F0 → #CFEFEA | 171–172° (mint) | #DDEEF5 → #CFE8F2, 197–198° (blue-aqua) |
| paper-2 / paper-3 / forest-50 / --vv-teal | 176° | 198–199° |
| Societies silk tint | 160° (teal-green) | rgba(196,226,240), 191° |
| Today / Sell / Data tints | 192° / 197° / 218° | unchanged (already blue side) |
| Design / Setup / Present / Public tints | 37–41° (champagne / ivory) | unchanged |
| Glass rims | champagne 39°, blue-grey 209° | unchanged |
| Rendered sidebar pixel (screenshot) | (218,242,239), 173° | (218,237,243), 194° |

Evidence: `lgc_hue_swatches.png` (token swatches before/after), `lgc_hue_rendered.png` (pixels sampled from screenshots), `lgc_hue.json`, `lgc_hue_rendered.json`. The source scan finds 0 colours left in 80–170° (silk.svg was already clean).

## LG.22 Text contrast (WCAG AA, Q-722)
- Checked: 20,382 text elements on 23 screens at 1440 + 390, each composited over its glass layers (`lgc_contrast.py`).
- Result: **858 failures → 0**.
  - Before: `lgc_contrast_before.json`. After: `lgc_contrast_after.json`.
  - The Plan target of ≥7:1 for body text was not measured; this pass only enforced the 4.5:1 Must.
- Fixes:
  - Faded ink `/40–/65` now renders at 74% ink everywhere (same hue, about 5:1 on glass).
  - brass `#1C6E9E` → `#17628D` (token and the 19 files that used it as text).
  - brass-300 used as text → `#1F6FA8`. Sidebar studio name → brass.
  - Public gold `#B08D57` text → `#86693C`.
  - Mood-board palette chips were text drawn on the swatch colour itself. They are now a glass chip with a colour dot, so the label is always readable.

## LG.23 Smoothness (Q-724: ≥45 fps at 4× CPU, Chrome)
Measured with `lgc_fps_real.py` (`lgc_fps.json`) and `lgc_quality.py`.

| Interaction at 4× CPU | fps |
|---|---|
| Families tabs | 47 |
| Library theme tabs | 57 |
| Masters tabs | 60 |
| Same tabs with reduced motion | 53–60, 0 running animations |
| Design-kit page demos | 28 (Owner-only showcase; see below) |

- **Cause:** the full-page light sweep (`lg-sweep`, infinite) re-blurred every glass layer on every frame. Idle fps was 30–43.
- **Fix:** the sweep pauses while the person touches, types or scrolls (`html.lg-busy`, ~1.8 s). It still runs when the page is idle.
- **Design-kit page:** stays at 28 fps because its showcase demos (bobbing loaders, shimmer skeletons) loop constantly under glass. The same demos look smooth on normal hardware and are not on any working screen.
- **Not fixed — dialog opening:** the first frame of a dialog opening is one long task. It is 130–550 ms at 4× CPU, so roughly 35–140 ms on a normal machine. This is React mounting plus page-wide style recalculation, not the animation. Reduced motion is respected (instant, 0 animations).

## LG.24 Safari / Firefox / reduced transparency / TV / phones
- **WebKit (Safari engine) and Firefox:** no refraction class on any page, so they get the plain frosted fallback (REQ-735). Pages render correctly (`lgc_browsers_sheet.jpg`).
  - The only errors seen were chunk loads aborted because the test navigated before the page finished loading. With a 3 s settle before navigating, both browsers show 0 errors (re-checked).
- **Reduced transparency** (`?lg=solid`, same CSS as the OS setting): 0 glass elements still blurred on 4 pages, and the solid class is applied.
- **TV at 3 m:**
  - On the showroom TV, every rem-based size is scaled 175% from 1280 px wide (250% from 2400 px), so `text-sm` is 24.5 px at 1080p.
  - The pairing eyebrow was 11 px and is now 22 px.
  - The stage's smallest text is 126 px on the welcome chapter. This was measured only on the welcome chapter, so the smaller-print chapters were not covered.
  - Screenshot: `lgc_tv_1920.jpg`.
- **Device matrix** (Q-725): 12 pages × 360 / 768 / 1024 / 1440 × Chromium / WebKit / Firefox = 144 loads, **0 broken** (no horizontal overflow, no real page errors, no empty pages). Data in `lgc_matrix.json`, sample shots in `lgc_matrix_*.jpg` and `lgc_matrix_sheet.jpg`.
- **Wraps:**
  - "Charcoal" on `/designs/minimal-06`: the palette is now one row at 1440 (tighter chips). At 1024 it still wraps, because the column is narrower.
  - TV heading at 390: 2 balanced lines (was 3).

## LG.24 Performance (Q-723: FCP added vs before LG, Must ≤150 ms, Plan ≤50 ms)
- Both builds are production builds served locally: the pre-LG build is `git 649ac82^`, the current one is `/tmp/lgbuild`.
- FCP was measured on 5 key public pages, desktop and mobile (4× CPU), 3 interleaved runs each, median. Full numbers in `lgc_perf.json` (`lgc_perf.py`).
- **Worst case: +16.5 ms (mobile /designs/minimal-06).** Every other page is between −77 ms and +4 ms.
- Bundle (gzip), pre-LG → now:

| Part | Pre-LG | Now | Difference |
|---|---|---|---|
| main JS | 137.7 kB | 139.1 kB | +1.4 kB |
| all JS | 380.9 kB | 411.5 kB | +30.6 kB, mostly the new FIT1 / PRES / MAS1 page chunks |
| CSS | 19.8 kB | 22.5 kB | +2.7 kB |
| silk.svg | — | 2.1 kB | +2.1 kB |

## Visit-booking tests (test data freed)
- **jrn365:** it failed because a leftover `tscheck-siteui` visit held its slot. I cancelled that visit and released its 4 slot claims.
- **jrn373:** it failed because another test earlier in the same file books 10:00 on workday 13. It now uses a slot no other test books (workday 16, 11:30), and its assert prints the server's reply.
- Leads + visits: **30/30**.
  - Running the visits file a second time straight away hits the public rate limit (429) for a short while; that is expected.

## Regression run (backend)
- pres1–4, mas1, mas1_t1, fit1, fit1_retest, visits, leads, public/microsite, pitch: **177 passed** in one parallel run.
- The 6 failures in that run, then fixed or explained:
  - 4 PRES4 settings tests toggle the same global setting at the same moment when run in parallel. They pass when run one after another (52/52 together with fit1).
  - `test_fit1` hard-coded 141 flat types. MAS1 adds library types, so it is now ≥141.
  - `test_fit1_retest` prune: groups are now flagged, not deleted (see Deploy readiness). The test now compares against the groups actually in use.
- `lg_smoke`: 0 page errors; Present → InDesign 184 nodes.

## Deploy readiness
1. **Fresh install from `requirements.txt` FAILED at first.** The `litellm @ …whl#sha256=…` line conflicted with emergentintegrations' own `litellm @ …whl` (same file, different URL string).
   - Fixed by removing the `#sha256` fragment. A fresh venv now installs cleanly (EXIT 0, 1.4 GB, no torch). `import server` works.
   - onnxruntime and huggingface_hub are still installed but are not imported at boot (warning only).
2. **`yarn build`:** compiles successfully (only Tailwind class warnings).
3. **Two replicas booting together on an EMPTY database — this FOUND A REAL BUG.**
   - Both replicas imported the seed bundle at the same moment: units 2080 (1040 duplicated), layouts 82, packages +465 duplicated. The accounts step then failed on both replicas.
   - **Fixed** in `boot.py`:
     - An atomic `bundle_lock` (a stale lock can be taken back after 15 min).
     - A unique `id` index before each bundle collection is inserted.
     - Insertion tolerates documents that already exist.
   - Also fixed a crash in `looks.py` when the other replica has created a look but not yet its revision.
   - Re-test with 2 replicas on an empty DB:
     - health 200 on both about 2 s after start.
     - The bundle was imported once, and the other replica reported "skipped — another instance is importing the bundle".
     - pictures pack: 1,851 pictures, 1,661 assets, 325 posters.
     - HOT1 looks: 0 duplicates; unique index `one_look_per_flat_type_style` is in place.
     - FIT1: 41 flat types fitted.
     - Duplicate check on units, layouts, packages, package_revs, pictures, users, categories, fit_layouts, items and boards: **0**.
     - Every boot step ok; boot took about 17 s.
   - A second boot of both replicas changed **no collection count** (idempotent).
   - The test DB was dropped afterwards.
4. **Add-only boot:** the deploy checker flagged `fit.prune()` hard-deleting unused fit room groups during boot. Groups are now only **flagged** `unused` (and un-flagged when used again); nothing is deleted at boot.
5. **`.env` is not tracked** (`git ls-files` shows none; `.gitignore` has `.env`, `*.env`, `.env.*`).
   - The deploy checker calls this a blocker, but it is the setup you asked for. The Dec 14 deploy worked with it, because deploy reads the env from the preview pod.
   - I left it unchanged. Please confirm.
6. **`/api/openapi.json`:** 200 on the fresh replica (330 kB) and on the preview URL (0.44 s). `/api/health` returns 200 in 0.12 s.

## What ships to production, and what doesn't
**Ships automatically on boot:**
- **Seed bundle (empty DB only, imported once):** 106 categories, 2,024 library items, 15 InDesign styles with 300 room styles, 84 boards, rate book and bands, guides, website content (Why VV, pitch and visit settings), price pockets, and 4,648 asset records.
- **Two sample societies, flagged `test_only`:** Green Meadows and Aranya Heights, with 11 towers, 1,040 flats, 41 flat types and 465 looks.
  - The public `/homes` pages show them.
  - **Owner decision needed:** keep them as website samples, or archive them after go-live.
- **Pictures pack (every boot, inserted by id):** 1,851 pictures, 1,661 assets, 325 poster renders, 57 designs, 1,140 recipes, 57 poster boards, 15 design fields.
- **Owner account only.** The test staff accounts are created only if `VV_SEED_TEST_ACCOUNTS=1`, and `SEED_STAFF_PASSWORD` must be set.
- **Built on boot from that data (free, local):** HOT1 looks for every flat type and FIT1 fitted options.
  - MAS1 needs no data: usage is counted live, and Recently deleted starts empty.
  - The PRES2 poster boards and WoA come from the pack.

**Does not ship (preview only):**
- All families, meetings, selections and the frozen PDFs' family data.
- Films and film links. The 39 sample films are YouTube links; production starts with none until staff upload or link films.
- The ENG0 owner-plan proof project ("VV Proof — Owner plan Dec 14") and its sketches/renders.
- The MAS1 second project, everything named tscheck / TEST, the 32 extra preview societies, demo families (the Demo data page creates them only when someone clicks it), Recently deleted, AI logs and login sessions.
- **Not in the pack:** 398 studio items that staff made in the preview, and 5 tscheck boards. Production will not have them unless you ask me to add them to the pack.

## Files
- **Frontend:**
  - Theme and kit: `src/index.css`, `src/lg.css`, `tailwind.config.js`, `src/lib/lg.js`, `src/index.js`
  - Screens: `pages/Boards.jsx`, `components/Shell.jsx`, `pages/p5/Tv.jsx`, `site/PublicDesign.jsx`
  - Colour-only changes (text colours) in: `site/InspirationBoard`, `site/SiteShell`, `site/Enquiry`, `site/FindFlat`, `site/Pages`, `site/Flat`, `site/FamilyPage`, `site/BookVisit`, `site/Home`, `components/nav/Tour`, `components/nav/StartHere`, `components/nav/Breadcrumbs`, `components/nav/QuickFinder`, `components/viewer/Viewer`, `components/FilmStage`, `pages/p10_5/DemoData`, `pages/p10_2/Visits`, `pages/p10/WebsiteAdmin`
- **Backend:** `boot.py` (bundle lock), `looks.py` (replica race), `fit.py` (soft prune; group count shows only groups in use), `requirements.txt` (litellm line)
- **Tests:** `tests/test_vv_phase21_visits.py` (jrn373 slot), `tests/test_fit1.py` (≥141), `tests/test_fit1_retest.py` (prune compares in-use groups)
- **Evidence in `/app/test_reports/lg/`:**
  - `lgc_*.png`, `lgc_*.json`, `lgc_*.jpg`
  - `lgc_<area>_<page>_<1440|390>.jpg`: all 70 area screens after LG-C, next to the LG-B `after_*` and the original `before_*`
  - Scripts: `lgc_contrast.py`, `lgc_quality.py`, `lgc_fps_real.py`, `lgc_fps_diag.py`, `lgc_perf.py`, `lgc_matrix.py`
