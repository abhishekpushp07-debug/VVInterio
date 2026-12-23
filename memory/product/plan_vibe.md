# Plan — Owner production feedback, 20 Dec 2026 (phases 25–32)

Source: Owner's messages from production use (b2bpe.com), 20 Dec, plus clarifications:
- the 41 Inspirational Boards, and merging InDesign beautifully;
- "Upload your dream" with its three refinements and straight-to-WoA publishing;
- "no image wasted; every image with proper tags and product category".

The Owner delegated every decision to the CTO. The earlier plan_perfect phases 13–24 are done, except REL2 steps 7–10, which resume in phase 32. The Neon and Elite plans come after phase 32.

| Phase | Code | What |
|---|---|---|
| 25 | GAL2 | DONE. Immersive full-screen gallery, auto-import, sandboxed fallback, Ref errors, Confirm fallback. |
| 26 | SEL1 | One room plan: hearted products win, the vibe fills the rest (tickable), then defaults. Older families use Customise. Heart, Summary, TV, book (2D + 3D) and Confirm for every family all read it. Final independent test after the LIB1 matching hook. |
| 27 | LIB1 | One product taxonomy (incl. Lights, Rugs, Art, Mirrors, Decor, Plants, Curtains). An inventory of every image with kind, category, room, style, palette and tags, built free first (metadata, colour, local CLIP in preview) then an Owner-approved paid vision pass over all photos and vibe boards (cap ₹1,000 incl. boards; the leftovers cost ₹7). Board pictures cut into product crops tied to their item names, so vibe items get real pictures. New WoA aisles; library search; "Need a look" queue. **DONE 20 Dec**: tester iteration_141 11/0. 54 categories; 1,913 crops; 808 in WoA; one WoA with the woa_lib1 switch; live reader (₹200/month) and the REL3 bundle built. Spend ₹137.10. |
| 28 | VB1 | InDesign becomes one sub-tab, "Vibe Board" (mood boards + Colours + the 41 Inspirational Boards), made beautiful, with "Show All" as an in-presentation 5×5 grid. Studio "Vibe search". **DONE 21 Dec**: tester iteration_143 12/0 (1 blocked lane checked by hand). Q-2015 at 75.3%; 70/70 legacy plans byte-identical; 0 data changes. |
| 29 | NOTE1 | Summary: Notes per space (numbered, Save per room) and numbered Remarks, redesigned, included in the book. **DONE 21 Dec**: tester iteration_144 4/0 (backend 14/14); amounts masked in the book; p7 remarks kept. |
| 30 | DRM1 | "Upload your dream" above Confirm: product pictures go to WoA room → category, vibes to the Vibe Board, PDFs through our reader (with AI optional) so products land in the right categories. All published straight away and counted as the family's choice in the room plan and book. **DONE 21 Dec**: tester iteration_145 9/0, iteration_148 6/0 (browser retests); fake-store sweep verified test-only. Paused for the Owner deploy. |
| 31 | APP5 | Phone/tablet parity for 25–30. |
| 32 | REL3 | Independent full regression, REL2 steps 7–10, HJ2 approval and production bundles (HJ + LIB1 tags/crops). |

## Human checks after deploy (Owner said: "after deploy and all phases")
- On b2bpe.com, go to Studio → Asset sync: check for "Supabase connected · bucket ok" and that new uploads go to Supabase. If the trial is not started, start it or use Keep Supabase on (STO2). Upload one picture and confirm it appears under "On Supabase".
- Live uses its own database, so the Supabase switch starts OFF there. Until the Owner turns it on, live uploads land on Emergent.

## After the 21 Dec deploy (Owner-picked next items)
| # | Code | Scope |
|---|---|---|
| 31 | VB2 | PRIORITY (Owner, live feedback): Vibe Board with every presentable board (Home Vibe 163 + incomplete ones that pass the gate, Designs 59 incl. Burgundy Club, Inspirational as 41 vibes, 60 palettes), colour/room/style filters, search, Show All; WoA category search with main items first. 20 pockets. Spec: vb2/. |
| 31b | LIVE1 | Missing picture tile + one-tap re-upload (staff), Live setup page (auto-ticked post-deploy checks), Import progress bar (background job, resumable). Web. 12 pockets. Spec: live1/. |
| 32 | APP5 | Phone/tablet (Expo) parity for phases 25–31: full-screen gallery, effective room plan, Vibe Board, Notes/Remarks, Upload your dream, missing tile. Built by the Expo specialist. |
| 33 | REL3 | Final full verification, HJ approval + bundle, release sign-off. |

