# Home Jewels + renumbered roadmap (Owner, Dec 2026)

Owner, verbatim (Hinglish): "home jewels tabs — after the completion of room take them to a store of home jewels where they see a lot of home decor. Focus should be on aesthetic additions to the room (jhoomar, vase, shoe rack etc — lots of beautiful small additions except the categories we already did in Specific and World of Aesthetics). We will need 500 image cards. Use pinterest, google and free libraries. Understand the picture, add 7 tags. Make the tab highly aesthetic, highly beautiful and easy to navigate. Same hearting a card means selecting it for flat." Budget (Owner): ₹1,000 AI for Home Jewels, "lekin perfect".

## Roadmap (replaces old NEON numbering 13–17)
- 12c TST1: test closeout
- 13 HJ1: collect 500 Home Jewels
- 14 HJ2: understand + 7 tags + Studio curation
- 15 HJ3: the Home Jewels store chapter (web + phone)
- 16 RC1: Room complete moment on the TV, plus "See Home Jewels for this room"
- 17 NEON1: module boundary + unified asset registry (old NEON1 + NEON2)
- 18 NEON2: kit, guide, screenshots, speed proof, fresh-install rehearsal (old NEON5)
- 19 ELITE1: sales-team toggle + Amenities
- 20 ELITE2: Facilities + Life
- 21 ELITE3: gallery/sales book + branding (old NEON4)

## Rules (CTO)
- **Image sources:** Pinterest and Google images are inspiration only. They're used for trend research and search terms, and never stored or shown to clients (Indian Copyright Act 1957 s.51/63; Owner's imagery rule in overview.md). Client-facing images come only from free commercial-licence sources with the licence and credit recorded: Unsplash and Pixabay (keys present), Openverse, and Wikimedia Commons (CC0 / PDM / CC-BY with credit). Pexels only if the Owner adds a free key.
- **AI budget:** ₹1,000 total across HJ1 + HJ2, on its own switch `hj` that is OFF outside runs. The run stops at the cap. Tests never call AI. Cheapest capable vision model, small image size.
- **Quality gates** (all-context rules from the boards programme), reject:
  - people or faces, deities or statues, readable text or logos, watermarks;
  - product cut-out cards on white (interpreted: allowed only when tasteful, styled in a room);
  - hotels, showrooms, offices, villas, outdoor scenes;
  - warped CGI, duplicates (pHash), and images smaller than 1200 px on the long side.
- **Indian-home fit:** the decor item must suit an Indian apartment; Indian craft (brass, urli, diya, jharokha mirror, Jaipur blue pottery) is welcome.
- **Categories:** about 20 decor categories with about 25 cards each, e.g.:
  - lighting: Jhoomar / Chandelier, Pendant lights, Table lamps, Floor lamps, Wall sconces;
  - wall and surfaces: Vases, Mirrors, Wall clocks, Wall art, Wall plates, Wall shelves & niches;
  - small decor: Brass & Urli decor, Diyas & Candle stands, Planters & Indoor plants, Trays & Bowls, Photo frames, Bookends & Objects, Decorative boxes;
  - utility: Shoe racks, Key holders & Entryway.

  Any category that already exists in PROD1 product categories or World of Aesthetics is excluded. The final category list is shown to the Owner in Studio.
- **Storage:** images are stored once (sha256). New uploads go to Supabase while the trial runs, else to Emergent, with a backup copy either way. Variants are thumb / card / large / original.
- **Selection:** heart = select for this flat's room(s), or the whole home. Several decor items per room and per category are allowed. Picks appear in Choose items, the book, the TV and the phone.

## Phase 13 — HJ1 Collect 500 Home Jewels (25 pockets)
13.1 category list + exclusion check vs PROD1/WoA · 13.2 trend research list (Pinterest/Google as text references only) · 13.3 search-term bank per category (EN + Indian terms) · 13.4 Unsplash importer reuse · 13.5 Pixabay importer reuse · 13.6 Openverse importer · 13.7 Wikimedia importer · 13.8 licence + credit record per image · 13.9 download to staging (not live) · 13.10 size/format gate · 13.11 pHash + sha256 dedupe (also vs the existing library) · 13.12 free pre-filter (library tags/keywords) · 13.13 AI whole-image quality check with reasons (capped) · 13.14 Indian-home fit score · 13.15 per-category quota balancing (≥ 20, target 25) · 13.16 variants thumb/card/large · 13.17 storage via SUPA adapter · 13.18 `hj_items` collection + indexes · 13.19 Studio review queue (approve / hold / reject, bulk) · 13.20 credit display rules · 13.21 spend ledger + switch + cap stop · 13.22 run report (candidates, rejected by reason, approved per category) · 13.23 tiny-image fixture for tests · 13.24 tests (no AI) · 13.25 independent E2E.

## Phase 14 — HJ2 Understand + 7 tags (25 pockets)
14.1 tag schema: category · room · style · material · colour palette · placement (ceiling / wall / table / floor / entry) · size (small / medium / statement) · 14.2 controlled vocabularies · 14.3 AI tagging pass (capped, shares the ₹1,000) · 14.4 confidence per tag · 14.5 low-confidence queue · 14.6 Owner tag editor · 14.7 bulk tag edit · 14.8 room-fit mapping to MOD1 spaces · 14.9 style mapping to Pattern styles · 14.10 colour extraction (free, from pixels) · 14.11 search index · 14.12 facets API · 14.13 "similar items" by tags + colour · 14.14 dedupe review of near-duplicates · 14.15 title + one-line description (no prices) · 14.16 approve-to-live gate · 14.17 coverage per room × category · 14.18 gap report · 14.19 re-run for new images only · 14.20 audit log · 14.21 export CSV · 14.22 role guard (Owner/Designer edit) · 14.23 tests · 14.24 regression · 14.25 independent E2E.

## Phase 15 — HJ3 The Home Jewels store (25 pockets)
15.1 new chapter "Home Jewels" after Inspiration · 15.2 boutique hero per room (calm, large imagery) · 15.3 room chips from the flat's pack · 15.4 "aisles" = category rows · 15.5 masonry/editorial grid option · 15.6 filters: style, material, colour, placement, size (chips) · 15.7 "Goes with your pattern" ranking · 15.8 CARD1 card + viewer · 15.9 heart sheet (rooms, whole home; several allowed) · 15.10 "Your jewels" tray per room · 15.11 Undo · 15.12 Choose items hub section "Home Jewels" · 15.13 book page "Home Jewels" per room · 15.14 share/version snapshot · 15.15 TV mirror · 15.16 lazy images + prefetch · 15.17 speed budget ≤ 1 s · 15.18 empty/edge states · 15.19 older flats fallback · 15.20 phone app parity (Expo specialist) · 15.21 tablet layout · 15.22 privacy/no prices · 15.23 tests · 15.24 regression · 15.25 independent E2E.

## Phase 16 — RC1 Room complete moment
When every category of a room has a pick (or a Default accepted), the TV shows a gentle "Room complete" moment (soft fade, the room's chosen images, 4 s, never blocking). The tablet gets a "See Home Jewels for <room>" button.
