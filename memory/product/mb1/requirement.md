# MB1 — Poster engine (mood boards as finished poster images)

Version: mb1
Plan: `/app/memory/product/plan_pictures.md` (MB1.01–MB1.25, rules §2). Supersedes the poster parts of `phase10_6/requirement.md`. Builds on cycles 1–10.5 and ID1 (picture library, palettes, focal points, credits). Owner references (inspiration only, never shown): `/opt/vv_source/design_refs/moodboard_refs/`. Zero paid AI.

## Goal
Any mood board renders as one finished, magazine-quality poster like the owner's references — 8 layout templates, real typography, focal-point crops, named palettes, labelled materials, clips / tape / arches — as a 2160 × 2700 image and an A4 print PDF.

## Functional requirements
- REQ-662 [always] The system shall hold board v2 data: template, title, subtitle, level, style, room focus, slots (photos, cut-outs, swatches, labels), palette (5–6 named colours + hex), mood words, credits, version.
- REQ-663 [always] The system shall render posters from HTML/CSS templates in headless Chromium to PNG/JPEG 2160 × 2700 and to a one-page A4 PDF, in a background queue that resumes after restarts.
- REQ-664 [always] The system shall bundle OFL fonts (Cormorant Garamond, Manrope, one script face) so preview and production render identically.
- REQ-665 [always] The system shall provide 8 templates matching the reference structures: Arch Grid (Japandi: title + arch chips top and bottom, 6-photo grid), Scrapbook Script (Neutral Minimalism: script title, offset bordered photos, swatch bars, fabric tile), Editorial Sheet (Luxury New Deco: hero, palette, materials & finishes, furniture direction, lighting, console & TV wall, decor accents, footer mark), Concrete Pinboard (Industrial: concrete ground, binder clips, labelled swatches, product cut-outs), Product Pinboard (Modern Monochrome: light grey ground, clipped products, material strip), Washi Paper (Wabi-Sabi: paper ground, washi tape, polaroids), Flat-lay (Warm Neutral: top-down swatch stack + photos), Material Stack (Sage & Stone: layered material samples + room photo).
- REQ-666 [always] The system shall crop every photo to its slot around its focal point and never upscale beyond native size (pick a larger source or a smaller slot instead).
- REQ-667 [always] The system shall auto-fit titles and labels so no text is clipped or overlaps.
- REQ-668 [always] The system shall print a small credit line for Pixabay / CC-BY / Openverse material and a small "VV Interio" mark; Unsplash photos appear only in the live HTML board view, not baked into stored poster files. (interpreted: Unsplash API requires hotlinking)
- REQ-669 [unwanted] If a slot has no suitable picture, then the system shall not render the poster and list the board under "Needs images" with the missing slots.
- REQ-670 [always] The system shall run render QA (empty slot, low resolution, text overflow) and refuse to publish a failing poster.
- REQ-671 [event] When a board's content changes, the system shall re-render and keep the previous version.
- REQ-672 [always] The system shall give Designers a live template preview in Studio (pick template, see the poster update).
- REQ-673 [always] The system shall store poster variants (thumb, card, large, print) in object storage.
- REQ-674 [always] The system shall render 8 sample posters (one per template) from existing editorial boards and ID1 pictures as the phase proof.

## Quality requirements
```
Q-439  Tag: Poster.Look     Scale: visible flaws (clipped text, stretched/blurred photo, overlap, empty slot) on the 8 sample posters   Meter: builder visual review + owner   Must: 0   Plan: 0
Q-440  Tag: Poster.Speed    Scale: s to render one poster (PNG + A4)   Meter: 5 runs   Must: ≤20   Plan: ≤8
Q-441  Tag: Poster.Fidelity Scale: preview vs production render difference (fonts / layout)   Meter: render twice in clean env   Must: 0   Plan: 0
Q-442  Tag: Cost.AI         Scale: paid AI calls   Meter: AI log   Must: 0   Plan: 0
```
