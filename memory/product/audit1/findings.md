# AUDIT1 — reproduction of the owner's production findings (preview, same code) · 19 Dec 2026

Nothing was fixed or deployed. The only paid AI was one text-only probe (F3), about $0.0003. Supabase trial and /app/mobile were not touched.

**Fixture** (kept until root says drop): `backend/e1_tests/uitest_audit1_fixture.py` ("uitest Veena Vatika audit").
- Ids: project `0a00128b0f91`, Olive tower `bca1797e31a3`.
- **Model 101** `dab382e91546`: 8 spaces × 3 patterns, walkthrough = the owner's real tour site, gallery link, drawn 2D plan PNG, 3D render image. Products: Living room Sofa ×3 + Cushions ×2, Master bedroom Wardrobe ×2.
- **Model 102** `07e6b8ade998`: the owner's full path, with the 8 suggested spaces, the Olive walkthrough, gallery, 2D, 3D, 2 patterns in 3 spaces and Sofa ×3.
- Family "uitest audit family" `13bb7fed…` on Olive 101, session `78c843d5f9b1`, with hearts: 1 pattern, 1 cushion, and the WoA board "Scandinavian" as a look.
- **Older family (read-only):** Anita Kapoor family `c2e14e50a00b`. Only GET calls were made; its last session `9de071710f9e` is ended, and opening it redirects to the family page. I did not start a new meeting on it.
- PDF: a 12-page catalogue built from real decor photos, `/tmp/audit_catalogue.pdf`, job `pdf-e42185554eb4`.

Screenshots are in `shots/` (1280 px; 1024 where noted).

## Summary table

