# LG-B rollout (LG.16–LG.21), plus the MAS1 tower-card fix

This change is styling only. Copy, routes and behaviour are the same, everything is light mode, nothing is green, and no AI was called (0 ai_calls since LG-B started). Frozen Selection PDF SEL-2026-00201-v3 is byte-identical (`lg_smoke.py` reports `hash_matches_frozen: true`).

## Order and tests per area
| # | Area | What changed | Tests run after it |
|---|---|---|---|
| 0 | MAS1 fix | Tower card shows the real floor range of its flats, e.g. "floors 5–54". This needed a new `floor_range` value in `GET /masters/projects/{sid}/towers`. | test_mas1 13/13 |
| 1 | Today + Sell | Hand-made white cards and table wrappers now use the kit `glass` surface. Loaders now use `lg-skeleton`. The price-calculator hub cards no longer darken their photos: the photo is shown at full strength and the text sits in a pearl caption below it. The Live Helper button is solid glass with no blur, so it never blurs a photo. Follow-ups/Leads now get the Sell tint. | lg_check today,sell (clean), leads + visits API 28/30 (see note 1) |
| 2 | Design | Same kit swap in 22 files: InDesign, library, boards, catalogue, design page, pictures, studio, fit, WoA, posters, films, mood-board setup, starter. Library chips over photos and the Curation focus bar no longer blur. | lg_check design + design+ (clean), test_pres2 + test_pres3 23 passed + 1 skipped |
| 3 | Societies & flats + Studio setup + Data | Same kit swap in 24 files, including the MAS1 screens and the shared `inp` input style, which is now a glass input. The look-card swatch chip has no blur. | lg_check societies, setup, data + extras (clean; see note 2), test_mas1 13/13 |
| 4 | Present + paired TV | The pre-pairing TV screen is a thick glass panel (`lg-glass lg-t3` + glint) on champagne silk. InDesign strip thumbnails show their label in pearl below the photo, not on a black band over it. Film posters no longer have a dark gradient. The end-meeting scrim, the poster viewer and the TV "Paused" chip have no blur. | lg_smoke (PDF frozen ✓, Present → InDesign 184 nodes, 0 page errors), test_pres1 + test_pres4 40/40 |
| 5 | Public website | Site and calculator wrappers are now transparent, so the silk shows through. On the design page, "Get this look" is the kit primary button, the secondary buttons and palette chips are glass, and the dark ink button is gone. The film dialog scrim is light with no blur. | lg_check public (clean), public API tests 22/22 |
| 6 | Per-area silk tints | `<html data-area>` is set by `useArea()`. The Shell picks the area from the sidebar group (`nav/area.js`); public pages are `public`, Present/TV are `present`. Tints follow the plan table: today pearl+soft sky, sell sky, design champagne, societies lightest teal, setup warm ivory, data silver-blue, present champagne (larger silk on desktop), public champagne. | lg_check all: 104 page loads, all clean (see note 2) |

## Speed fix: silk loads after first paint
- The first paint uses only the pearl background and area tint, with no image. `lgSilkAfterPaint()` loads `silk.svg` after the page has loaded and the browser is idle, then sets `--lg-silk` and `html.lg-silk-on`. Only one silk file is shipped.
- Measured on a production build (`yarn build`, served locally), FCP on `/designs/minimal-06`, 12 interleaved runs each:
  - Shipped (silk after paint): median **314.3 ms**.
  - No silk at all: **325.1 ms**.
  - Old eager silk: **376.2 ms**.
- So the shipped version adds **−10.8 ms (≈0, within noise; budget ≤50 ms)**, where eager silk added **+51 ms**. Details: `speed_fcp_minimal06.json` (script `lg_speed.py`).

## Files (frontend unless marked)
- Kit and plumbing:
  - `src/lg.css` (silk after paint, area tints, skeleton radius)
  - `src/lib/lg.js` (`useArea`, `lgSilkAfterPaint`)
  - `src/index.js`
  - `src/components/nav/area.js` (new)
  - `src/components/Shell.jsx`, `src/site/SiteShell.jsx`, `src/pages/calc/Public.jsx`
  - `src/pages/p5/Tv.jsx`, `src/pages/p5/Present.jsx`
