# "Make it perfect" programme v2: 12 phases × 25 pockets (grounded in AUDIT1)

Evidence: /app/memory/product/audit1/findings.md, with screenshots in audit1/shots/ (F1–F19). Rules: protect everything already built, add rather than rewrite, one phase at a time, independent E2E after each, never touch production data, no deploy (the Owner publishes), no paid AI in tests.

## Audit → phase map
| Finding | What's really wrong | Phase |
|---|---|---|
| F1 | Model can't confirm: needs ≥3 patterns in every space and ≥10 products in every category. Chips start red, so they look added. Edit/Archive hidden behind ⓘ, no Delete. Model Delete blocked by its own flat. | 13 |
| F2 | Scanned pages aren't split into products; junk whole-page pictures; Ø×H sizes and product codes not read; wrong caption used as the name | 13 |
| F3 | AI didn't fail on preview. There's no AI switch or screen, and the cap counts failed calls as spend. Need the exact production error text. | 13 |
| F4 | 2D/3D are only links: they open a new tab, give 401 on TV/family, and GLB can't be uploaded | 16 |
| F5 | No customers inside VV; a family can be linked only from Families → New family | 14–15 |
| F6–F8, F19 | Gallery is the external site in an iframe (26% of the screen); a photo opens a new tab; next takes 200–360 ms. Gallery and plans can be read straight from the link. | 16 |
| F9 | Designs covers are random fit pictures picked by modulo (11 of 24 duplicates); VV flats show "no flat type" | 17 |
| F10 | Classic view has Love/Maybe/No and no room picker | 17 |
| F11 | InDesign → Inspiration and the Inspiration chapter show the raw picture pool, not WoA | 17–18 |
| F12–F13 | Cards are 143–230 px wide; viewer 220–260 ms with no prefetch | 18 |
| F15 | VV flats use a separate hub; InDesign hearts never reach it | 17, 19 |
| F16 | VV Summary has no book or PDF before Confirm | 20 |
| F17 | Home Jewels isn't in Present yet (by design) | 21–22 |
| F18 | 180 "TEST tscheck…" families were missed by the sweep | 13 |

### 13 FIX1 Studio trust
13.1 minimums become advice: "Mark ready" works with a warning list · 13.2 space chips start OFF (outline) and turn solid when added · 13.3 a "Saved ✓ <time>" indicator on autosave · 13.4 visible Edit / Archive / Delete on every pattern and product row · 13.5 Delete with Undo (archive first, delete after 30 days) · 13.6 model Delete ignores its own source flat · 13.7 status words: In progress / Ready · 13.8 "Mark ready" undo · 13.9 checklist rows link to the gap · 13.10 PDF: split scanned pages into product crops · 13.11 drop whole-page pictures on text-only pages · 13.12 parse Ø×H / W×D×H sizes and product codes · 13.13 pick the name from the nearest caption · 13.14 per-page review and re-read · 13.15 PDF AI: a clear error text for every failure path · 13.16 the cap counts real spend only · 13.17 a `pdf2` switch (ON, explicit tap) · 13.18 Studio → Settings → AI switches & spend (Owner) · 13.19 the last 20 AI calls with results · 13.20 GLB/GLTF upload for 3D plans · 13.21 sweep the 180 "TEST tscheck" families (preview only) · 13.22 role guards + audit · 13.23 tests (no AI) · 13.24 regression · 13.25 independent E2E.

### 14 VVC1 Customers inside Veena Vatika
14.1 a Customers tab in the VV module · 14.2 list/search/filter by tower and stage · 14.3 Add customer (family, members, phones, notes) · 14.4 duplicate-phone check · 14.5 profile page · 14.6 members · 14.7 notes/contact log · 14.8 connect a flat: tower → flat · 14.9 one owner family per flat, with "Move" · 14.10 several flats per family · 14.11 unlink with Undo · 14.12 the flat dialog shows its family + "Connect customer" · 14.13 VV scope tag · 14.14 VV families hidden from the main Families list (with a note) · 14.15 reuse the family engine · 14.16 stages Lead → Visit → Presented → Confirmed · 14.17 attachments via storage · 14.18 roles · 14.19 privacy · 14.20 audit · 14.21 move an existing family into VV (Owner) · 14.22 empty states · 14.23 tests · 14.24 regression of Families/CUS · 14.25 independent E2E.

