# INSP5 — Inspiration perfect: big cards, instant viewer (Phase 18)

Phase version: phase-18 (insp5). Plan: /app/memory/product/plan_perfect.md → 18. Evidence: audit1 F12 (Pattern 230 px / Specific 143 px wide at 1280), F13 (viewer 220–260 ms, no prefetch); IND2 iteration_126 (board viewer one run up to 221 ms right after warm-up). The Owner asked for "double card sizes" and large images. Builds on PRE3/PRE4 Inspiration (`present2/InspirationShell.jsx`, `InspoBrowse.jsx`, `cards/`), IND2 WoA aisles, GAL1 prefetch. Product rules: overview.md.

## Goal
Every Inspiration card is at least twice as wide as today. Every viewer (Pattern, Specific, Inspirational, WoA, InDesign boards, gallery) opens and steps instantly, and the page never jumps or shows broken images. Phones, tablets and the TV all look good.

## Decisions (CTO)
- **Sizes (content width at 1280 ≈ 1200 px):**
  - Pattern: 2 columns at ≥ 1024, 3 at ≥ 1600, 1 on phone → cards ≥ 460 px at 1280.
  - Specific, Inspirational and WoA: 4 columns at 1280, 3 at 1024, 2 on phone → cards ≥ 286 px at 1280.
  - Aspect ratios are kept as today; images are always `object-cover` inside fixed-ratio frames (cards) and `object-contain` in viewers.
- **One shared image engine** (`imageCache` module) for all viewers:
  - prefetch ±3 around the current item;
  - `img.decode()` before swap;
  - an LRU of decoded images (≈ 40);
  - priority to the direction of travel;
  - the viewer is reused by Inspiration, the InDesign board viewer and the GAL1 player without changing their behaviour.
- **Progressive load:** cards use the right-sized thumbnail (`srcset`/size param on the existing media route, server-resized and cached once). Viewers show the thumb instantly and swap to large once it is decoded. Skeletons hold the exact frame size (no layout jump).
- **Network budget:** card thumbnails ≤ 120 KB each at 1280 (estimate); only visible rows plus one screen ahead load (lazy + intersection).
- **WoA aisles:** sorted in a fixed room-friendly order (Sofas, Chairs, Tables, Beds, Wardrobes, Storage, Lighting, Decor, Rugs, Curtains, Others). A small synonym list merges look-alike aisles (Sofa ↔ Sofas & Sectionals, Wardrobe ↔ Full-Wall Wardrobes, TV unit ↔ TV Consoles & Media Walls, etc.); the WoA name wins. Category chips stick under the chapter bar while scrolling, and tapping one scrolls to that aisle.
- **Filters:** the native browser dropdowns are replaced by the app's glass dropdown component.
- **Kept as is:** the WoA ♥ (end to end into hub/Summary), "Hearted only", per-room progress, CARD1 rules (one pattern per room, one product per category unless "Allow several", Undo), no prices.
- **TV** shows the new sizes (2/4 columns at 1920) and mirrors the open viewer item.
- **Empty states:** "No patterns for this room yet" / "No items in this category yet" with no broken frames.
- **Test hygiene carry-over:** `uitest_ind2_fixture.make()` must work a second time with an existing VV project (reuse the single VV project, unique phone prefix), so testers can build their own VV half.

## Functional requirements
- REQ-2155 [always] Pattern cards shall be at least 460 px wide at 1280 px screen width.
- REQ-2156 [always] Specific cards shall be at least 286 px wide at 1280 px screen width.
- REQ-2157 [always] Inspirational and WoA cards shall be at least 286 px wide at 1280 px screen width.
- REQ-2158 [always] On a 390 px phone, Pattern shall show 1 column and Specific/Inspirational/WoA 2 columns.
- REQ-2159 [always] Card images shall never be stretched.
- REQ-2160 [always] Every viewer shall prefetch and decode the 3 items on each side of the current item.
- REQ-2161 [event] When next/previous is pressed in any viewer, the system shall show the next decoded image without a blank frame.
- REQ-2162 [always] Cards shall load a right-sized thumbnail rather than the original.
- REQ-2163 [always] Skeletons shall keep each card's final size so the page doesn't jump.
- REQ-2164 [unwanted] If an image fails to load, then the card shall show a neutral placeholder with the item title, not a broken-image icon.
- REQ-2165 [always] WoA aisles shall appear in the fixed room-friendly order.
- REQ-2166 [always] Look-alike WoA aisles in the synonym list shall be merged into one aisle.
- REQ-2167 [state] While scrolling Inspiration, the category chips shall stay visible under the chapter bar.
- REQ-2168 [event] When a category chip is tapped, the system shall scroll to that aisle.
- REQ-2169 [always] Inspiration filters shall use the app's glass dropdown.
- REQ-2170 [always] The WoA ♥ shall appear in the hub and Summary for its room.
- REQ-2171 [always] "Hearted only", per-room progress and the CARD1 selection rules shall work as before.
- REQ-2172 [event] When the tablet opens or steps a viewer, the paired TV shall mirror the same item within 2 s.
- REQ-2173 [always] Inspiration, its viewers and the TV shall show no prices.
- REQ-2174 [always] An empty room or category shall show "No patterns for this room yet" or "No items in this category yet".
- REQ-2175 [always] Non-VV families' Inspiration content shall stay the same apart from sizes and speed.

## Quality
Q-1932 Tag: Insp.Size  Scale: px card width at 1280 (Pattern / Specific)  Meter: DOM measure  Must: ≥ 440 / ≥ 280  Plan: ≥ 460 / ≥ 286
Q-1933 Tag: View.Speed  Scale: ms warm next/prev, worst of 3 runs × 10 steps, each viewer (Pattern, Specific, WoA, InDesign board, gallery)  Meter: browser timing  Must: ≤ 200  Plan: ≤ 120
Q-1934 Tag: Insp.Open  Scale: ms from opening the Inspiration chapter to first row of images painted (warm)  Meter: browser timing, 3 runs  Must: ≤ 1500  Plan: ≤ 800
Q-1935 Tag: Insp.Jump  Scale: cumulative layout shift while loading Inspiration  Meter: PerformanceObserver  Must: ≤ 0.1  Plan: ≤ 0.02
Q-1936 Tag: Insp.Bytes  Scale: KB downloaded for the first screen of Specific at 1280  Meter: network log  Must: ≤ 3000  Plan: ≤ 1500 (estimate)
Q-1937 Tag: Insp.Look  Scale: stretched, blurry (upscaled thumb in a big card) or broken images at 1024/1280/TV/phone  Meter: screenshots  Must: 0  Plan: 0
Q-1938 Tag: Insp.Kept  Scale: hearts / progress lost or changed  Meter: before/after DB diff  Must: 0  Plan: 0