- Today/Sell: `pages/Home.jsx`, `p10_2/Visits.jsx`, `p10_2/Leads.jsx`, `p5/Families.jsx`, `p5/Pricing.jsx`, `calc/Staff.jsx`, `calc/Public.jsx`, `components/Helper.jsx`
- Design:
  - `pages/Boards.jsx`, `CategoryPage.jsx`, `DesignEditor.jsx`, `DesignStudio.jsx`, `Guides.jsx`, `ItemDetail.jsx`, `Library.jsx`, `Starter.jsx`
  - `id1/Coverage.jsx`, `id1/Curation.jsx`, `id1/Vault.jsx`, `id2/DesignPage.jsx`, `id2/Designs.jsx`
  - `mb1/PosterStudio.jsx`, `p4/Packages.jsx`, `p4b/InDesign.jsx`, `p5/Films.jsx`, `p6/Favourites.jsx`, `p6/Woa.jsx`
  - `p7/BoardsAdmin.jsx`, `p8/EditorialAdmin.jsx`
- Societies/Setup/Data:
  - `p4b/Masters.jsx`, `MastersAdd.jsx`, `FlatTypeLibrary.jsx`, `RecentlyDeleted.jsx`, `Societies.jsx`, `Looks.jsx`
  - `p4/Sites.jsx`, `p4/Layouts.jsx`
  - `Studio.jsx`, `People.jsx`, `p10_2/Branches.jsx`, `p10_3/Offers.jsx`, `WhyVVAdmin.jsx`, `TestimonialsAdmin.jsx`, `p10_5/DemoData.jsx`
  - `p7/Bands.jsx`, `p8/Brand.jsx`, `p10/WebsiteAdmin.jsx`
  - `Imports.jsx`, `Ledger.jsx`, `Outbox.jsx`, `p10/Rights.jsx`, `p9/Growth.jsx`, `p9/SourceUsage.jsx`
- Present: `p6/InDesignChapter.jsx`, `p6/CustomiseChapter.jsx`, `p6/Pres3.jsx`, `p6/FitViews.jsx`, `components/meeting/Cinema.jsx`, `components/LookFilm.jsx`
- Public: `site/PublicDesign.jsx`, `site/Flat.jsx`, `site/InspirationBoard.jsx`, `pages/calc/Flow.jsx`, `components/calc/Results.jsx`
- Backend (MAS1 fix only): `backend/masters.py` (`floor_range`)

## Evidence in `/app/test_reports/lg/`
- `before_*` (70, from before the pause) and `after_*` (70): the same pages at 1440 and 390, for every area.
- Side-by-side sheets: `cmp_a.jpg` (Today/Sell/Design), `cmp_b.jpg` (Societies/Setup/Data/TV pair), `cmp_c.jpg` (Public/Present), `cmp_d.jpg` (390 samples).
- `check_all.json` / `lg_check.py`: each page at 1440 and 390, checked for page errors, green UI, large dark surfaces, and blur or tint over any visible photo (5 sample points per photo). This includes the FIT1, PRES and MAS1 screens that have no "before" shot.
- `speed_fcp_minimal06.json` / `lg_speed.py`; `lg_kitify.py` (the class swaps, listed per file); `lg_shots.py`; `lg_smoke.py`.

## Deviations and notes
1. Two visit-booking API tests (`test_jrn365`, `test_jrn373`) fail with 409 "slot taken". Those slots are held by earlier test runs. The backend for visits was not touched in LG-B, so this is test data, not a regression.
2. The checker flags a large dark block on Studio setup › Brand. That is the owner's own brand-colour preview (content), not UI.
3. Sticky top bars (staff, site, calculator) still use the LG-A navigation glass with blur. Photos that scroll under them are blurred only inside the bar strip, which is the kit's nav material. Every blur that sat on a photo inside the page was removed.
4. On `/designs/minimal-06` the glass palette chips are a little wider, so "Charcoal" wraps to a second line at 1440. On the TV pairing screen the headline wraps at 390.
5. The `before_sell_families` and `before_present_present` shots differ in content as well as style, because of later data and PRES4 (Show prices removed, a welcome film linked).
6. Tower B in "MAS1 Proof — Second project" shows "floors 5–54". The fix is reporting correctly: flat B-5401 was left by the tester and is linked to the family "tscheck-mas1-54 family". I left it as it is.
7. Not done here because they belong to LG-C: the contrast audit, the 4× CPU frame-rate check, and the Safari/Firefox device matrix. No independent testing-agent run was done, because you asked to review the screenshots first.