### 15 VVC2 Present from inside Veena Vatika
15.1 Present from the profile · 15.2 the meeting inside the VV shell, with Back to the profile · 15.3 a flat chooser when there are several · 15.4 TV pairing · 15.5 meeting history · 15.6 hearts summary · 15.7 book versions · 15.8 share link · 15.9 visits inside VV · 15.10 next step/reminder · 15.11 old routes for VV families redirect into VV · 15.12 deep links · 15.13 "In progress" models presentable · 15.14 staff-only gap hints · 15.15 tower dashboard · 15.16 CSV export (Owner) · 15.17 roles · 15.18 TV/share privacy · 15.19 speed ≤ 1 s · 15.20 phone width · 15.21 red-module styling · 15.22 audit · 15.23 tests · 15.24 regression · 15.25 independent E2E.

### 16 GAL1 Our own gallery + plans (Owner's idea)
16.1 a walkthrough-link reader: rooms (`const rooms`), gallery/{k}.jpg, thumbs, plan PDFs · 16.2 Olive, Marine, Pearl tested · 16.3 store once (sha256) via the adapter · 16.4 room → model-space mapping by name, with a manual map for the rest · 16.5 "Refresh from link" (Owner) with a diff · 16.6 graceful failure if the site changes · 16.7 a full-screen one-photo player in Your home (≥ 80% of the first screen) · 16.8 details scroll below · 16.9 prefetch ±2 and decode ahead (next ≤ 150 ms) · 16.10 swipe/keys · 16.11 tapping a photo opens ♥ with the room prefilled, never a new tab · 16.12 a heart = a vibe for that room → Heart/Inspiration · 16.13 2D plan inline (PDF → image pages, zoom/pan) · 16.14 3D plan inline (GLB orbit viewer, or images) · 16.15 plans served to the TV/family session (no 401) · 16.16 TV mirrors the photo/plan · 16.17 Welcome keeps the walkthrough (Auto walk) · 16.18 VV-hosted Marine still works · 16.19 Studio shows the imported gallery per model · 16.20 speed · 16.21 phone/tablet layouts · 16.22 no prices · 16.23 tests (local fake site) · 16.24 regression · 16.25 independent E2E.

### 17 IND2 InDesign restored + hearts
17.1 classic InDesign is the main view (Designs · Inspiration · Home Vibe · Room by Room · Colours) · 17.2 card-grid InDesign off · 17.3 Designs covers: real mood boards only (no modulo fit pictures, no duplicates) · 17.4 one ♥ on every design/board/vibe/colour · 17.5 room picker: this flat's rooms + Whole home, one tap · 17.6 remember the last room · 17.7 Undo · 17.8 Love/Maybe/No: Love = ♥ (kept), Maybe kept · 17.9 VV flats get InDesign content through model spaces → room types · 17.10 older flats unchanged plus ♥ · 17.11 InDesign → Inspiration shows mood/inspiration boards only · 17.12 the raw picture pool moves to WoA, sorted by category · 17.13 InDesign hearts flow into the hub · 17.14 earlier hearts kept · 17.15 large viewer with prefetch · 17.16 TV mirror · 17.17 Colours: palette → room · 17.18 Home Vibe defaults to Whole home · 17.19 speed · 17.20 phone width · 17.21 no prices · 17.22 audit · 17.23 tests · 17.24 regression · 17.25 independent E2E.

### 18 INSP5 Inspiration perfect
18.1 Pattern cards 2× (≈ 460 px at 1280) · 18.2 Specific cards 2× · 18.3 Inspirational/WoA 2× · 18.4 responsive columns · 18.5 viewer prefetch ±2 · 18.6 a shared image cache · 18.7 progressive load · 18.8 decode before swap · 18.9 skeletons without jump · 18.10 WoA sorted aisles · 18.11 sticky category chips · 18.12 the WoA heart verified end to end · 18.13 Hearted-only kept · 18.14 progress kept · 18.15 TV at the new sizes · 18.16 next ≤ 150 ms warm · 18.17 network budget · 18.18 phone · 18.19 no prices · 18.20 empty states · 18.21 earlier rules intact · 18.22 audit · 18.23 tests · 18.24 regression · 18.25 independent E2E.

