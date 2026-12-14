# Owner feedback — the family meeting (Present) — Dec 14 2026, 19:20

Owner calls Present "the meeting". He loved the work ("60% done, 40% left — now polish it perfectly"). Priority: perfect the meeting FIRST, then the rest. Build order below is the CTO plan (Owner delegated decisions).

## What he asked (condensed, every point kept)
### Start
- A clear **"Start meeting"** button on the homepage (today it is hidden: Families → family → Start presenting).
- Two kinds of customer: (1) known flat → toggle **"Bring the flat from our records"**; (2) **guest** with a normal house or office, no society, details maybe unknown. Meetings must work even with no details.
### Welcome + Your flat
- Make Welcome and Your flat more beautiful; it must be obvious where the short film plays.
- Films: one tower has hundreds of similar flats → he makes 1–3 videos per flat type. In the backend: paste a YouTube link and **link one video to many flats, towers, flat types, across multiple projects** — custom, very flexible.
- Each flat type can have 3 films: **Minimal, Modern, Luxe**. If only one exists, show only that one — never show missing options.
- Every flat detail must be **editable during the meeting**.
- A **2D layout + 3D layout** section on Your flat, with a place to upload them. Uploaded → shown. Not uploaded → section **completely invisible** (no "not available").
### InDesign
- Is it connected to the world's best imagery? Put the **Poster Studio inside InDesign**. Grow the collection by also connecting the poster studio and the approved pictures.
### Customise
- Must be connected to World of Aesthetics, Interior Library, free starter library and every module with designs. Collection too small: **30–40 options per category** (e.g. beds), not 5.
- **Toggle on each item** (customer refuses → switch off).
- **Add button**: e.g. "fridge" → show all fridges from the library → add. If not in the library, **add by name + remarks**.
### Mood boards
- Section not needed as it is (and not showing). Use mood boards **for colours only**, from the Poster Studio: "Living room → pick a colour from the mood board", "Kitchen → pick a colour…". Design comes from InDesign; colours from mood boards. Flexible and magnificent.
### Review
- Too few items. Sell **30–40+ items**, including small decoratives from InDesign.
### Confirmation PDF
- Cover is beautiful; add the flat's **2D layout on the cover**.
- **No prices in the PDF.**
### Prices
- Prices are private. Keep pricing as a module, but **never in the meeting** (customers will ask) and **never in the PDF**. Staff quote ranges later by phone/message (2nd/3rd meeting). Option in the backend to show prices when the Owner wants. (interpreted: Owner-only switch, default OFF; PDF never.)
### Pictures queue
- Where do approved pictures go? They are very good — they must reach the presentation: poster library and World of Aesthetics.
### Entry points + Masters (after the meeting is perfect)
- Edit / Add / Delete buttons are missing at entry points.
- A model flat (flat type) must come from the **Master** and be reusable for many flats in a tower and across projects. Create a flat → pick its flat type from the master. Think deep, flexible, best.
### Deploy
- Pause at the right place so he can deploy (all images to production) before the new work starts.

## Facts found (explore, Dec 14)
- Chapters: `frontend/src/pages/p5/Stage.jsx:11-18`; Present `p5/Present.jsx`; InDesign `p6/InDesignChapter.jsx`; Customise `p6/CustomiseChapter.jsx`; Mood boards `p7/MoodboardsChapter.jsx` (in code, Owner says not showing — investigate); Review `p7/ReviewChapter.jsx`; TV `p5/Tv.jsx`.
- Films: one global `welcome:true`; tags single-valued (project_id, style_id, area_type, category); no tower/flat/flat-type/level links; Present ignores tags.
- Your flat: read-only in the meeting; family = `projects` kind "family" with optional `unit_id`.
- Masters: sites → towers → floors → units → `layouts` (flat types, 140, each tied to one `site_id`); no 2D/3D files on layouts.
- InDesign: indesign_styles + packages + designs + pictures; no posters inside Present/InDesign.
- Customise: only `items` filtered by slot families + same theme (level); 2,422 items / 611 categories (~4 per category average) — the collection is genuinely thin; free_refs 138, concepts 201, room_styles 1,440 not connected.
- Prices: Present `show_prices` toggle; Review price + AI narrative; PDF "PRICE RANGE" section in `selpdf_v2.py`; cover has no 2D plan.
- Approved pictures: used by InDesign designs and the poster engine only; not in World of Aesthetics; not browsable on their own in the meeting.

## CTO build order
PRES1 Start + Welcome + Your flat (films linking ×3 levels, guest/known, editable, 2D/3D) → PRES2 InDesign + Mood boards (posters inside InDesign, inspiration gallery from all approved pictures, colours-per-room from poster studio) → PRES3 Customise + Review (all libraries, toggles, + Add / custom item, 30–40+ items incl. decor, catalogue-gap report) → PRES4 Prices out of the meeting + PDF (2D cover, no price section, private pricing module) → MAS1 Flat-type master library + Add/Edit/Delete everywhere → resume LG-B/LG-C → APP1 → MB2/MB3 → BIZ1–3 → ID4–6.
All PRES screens are built in the LG kit.
