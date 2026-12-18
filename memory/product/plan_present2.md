# Presentation 2.0 + Veena Vatika programme — 12 phases × 25 pockets

Version 2 (20 Dec 2026), replanned after the owner's corrections. Parent: [overview.md](overview.md).

## Owner's words (condensed, 18 + 20 Dec)
- Welcome tied to the **tower**: project name + the tower's walkthrough in auto walk; no tower → VV's own walkthrough. Your home: same walkthrough opening on its **gallery**; only that flat's details.
- "Designs" → **InDesign** with sub-tabs Designs · Inspiration · Home Vibe · Room by Room · Colours.
- **Name is Veena Vatika.** 528 flats **added manually inside towers**: Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48 (with flat codes).
- "Per room first add **spaces**" — e.g. 8: Living room, Dining, Kitchen, Master bedroom, Bedroom 2, Guest/Child room, Study, Balconies.
- "In all added spaces add **up to 10, minimum 3 patterns**." A pattern = the **overview** of a space ("shows the whole living room, including the TV cabinet, sofa sitting … temple … wardrobe … trophy cabinet").
- "Once pattern selected, **Specific** should open again as spaces — but this time **product category**." Product categories are added per space like spaces (e.g. Sofa). "**Up to 100 products per product category** for a particular flat, **minimum 10**."
- Flow: 1. choose the overview (pattern) of each space, 2. choose the product from each product category.
- "**Every card** … only an image card with two buttons: **View details** (measurements and all) and **Heart** (selected for that flat)". Everything tagged ("this pattern selected in living room"). Product heart: "Do you want to select it for multiple rooms?"
- "Very flexible, very aesthetic, very presentable. Do not write a lot. Use toggle buttons."
- Model flats in a tower (pick a flat, add assets, Confirm); flats choose their model from a dropdown; several models per tower; **assets referenced, never copied**; module built "in red".
- Unused assets (e.g. Pearl's) go to Inspirational by category; nothing wasted.
- Choose items shows everything chosen + defaults; Options → back to that item; **Confirm** → download the book.
- Flexible copying of whole or selected assets.
- PDF: "add **AI button (Opus 5.5 from Emergent)** … inexpensive … index or look or words … **maximum $0.5 per PDF** … only when clicked; firstly your processor will try."

## CTO decisions
- **Name** "Veena Vatika", editable. **Towers** Aqua, Marine, Olive, Pearl, Aries, Orion with targets 48/144/144/72/72/48 (= 528). Flats are entered by hand inside each tower (type one, or paste a list of codes); no automatic generation. A counter shows "37 of 48 added".
- **Red module** "Veena Vatika" in Studio (red accent only here). "Focus project" switch: on = Present/Studio open on Veena Vatika; off = public mode.
- **Hierarchy of content:** Model flat → Spaces → (Patterns 3–10 per space) and (Product categories per space → Products 10–100 per category). Owner adds spaces and product categories (free names, with suggestions). Min/max are shown as a checklist ("Living: 2 of min 3 patterns") — the model can be saved as draft below minimum, but can be Confirmed only when every space has ≥3 patterns and every product category ≥10 products. (interpreted)
- **Model = reference pack.** Flats store only `model_id`; resolution flat (own additions/hides) → model → tower → project. Editing a model updates every flat instantly; no files are copied.
- **Universal card:** image only + two buttons: **ⓘ View details** (name, measurements W×D×H, material/finish, notes, source) and **♥ Heart**. Used everywhere in Present: designs, boards, home vibes, colours, patterns, products, pool, WoA.
- **Heart = select for this flat.** Each heart is tagged with what + where (space, product category). Hearting opens a small toggle sheet: the current space is on; "Also use in…" toggles for other spaces (and "Whole home" for designs/boards/vibes). Patterns: one per space (hearting another replaces it, with Undo). Products: one per category per space by default; "allow several" toggle per category (e.g. 2 wardrobes). (interpreted)
- **Defaults:** each model marks the pattern and products seen in its walkthrough ("In walkthrough"); a space with no heart uses its default, labelled "Default".
- Existing hearts/loved items stay valid; the book's "Inspirations you loved" becomes "Your selections" grouped by space.
- **Confirm** freezes a selection version; changes later = new version; the book download appears after Confirm.
- **PDF AI button:** our processor runs first (images + page text + index pages). Staff may click **"Improve with AI"** per PDF: Claude **Opus 5.5** via the Emergent LLM key, text-first (index pages, page words, captions) and only small page thumbnails when text is missing; hard cap **$0.50 per PDF** (estimate shown before running, stops at the cap); never automatic, never from tests; ledger kind `pdf_ai`.
- **No prices** anywhere in Present, book, share, TV. Money roles unchanged.
- **Paused content work** (BC2c room boards; mbr6b ₹677.60 of ₹800, OFF) is stabilised in pocket 1.1 and resumes after this programme.

## Phases

### Phase 1 — VV1 Veena Vatika foundation (red module)
1.1 Stabilise paused BC2c work · 1.2 red module shell · 1.3 Focus-project switch · 1.4 create Veena Vatika · 1.5 six towers + targets · 1.6 tower page with flat list · 1.7 add one flat (code) · 1.8 paste many codes · 1.9 refuse duplicates/bad codes · 1.10 counter "x of target" · 1.11 edit/rename/remove empty flat · 1.12 floor grouping from code · 1.13 flat type (layout) per flat · 1.14 bulk flat type · 1.15 search · 1.16 tower walkthrough link · 1.17 project walkthrough link · 1.18 link check + modes · 1.19 roles · 1.20 audit + undo · 1.21 empty states · 1.22 tablet layout · 1.23 OpenAPI + tests · 1.24 guard other projects · 1.25 independent E2E.

### Phase 2 — MOD1 Model flats + spaces
2.1 Model entity · 2.2 "Create model flat" in a tower · 2.3 pick reference flat · 2.4 name + flat type · 2.5 add spaces (suggested 8, free names) · 2.6 reorder/rename/remove spaces · 2.7 space size (ft/m toggle) · 2.8 walkthrough link + default mode · 2.9 gallery link · 2.10 2D plan · 2.11 3D plan · 2.12 completeness checklist · 2.13 Save draft / Confirm · 2.14 tower list "Model" dropdown per flat · 2.15 bulk apply to selected flats · 2.16 several models per tower · 2.17 change/remove model · 2.18 resolution flat → model → tower → project · 2.19 flat's own additions/hides · 2.20 "Used by N flats" · 2.21 edits reach all flats instantly · 2.22 no file copies (proof) · 2.23 speed on 144 flats · 2.24 tests · 2.25 independent E2E.

### Phase 3 — PAT1 Patterns per space
3.1 Pattern item kind · 3.2 space → patterns board · 3.3 upload many · 3.4 min 3 / max 10 rule · 3.5 details: title, size, notes · 3.6 "In walkthrough" default · 3.7 reorder · 3.8 replace/archive/restore · 3.9 tower/project patterns inherited · 3.10 hide per flat · 3.11 thumbnails · 3.12 card preview · 3.13 checklist per space · 3.14 PDF add as patterns · 3.15 Object Storage only · 3.16 HEIC note · 3.17 credits/source · 3.18 pool eligibility · 3.19 roles · 3.20 audit · 3.21 speed · 3.22 empty state · 3.23 tests · 3.24 polish · 3.25 independent E2E.

### Phase 4 — PROD1 Product categories + products
4.1 Product item kind · 4.2 add product categories per space (suggestions: Sofa, TV cabinet, Dining table, False ceiling, Bed, Wardrobe, Modular kitchen, Temple, Trophy cabinet…) · 4.3 reorder/rename/remove · 4.4 upload many into a category · 4.5 min 10 / max 100 rule · 4.6 details: name, W×D×H, material, finish, notes · 4.7 bulk edit details · 4.8 "In walkthrough" default · 4.9 "allow several" toggle per category · 4.10 reorder · 4.11 archive/restore · 4.12 inherited from tower/project · 4.13 hide per flat · 4.14 thumbnails · 4.15 checklist per category · 4.16 counts "37/100" · 4.17 duplicate detection · 4.18 Object Storage only · 4.19 pool eligibility · 4.20 roles · 4.21 audit · 4.22 speed with 100 × categories · 4.23 tests · 4.24 polish · 4.25 independent E2E.

### Phase 5 — PDF2 Catalogues: our processor + AI button
5.1 Upload PDF into a space/category · 5.2 multi-PDF queue · 5.3 background extraction · 5.4 read page words · 5.5 read index/contents pages · 5.6 suggest category from words · 5.7 suggest product name + size from words · 5.8 group by section/page · 5.9 logo/repeat/tiny filter · 5.10 review grid with select all/range · 5.11 bulk assign space + category · 5.12 crop · 5.13 add as products or patterns, once · 5.14 provenance PDF · page · 5.15 "Improve with AI" button (Opus 5.5, Emergent key) · 5.16 cost estimate before run · 5.17 hard cap $0.50 per PDF · 5.18 text-first, thumbnails only if no text · 5.19 AI suggestions shown, staff accepts · 5.20 ledger + switch, never in tests · 5.21 progress/resume · 5.22 200-image proof run · 5.23 refusals kept · 5.24 owner real-catalogue check · 5.25 independent E2E.

### Phase 6 — PRE1 Welcome, Your home, InDesign shell
6.1 Welcome from tower + project name · 6.2 tower walkthrough auto walk · 6.3 fallback VV walkthrough · 6.4 independent homes · 6.5 full screen + TV · 6.6 Your home = this flat only (proof) · 6.7 walkthrough opens on gallery · 6.8 details from model + flat · 6.9 spaces list with sizes · 6.10 2D/3D plans · 6.11 rename to InDesign · 6.12 sub-tabs Designs · Inspiration · Home Vibe · Room by Room · Colours · 6.13 Colours moved in · 6.14 new chapter order · 6.15 back/deep links · 6.16 TV per sub-tab · 6.17 speed · 6.18 empty states · 6.19 no prices · 6.20 roles · 6.21 old meetings open · 6.22 share/book unaffected · 6.23 tests · 6.24 polish · 6.25 independent E2E.

### Phase 7 — CARD1 Universal card + Heart = select
7.1 Card component (image, ⓘ, ♥) · 7.2 View details sheet (measurements, material, notes) · 7.3 heart sheet with space toggles · 7.4 "Also use in…" multi-space · 7.5 "Whole home" for designs/boards/vibes · 7.6 tags (what + where) saved · 7.7 one pattern per space rule · 7.8 one/several products per category · 7.9 Undo · 7.10 hearted state on cards · 7.11 defaults labelled · 7.12 apply to InDesign Designs · 7.13 Inspiration boards · 7.14 Home Vibe · 7.15 Room by Room · 7.16 Colours · 7.17 staff "Move to…" renamed "Re-file (staff)" · 7.18 old hearts migrated as selections (no loss) · 7.19 TV shows hearts · 7.20 keyboard/swipe · 7.21 speed · 7.22 no prices · 7.23 tests · 7.24 polish · 7.25 independent E2E.

### Phase 8 — PRE3 Inspiration rebuilt: Pattern → Specific
8.1 Sub-sections Pattern · Specific · Inspirational · World of Aesthetics (toggle bar) · 8.2 Pattern: spaces as chips · 8.3 3–10 pattern cards per space · 8.4 heart a pattern · 8.5 auto-advance to next space (toggle) · 8.6 Specific: spaces as chips · 8.7 chosen pattern shown small on top · 8.8 product categories as rows · 8.9 compact cards, many per screen · 8.10 minimise/maximise per category · 8.11 heart a product (+ multi-space) · 8.12 progress "Living 4/5" · 8.13 only this flat's model/tower/project items · 8.14 defaults · 8.15 filters (toggle: hearted only) · 8.16 lazy loading 100 per row · 8.17 TV mirror · 8.18 mobile web · 8.19 no prices · 8.20 empty states with owner hint · 8.21 hearts flow to Choose items · 8.22 roles · 8.23 tests · 8.24 polish · 8.25 independent E2E.

### Phase 9 — PRE4 Inspirational + World of Aesthetics as options
9.1 Same card + heart · 9.2 heart asks space + product category · 9.3 replaces/adds per category rule · 9.4 source label · 9.5 unused assets of all towers (e.g. Pearl) by category · 9.6 exclude this flat's own items · 9.7 privacy labels · 9.8 filters space/category · 9.9 ranking by family spaces/style · 9.10 boards as space vibe · 9.11 dedupe · 9.12 coverage report "nothing wasted" · 9.13 speed · 9.14 TV · 9.15 mobile web · 9.16 no prices · 9.17 roles · 9.18 audit · 9.19 Undo · 9.20 regression POOL1 · 9.21 regression WoA · 9.22 owner check · 9.23 tests · 9.24 polish · 9.25 independent E2E.

### Phase 10 — PRE5 Choose items, Confirm, book
10.1 Choose items from hearts · 10.2 by space: vibe, pattern, products · 10.3 whole-home vibe · 10.4 defaults labelled · 10.5 missing list · 10.6 Options → back to that space/category · 10.7 return to Choose items · 10.8 Confirm · 10.9 frozen version · 10.10 change = new version · 10.11 book "Your selections" by space · 10.12 book download place · 10.13 share link · 10.14 PDF · 10.15 TV · 10.16 frozen PDFs untouched · 10.17 old families still work · 10.18 no prices · 10.19 roles · 10.20 speed · 10.21 mobile web · 10.22 Hindi title kept · 10.23 tests · 10.24 polish · 10.25 independent E2E.

### Phase 11 — COPY1 Flexible copying
11.1 Copy dialog (source flat/model/tower/project) · 11.2 all or selected · 11.3 pick spaces/categories/items · 11.4 targets: flats, models, towers, projects, homes · 11.5 reference (default) vs copy · 11.6 same-space/category mapping · 11.7 name mismatch mapping · 11.8 preview counts · 11.9 conflicts skip/replace/add · 11.10 apply · 11.11 Undo 30 days · 11.12 history · 11.13 "Copy from…" on independent homes · 11.14 patterns · 11.15 products · 11.16 walkthrough/gallery links · 11.17 plans · 11.18 bulk 144 flats · 11.19 where-used panel · 11.20 move up/down hierarchy · 11.21 speed · 11.22 roles · 11.23 guard · 11.24 tests · 11.25 independent E2E.

### Phase 12 — APP3 + REL1 Phone app, polish, release
12.1 Phone: new chapter order · 12.2 Welcome/Your home modes · 12.3 InDesign sub-tabs · 12.4 universal card + heart sheet · 12.5 Pattern → Specific · 12.6 Choose items + Confirm + book · 12.7 site camera into model space/category · 12.8 touch sizes/tablet · 12.9 phone tests · 12.10 real-phone checklist · 12.11 visual polish pass · 12.12 navigation review · 12.13 speed budget per chapter · 12.14 image sizes/caching · 12.15 indexes · 12.16 lightness audit (no copies) · 12.17 privacy/money/role audit · 12.18 paid-AI gate proof · 12.19 load test 528 flats · 12.20 full backend suite · 12.21 full E2E web · 12.22 full E2E phone · 12.23 production pack plan · 12.24 deploy readiness · 12.25 owner sign-off checklist.