## Owner live feedback after the 21 Dec evening deploy (CTO order, Owner: "you decide, don't stop")
Live shows ~100 vibes because production has no Home Vibe `vibe_boards` (no import path existed) and likely no Design boards: 41 Inspirational + 60 palettes = 101.
| # | Code | Scope |
|---|---|---|
| 34 | MEET3 | Heart Confirm always works (no selection needed); Summary "Products from the vibe" section with a Keep toggle (default ON); Summary "Final confirmation"; no PDF in the presentation (switch "PDF in meeting" OFF); family profile "Confirmed selections" → Create PDF → Download (Families + VV profile). P0: resume preview jobs, trace the 2 missing hearts. Spec: meet3/. |
| 35 | VBL1 | Vibe boards bundle (Home Vibe + Designs + posters/renders by reference, insert-only, dry run/IMPORT/Undo) in "Import library from preview"; Show All lists every look; VB2 P13–P15, P18–P19 finish (book/TV for new kinds, Vibe search, speed, diff). |
| 36 | INSP6 | Specific categories as the WoA horizontal chip bar + rows; False ceiling swap Inspirational ↔ WoA (Inspiration tab only, Owner switch, reversible); WoA category search, main items first (VB2 P16–P17). |
| 37 | VVC3 | Rename "Customers" → "Families of Veena Vatika"; VV profile reuses the Families profile sections (measurement, documents, quotation, payments, receipts, agreement, timeline) on the same record and with the same role gates. |
| 38 | LIVE1 | Finish the UI (missing picture tile, Missing pictures page, Live setup page, import progress), the HJ book page check, and safe chunked trash archiving. |
| 39 | APP5 | Phone/tablet (Expo) parity for 25–38. **DONE**: tester iteration_156, 9/0. |
| 40 | HJ4 | Owner request: Studio → Home Jewels → Upload (pictures with category + tags; PDFs through the shared PDF processor → review → add). Behind the switch "Home Jewels upload" until tested. Spec: hj4/. |

## Remaining plan after the vvinterio.com move (Owner, 22 Dec: "plan every phase first, then make it error-free")
Production is now https://vvinterio.com.
| # | Code | Scope |
|---|---|---|
| 41 | LIVE2 | URGENT, live. (a) Login stays signed in on vvinterio.com: same-origin API at runtime, logout only on a real 401, sliding session. (b) Presentation navigation: section tabs always visible, a Back + breadcrumb on every drill-down, and phone/browser back closes the drill-down. (c) The new VV Interio logo everywhere: site, staff app, presentation, TV, share pages, every PDF, favicon, plus a Live setup step. Spec: live2/. |
| 40 | HJ4 | Finish Home Jewels upload (pictures + PDFs) after LIVE2. Spec: hj4/. |
| 42 | APP6 | Phone/tablet parity for LIVE2 (logo, back/breadcrumb, session) + HJ4 upload from the phone camera. |
| 44 | HJ5 | Owner (night of 22 Dec): Home Jewels to 2,000 premium pieces from free-licence libraries (no Pinterest; licence risk), HJ5 cap ₹1,000 more, CEO sheet review before approval. Spec: hj5/. Runs in the background alongside REL3; REL3 signs off after HJ5. |
| 43 | REL3 | Error-free release: full regression of every phase's journeys (web + phone), a console-error / 4xx-5xx / broken-image scan of every page, stale-test cleanup (fix1_public), the production checklist, sign-off. |

## Status 23 Dec
- DONE and independently tested:
  - MEET3: iteration_150, 6/0
  - VBL1: iteration_151, 6/0 (picture lane: env)
  - INSP6: iteration_152, 6/0
  - VVC3: iteration_153, 7/0
  - LIVE1 resume: iterations 154/155, 6/0
  - APP5: iteration_156, 9/0
  - LIVE2: iteration_158, 7/0
  - HJ4: iteration_159
  - APP6: iteration_160, 9/0
  - REL3: iterations 161/162, 6/0
- HJ5: free sources stopped by the Owner (no random jewels). Pinterest sheet 1: 23 approved. Total 395 real approved.
- Deployed to vvinterio.com: 5e7fa83. Fixes made after that deploy: df3c010 (share-book logo, dead spec items) and d35b96f (untagged jewels use their category's rooms). These need the next deploy.

| 45 | MEAS1 | Owner: feet + inches in every length input (web, then phone). Spec: meas1/. |
| 44b | HJ5 Pinterest sheet 2+ | The Owner filled 9 VV boards (~130 pins each, ~1,180). Pull → gates → AI → CEO sheets → approve. |