| F | Reproduced? | Root cause (path:line) | Smallest safe fix |
|---|---|---|---|
| F1 | **Yes** | Confirm is hard-blocked by the "≥ 10 products per category" row (`prod1.py:22` MIN=10, required) and "≥ 3 patterns per space" (`pat1.py:21`). Every space must reach both. Each section saves itself, so there is no Save. The suggestion chips start **pre-selected red** (`frontend/src/pages/vv/spaces.jsx:19` `useState(new Set(suggestions))`). Model Delete always refuses "Used by 1 flat" because the model's own source flat counts (`mod1.py:268–276`). | Make Confirm need only the essentials: ≥ 1 space, walkthrough, a pattern somewhere. Show the 3/10 minimums as advice ("Ready to present" vs "Complete"). Start chips unselected. Add a visible "Saved ✓ · changes save automatically" line. Let Delete ignore the model's own source flat. |
| F2 | **Partly** | 12/12 pages read; 35 of 37 product photos found. Misses: a scanned page gives one whole-page picture (2 products not split); every text-only page adds a whole-page render as a junk candidate (`pdf1` "page" kind); codes/sizes in "MD-104 · W 30 × D 30 × H 55 cm" and "Ø18 × H32 cm" are not parsed; the name takes the second caption line. | Skip page renders on pages with no picture area. Parse `Ø`, `W×D×H` and code patterns. Use the line nearest the picture as the name. |
| F3 | **Not on preview** | On preview the model `claude-opus-5-5` / anthropic answers (1 probe OK), and a mocked full run completes (2 batches, state "done"). No pdf_ai call has ever been logged on preview. Production logs could not be read (the deployment tool returned only /health lines). AI switches have **no Studio screen**: they are only reachable through `GET/PUT /api/paid-ai/switches`, and Improve with AI is not gated by a switch at all (`pdf2_ai.py`, no `is_on`). | Need the exact message from the production AI panel ("AI stopped: …") or production logs. Then: show the full error, add a "Paid AI" panel in Studio settings, and gate pdf2 with its own switch. |
| F4 | **Yes** | Present → Your home shows the plans only as two link pills (`present2/HomeDetails.jsx:18–19`). They open `/api/vv/models/{mid}/plans/2d/file` in a **new tab**. That URL needs a staff login (401 without it), so on the TV / family view it "doesn't work", and on the tablet it leaves the presentation. No inline viewer, nothing on the TV. A GLB 3D file can't be uploaded (`mod1.py` PLAN_EXT = images/PDF). | Show the 2D/3D thumbnails inline with an in-app full-screen viewer (the asset already has variants), and mirror it to the TV via the session focus. |
| F5 | **Yes (by design so far)** | VV module: the flat dialog says only "Used by a meeting" (`pages/vv/flats.jsx` ~119), with no family name, link or "Add customer". Linking is possible **only** from Sell → Families → New family (or the family page → "Add their home"): HomePicker → society "Veena Vatika" → Olive → flat (`components/cus/HomePicker.jsx`). The picker doesn't show taken flats. | In the VV flat dialog: family name + link, and "Add customer to this flat" (opens New family with the flat prefilled). |
| F6 | **Yes** | The walkthrough iframe is the right column of a 2-column grid with `aspect-video` (`present2/HomeDetails.jsx:12,21`). Measured: **25.9 %** of the viewport at 1280×800 (646×363 px) and **20.6 %** at 1024×768. At 1024, "Not loading?" overlaps "Enter 360°". | A full-width gallery (≥ 80 % of the viewport), with the details moved below or into a side sheet. |
| F7 | **Yes, outside our code** | Next/prev runs inside the external tour site's iframe. Measured 200–360 ms per step on preview, and the image is not loaded before the click (the site has no prefetch). Production over a weaker link will be slower. | F19: our own player with neighbour prefetch. |
| F8 | **Yes** | The model's walkthrough link is the external site. `classify()` (`present2.py:31`) treats it as "external" and embeds `…/?view=gallery` (`vv1.py:101`) in an iframe. Clicking the big photo in that site opens a **new tab** to `…/gallery/4.jpg`; "+" does the same. A VV-hosted collection (`/experience/<col>`, e.g. Marine imported by SYNC1) would render in our in-app viewer instead. **Olive was never imported**, so it stays external. | Import Olive via SYNC1 (manifest), or F19's server-side read, so the gallery is ours. |
| F9 | **Yes** | InDesign → Designs = `card1.py:154–160`, the old InDesign looks for the flat type. The cover is either a room render or, if none, the board's **"Illustrative reference"** picture, chosen as `refs[(order-1+len(room_id)) % len(pool)]` (`looks.py:821`). That is a modulo pick from the fit reference library (sofas, egg chair, chandelier rooms), so different styles land on the **same** reference. Older family: 24 designs, **11 duplicate cover assets**. A VV flat (no flat type) gets an empty "This flat has no flat type yet". | Use the board's product collage / palette as the cover, or dedupe references per page; never show a random reference as a design's face. |
| F10 | **Yes** | "Classic view (staff)" switches to the old p6 components (`InDesignShell.jsx:22`), which use Love/Maybe/No reactions with **no room picker** (`pages/p6/InDesignChapter.jsx:21,69`). Only the card view has the ♥ HeartSheet with rooms (`cards/CardGrid.jsx:50`). Measured on the VV flat: 0 heart controls; every classic tab says "no flat type yet". | Remove Classic, or route its ♥ through the same HeartSheet. |
| F11 | **Yes** | InDesign → Inspiration and the Inspiration chapter both read `pool1.pool(view="all")` (`card1.py:162–163`). That is the whole VV picture library (Unsplash-style titles: "brown wooden round table…", "a kitchen with a refrigerator…") with the 10 "Inspiration board" posters (Scandinavian, Champagne Luxe…) mixed in, sorted only with hearted items first (`card1.py:227`). It is not WoA. | A curated feed: approved WoA boards + rooms grouped by room, with no raw pool by default. |
| F12 | **Yes** | Pattern grid `grid-cols-2 sm:3 lg:5` (`InspirationShell.jsx:85`): **230×288 px** at 1280 and 179×224 at 1024. Specific rows `grid-cols-3 sm:4 lg:6 xl:8` (`InspirationShell.jsx:99`): **143×179 px** at 1280 and 151×188 at 1024. | Specific `lg:grid-cols-4`, pattern `lg:grid-cols-3`, giving about 300–380 px cards. |
| F13 | **Partly** | Viewer next measured **220–260 ms** on preview, with 1 media request per step: **no neighbour prefetch** (`cards/Card.jsx:40–47` preloads only the current original). | Preload i±1 large images when the viewer opens or moves. |
| F14 | **Works** | Hearting a WoA board as a look for Master bedroom shows in Choose items ("LOOK · Scandinavian") and in Summary ("Look · World of Aesthetics"). | — |
| F15 | **Yes** | Present branches on `flat.flat_type` (`pages/p5/Present.jsx:74,106–109`). VV flats (no flat type) get `ChooseHub` = CARD1 hearts only: patterns/products/looks. Older families get the old CustomiseChapter. InDesign vibes/boards/colours hearts come from the looks system, which needs a flat type, so for a VV flat InDesign is empty ("no flat type yet") and nothing reaches the hub. Older families keep their old Choose (not hub-based). | Give VV models a "design source" (a flat type or WoA looks) so InDesign has content, and feed InDesign hearts into the CARD1 hub. |
| F16 | **Yes** | VV flats get `VvSummary` (`Present.jsx:109`): it lists picks and says "Your selections will appear here after confirmation". No book/PDF before Confirm, and no buttons. Typed (older) families get `BookChapter` with the full book builder. | Show a draft book preview (watermarked "Draft") before Confirm, built from the hub picks. |
| F17 | **By design** | No module except `hj1.py` reads `hj_items` (test `test_home_jewels_stay_out_of_client_surfaces`); the frontend only references /hj in Studio. | — (HJ2/HJ3) |
| F18 | **Notes** | (a) The Present pages only logged the expected pre-login `401 /auth/me`; no 4xx/5xx after sign-in. (b) **180 "TEST tscheck…" families** were missed by the REQ-2020 sweep, whose regex is anchored `^(uitest\|tscheck)`. (c) At 1024 "Not loading?" overlaps "Enter 360°". (d) The per-PDF AI cap counts mocked and failed calls as spent (`pdf2_ai.py:129–131`). (e) Health check flags boot-time deletes in `cat1.py:91,536` and the local-ML packages. | Widen the sweep regex; nudge the overlay; count only ok, non-mock calls. |
| F19 | **Feasible** | See below. | — |

