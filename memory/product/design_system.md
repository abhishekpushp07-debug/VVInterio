# VV Interio — Design System v2 ("Liquid Glass, no green")

Owner direction (Dec 2026): "Use these as design elements everywhere — I will give some more." Also: no green; sky blue, lightest teal and a baby-pink hint for selection tabs are the three primary colours.
References (read-only): `/opt/vv_source/design_refs/` — videos A–D plus extracted frames `*_f1…f4.jpg` (look at the frames before building):
- A `liquid_glass_kit_A` — frosted glass card on soft pastel blurred blobs; glossy pill buttons (primary gradient + teal secondary), glass search with ⌘K hint and round "+" button, round glass icon actions, small "v2.0 · Live" status pill.
- B `liquid_glass_controls_B` — frosted toggles, segmented controls, sliders, glowing primary button, glass search bar.
- C `glass_secure_inputs_C` — 6-digit code boxes with glowing focus ring; multi-select filter tokens (chips with ×, suggested chips with +); cylindrical wheel date picker; micro-detent stepper (− 24 +); strength bar; dark-glass variants with electric-blue glow; letter-spaced mono eyebrow labels ("PASSCODE VERIFICATION · 6-DIGIT OTP").
- D `soft_fluid_cards_D` — glass bubble with progress ring; day selector with floating selected pill; editorial two-tone headline sentences ("2 meetings move to the afternoon, and 3 people get told."); jelly/liquid draggable time blocks; list rows as white pills with initials avatars; soft back button circle.
- `current_menu_screenshot.webp` — the current phone drawer (dark navy). Move to the light glass style below.

## Tokens
- Background: warm white #FCFBF8 with a static ambient layer of 3 very soft blurred blobs — sky blue #9ED8F5, lightest teal #CFEFEA, baby pink #F9DCE5 (opacity 0.35–0.55, CSS radial gradients; optional 30 s slow drift, off under reduced motion).
- Ink text #1F2A37; secondary text #5B6676; hairlines rgba(31,42,55,0.08).
- Primary (sky blue): gradient #6BC0EC → #3A9AD6; deep sky #1F74B3 for text links/focus. Button text: white only when the darkest stop is ≥ 4.5 : 1 against it (use #2A86C6 → #1F74B3 for white text), otherwise ink text on light sky #CFEAF8 → #9ED8F5.
- Secondary (lightest teal): #E6F6F5 → #CDEFEA, ink text.
- Selected (baby-pink hint): fill #FBE6EC, edge #E8A9BC, ink text — tabs, segments, chips, selected cards, active nav item.
- Status without green: success = sky blue tick on #E3F3FC; warning = soft amber #F6E3C4 / #8A5A12; error = soft red #FBE3E3 / #B42318.
- Glass surface: rgba(255,255,255,0.55), backdrop-filter blur(20px) saturate(140%), 1 px inner highlight rgba(255,255,255,0.7), shadow 0 10px 30px rgba(31,42,55,0.08). Max 2 stacked blurred layers; solid #F7FAFC fallback when backdrop-filter is unsupported or on slow devices.
- Radius: panels 24–28 px, cards 20 px, controls 14–16 px, buttons/chips pill 999 px, icon actions 50 %.
- Type: serif display (Cormorant Garamond) for room/design/style names and editorial headlines; sans (Manrope) for UI; letter-spaced (0.12 em) small-caps eyebrow labels for section titles.
- Present mode / TV: same light theme, larger type and touch sizes (no dark variant).

## Components (build once as a shared kit; use everywhere)
| Component | Look | Use it for |
|---|---|---|
| GlassPanel / GlassCard | frosted surface, inner highlight | every page section, cards, drawers, dialogs |
| PillButton primary | glossy sky gradient, inner top highlight, soft glow; hover lift 1 px + glow; press scale 0.98 | one main action per screen |
| PillButton secondary | lightest-teal glass | second actions ("Watch film", "Compare") |
| IconAction | round glass 44 px; active filled sky | heart / favourite, share, add, settings |
| GlassSearch | glass field, left icon, ⌘K hint, round "+" beside it | library, World of Aesthetics, masters search, flat quick entry |
| Segmented / DaySelector | glass track, floating baby-pink selected pill that slides (spring ~280 ms) | Minimal / Modern / Luxe tabs, filters, chapter steps |
| Toggle / Slider | frosted track, glass knob | calculator options, prices show/hide |
| FilterTokens | chips with ×, suggested chips with + | product filters, area-type pickers |
| CodeInput (6 boxes) | glowing focus box, dash separator | TV pairing code, OTP for client room |
| WheelPicker | cylindrical scroll picker | visit date/time, move-in month |
| Stepper (− n +) | micro-detent, centred value box | quantities, tall units, floors, flats per floor |
| ProgressRing / GlassBubble | glass bubble with ring | readiness %, upload progress, price meter |
| EditorialSummary | two-tone serif sentence | summaries ("3 rooms changed, 12 stay included") |
| LiquidBlock | jelly draggable glass block | booking calendar slots |
| PillRow | white pill row with initials avatar | people, families, enquiries, timeline |
| StatusPill | small glass pill with dot | "Live", "Draft", "Ready" (dot colours from status tokens) |
| Sidebar / Drawer | light frosted glass (not dark navy); active item baby-pink pill; phone drawer is a glass sheet over blurred content | studio navigation |

## Motion
- Hover / press 160–200 ms ease-out; selection moves 260–320 ms spring; page enter fade + 8 px rise 220 ms; list stagger 30 ms; presenter crossfades 600 ms. Nothing else above 400 ms.
- Reduced motion: no drift, no stagger, instant state changes.
- Performance budget: blur only on chrome (nav, panels, controls), never over large photos; images stay crisp.

