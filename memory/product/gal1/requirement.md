# GAL1 — Our own gallery + inline plans (Phase 16)

Phase version: phase-16 (gal1). Plan: /app/memory/product/plan_perfect.md → 16. Evidence: audit1 F4, F6–F8, F19. Builds on MOD1 (models: walkthrough/gallery links, 2D/3D plans), PRE1 Your home, CARD1 heart sheet, the SUPA/Emergent storage adapter, SYNC1/EXP6 (Marine VV-hosted library), VVC2 meeting shell. Product rules: overview.md.

## Goal
Your home shows the flat's gallery in **our own** full-screen player, one photo at a time, instantly. It never opens a new tab or an external page. Tapping a photo opens ♥ with its room prefilled, and the heart becomes a vibe for that room. The 2D and 3D plans show inline and on the TV. The Owner's idea: read the photos straight from the walkthrough link.

## Decisions (CTO)
- **Link reader:** from a model's walkthrough/gallery link (e.g. `https://vv-interio-olive.quick-hare-6379.chatgpt.site/`), the server reads:
  - `tour.js` → `const rooms=[…]` (name, short, area, dims);
  - `gallery/{k}.jpg` for each room index;
  - thumbs, and the plan PDFs (`*_Plan.pdf`, `*_360_Plan.pdf`).

  Each file is downloaded once, stored by sha256 via the adapter, and recorded per model as `gallery_items` (room, order, source URL, sha256). There's no login and a proper User-Agent is sent.
- **Mapping:** rooms map to the model's spaces by name, ignoring case and synonyms (Master ↔ Master bedroom, Kids ↔ Bedroom 2/Guest-Child, Balcony ↔ Balconies). Unmatched rooms (e.g. Ensuite, Common bath) appear in a Studio "Map rooms" list as "Not mapped" until mapped or skipped.
- **Studio:**
  - the model page gets a "Gallery" section with thumbnails per room, "Import from link", "Refresh from link" (shows added / changed / removed first, then applies; Undo), and manual add/remove/reorder of photos;
  - "Map rooms" for the unmatched rooms;
  - an honest failure message if the site's structure changes: "Couldn't read photos from this link — add photos manually".
- **Player in Your home:**
  - full width, ≥ 80% of the first screen height on tablet/TV, black letterbox, the image never stretched;
  - a room label + counter "Living · 1/9" and swipe/arrow keys;
  - prefetch ±2 and decode before swap, so next/prev ≤ 150 ms warm;
  - thumbnails strip optional (tap to jump);
  - details (flat code, tower, floor, spaces with sizes) scroll **below**.
- **Tap a photo** → the CARD1 heart sheet with the photo's room prefilled ("Use as room vibe"), plus "Whole home". Saving makes a selection (kind `gallery_vibe`) that shows in Inspiration/Heart and the hub, like other vibes. There's no new tab, ever.
- **Walkthrough:** Welcome keeps the Auto-walk walkthrough as built (VV-hosted Marine in our viewer; external links in the existing embed). Your home no longer embeds the external site for the gallery when imported photos exist. Without imported photos, the existing embed stays as the fallback.
- **Plans inline below the gallery:** tabs "2D · 3D".
  - 2D: PDF pages are rendered to images (server, cached) or shown as images, with zoom/pan and next page.
  - 3D: GLB/GLTF in an orbit viewer (`<model-viewer>`-style, lazy-loaded, reset button), or a 3D image set if that's what was uploaded.
  - Plans are served to the family/TV session through a session-scoped route (no 401).
- **TV:** mirrors the gallery photo index and the plan tab/page/3D view (best effort, ≤ 2 s).
- **Carry-overs:**
  - the model admin "Auto walk"/"Gallery" links get ≥ 44 px and open an in-app preview, not a new tab;
  - the VVC1 fixture seeds a confirmed version with a PDF so the profile "Open PDF" is testable.
- **Tests:** a local fake site serves `tour.js` + `gallery/*.jpg` + PDFs. No external calls are made in tests.

## Functional requirements
- REQ-2112 [event] When the Owner/Designer taps "Import from link" on a model, the system shall read the rooms, gallery photos, thumbs and plan PDFs from the link and store each once by sha256.
- REQ-2113 [always] Imported photos shall map to model spaces by name/synonym; unmatched rooms shall show as "Not mapped" in "Map rooms".
- REQ-2114 [unwanted] If the link's structure can't be read, then the system shall show "Couldn't read photos from this link — add photos manually" and change nothing.
- REQ-2115 [event] When "Refresh from link" is tapped, the system shall show added/changed/removed photos before applying, with Undo after.
- REQ-2116 [always] Staff shall be able to add, remove and reorder gallery photos manually.
- REQ-2117 [always] Your home shall show the gallery player at full width, ≥ 80% of the first-screen height on tablet/TV, with details scrolling below.
- REQ-2118 [always] The player shall show the room label and "<n>/<total>", support swipe/arrow keys, and never stretch an image.
- REQ-2119 [always] The player shall prefetch the next 2 and previous 2 photos and decode before showing.
- REQ-2120 [event] When a photo is tapped, the system shall open the heart sheet with the photo's room prefilled and "Whole home" available.
- REQ-2121 [event] When the heart is saved, the system shall store a room vibe selection that appears in Inspiration/Heart and the hub.
- REQ-2122 [always] No gallery or plan action in Present shall open a new tab or another site.
- REQ-2123 [unwanted] If a model has no imported photos, then Your home shall keep the existing gallery embed.
- REQ-2124 [always] Your home shall show the 2D plan inline (rendered pages, zoom/pan, page next/prev).
- REQ-2125 [always] Your home shall show the 3D plan inline (GLB orbit viewer with reset, or 3D images).
- REQ-2126 [always] Plans and gallery photos shall load for family and TV sessions without a 401.
- REQ-2127 [event] When the photo or plan view changes, the paired TV shall mirror it within 2 s.
- REQ-2128 [always] Model admin walkthrough/gallery links shall be ≥ 44 px and open an in-app preview.
- REQ-2129 [always] Welcome, the Marine VV-hosted viewer and non-VV families shall work as before.

## Quality
Q-1919 Tag: Gal.Speed  Scale: ms next/prev photo warm  Meter: browser timing, 10 steps  Must: ≤ 300  Plan: ≤ 150
Q-1920 Tag: Gal.Size  Scale: % of first-screen height used by the player at 1024 and 1280  Meter: screenshot measure  Must: ≥ 70%  Plan: ≥ 80%
Q-1921 Tag: Gal.Inside  Scale: new tabs/external navigations during Your home  Meter: browser URL log  Must: 0  Plan: 0
Q-1922 Tag: Gal.Import  Scale: rooms correctly mapped automatically on the Olive/Marine-style fake sites  Meter: answer key  Must: ≥ 70%  Plan: ≥ 85%
Q-1923 Tag: Plan.Look  Scale: blurry/clipped 2D pages or broken 3D views  Meter: screenshots at 1024/TV  Must: 0  Plan: 0
Q-1924 Tag: Gal.Light  Scale: duplicate stored files after repeated imports  Meter: sha256 count  Must: 0  Plan: 0