### 19 HRT1 "Heart" chapter (one hub for every family)
19.1 rename Choose items → Heart (tablet, TV, phone, book) · 19.2 one hub for VV and older families · 19.3 every heart: InDesign, gallery vibes, patterns, products, Inspirational, WoA, Home Jewels · 19.4 grouped by room + Whole home · 19.5 model/room order · 19.6 Default / Not chosen · 19.7 "<n> to choose" · 19.8 Options deep links · 19.9 Back to the same spot · 19.10 remove with Undo · 19.11 move to another room · 19.12 large viewer · 19.13 counts · 19.14 Confirm (staff) · 19.15 TV · 19.16 earlier behaviour preserved · 19.17 speed · 19.18 phone · 19.19 no prices · 19.20 isolation · 19.21 audit · 19.22 labels · 19.23 tests · 19.24 regression · 19.25 independent E2E.

### 20 BOOK2 Summary + book builder for every family
20.1 Summary shows the chosen InDesign, vibes, patterns, products and jewels by room · 20.2 "Build book" any time (draft) · 20.3 page preview · 20.4 the earlier builder features (chapters on/off, order, cover) for VV flats too · 20.5 Your selections per room · 20.6 InDesign chapter · 20.7 patterns chapter · 20.8 products by category · 20.9 Home Jewels chapter · 20.10 Hindi title · 20.11 draft PDF with a "Draft" mark · 20.12 Confirm → frozen version · 20.13 history · 20.14 share the latest confirmed · 20.15 TV book pages · 20.16 page-by-page quality review · 20.17 ≤ 20 s · 20.18 older books unchanged unless rebuilt · 20.19 no prices · 20.20 isolation · 20.21 audit · 20.22 phone share · 20.23 tests · 20.24 regression · 20.25 independent E2E.

### 21 HJ2 Home Jewels library complete
21.1 resume collection · 21.2 the 6 thin categories to ≥ 20 · 21.3 ≥ 500 total · 21.4 a "food as subject" reject · 21.5 contact sheets · 21.6 the 7 tags · 21.7 vocabularies · 21.8 confidence queue · 21.9 free colour extraction · 21.10 tag editor · 21.11 bulk edit · 21.12 room fit · 21.13 style fit · 21.14 titles · 21.15 near-duplicates · 21.16 Owner approval (bulk) · 21.17 coverage · 21.18 gaps · 21.19 ≤ ₹1,000 total · 21.20 switch OFF · 21.21 licence audit · 21.22 roles · 21.23 tests · 21.24 regression · 21.25 independent E2E.

### 22 HJ3 Home Jewels store + Room complete
22.1 the chapter after Inspiration · 22.2 boutique hero per room · 22.3 room chips · 22.4 aisles · 22.5 editorial grid · 22.6 tag filter chips · 22.7 "Goes with your pattern" · 22.8 big cards + instant viewer · 22.9 ♥ → room(s), several allowed · 22.10 a jewels tray · 22.11 Undo · 22.12 in Heart · 22.13 in the book · 22.14 TV · 22.15 the Room complete moment (TV, 4 s) · 22.16 "See Home Jewels for <room>" · 22.17 speed · 22.18 empty states · 22.19 older flats · 22.20 no prices · 22.21 isolation · 22.22 audit · 22.23 tests · 22.24 regression · 22.25 independent E2E.

### 23 APP4 Phone parity (Expo specialist)
23.1–23.22 everything from phases 13–22 on the phone/tablet (customers, connect a flat, present from the profile, gallery player + plans, InDesign hearts, 2× cards, Heart, book builder, Home Jewels, Room complete, model ready, site camera kept, image cache, touch ≥ 44 pt, roles, no prices, real-phone checklist) · 23.23 tests · 23.24 regression · 23.25 independent E2E.

### 24 REL2 Perfect pass + sign-off
24.1 full journey regression · 24.2 speed · 24.3 privacy/roles · 24.4 paid AI · 24.5 lightness · 24.6 528-flat load · 24.7 visual polish · 24.8 wording · 24.9 empty/error states · 24.10 TV · 24.11 phone · 24.12 production pack · 24.13 production data safety (reversible one-time steps) · 24.14 deploy health check · 24.15 fix the pre-existing health items (cat1 upserts, fit/looks projections) · 24.16 Owner sign-off · 24.17 real-phone checklist · 24.18 15-min demo script · 24.19 docs index · 24.20 test hygiene · 24.21 fixtures dropped · 24.22 rollback note · 24.23 final suite · 24.24 independent full E2E · 24.25 handover.

Afterwards: 25–26 Neon, 27–29 Elite (plan_homejewels.md).
