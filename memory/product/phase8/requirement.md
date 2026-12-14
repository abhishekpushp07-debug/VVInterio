# Cycle 8 — Brand kit · Editorial mood boards · Premium Selection PDF (template v2)

Version: cycle-8
Overall product: `/app/memory/product/overview.md` (F-54, F-55, F-56; "Selection PDF look" rule). Extends plan phases 16 (mood boards) and 18 (Selection PDF). Design: `/app/memory/product/design_system.md` — the app UI stays light; the maroon + gold palette below is for the PDF (and printed board cards) only. Builds on cycles 1–7; every earlier journey keeps passing.
Owner references (inspiration only, never shown in the app): `/opt/vv_source/design_refs/moodboard_refs/` — Scandinavian, Japandi, Wabi-Sabi, Neutral Minimalism, Warm Neutral flat-lay, Sage & Stone materials (green-grey), Luxury New Deco (structured: palette · materials & finishes · furniture direction · lighting · console & TV wall · decor accents), Industrial, Modern Monochrome.

## Goal
When VV Interio presents to a family, everything looks like one premium studio: the VV Interio logo everywhere, magazine-quality editorial mood boards like the owner's references, and a lavish Selection PDF — deep maroon and champagne gold on ivory paper — whose inner pages take their colours, materials and imagery from the family's own chosen mood board.

## Pockets (Track X8, 25 pockets; add to the v4 ledger as X8.01–X8.25)
01 Brand settings page · 02 Logo upload (light + dark, SVG/PNG) · 03 Interim vector monogram wordmark · 04 Brand on Present mode, TV, share pages, calculator PDF · 05 Editorial board data model · 06 Board image generation pipeline (AI, private, labelled) · 07 Boards 1–9 from owner references · 08 Boards 10–24 Indian-home styles · 09 Link one editorial board to each of the 15 InDesign styles · 10 Editorial board viewer (collage) · 11 Editorial board on TV · 12 Editorial boards inside Mood boards chapter · 13 Board image approval · 14 PDF template v2 cover (maroon + gold) · 15 PDF theming from chosen board · 16 PDF style pages · 17 PDF editorial board page per room board · 18 PDF favourites page · 19 PDF price + remarks + signatures · 20 Template versioning, old versions untouched · 21 Print quality (images, fonts, Hindi) · 22 Print-ready board card PDF · 23 Contrast + legibility on dark pages · 24 Regression of cycles 5–7 · 25 Ledger + evidence

## Functional requirements

### Brand kit
- REQ-469 [always] The system shall give the Owner a Brand page with studio name, tagline, address, phone, email, GSTIN, website, signatory name and title, light logo and dark logo.
- REQ-470 [event] When the Owner uploads a logo (SVG or PNG), the system shall store it in object storage and show it on the Brand page preview on light and maroon backgrounds.
- REQ-471 [unwanted] If an uploaded logo is not SVG/PNG or is under 512 px wide for PNG, then the system shall show "Upload an SVG, or a PNG at least 512 px wide".
- REQ-472 [state] While no logo is uploaded, the system shall use an interim vector "VV INTERIO" monogram wordmark in champagne gold. (interpreted)
- REQ-473 [always] The system shall show the active logo on the Selection PDF, calculator estimate PDF, Present mode Welcome, the paired TV, and public share pages.
- REQ-474 [event] When the logo is replaced, the system shall use it for new PDFs only and never change already frozen PDFs.