## Details

### F1 — Model flat stays Draft
I followed the owner's full path on Model 102 (`shots/F1_spaces0_chips_red.png`, `F1_full_confirm_blocked.png`):

1. Start: header "Spaces 0", 8 chips pre-filled red, "Add 8 spaces" button, checklist "Add at least one space first". Exactly the owner's screenshot. The red chips look already added.
2. After adding the spaces, walkthrough, gallery, 2D and 3D, plus patterns in 3 spaces and Sofa ×3, Confirm returns 409. Toast: "Living room: 2 of min 3 patterns · Dining: 0 of min 3 …".

Checklist rows still unticked:
- **Patterns:** min 3 per space, × 8 spaces = 24 needed.
- **Products:** "Living room · Sofa: 3 of min 10"; every category needs 10.

The Confirm button is always enabled, and its message is the missing list. Model 101 (24 patterns) is still blocked only by products: Sofa 3/10, Cushions 2/10, Wardrobe 2/10 (`shots/F1_model_top.png`, `F1_after_confirm.png`).

Where Save / Edit / Delete live:

| Item | What exists |
|---|---|
| **Model** | Rename pencil next to the name; Archive / Delete at the bottom of the side card. Delete always refuses: "Used by 1 flat — remove it from them first". No Save: everything auto-saves. |
| **Space** | Row controls: rename, size, delete, reorder (`vv-space-0`). |
| **Pattern / product** | Only through the small ⓘ on each thumbnail. It opens Details with Save, Replace picture, Archive, Move to tower / project (`shots/F1_pattern_details.png`, `F1_product_details.png`). There is no Delete, only Archive, and the ⓘ is easy to miss. |

Draft does **not** block Present: the family on Draft Model 101 sees all patterns and products. Copy (COPY1) is available on Draft too.

### F2 — Free PDF reader
12/12 pages read in about 25 s. Result: 31 candidates and 3 filtered.
- 12 whole-page renders: 1 per page, including text-only pages.
- 19 embedded photos.
- 3 near-duplicates filtered: pages 7, 8 and 9 reused photos, which is correct.

Typical misses:
- The scanned page (2 products baked into one raster) gives 1 picture.
- Small 3×3 captions ("VS-204 Ø18 × H32 cm") give no name or size.
- Grid captions give name = the second line ("Brass, linen shade") instead of the code line.
- Cover / about / price-list pages produce junk "page" candidates.

### F3 — Improve with AI
- Model string: `MODEL, PROVIDER = "claude-opus-5-5", "anthropic"` (`pdf2_ai.py:19`).
- The key is present on preview (injected, not in .env).
- One text probe ("Say OK") succeeded in ~2 s.
- Mocked full run: 2 batches, 3 thumbnails, state "done".
- Error path: any exception in the call becomes `failed · "AI stopped: <first 120 chars>"`; an exception outside the call becomes `failed · "AI stopped"` with no reason (`pdf2_ai.py:148–150`).

