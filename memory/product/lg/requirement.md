# LG — Liquid Lucidity (whole website + Present/TV; app inherits the kit)

Version: lg (Dec 14 2026). Plan + references: [../plan_liquid_glass.md](../plan_liquid_glass.md) (pockets LG.01–LG.25, colour-per-area table, TAKE / DO NOT TAKE lists) · tokens: [../design_system.md](../design_system.md) · refs `/app/memory/product/refs/liquid_glass/`.

## Goal
One lucid, liquid glass material — thick glass, bright rim, inner bevel, specular highlight, travelling glints, gentle refraction, satin-silk backgrounds, droplet-like motion — on every staff, Present/TV and public page, light mode only, without blurring any photo or slowing any screen.

## Slices (each ends with a report + screenshots before the next starts)
- LG-A Kit: LG.01–LG.15 (tokens, silk, glass, refraction + fallback, motion, toggle, tabs, buttons, inputs, cards, nav, dialogs/toasts, viewer chrome, loaders, `/studio/design-kit`).
- LG-B Rollout: LG.16–LG.21 (area by area, per-area silk tints).
- LG-C Quality: LG.22–LG.25 (contrast, speed, devices, full regression).

## Functional requirements
- REQ-727 [always] The system shall render every control, card, panel, navigation bar, dialog and loader from one shared LG kit.
- REQ-728 [always] The system shall show light mode only, with no green anywhere.
- REQ-729 [always] The system shall never blur, tint, distort or overlay glass on a photo; glass, silk and glints sit on chrome only.
- REQ-730 [always] The system shall give each area its own silk tint per the colour-per-area table in plan_liquid_glass.md.
- REQ-731 [always] The system shall keep the faded baby-pink hint as the selected state everywhere.
- REQ-732 [event] When a toggle, segmented tab or selection pill moves, the system shall animate it stretch → lens → settle.
- REQ-733 [state] While the device asks for reduced motion, the system shall change state instantly without the liquid animation.
- REQ-734 [state] While the device asks for reduced transparency, the system shall show solid frosted surfaces with the same rim and contrast.
- REQ-735 [unwanted] If the browser cannot run the refraction effect (Safari, Firefox, slow devices), then the system shall show the matching non-refraction glass automatically.
- REQ-736 [always] The system shall show every LG component live, next to the 4 references, on `/studio/design-kit` (Owner only).
- REQ-737 [always] The system shall keep every previously verified behaviour, copy and route unchanged; only styling changes. (interpreted)

## Quality
```
Q-720  Tag: Look.Lucid        Scale: areas whose before/after screenshots clearly show rim, bevel, highlight and silk   Meter: builder + tester visual review of lg_* screenshots   Must: all areas   Plan: all areas
Q-721  Tag: Look.PhotoTruth   Scale: photos blurred / tinted / covered by glass   Meter: visual audit of every picture surface   Must: 0   Plan: 0
Q-722  Tag: Read.Contrast     Scale: text-on-glass contrast ratio   Meter: axe / contrast checker on 20 screens   Must: ≥4.5:1   Plan: ≥7:1 for body text
Q-723  Tag: Speed.Paint       Scale: ms added to first contentful paint vs before LG   Meter: Lighthouse desktop + mobile, 3 runs, 5 key pages   Must: ≤150   Plan: ≤50
Q-724  Tag: Speed.Smooth      Scale: frames per second during a toggle / tab animation   Meter: Chrome performance trace, 4× CPU throttle   Must: ≥45   Plan: ≥58
Q-725  Tag: Device.Works      Scale: broken layouts at 360 / 768 / 1024 / 1440 px on Chrome, Safari, Firefox   Meter: screenshot matrix   Must: 0   Plan: 0
Q-726  Tag: Safety.Regress    Scale: prior journeys failing; frozen PDFs changed   Meter: full regression + PDF hashes   Must: 0   Plan: 0
Q-727  Tag: Cost.AI           Scale: paid AI calls (silk is drawn in code, no AI images)   Meter: AI log diff   Must: 0   Plan: 0
```
