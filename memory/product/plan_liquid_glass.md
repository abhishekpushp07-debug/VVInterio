# LG — Liquid Lucidity: one beautiful material across the whole website + app

Owner request (Dec 13, 2026, 4 phone screenshots of a "magical" glass toggle):
"I am not asking you to just see the toggle. I am asking you to see the lucidity, the effect — this I want in my whole website and application. Every tab will be different, every colour will be different, but this beautification, this effect, this lucidity, this liquidity is needed across the website and app. My whole website and app should be so aesthetic, so beautiful. Add it to the phase you want to add."

References (read-only, look at them before building): `/app/memory/product/refs/liquid_glass/`
- `lg_light_pill_sun.webp` — light state: pearl/champagne satin silk background with brushed fine grain; thick clear glass capsule track with a bright metallic rim; the knob is a convex glass pill with a bevelled champagne edge, inner shadow, a dark sun icon.
- `lg_dark_morph_ring_a.webp`, `lg_dark_morph_ring_b.webp` — mid-transition: the knob shrinks from a pill into a round lens, refracting the background, with a glowing warm-gold ring at its centre (the "liquid" moment).
- `lg_dark_pill_moon.webp` — end state: the knob stretches back into a pill on the other side with a bright moon icon; glints slide along the rim.

## Where it sits in the plan (CTO decision)
Runs as its own phase **right after ID3 is finished and tested, before MB2**. Order becomes:
ID1 → MB1 → ID2 → ID3 → **LG** → MB2 → MB3 → MB4 → ID4 → MB5 → ID5 → MB6 → ID6.
Reason: it is the material every later screen is made of; doing it now means MB2–ID6 are built once in the new kit instead of being restyled later.
From LG onwards every new screen in every phase uses the LG kit only (no one-off styling).

## What we take from the references (and what we do not)
TAKE — the material and the motion:
1. Thick lucid glass: real depth — a bright outer hairline rim, an inner bevel, a soft inner shadow at the bottom, a curved specular highlight on top, and glints that travel along the rim when the control moves.
2. Refraction: what is behind a glass control bends slightly through its edge (lens effect), not just blurs.
3. Satin silk light: backgrounds are soft flowing silk waves with a fine brushed grain and a gentle light sweep — not flat colour, not blobs.
4. Liquidity: controls move like a liquid droplet — the knob stretches in the direction of travel, narrows into a lens mid-way, and settles with a tiny overshoot.
5. Warm metal accents: a champagne/pearl rim glint that matches the VV premium PDF gold.
DO NOT TAKE:
- No dark / night mode. The Owner's light-only rule stays. The dark frames are used only to study the glass, rim glow and morph.
- No sun/moon theme toggle as a feature.
- Photos are never blurred, tinted or distorted — glass, silk and glints are on chrome only.

## Colour per area ("every tab will be different, every colour will be different")  (interpreted)
Same material everywhere; each area of the app gets its own silk tint so it feels distinct, all inside the VV light palette (no green):
| Area | Silk tint |
|---|---|
| Today | pearl + soft sky |
| Sell (families, leads, visits, front desk) | sky blue |
| Design (InDesign, library, mood boards, studio) | pearl + champagne |
| Societies & flats | lightest teal |
| Studio setup | warm ivory |
| Data & growth | cool silver-blue |
| Present mode / TV | pearl + champagne, larger scale |
| Public website | pearl + champagne hero, sky accents |
| Selected states everywhere | the faded baby-pink hint (unchanged rule) |

## 25 pockets (LG.01–LG.25)
Foundation (kit)
01 Reference study → design_system v3 "Liquid Lucidity" tokens (depth, rim, glint, refraction strength, silk tints, motion curves)
02 Satin silk backgrounds: drawn in code (SVG/CSS gradients + fine grain), one per area tint, static on phones, very slow light sweep on desktop; no AI images
03 Lucid glass material: rim + bevel + inner shadow + specular highlight + rim glint, in 3 thicknesses (control / card / panel)
04 Refraction lens: SVG displacement where the browser supports it; a matching non-refraction look on Safari / Firefox / slow devices; automatic detection
05 Liquid motion engine: stretch → lens → settle spring for knobs, pills and selection; reduced-motion = instant change
06 Liquid toggle (the reference control) — e.g. show/hide prices, include/exclude, on/off settings
07 Liquid segmented tabs — Minimal / Modern / Luxe, Living / Bedroom, chapter steps
08 Buttons: primary, secondary, icon actions, + New — glass with glint, press sinks like liquid
09 Inputs: search, text, dropdowns, code boxes (TV pairing), steppers, sliders, date/time wheels
10 Cards and panels around crisp photos (picture cards, design cards, family cards, stat cards)
11 Navigation glass: sidebar, top bar, breadcrumbs, Ctrl/⌘-K finder, phone drawer
12 Dialogs, drawers, menus, tooltips, toasts with Undo
13 Shared image viewer chrome moved to light lucid glass (removes the dark-backdrop deviation)
14 Loaders, skeletons, progress rings and pearl bubbles in the liquid style
15 Owner design-kit page `/studio/design-kit` refreshed: every LG component live, side by side, with the 4 references
Rollout (area by area, one pocket each, nothing else changes)
16 Today + Sell
17 Design (InDesign, library, mood boards, studio, pictures curation)
18 Societies & flats + Studio setup + Data & growth
19 Present mode + paired TV (large-screen tuned, light)
20 Public website: home, designs, flat pages, calculator, booking, rights, inspiration
21 Per-area silk tints applied + checked side by side
Quality
22 Readability: text over glass ≥ 4.5 : 1, visible focus, reduced-motion and reduced-transparency modes
23 Speed: smooth on a mid-range Android phone and the TV browser; blur/refraction budget per screen
24 Devices + browsers: Chrome, Safari iPhone, Firefox, Android, TV; 360 / 768 / 1024 / 1440 px
25 Full regression (frozen PDFs byte-identical, all prior journeys), before/after screenshots of every area saved to `/app/test_reports/lg_*`, ledger

Exit: every page of the staff app, Present/TV and the public website uses the LG kit; the owner design-kit page shows each component next to the references; no photo is blurred or tinted; nothing previously verified breaks.