So on production the panel text is the key evidence. Likely candidates, unconfirmed:
- the Universal Key balance on production;
- access to this model on the production key;
- a pod restart mid-run, which leaves "running" until the next poll and then shows "AI stopped" with no reason.

There is no Studio screen for AI switches.

### F4 — Plans
`shots/F6_yourhome_1280.png` shows the two pills under the details. Clicking one opens a new tab at a staff-only URL; without staff auth it is 401. Nothing is mirrored to the TV, and GLB is not accepted.

### F6 / F7 / F8 — Your home gallery
- F6: `shots/F6_yourhome_1280.png`, `F6_yourhome_1024.png`.
- F7: `shots/F7_after_next_1280.png`.
- F8: `shots/F8_after_image_click_1280.png`, `F8_after_plus_click_1280.png`. A new tab opens `…/gallery/4.jpg`.

External vs VV-hosted: `walk_for()` (`present2.py:49`) picks the model link. `classify()` returns "vv" (in-app viewer, no iframe) only for `/experience/<collection>` links on our host, which is what a SYNC1-imported kit like Marine provides. Any other https link becomes an external iframe. To keep Olive inside the presentation it needs an Olive manifest/kit import via SYNC1, or F19.

### F9 / F11 — Sources (owner's production screens, older family `a3edf3a6031c`)
- **Designs:** the red egg chair twice, the ornate-table chair, the chandelier bedroom and the bay-window living room are fit *reference* pictures used as covers when a style room has no render (`looks.py:819–825`). The duplicate comes from the modulo pick.
- **Inspiration:** room photos come from the VV picture pool; "Scandinavian" and "Coastal Calm" are the 10 "Inspiration board" posters that `card1` mixes in. They are not WoA approved boards.

### F15 / F16
Screenshots: `shots/F15_choose_vv.png`, `F16_summary_vv.png`. For the older family, Present redirects the ended session; code path read from `Present.jsx:107,110` (CustomiseChapter / BookChapter with the book builder).

### F19 — Read the gallery from the walkthrough link (feasibility)
Probed from the server without a login (all HTTP 200):

| Site | `tour.js` → `const rooms=[…]` | Gallery photos | Thumbs | Plans |
|---|---|---|---|---|
| **Olive** | **9 rooms**: Living room, Dining room, Kids' bedroom, Guest bedroom, Balcony, Master bedroom, Ensuite, Kitchen, Common bath | `gallery/0–8.jpg` (9 = 404), about 0.5–0.7 MB each | `thumbs/d0–d8.jpg` | `Olive_Plan.pdf`, `Olive_360_Plan.pdf` |
| **Marine** | **8 rooms** | `gallery/0–7.jpg` | d0–d7 | `Marine_Plan.pdf` / `Marine_360_Plan.pdf` |
| Pearl (for comparison) | 13 rooms | 0–12 | d0–d12 | no plan PDFs |

Each room entry has name, short, area, dims, detail, plus 360 position fields. `download.html` returns 307 (the film list is behind a redirect).

**Answer: yes, it is feasible.**
1. The server fetches `tour.js`, pulls out `const rooms=[…]` and parses it as JSON. It must decode as UTF-8; the default decoding garbles ′ ″ ’.
2. It downloads `gallery/{i}.jpg` for i = 0…n−1 and stores each once through the existing asset pipeline (sha256 dedupe + variants via `media.make_asset` / the SUPA adapter).
3. It maps rooms to model spaces by normalised name, e.g. Olive "Dining room" → Dining, "Balcony" → Balconies, "Guest bedroom" → Guest/Child room. Ensuite and Common bath have no space and become "unmapped", which staff map once.
4. Our own full-screen player (prefetch ±1, one photo at a time) replaces the iframe gallery.
5. Tapping a photo opens the existing HeartSheet with the room prefilled, saved as a CARD1 picture heart ("vibe") for that space, so it shows in Choose items and on the Heart side.

No ChatGPT asset request is needed.

**Risks**
- The site's structure can change (`tour.js` variable name, gallery path): pin a parser per host, keep the last good copy, and re-check on SYNC1 "Check for updates".
- The index page carries a Cloudflare challenge script (`/cdn-cgi/challenge-platform/…/jsd/main.js`). Plain server GETs pass today, but a stricter setting could block them; copies stored once keep Present working.
- Only **one photo per room**, so the gallery is n photos.
- Licence/ownership: it is the owner's own site.
- Room names don't always match model spaces.
