# Cycle 10.6 — Mood Board Studio: poster boards (×300)

Version: cycle-10.6
Overall product: `/app/memory/product/overview.md` (F-79). Builds on cycles 1–10.5 (60 classic palette boards, 24 editorial boards with 329 AI images, collage viewer, shared image viewer from 10.5b, Pixabay key, approved concepts, catalogue). Owner references (inspiration only, never shown): `/opt/vv_source/design_refs/moodboard_refs/` — Japandi arch grid, Neutral Minimalism scrapbook, Luxury New Deco editorial sheet, Industrial concrete pinboard, Modern Monochrome product pinboard, Wabi-Sabi, Warm Neutral flat-lay, Sage & Stone, Scandinavian.

## Owner feedback (Dec 2026)
"I gave you such beautiful mood boards and you just made it a colour combination. The whole section should be there. The whole image is to be presented as a mood board — sexy, aesthetic, appealing. Make hundreds."
Finding: the staff "Mood boards" page (`/boards`) shows only the 60 classic colour-palette boards; the 24 rich editorial boards are hidden in Studio → Editorial boards and a Present filter.

## Goal
A mood board IS a finished, composed poster — one beautiful image like the owner's references — not a palette. The Mood boards section opens to a gallery of hundreds of poster boards; each opens full screen, can be shared as an image, printed, used for a room, and explored as an interactive board.

## Cost rule (Owner paused AI spend)
This cycle makes **no AI image calls and no AI text calls**. Boards are composed from: the existing 329 approved editorial AI images and approved concepts (VV-owned), catalogue product images (VV's own; staff/Present use; public only when marked Public), Pixabay photos (downloaded via the official API — Pixabay requires storing copies, not hotlinking — licence + photographer credit recorded), and CC0 textures (ambientCG, Poly Haven). Palettes are extracted from the chosen images by code (colour clustering); names and stories come from a curated style list written in code.

## Functional requirements

### Poster rendering
- REQ-629 [always] The system shall render every mood board as a finished poster image (portrait 4:5 at 2160 × 2700 px and an A4 print variant) using one of 8 layout templates inspired by the owner references: Arch Grid, Scrapbook Script, Editorial Sheet, Concrete Pinboard, Product Pinboard, Washi Paper, Flat-lay, Material Stack.
- REQ-630 [always] Each poster shall show a title (+ script or spaced subtitle), 4–8 photos (hero room + secondary rooms / details), a 5–6 colour palette with names (and hex on the editorial template), and, by template, material swatches with labels, product cut-outs, decor/lighting accents, clips/tape/arches, and a small "VV Interio" mark.
- REQ-631 [always] The system shall render posters with real typography (Cormorant / Manrope / one script face) through an HTML template rendered to image, never upscale any source photo beyond native size, and fit crops by focal point.
- REQ-632 [always] The system shall print a small credit line on posters that use Pixabay or CC-BY material and store full credits on the board.
- REQ-633 [event] When a board's images or palette change, the system shall re-render its poster and keep the previous version.

### Board library (×300)
- REQ-634 [always] The system shall provide at least 300 poster boards: about 40 styles × room focus (Living, Bedroom, Kitchen & Dining, Kids, Study, Pooja, Bath, Entry & Foyer, Balcony, Whole home), each with level (Minimal / Modern / Luxe), style, room, palette, mood words and story.
- REQ-635 [always] The style list shall include the owner-reference styles (Japandi, Neutral Minimalism, Luxury New Deco, Industrial, Modern Monochrome, Wabi-Sabi, Warm Neutral, Sage & Stone, Scandinavian) and Indian-home styles (e.g. Contemporary Indian, Maroon & Gold Heritage, Champagne Luxe, Ivory Neo-classical, Mid-century Teak, Terracotta Earth, Coastal Calm, Rattan Boho, Concrete Calm, Pastel Modern, Art Deco Emerald, Royal Rajasthani, Kerala Teak & Brass, Chettinad Heritage, Bombay Deco, Plum Library, Sapphire Hall, Walnut Modern, Cinnamon Oak, Rice Paper Minimal, Mediterranean Lime, Tropical Modern, French Provincial, Transitional Greige, Soft Glam). (interpreted)
- REQ-636 [always] The system shall turn the 24 existing editorial boards into posters as part of the 300 and keep their interactive collages.
- REQ-637 [unwanted] If a board cannot find enough suitable images (fewer than 4 good photos), then the system shall not publish it and list it under "Needs images".
- REQ-638 [always] The system shall prevent near-duplicate boards (same template + ≥3 shared photos) and never reuse one hero photo on more than 3 boards.
- REQ-639 [always] The system shall keep new boards private until a Designer approves them, with a "Pre-approved by studio" switch for the Owner (as with concepts), and let a Designer reject any.

### Mood boards section
- REQ-640 [always] The system shall open the staff "Mood boards" menu to a poster gallery (masonry, portrait cards) with filters for style, room, level and colour, and tabs "Poster boards" · "Colour palettes" (the 60 classic boards).
- REQ-641 [event] When a poster is tapped, the system shall open it full screen in the shared viewer with actions: Use for room / whole flat (inside a family), Open interactive board, Download image, Download A4 PDF, Share (WhatsApp text to outbox), Heart.
- REQ-642 [always] The system shall use posters in Present mode's Mood boards chapter (poster first, interactive board second), on the paired TV, in Selection PDF board pages for new versions, and on the public Inspiration pages (Public-eligible images only).
- REQ-643 [always] The system shall keep existing board assignments, mood words, history and frozen PDFs unchanged.

### Production
- REQ-644 [always] The system shall deliver new boards to production through an additive content pack (insert by stable id, never overwrite or delete existing production data) imported on startup, with images already in object storage.

## Quality requirements
```
Q-425  Tag: Board.Count         Scale: approved poster boards
       Meter: API count                  Must: ≥300   Plan: ≥300
Q-426  Tag: Board.Beauty        Scale: % of 60 random posters with a visible flaw (clipped text, stretched/blurred photo, overlap, off-palette, empty slot, wrong-room photo)
       Meter: human review by builder + owner spot check   Must: ≤3%   Plan: 0%
Q-427  Tag: Board.Rights        Scale: poster photos without recorded licence/credit; owner reference images used
       Meter: data audit + hash check   Must: 0   Plan: 0
Q-428  Tag: Board.Variety       Scale: hero photos used on >3 boards; near-duplicate boards
       Meter: data audit                Must: 0   Plan: 0
Q-429  Tag: Gallery.Speed       Scale: s to show the first 24 poster cards (preview, cold)
       Meter: 5 runs                    Must: ≤2   Plan: ≤1
Q-430  Tag: Cost.AI             Scale: AI image or text calls made by this cycle
       Meter: AI call log               Must: 0   Plan: 0
Q-431  Tag: Prod.Safety         Scale: production records overwritten or deleted by the content pack
       Meter: pack import test on a copy   Must: 0   Plan: 0
```