### Editorial mood boards
- REQ-475 [always] The system shall hold editorial boards with title, script subtitle, level (Minimal / Modern / Luxe), story, mood words, named palette (5–6 colours with hex), materials & finishes (6–9 named tiles), furniture direction (4–6 pieces), lighting (2–3), feature wall concept, decor accents, hero room image, 2–3 secondary room images and a material flat-lay image.
- REQ-476 [always] The system shall provide at least 24 editorial boards: 9 inspired by the owner references (Scandinavian, Japandi, Wabi-Sabi, Neutral Minimalism, Warm Neutral, Sage & Stone, Luxury New Deco, Industrial, Modern Monochrome) and 15 Indian-home styles. (interpreted: names below)
- REQ-477 [always] The system shall include these 15 Indian-home boards: Contemporary Indian, Maroon & Gold Heritage, Ivory Neo-classical, Champagne Luxe, Sapphire Hall, Plum Library, Warm Walnut Modern, Mid-century Teak, Terracotta Earth, Coastal Calm, Soft Pastel Modern, Rattan Boho, Concrete Calm, Rice Paper Minimal, Cinnamon Oak.
- REQ-478 [always] The system shall generate board imagery with AI (Emergent Universal Key) as original images, label each "AI concept — VV Interio", and keep them private until a Designer approves them.
- REQ-479 [unwanted] If an image generation fails or the key budget runs out, then the system shall mark that image "Pending generation", keep the board usable with its other images, and allow "Retry".
- REQ-480 [always] The system shall link each of the 15 InDesign styles to one editorial board while keeping its existing anchor board.
- REQ-481 [event] When an editorial board is opened, the system shall show it as a collage layout (title + script subtitle, hero, flat-lay, palette chips with names and hex, materials, furniture, lighting, accents).
- REQ-482 [always] The system shall show editorial boards in the Mood boards chapter, alongside the 60 existing boards, assignable to the whole flat or to a room.
- REQ-483 [always] The system shall show the paired TV the editorial collage without mood-word remarks.
- REQ-484 [event] When "Print board card" is tapped, the system shall produce a one-page A4 board card PDF in the premium template.

### Premium Selection PDF (template v2)
- REQ-485 [always] The system shall render new Selection PDFs with template v2 and record the template version on each frozen version.
- REQ-486 [always] The system shall keep every previously frozen PDF byte-identical (same SHA-256) on reopen.
- REQ-487 [always] The system shall render the v2 cover full-bleed deep maroon (≈ #4A1420) with a champagne-gold (≈ #C8A66A) logo, gold hairlines, family name, flat line and reference.
- REQ-488 [always] The system shall render inner pages on ivory (≈ #F6F0E6) with maroon headings and gold rules.
- REQ-489 [always] The system shall theme inner pages from the family's whole-flat board: its palette strip in section headers and its material tiles as section dividers.
- REQ-490 [always] The system shall give each room page the accent of that room's own board when it differs from the whole-flat board.
- REQ-491 [always] The system shall include one editorial board page for each distinct board chosen by the family, with the rooms using it and their mood words.
- REQ-492 [always] The system shall keep existing PDF content (flat details, style pictures, favourites by category, price range "GST extra", disclaimer, remarks, QR, signatures).
- REQ-493 [unwanted] If the family chose no board, then the system shall theme the PDF from the chosen InDesign style's editorial board.
- REQ-494 [always] The system shall keep text contrast at WCAG AA or better on maroon and ivory pages.
- REQ-495 [always] The system shall never upscale images beyond native size and never stretch them.
- REQ-496 [always] The system shall keep internal fields, supplier costs, staff notes and budget band out of every PDF.

## Quality requirements
```
Q-383  Tag: PDF.Look                Scale: owner-visible defects (stretched/blurred image, clipped text, broken Hindi, misaligned gold rule)
       Meter: human + rendered page PNGs at 150 dpi, every page   Must: 0   Plan: 0
Q-384  Tag: PDF.Frozen              Scale: SHA-256 changes on reopen of any version frozen before or after this cycle
       Meter: backend, all frozen versions                          Must: 0   Plan: 0
Q-385  Tag: PDF.Contrast            Scale: text/background contrast ratio on cover and inner pages
       Meter: computed from template colours                         Must: ≥4.5:1 body, ≥3:1 large   Plan: ≥7:1 body
Q-386  Tag: PDF.Speed               Scale: s to generate a 12-page v2 PDF
       Meter: API timing, 3 runs                                     Must: ≤20   Plan: ≤8
Q-387  Tag: Board.Quality           Scale: boards with any image that is off-style, distorted furniture, text artefacts or watermark-like marks
       Meter: human review of all 24 boards                          Must: 0 shipped approved   Plan: 0
Q-388  Tag: Board.Completeness      Scale: editorial boards with every section filled
       Meter: API count                                              Must: 24   Plan: 24
Q-389  Tag: Image.Rights            Scale: owner reference images shown anywhere in app/PDF
       Meter: hash check against moodboard_refs                       Must: 0   Plan: 0
Q-390  Tag: Brand.Consistency       Scale: surfaces (Selection PDF, estimate PDF, Present Welcome, TV, share page) showing the active logo
       Meter: e2e                                                    Must: 5/5  Plan: 5/5
Q-391  Tag: Board.Speed             Scale: s from tap to editorial collage rendered (card images)
       Meter: browser, 5 trials                                      Must: ≤2.5  Plan: ≤1.2
```