## Owner review page
`/studio/design-kit` (staff only): every component above (light mode only), so the owner can review and add more references later.

## Light-mode interaction details (owner: "No night mode — only light mode, aesthetic, beautiful, perfect")
There is NO night / dark mode anywhere, including Present mode on the TV (light presentation theme tuned for large screens). The owner's later references in `/opt/vv_source/design_refs/night/` are used only for their interaction ideas, rebuilt in the light Liquid-Glass style above (night_3, a cricket clip, is not a reference):
| Interaction | Use |
|---|---|
| Cover flow | the 5 InDesign styles of a category (Present mode + flat view) |
| Tilt card + soft hover glow | product and style cards (desktop only, off under reduced motion) |
| Text reveal | chapter titles in Present mode |
| Stories | quick style tour (tap through rooms) |
| Like counter / badge | favourites heart + count; favourites badge in the top menu |
| Toast with Undo / notification stack | every reversible action (favourite, Use in my flat, remove, assign board) |
| Skeleton, soft pulse / breath loaders | grid loading, Live Helper typing, AI price analysis "thinking" |
| Loading button with spinner | Generate looks, Confirm & create PDF |
| Big number + floating glass tabs | price analysis total, owner stats |
| Stepper, elastic slider | calculator quantities, contingency, budget band |
| Mini player | films library |
| Swipe actions | phone lists (families, enquiries) |

## Signature feel — "Lucid iPhone · Pearl · Water droplet" (owner, Dec 2026)
The whole light mode should feel like clear iPhone glass, a pearl's soft sheen, and a water droplet's glossy curve. Tasteful and quiet, never rainbow or kitsch.
- Lucid glass: very clear frosted glass — rgba(255,255,255,0.42), blur 14–18 px, saturate 150 %, brightness 1.04; crisp 1 px bright rim rgba(255,255,255,0.85); generous iPhone-like rounded corners (continuous / squircle feel: large radii, no sharp corners anywhere).
- Pearl surfaces: pearl white base #FBFAF8 with a faint iridescent sheen — a low-opacity (6–10 %) gradient of baby pink #F9DCE5, sky #CFEAF8 and lightest teal #DDF3F0 laid over cards, panels and the selected pill. On desktop the sheen angle drifts slightly with the pointer (throttled); static on touch devices and under reduced motion. No green in the sheen.
- Water-droplet controls: buttons, segmented pills, toggles' knobs, chips and icon actions look convex like a droplet — a soft top-left specular highlight (radial white 70 % → 0), a gentle inner shadow at the bottom edge, a bright rim, and a faint refraction of what's behind (backdrop blur + saturate). The selected pill "settles" like a droplet: slide + tiny overshoot (scale 1 → 1.03 → 1, ~300 ms spring).
- Tap feedback: a soft circular ripple of light from the touch point (300 ms), not a coloured ink splash.
- Pearl bubbles: progress rings, readiness %, upload progress and loaders use the glass-bubble style (reference D) with a pearl sheen.
- Icons: thin rounded strokes (1.5 px), consistent set.
- Photos stay perfectly crisp and colour-true — sheen, blur and highlights apply only to chrome, never over product or room images.
- Performance: CSS only (gradients, shadows, backdrop-filter); no WebGL; ≤ 2 stacked blur layers; solid pearl fallback where backdrop-filter is missing.

## Owner tweaks (Dec 12, from phone screenshots)
- Sidebar / phone drawer background = the same lightest-teal droplet gradient as the horizontal "Families" bar in the Library (≈ #DDF3F0 → #CFEFEA, glassy, with the pearl sheen), not near-white.
- Baby pink must be ~75 % faded — only a hint. Selected fill ≈ rgba(249,220,229,0.25) (≈ #FDF3F6) with a very soft edge ≈ rgba(232,169,188,0.35); never a solid pink block.
- "Bubbly bubbly": rounder, softer, more droplet — fully pill-shaped selected items and bars, softer glossy highlights, gentle droplet settle animation on selection.

## v3 — "Liquid Lucidity" (owner, Dec 13 2026) — supersedes conflicting lines above
Owner: "I am not asking you to just see the toggle — see the lucidity, the effect. I want it in my whole website and application… so aesthetic, so beautiful." References: `/app/memory/product/refs/liquid_glass/` (4 frames of a glass toggle morphing). Full phase: [plan_liquid_glass.md](plan_liquid_glass.md).
- Material: thick lucid glass with real depth — bright outer hairline rim, inner bevel, soft bottom inner shadow, curved top specular highlight, champagne/pearl glints that travel along the rim when a control moves.
- Refraction: glass controls bend what is behind them at their edges (SVG displacement where supported; matching non-refraction look on Safari/Firefox/slow devices). This replaces the earlier "CSS only; no WebGL" line only to allow SVG filters — still no WebGL, still ≤ 2 stacked blur layers per view.
- Silk light: backgrounds are satin silk waves with a fine brushed grain and a slow light sweep (static on phones and under reduced motion), drawn in code. Each app area has its own silk tint (table in plan_liquid_glass.md); the faded baby-pink selected rule stays.
- Liquidity: knobs and selection pills stretch in the direction of travel, narrow into a round lens mid-way, then settle with a small overshoot (~320–420 ms spring). Reduced motion = instant.
- Still light-only. The dark frames are studied for glass, rim glow and morph only — no dark mode, no theme toggle feature.
- Photos remain crisp and colour-true; glass, silk, refraction and glints never cover product or room photos.
